"""
Relationship Analyzer - Discovers and analyzes table relationships
"""

import logging
from typing import Dict, List, Any, Optional, Set, Tuple
from dataclasses import dataclass, field
from collections import defaultdict

from ..connectors.base import BaseConnector
from ..models.schemas import (
    Relationship,
    RelationshipType,
    TableSchema
)

logger = logging.getLogger(__name__)


@dataclass
class RelationshipProfile:
    """Detailed profile of a relationship"""
    relationship: Relationship
    source_cardinality: int = 0
    target_cardinality: int = 0
    referential_integrity: float = 1.0  # Percentage of valid references
    orphan_count: int = 0  # Source rows with no matching target
    null_fk_count: int = 0  # Source rows with null FK
    coverage: float = 1.0  # Percentage of target rows referenced


@dataclass
class HierarchyProfile:
    """Profile of a hierarchical structure (org chart)"""
    table_name: str
    id_column: str
    parent_column: str
    max_depth: int = 0
    avg_children: float = 0.0
    root_count: int = 0
    leaf_count: int = 0
    levels: Dict[int, int] = field(default_factory=dict)  # level -> count


class RelationshipAnalyzer:
    """
    Analyzes relationships between tables including:
    - Foreign key relationships
    - Self-referential hierarchies (org charts)
    - Implicit relationships (naming conventions)
    """

    def __init__(self, connector: BaseConnector):
        self.connector = connector
        self._relationship_cache: Dict[str, RelationshipProfile] = {}
        self._hierarchy_cache: Dict[str, HierarchyProfile] = {}

    def analyze_all(
        self,
        table_schemas: Dict[str, TableSchema]
    ) -> Tuple[List[RelationshipProfile], List[HierarchyProfile]]:
        """
        Analyze all relationships in the database.

        Returns:
            Tuple of (relationship_profiles, hierarchy_profiles)
        """
        # Get explicit relationships
        explicit_rels = self.connector.get_relationships()

        # Analyze each relationship
        rel_profiles = []
        for rel in explicit_rels:
            profile = self.analyze_relationship(rel)
            rel_profiles.append(profile)
            self._relationship_cache[rel.id] = profile

        # Discover implicit relationships
        implicit_rels = self._discover_implicit_relationships(table_schemas)
        for rel in implicit_rels:
            if not self._relationship_exists(rel, explicit_rels):
                profile = self.analyze_relationship(rel)
                rel_profiles.append(profile)

        # Analyze hierarchies
        hierarchy_profiles = []
        for table_name, schema in table_schemas.items():
            if schema.is_hierarchical and schema.hierarchy_column:
                profile = self.analyze_hierarchy(
                    table_name,
                    schema.primary_keys[0] if schema.primary_keys else 'id',
                    schema.hierarchy_column
                )
                hierarchy_profiles.append(profile)
                self._hierarchy_cache[table_name] = profile

        return rel_profiles, hierarchy_profiles

    def analyze_relationship(self, relationship: Relationship) -> RelationshipProfile:
        """Analyze a specific relationship for integrity and patterns"""
        profile = RelationshipProfile(relationship=relationship)

        try:
            # Get cardinalities
            profile.source_cardinality = self.connector.get_row_count(
                relationship.source_table
            )
            profile.target_cardinality = self.connector.get_row_count(
                relationship.target_table
            )

            # Sample source table to check referential integrity
            source_sample = self.connector.sample_data(
                relationship.source_table,
                sample_size=1000
            )

            target_sample = self.connector.sample_data(
                relationship.target_table,
                sample_size=5000
            )

            # Build target key set
            target_keys = set()
            for row in target_sample:
                key = row.get(relationship.target_column)
                if key is not None:
                    target_keys.add(key)

            # Check source references
            valid_refs = 0
            null_refs = 0
            orphan_refs = 0

            for row in source_sample:
                fk_value = row.get(relationship.source_column)
                if fk_value is None:
                    null_refs += 1
                elif fk_value in target_keys:
                    valid_refs += 1
                else:
                    orphan_refs += 1

            total = len(source_sample)
            if total > 0:
                profile.referential_integrity = valid_refs / (total - null_refs) if (total - null_refs) > 0 else 1.0
                profile.null_fk_count = null_refs
                profile.orphan_count = orphan_refs

            # Calculate coverage (what % of target rows are referenced)
            referenced_keys = set()
            for row in source_sample:
                fk_value = row.get(relationship.source_column)
                if fk_value is not None:
                    referenced_keys.add(fk_value)

            if target_keys:
                profile.coverage = len(referenced_keys & target_keys) / len(target_keys)

        except Exception as e:
            logger.warning(f"Error analyzing relationship: {str(e)}")

        return profile

    def analyze_hierarchy(
        self,
        table_name: str,
        id_column: str,
        parent_column: str
    ) -> HierarchyProfile:
        """
        Analyze a hierarchical structure (e.g., org chart).
        """
        profile = HierarchyProfile(
            table_name=table_name,
            id_column=id_column,
            parent_column=parent_column
        )

        try:
            # Get all rows
            data = list(self.connector.read_data(table_name))

            if not data:
                return profile

            # Build parent-child map
            children: Dict[Any, List[Any]] = defaultdict(list)
            all_ids: Set[Any] = set()
            parents: Set[Any] = set()

            for row in data:
                node_id = row.get(id_column)
                parent_id = row.get(parent_column)

                if node_id is not None:
                    all_ids.add(node_id)

                if parent_id is not None:
                    children[parent_id].append(node_id)
                    parents.add(parent_id)

            # Find roots (nodes with no parent or null parent)
            roots = []
            for row in data:
                parent_id = row.get(parent_column)
                if parent_id is None or parent_id not in all_ids:
                    roots.append(row.get(id_column))

            profile.root_count = len(roots)

            # Find leaves (nodes with no children)
            leaves = all_ids - parents
            profile.leaf_count = len(leaves)

            # Calculate depths and level counts
            levels: Dict[int, int] = defaultdict(int)

            def get_depth(node_id: Any, visited: Set[Any] = None) -> int:
                if visited is None:
                    visited = set()

                if node_id in visited:
                    return 0  # Circular reference

                visited.add(node_id)

                child_depths = []
                for child in children.get(node_id, []):
                    child_depths.append(get_depth(child, visited.copy()))

                return 1 + max(child_depths) if child_depths else 1

            # Calculate max depth from roots
            max_depth = 0
            for root in roots:
                depth = get_depth(root)
                max_depth = max(max_depth, depth)

            profile.max_depth = max_depth

            # Calculate level distribution
            def assign_levels(node_id: Any, level: int, visited: Set[Any]):
                if node_id in visited:
                    return
                visited.add(node_id)

                levels[level] += 1
                for child in children.get(node_id, []):
                    assign_levels(child, level + 1, visited)

            visited: Set[Any] = set()
            for root in roots:
                assign_levels(root, 0, visited)

            profile.levels = dict(levels)

            # Calculate average children per non-leaf node
            non_leaves = parents
            if non_leaves:
                total_children = sum(len(children[p]) for p in non_leaves)
                profile.avg_children = total_children / len(non_leaves)

        except Exception as e:
            logger.warning(f"Error analyzing hierarchy: {str(e)}")

        return profile

    def _discover_implicit_relationships(
        self,
        table_schemas: Dict[str, TableSchema]
    ) -> List[Relationship]:
        """
        Discover implicit relationships based on naming conventions.
        E.g., 'user_id' in orders table likely references 'id' in users table.
        """
        implicit_rels = []

        # Build map of table -> primary keys
        pk_map: Dict[str, str] = {}
        for table_name, schema in table_schemas.items():
            if schema.primary_keys:
                pk_map[table_name] = schema.primary_keys[0]

        # Check each table for potential FK columns
        for table_name, schema in table_schemas.items():
            for column in schema.columns:
                if column.is_foreign_key:
                    continue  # Already explicit

                col_name = column.name.lower()

                # Check for _id suffix pattern
                if col_name.endswith('_id'):
                    potential_table = col_name[:-3]  # Remove '_id'

                    # Check if matching table exists
                    for other_table in table_schemas.keys():
                        other_lower = other_table.lower()

                        # Check singular/plural matches
                        if (other_lower == potential_table or
                            other_lower == potential_table + 's' or
                            other_lower + 's' == potential_table or
                            other_lower.rstrip('s') == potential_table):

                            # Found potential relationship
                            target_pk = pk_map.get(other_table, 'id')

                            rel = Relationship(
                                name=f"implicit_{table_name}_{column.name}",
                                type=RelationshipType.MANY_TO_ONE,
                                source_table=table_name,
                                source_column=column.name,
                                target_table=other_table,
                                target_column=target_pk,
                                is_hierarchical=(table_name == other_table)
                            )
                            implicit_rels.append(rel)
                            break

        return implicit_rels

    def _relationship_exists(
        self,
        rel: Relationship,
        existing: List[Relationship]
    ) -> bool:
        """Check if a relationship already exists"""
        for existing_rel in existing:
            if (existing_rel.source_table == rel.source_table and
                existing_rel.source_column == rel.source_column and
                existing_rel.target_table == rel.target_table and
                existing_rel.target_column == rel.target_column):
                return True
        return False

    def get_generation_order(
        self,
        relationships: List[Relationship],
        tables: List[str]
    ) -> List[str]:
        """
        Determine optimal order for generating synthetic data.
        Tables without dependencies come first.
        """
        # Build dependency graph
        dependencies: Dict[str, Set[str]] = {t: set() for t in tables}

        for rel in relationships:
            if rel.source_table in tables and rel.target_table in tables:
                if rel.source_table != rel.target_table:  # Exclude self-referential
                    dependencies[rel.source_table].add(rel.target_table)

        # Topological sort with cycle detection
        ordered = []
        visited = set()
        in_progress = set()

        def visit(table: str) -> bool:
            if table in ordered:
                return True
            if table in in_progress:
                # Cycle detected
                return False

            in_progress.add(table)

            for dep in dependencies.get(table, []):
                if dep in tables and dep not in ordered:
                    if not visit(dep):
                        # Break cycle by adding dependency anyway
                        pass

            in_progress.remove(table)
            ordered.append(table)
            return True

        for table in tables:
            if table not in ordered:
                visit(table)

        return ordered

    def get_hierarchy_generation_strategy(
        self,
        hierarchy: HierarchyProfile
    ) -> Dict[str, Any]:
        """
        Get strategy for generating hierarchical data.
        Returns parameters for top-down generation.
        """
        return {
            "strategy": "top_down",
            "root_count": hierarchy.root_count,
            "target_depth": hierarchy.max_depth,
            "avg_children_per_node": hierarchy.avg_children,
            "level_distribution": hierarchy.levels,
            "generate_balanced": hierarchy.avg_children < 10,
        }
