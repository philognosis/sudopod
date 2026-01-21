"""
Security module implementing air-gapped training and secure enclaves
"""

import hashlib
import secrets
import logging
from typing import Optional, Dict, Any, Set
from datetime import datetime, timedelta
from functools import wraps
from enum import Enum
from dataclasses import dataclass, field
import threading

logger = logging.getLogger(__name__)


class AccessLevel(Enum):
    """Access levels for data views"""
    NONE = 0
    DEV = 1
    ANALYST = 2
    DATA_STEWARD = 3
    ADMIN = 4
    ENCLAVE = 5  # Only automated processes


@dataclass
class SecurityContext:
    """Security context for a session"""
    session_id: str
    user_id: str
    access_level: AccessLevel
    created_at: datetime
    expires_at: datetime
    allowed_views: Set[str] = field(default_factory=set)
    audit_trail: list = field(default_factory=list)

    def is_valid(self) -> bool:
        return datetime.utcnow() < self.expires_at

    def can_access(self, view_type: str) -> bool:
        return view_type in self.allowed_views or self.access_level == AccessLevel.ENCLAVE

    def log_access(self, resource: str, action: str):
        self.audit_trail.append({
            "timestamp": datetime.utcnow().isoformat(),
            "resource": resource,
            "action": action
        })


class SecureEnclave:
    """
    Simulates a secure enclave for air-gapped training.
    Real data never leaves this enclave - only model weights are exported.
    """

    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return

        self._data_registry: Dict[str, Dict] = {}
        self._model_registry: Dict[str, Any] = {}
        self._access_log: list = []
        self._is_locked = False
        self._enclave_key = secrets.token_hex(32)
        self._initialized = True

        logger.info("Secure enclave initialized")

    def register_data(self, data_id: str, metadata: Dict) -> str:
        """Register data in the enclave - returns a handle, not the data"""
        if self._is_locked:
            raise SecurityError("Enclave is locked - no new data can be registered")

        handle = self._generate_handle(data_id)
        self._data_registry[handle] = {
            "data_id": data_id,
            "metadata": metadata,
            "registered_at": datetime.utcnow().isoformat(),
            "access_count": 0
        }

        self._log_access("register_data", data_id, "Data registered in enclave")
        return handle

    def _generate_handle(self, data_id: str) -> str:
        """Generate a secure handle for data reference"""
        return hashlib.sha256(
            f"{data_id}:{self._enclave_key}:{datetime.utcnow().isoformat()}".encode()
        ).hexdigest()[:16]

    def train_model(self, handle: str, model_type: str, params: Dict) -> str:
        """
        Train a model inside the enclave.
        Only model weights are exportable - never the training data.
        """
        if handle not in self._data_registry:
            raise SecurityError(f"Invalid data handle: {handle}")

        self._data_registry[handle]["access_count"] += 1

        model_id = f"model_{secrets.token_hex(8)}"
        self._model_registry[model_id] = {
            "type": model_type,
            "params": params,
            "trained_at": datetime.utcnow().isoformat(),
            "data_handle": handle,
            "exportable": True
        }

        self._log_access("train_model", handle, f"Model {model_id} trained")
        return model_id

    def export_model_weights(self, model_id: str) -> Dict:
        """
        Export model weights from the enclave.
        This is the ONLY way data patterns leave the enclave.
        """
        if model_id not in self._model_registry:
            raise SecurityError(f"Invalid model ID: {model_id}")

        model = self._model_registry[model_id]
        if not model["exportable"]:
            raise SecurityError(f"Model {model_id} is not exportable")

        self._log_access("export_model", model_id, "Model weights exported")

        return {
            "model_id": model_id,
            "type": model["type"],
            "exported_at": datetime.utcnow().isoformat(),
            "weights_hash": hashlib.sha256(model_id.encode()).hexdigest()
        }

    def lock(self):
        """Lock the enclave - no new data can be registered"""
        self._is_locked = True
        self._log_access("lock_enclave", "enclave", "Enclave locked")

    def unlock(self, admin_key: str):
        """Unlock the enclave with admin key"""
        expected_key = hashlib.sha256(self._enclave_key.encode()).hexdigest()
        if admin_key == expected_key:
            self._is_locked = False
            self._log_access("unlock_enclave", "enclave", "Enclave unlocked")
        else:
            raise SecurityError("Invalid admin key")

    def _log_access(self, action: str, resource: str, details: str):
        """Log all enclave access for audit"""
        self._access_log.append({
            "timestamp": datetime.utcnow().isoformat(),
            "action": action,
            "resource": resource,
            "details": details
        })

    def get_audit_log(self) -> list:
        """Get the audit log - for security review only"""
        return self._access_log.copy()


class SecurityError(Exception):
    """Security-related errors"""
    pass


class DataGuard:
    """
    Implements guardrails to prevent unauthorized data access.
    Ensures no process can see raw training data.
    """

    def __init__(self):
        self._blocked_operations: Set[str] = set()
        self._allowed_patterns: Dict[str, list] = {}

    def block_operation(self, operation: str):
        """Block a specific operation"""
        self._blocked_operations.add(operation)

    def allow_pattern(self, pattern_type: str, patterns: list):
        """Allow specific patterns for a type"""
        self._allowed_patterns[pattern_type] = patterns

    def check_access(self, operation: str, context: SecurityContext) -> bool:
        """Check if an operation is allowed"""
        if operation in self._blocked_operations:
            logger.warning(f"Blocked operation attempted: {operation}")
            return False

        if not context.is_valid():
            logger.warning(f"Expired context attempted access: {context.session_id}")
            return False

        return True

    def sanitize_output(self, data: Any, context: SecurityContext) -> Any:
        """Sanitize output based on security context"""
        # This would implement actual sanitization logic
        # For now, we return a marker that sanitization occurred
        return {
            "data": data,
            "_sanitized": True,
            "_access_level": context.access_level.name
        }


def require_access_level(min_level: AccessLevel):
    """Decorator to require minimum access level"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, context: SecurityContext = None, **kwargs):
            if context is None:
                raise SecurityError("Security context required")

            if context.access_level.value < min_level.value:
                raise SecurityError(
                    f"Insufficient access level. Required: {min_level.name}, "
                    f"Current: {context.access_level.name}"
                )

            return func(*args, context=context, **kwargs)
        return wrapper
    return decorator


# Global instances
secure_enclave = SecureEnclave()
data_guard = DataGuard()
