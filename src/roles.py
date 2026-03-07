"""User roles management for the Vo3lk3r automation orchestrator.

Defines:
- :class:`Permission` — granular capability flags
- :class:`UserRole` — named roles with associated permission sets
- :class:`RoleManager` — assign/query roles for a user
- :class:`PermissionDeniedError` — raised when access is not allowed

Usage::

    from src.roles import UserRole, Permission, RoleManager, PermissionDeniedError

    manager = RoleManager()
    manager.assign("alice", UserRole.ADMIN)
    manager.require("alice", Permission.RUN_AUTOMATION)   # OK
    manager.require("bob", Permission.RUN_AUTOMATION)     # raises PermissionDeniedError
"""

from __future__ import annotations

from enum import auto
from enum import Flag
from enum import StrEnum

from src.errors import ErrorContext
from src.errors import Vo3lk3rError
from src.cli_exit_codes import ExitCode


# ---------------------------------------------------------------------------
# Permissions
# ---------------------------------------------------------------------------


class Permission(Flag):
    """Granular permission flags used for role-based access control.

    Permissions can be combined with ``|``.
    """

    NONE = 0

    # Read-only access
    VIEW_REPORTS = auto()
    VIEW_AUDIT = auto()
    VIEW_CONFIG = auto()

    # Operational access
    RUN_AUTOMATION = auto()
    RUN_COMPLIANCE = auto()
    RUN_CONTENT_BUILD = auto()
    RUN_CASE_PACK = auto()
    RUN_EVALUATION = auto()

    # Administrative access
    MANAGE_CONFIG = auto()
    MANAGE_USERS = auto()
    MANAGE_ROLES = auto()

    # Convenience composites
    READ_ALL = VIEW_REPORTS | VIEW_AUDIT | VIEW_CONFIG
    OPERATE_ALL = RUN_AUTOMATION | RUN_COMPLIANCE | RUN_CONTENT_BUILD | RUN_CASE_PACK | RUN_EVALUATION
    ADMIN_ALL = MANAGE_CONFIG | MANAGE_USERS | MANAGE_ROLES


# ---------------------------------------------------------------------------
# Roles
# ---------------------------------------------------------------------------


class UserRole(StrEnum):
    """Named roles for the Vo3lk3r automation orchestrator.

    Each role maps to a fixed :class:`Permission` set via
    :data:`ROLE_PERMISSIONS`.
    """

    ADMIN = auto()
    OPERATOR = auto()
    AUDITOR = auto()
    VIEWER = auto()


#: Immutable mapping from :class:`UserRole` to granted :class:`Permission` flags.
ROLE_PERMISSIONS: dict[UserRole, Permission] = {
    UserRole.ADMIN: Permission.READ_ALL | Permission.OPERATE_ALL | Permission.ADMIN_ALL,
    UserRole.OPERATOR: Permission.READ_ALL | Permission.OPERATE_ALL,
    UserRole.AUDITOR: Permission.VIEW_REPORTS | Permission.VIEW_AUDIT,
    UserRole.VIEWER: Permission.VIEW_REPORTS,
}


def permissions_for(role: UserRole) -> Permission:
    """Return the :class:`Permission` set granted to *role*.

    Args:
        role: A :class:`UserRole` value.

    Returns:
        Combined :class:`Permission` flags granted to *role*.

    Raises:
        ValueError: If *role* is not a known :class:`UserRole`.
    """
    try:
        return ROLE_PERMISSIONS[role]
    except KeyError:
        raise ValueError(f"Unknown role: {role!r}") from None


# ---------------------------------------------------------------------------
# Errors
# ---------------------------------------------------------------------------


class PermissionDeniedError(Vo3lk3rError):
    """Raised when a user lacks the required permission.

    Attributes:
        exit_code: :attr:`ExitCode.COMPLIANCE_ERROR` (10)
    """

    exit_code = ExitCode.COMPLIANCE_ERROR

    def __init__(
        self,
        user: str,
        required: Permission,
        *,
        context: ErrorContext | None = None,
    ) -> None:
        super().__init__(
            f"User {user!r} lacks permission {required.name!r}",
            exit_code=ExitCode.COMPLIANCE_ERROR,
            context=context
            or ErrorContext(
                function_name="require",
                affected_data={"user": user, "required_permission": required.name},
            ),
        )
        self.user = user
        self.required = required


# ---------------------------------------------------------------------------
# RoleManager
# ---------------------------------------------------------------------------


class RoleManager:
    """Assign and query user roles.

    Roles are stored in memory; no persistence is assumed so that the class
    can be used as a lightweight in-process registry.

    Example::

        manager = RoleManager()
        manager.assign("alice", UserRole.ADMIN)
        assert manager.has_permission("alice", Permission.MANAGE_USERS)
        manager.require("alice", Permission.MANAGE_USERS)  # OK

        manager.assign("bob", UserRole.VIEWER)
        manager.require("bob", Permission.MANAGE_USERS)    # raises PermissionDeniedError
    """

    def __init__(self) -> None:
        self._roles: dict[str, UserRole] = {}

    # ------------------------------------------------------------------
    # Mutation
    # ------------------------------------------------------------------

    def assign(self, user: str, role: UserRole) -> None:
        """Assign *role* to *user*, replacing any previous role.

        Args:
            user: Unique user identifier (non-empty string).
            role: The :class:`UserRole` to grant.

        Raises:
            ValueError: If *user* is empty or *role* is not a valid
                :class:`UserRole`.
        """
        if not user or not user.strip():
            raise ValueError("user must be a non-empty string")
        if not isinstance(role, UserRole):
            raise ValueError(f"role must be a UserRole, got {type(role).__name__!r}")
        self._roles[user] = role

    def revoke(self, user: str) -> bool:
        """Remove any role assignment for *user*.

        Args:
            user: Unique user identifier.

        Returns:
            ``True`` if a role was removed, ``False`` if the user had no role.
        """
        return self._roles.pop(user, None) is not None

    # ------------------------------------------------------------------
    # Queries
    # ------------------------------------------------------------------

    def role_of(self, user: str) -> UserRole | None:
        """Return the current :class:`UserRole` for *user*, or ``None``.

        Args:
            user: Unique user identifier.

        Returns:
            The assigned :class:`UserRole`, or ``None`` if unassigned.
        """
        return self._roles.get(user)

    def has_permission(self, user: str, permission: Permission) -> bool:
        """Return whether *user* holds *permission*.

        A user with no assigned role is treated as having no permissions.

        Args:
            user: Unique user identifier.
            permission: The :class:`Permission` flag to check.

        Returns:
            ``True`` if the user's role grants *permission*.
        """
        role = self._roles.get(user)
        if role is None:
            return False
        granted = permissions_for(role)
        return bool(granted & permission)

    def require(self, user: str, permission: Permission) -> None:
        """Assert that *user* holds *permission*, raising if not.

        Args:
            user: Unique user identifier.
            permission: The :class:`Permission` flag required.

        Raises:
            PermissionDeniedError: If the user lacks *permission*.
        """
        if not self.has_permission(user, permission):
            raise PermissionDeniedError(user, permission)

    def list_users(self) -> list[str]:
        """Return a sorted list of all users with assigned roles.

        Returns:
            Sorted list of user identifiers.
        """
        return sorted(self._roles.keys())


__all__ = [
    "Permission",
    "UserRole",
    "ROLE_PERMISSIONS",
    "permissions_for",
    "PermissionDeniedError",
    "RoleManager",
]
