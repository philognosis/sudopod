"""
Hierarchy Generator - Generates synthetic hierarchical data (org charts)
"""

import random
import logging
from typing import Dict, List, Any, Optional, Iterator, Tuple
from dataclasses import dataclass, field
from collections import defaultdict

from faker import Faker

from .base import BaseGenerator, register_generator
from .tabular import TabularGenerator
from ..models.schemas import (
    TableSchema,
    PrivacyProfile
)
from ..analyzers.pattern_analyzer import PatternProfile
from ..analyzers.relationship_analyzer import HierarchyProfile

logger = logging.getLogger(__name__)


@dataclass
class OrgNode:
    """A node in the organizational hierarchy"""
    id: Any
    parent_id: Optional[Any]
    level: int
    data: Dict[str, Any]
    children: List['OrgNode'] = field(default_factory=list)


@register_generator("hierarchy")
class HierarchyGenerator(BaseGenerator):
    """
    Generates synthetic hierarchical data like org charts.
    Uses top-down generation to ensure valid reporting lines.
    Prevents circular references and orphan nodes.
    """

    def __init__(
        self,
        schema: TableSchema,
        patterns: Dict[str, PatternProfile],
        privacy: PrivacyProfile,
        hierarchy_profile: Optional[HierarchyProfile] = None
    ):
        super().__init__(schema, patterns, privacy)

        self.hierarchy_profile = hierarchy_profile
        self.faker = Faker()

        # Hierarchy settings
        self.id_column = hierarchy_profile.id_column if hierarchy_profile else 'id'
        self.parent_column = hierarchy_profile.parent_column if hierarchy_profile else 'manager_id'

        # Learned characteristics
        self.target_depth = 5
        self.avg_children = 4.0
        self.level_distribution: Dict[int, int] = {}

        # Generation state
        self._current_id = 1
        self._nodes: List[OrgNode] = []
        self._root_nodes: List[OrgNode] = []

        # Tabular generator for non-hierarchy columns
        self._tabular_generator: Optional[TabularGenerator] = None

    def train(self, data: List[Dict[str, Any]]) -> bool:
        """Learn hierarchy structure from real data"""
        if not data:
            return False

        logger.info(f"Training hierarchy generator on {len(data)} records")

        if self.hierarchy_profile:
            self.target_depth = self.hierarchy_profile.max_depth
            self.avg_children = self.hierarchy_profile.avg_children
            self.level_distribution = self.hierarchy_profile.levels
        else:
            # Learn from data
            self._learn_structure(data)

        # Create tabular generator for other columns
        self._tabular_generator = TabularGenerator(
            self.schema,
            self.patterns,
            self.privacy
        )
        self._tabular_generator.train(data)

        self._is_trained = True
        return True

    def _learn_structure(self, data: List[Dict[str, Any]]):
        """Learn hierarchy structure from data"""
        # Build parent-child relationships
        children_count: Dict[Any, int] = defaultdict(int)
        node_levels: Dict[Any, int] = {}
        roots = []

        # First pass: identify roots and build child counts
        id_set = {row.get(self.id_column) for row in data if row.get(self.id_column) is not None}

        for row in data:
            node_id = row.get(self.id_column)
            parent_id = row.get(self.parent_column)

            if parent_id is None or parent_id not in id_set:
                roots.append(node_id)
                node_levels[node_id] = 0
            else:
                children_count[parent_id] += 1

        # Calculate depths using BFS
        to_process = list(roots)
        while to_process:
            current_id = to_process.pop(0)
            current_level = node_levels.get(current_id, 0)

            for row in data:
                if row.get(self.parent_column) == current_id:
                    child_id = row.get(self.id_column)
                    node_levels[child_id] = current_level + 1
                    to_process.append(child_id)

        # Calculate statistics
        if node_levels:
            self.target_depth = max(node_levels.values()) + 1

        if children_count:
            counts = [c for c in children_count.values() if c > 0]
            self.avg_children = sum(counts) / len(counts) if counts else 3.0

        # Level distribution
        self.level_distribution = defaultdict(int)
        for level in node_levels.values():
            self.level_distribution[level] += 1

    def generate(self, count: int) -> Iterator[Dict[str, Any]]:
        """Generate synthetic hierarchical data"""
        # Reset state
        self._nodes = []
        self._root_nodes = []
        self._current_id = 1

        # Calculate structure
        num_roots = max(1, count // (self.target_depth * int(self.avg_children)))

        # Generate roots first
        for _ in range(num_roots):
            root = self._generate_node(level=0, parent_id=None)
            self._root_nodes.append(root)
            self._nodes.append(root)

        # Generate children recursively
        self._generate_children(self._root_nodes, count - num_roots)

        # Yield all nodes in order
        for node in self._nodes:
            self._generation_count += 1
            yield node.data

    def generate_batch(self, count: int) -> List[Dict[str, Any]]:
        return list(self.generate(count))

    def _generate_node(
        self,
        level: int,
        parent_id: Optional[Any]
    ) -> OrgNode:
        """Generate a single node"""
        node_id = self._current_id
        self._current_id += 1

        # Generate base data using tabular generator
        if self._tabular_generator:
            data = self._tabular_generator._generate_record()
        else:
            data = {}

        # Override hierarchy-specific columns
        data[self.id_column] = node_id
        data[self.parent_column] = parent_id

        # Add level-appropriate attributes
        data = self._enhance_by_level(data, level)

        return OrgNode(
            id=node_id,
            parent_id=parent_id,
            level=level,
            data=data
        )

    def _generate_children(
        self,
        parent_nodes: List[OrgNode],
        remaining_count: int
    ):
        """Recursively generate children for parent nodes"""
        if remaining_count <= 0 or not parent_nodes:
            return

        next_level_parents = []
        nodes_per_parent = max(1, remaining_count // len(parent_nodes))

        for parent in parent_nodes:
            if remaining_count <= 0:
                break

            # Determine number of children
            if parent.level >= self.target_depth - 1:
                num_children = 0  # Leaf nodes have no children
            else:
                # Sample from distribution around average
                num_children = self._sample_children_count(parent.level)
                num_children = min(num_children, remaining_count)

            for _ in range(num_children):
                child = self._generate_node(
                    level=parent.level + 1,
                    parent_id=parent.id
                )
                parent.children.append(child)
                self._nodes.append(child)
                remaining_count -= 1

                if child.level < self.target_depth - 1:
                    next_level_parents.append(child)

        # Recurse to next level
        if next_level_parents and remaining_count > 0:
            self._generate_children(next_level_parents, remaining_count)

    def _sample_children_count(self, level: int) -> int:
        """Sample number of children based on level"""
        # Higher levels tend to have more direct reports
        base = self.avg_children

        # Adjust by level (executives have fewer, middle managers more)
        if level == 0:
            base *= 0.8  # CEOs have fewer direct reports
        elif level == 1:
            base *= 1.0  # VPs
        elif level == 2:
            base *= 1.2  # Directors
        elif level == 3:
            base *= 1.1  # Managers
        else:
            base *= 0.6  # Lower levels

        # Add variance
        min_children = max(0, int(base * 0.5))
        max_children = int(base * 1.5)

        return random.randint(min_children, max_children)

    def _enhance_by_level(self, data: Dict[str, Any], level: int) -> Dict[str, Any]:
        """Enhance data based on hierarchy level"""
        # Typical title/role by level
        level_titles = {
            0: ["CEO", "President", "Founder"],
            1: ["VP", "Senior VP", "EVP", "Chief Officer"],
            2: ["Director", "Senior Director", "Head of"],
            3: ["Manager", "Senior Manager", "Team Lead"],
            4: ["Senior Engineer", "Senior Analyst", "Lead"],
            5: ["Engineer", "Analyst", "Specialist", "Coordinator"],
        }

        titles = level_titles.get(level, level_titles[5])

        # Find and update title/role columns
        for col in self.schema.columns:
            if col.name.lower() in ['title', 'job_title', 'position']:
                data[col.name] = random.choice(titles)
            elif col.name.lower() in ['level', 'grade', 'band']:
                data[col.name] = level
            elif col.name.lower() in ['is_manager', 'has_reports']:
                data[col.name] = level < self.target_depth - 1

        # Salary tends to increase with level (if applicable)
        for col in self.schema.columns:
            if col.name.lower() in ['salary', 'compensation', 'base_salary']:
                if isinstance(data.get(col.name), (int, float)):
                    # Increase salary by level
                    multiplier = 1.0 + (self.target_depth - level) * 0.3
                    data[col.name] = round(data[col.name] * multiplier, -3)

        return data

    def get_roots(self) -> List[OrgNode]:
        """Get root nodes after generation"""
        return self._root_nodes

    def get_by_level(self, level: int) -> List[OrgNode]:
        """Get all nodes at a specific level"""
        return [n for n in self._nodes if n.level == level]

    def validate_hierarchy(self) -> Dict[str, Any]:
        """Validate the generated hierarchy"""
        issues = []

        # Check for orphans
        ids = {n.id for n in self._nodes}
        for node in self._nodes:
            if node.parent_id is not None and node.parent_id not in ids:
                issues.append(f"Orphan node: {node.id} references non-existent parent {node.parent_id}")

        # Check for circular references
        visited = set()

        def has_cycle(node_id, path):
            if node_id in path:
                return True
            if node_id in visited:
                return False

            path.add(node_id)
            visited.add(node_id)

            node = next((n for n in self._nodes if n.id == node_id), None)
            if node and node.parent_id is not None:
                if has_cycle(node.parent_id, path):
                    return True

            path.remove(node_id)
            return False

        for node in self._nodes:
            if has_cycle(node.id, set()):
                issues.append(f"Circular reference detected involving node {node.id}")

        # Check depth
        actual_depth = max((n.level for n in self._nodes), default=0) + 1

        return {
            "valid": len(issues) == 0,
            "issues": issues,
            "total_nodes": len(self._nodes),
            "root_count": len(self._root_nodes),
            "actual_depth": actual_depth,
            "target_depth": self.target_depth
        }
