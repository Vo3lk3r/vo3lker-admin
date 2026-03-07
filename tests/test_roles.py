"""Tests for src/roles.py — user roles management."""

from __future__ import annotations

import pytest

from src.roles import (
    ROLE_PERMISSIONS,
    Permission,
    PermissionDeniedError,
    RoleManager,
    UserRole,
    permissions_for,
)


# ---------------------------------------------------------------------------
# Permission tests
# ---------------------------------------------------------------------------


class TestPermission:
    def test_none_has_no_bits(self):
        assert not bool(Permission.NONE)

    def test_flags_are_distinct(self):
        individual = [
            Permission.VIEW_REPORTS,
            Permission.VIEW_AUDIT,
            Permission.VIEW_CONFIG,
            Permission.RUN_AUTOMATION,
            Permission.RUN_COMPLIANCE,
            Permission.RUN_CONTENT_BUILD,
            Permission.RUN_CASE_PACK,
            Permission.RUN_EVALUATION,
            Permission.MANAGE_CONFIG,
            Permission.MANAGE_USERS,
            Permission.MANAGE_ROLES,
        ]
        # Each flag should be unique
        assert len(set(individual)) == len(individual)

    def test_read_all_contains_view_permissions(self):
        assert Permission.VIEW_REPORTS in Permission.READ_ALL
        assert Permission.VIEW_AUDIT in Permission.READ_ALL
        assert Permission.VIEW_CONFIG in Permission.READ_ALL

    def test_operate_all_contains_run_permissions(self):
        assert Permission.RUN_AUTOMATION in Permission.OPERATE_ALL
        assert Permission.RUN_COMPLIANCE in Permission.OPERATE_ALL
        assert Permission.RUN_CONTENT_BUILD in Permission.OPERATE_ALL
        assert Permission.RUN_CASE_PACK in Permission.OPERATE_ALL
        assert Permission.RUN_EVALUATION in Permission.OPERATE_ALL

    def test_admin_all_contains_manage_permissions(self):
        assert Permission.MANAGE_CONFIG in Permission.ADMIN_ALL
        assert Permission.MANAGE_USERS in Permission.ADMIN_ALL
        assert Permission.MANAGE_ROLES in Permission.ADMIN_ALL

    def test_flag_combination(self):
        combined = Permission.VIEW_REPORTS | Permission.MANAGE_USERS
        assert Permission.VIEW_REPORTS in combined
        assert Permission.MANAGE_USERS in combined
        assert Permission.VIEW_AUDIT not in combined


# ---------------------------------------------------------------------------
# UserRole tests
# ---------------------------------------------------------------------------


class TestUserRole:
    def test_all_roles_present(self):
        roles = {r.value for r in UserRole}
        assert roles == {"admin", "operator", "auditor", "viewer"}

    def test_roles_are_strings(self):
        for role in UserRole:
            assert isinstance(role, str)


# ---------------------------------------------------------------------------
# ROLE_PERMISSIONS / permissions_for tests
# ---------------------------------------------------------------------------


class TestRolePermissions:
    def test_all_roles_have_entry(self):
        for role in UserRole:
            assert role in ROLE_PERMISSIONS

    def test_admin_has_all_permissions(self):
        admin_perms = permissions_for(UserRole.ADMIN)
        for perm in [
            Permission.VIEW_REPORTS,
            Permission.VIEW_AUDIT,
            Permission.VIEW_CONFIG,
            Permission.RUN_AUTOMATION,
            Permission.MANAGE_CONFIG,
            Permission.MANAGE_USERS,
            Permission.MANAGE_ROLES,
        ]:
            assert perm in admin_perms, f"ADMIN should have {perm.name}"

    def test_operator_can_run_but_not_manage(self):
        perms = permissions_for(UserRole.OPERATOR)
        assert Permission.RUN_AUTOMATION in perms
        assert Permission.RUN_COMPLIANCE in perms
        assert Permission.MANAGE_USERS not in perms
        assert Permission.MANAGE_ROLES not in perms

    def test_auditor_can_view_audit_not_run(self):
        perms = permissions_for(UserRole.AUDITOR)
        assert Permission.VIEW_AUDIT in perms
        assert Permission.VIEW_REPORTS in perms
        assert Permission.RUN_AUTOMATION not in perms
        assert Permission.MANAGE_CONFIG not in perms

    def test_viewer_can_only_view_reports(self):
        perms = permissions_for(UserRole.VIEWER)
        assert Permission.VIEW_REPORTS in perms
        assert Permission.VIEW_AUDIT not in perms
        assert Permission.RUN_AUTOMATION not in perms
        assert Permission.MANAGE_CONFIG not in perms

    def test_permissions_for_unknown_role_raises(self):
        with pytest.raises(ValueError, match="Unknown role"):
            permissions_for("unknown_role")  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# PermissionDeniedError tests
# ---------------------------------------------------------------------------


class TestPermissionDeniedError:
    def test_message_contains_user_and_permission(self):
        err = PermissionDeniedError("alice", Permission.MANAGE_USERS)
        assert "alice" in str(err)
        assert "MANAGE_USERS" in str(err)

    def test_exit_code(self):
        from src.cli_exit_codes import ExitCode

        err = PermissionDeniedError("bob", Permission.RUN_AUTOMATION)
        assert err.exit_code == ExitCode.COMPLIANCE_ERROR
        assert int(err.exit_code) == 10  # COMPLIANCE_ERROR numeric value

    def test_context_contains_user_and_permission(self):
        err = PermissionDeniedError("carol", Permission.VIEW_AUDIT)
        assert err.context is not None
        assert err.context.affected_data["user"] == "carol"
        assert err.context.affected_data["required_permission"] == "VIEW_AUDIT"

    def test_user_and_required_attributes(self):
        err = PermissionDeniedError("dave", Permission.MANAGE_ROLES)
        assert err.user == "dave"
        assert err.required == Permission.MANAGE_ROLES


# ---------------------------------------------------------------------------
# RoleManager tests
# ---------------------------------------------------------------------------


class TestRoleManager:
    # -- assign --

    def test_assign_and_role_of(self):
        mgr = RoleManager()
        mgr.assign("alice", UserRole.ADMIN)
        assert mgr.role_of("alice") == UserRole.ADMIN

    def test_assign_overwrites_previous_role(self):
        mgr = RoleManager()
        mgr.assign("alice", UserRole.VIEWER)
        mgr.assign("alice", UserRole.ADMIN)
        assert mgr.role_of("alice") == UserRole.ADMIN

    def test_assign_empty_user_raises(self):
        mgr = RoleManager()
        with pytest.raises(ValueError, match="non-empty"):
            mgr.assign("", UserRole.ADMIN)

    def test_assign_whitespace_user_raises(self):
        mgr = RoleManager()
        with pytest.raises(ValueError, match="non-empty"):
            mgr.assign("   ", UserRole.VIEWER)

    def test_assign_invalid_role_raises(self):
        mgr = RoleManager()
        with pytest.raises(ValueError, match="UserRole"):
            mgr.assign("alice", "admin")  # type: ignore[arg-type]

    # -- revoke --

    def test_revoke_removes_role(self):
        mgr = RoleManager()
        mgr.assign("alice", UserRole.OPERATOR)
        removed = mgr.revoke("alice")
        assert removed is True
        assert mgr.role_of("alice") is None

    def test_revoke_unknown_user_returns_false(self):
        mgr = RoleManager()
        assert mgr.revoke("nobody") is False

    # -- role_of --

    def test_role_of_unknown_user_returns_none(self):
        mgr = RoleManager()
        assert mgr.role_of("ghost") is None

    # -- has_permission --

    def test_has_permission_admin(self):
        mgr = RoleManager()
        mgr.assign("alice", UserRole.ADMIN)
        assert mgr.has_permission("alice", Permission.MANAGE_USERS) is True
        assert mgr.has_permission("alice", Permission.RUN_AUTOMATION) is True

    def test_has_permission_viewer_denied_manage(self):
        mgr = RoleManager()
        mgr.assign("bob", UserRole.VIEWER)
        assert mgr.has_permission("bob", Permission.MANAGE_CONFIG) is False

    def test_has_permission_unassigned_user_is_false(self):
        mgr = RoleManager()
        assert mgr.has_permission("nobody", Permission.VIEW_REPORTS) is False

    def test_has_permission_operator_can_run(self):
        mgr = RoleManager()
        mgr.assign("op", UserRole.OPERATOR)
        assert mgr.has_permission("op", Permission.RUN_AUTOMATION) is True
        assert mgr.has_permission("op", Permission.MANAGE_ROLES) is False

    def test_has_permission_auditor(self):
        mgr = RoleManager()
        mgr.assign("audit", UserRole.AUDITOR)
        assert mgr.has_permission("audit", Permission.VIEW_AUDIT) is True
        assert mgr.has_permission("audit", Permission.RUN_AUTOMATION) is False

    # -- require --

    def test_require_passes_when_allowed(self):
        mgr = RoleManager()
        mgr.assign("alice", UserRole.ADMIN)
        mgr.require("alice", Permission.MANAGE_USERS)  # should not raise

    def test_require_raises_when_denied(self):
        mgr = RoleManager()
        mgr.assign("bob", UserRole.VIEWER)
        with pytest.raises(PermissionDeniedError) as exc_info:
            mgr.require("bob", Permission.MANAGE_USERS)
        err = exc_info.value
        assert err.user == "bob"
        assert err.required == Permission.MANAGE_USERS

    def test_require_raises_for_unknown_user(self):
        mgr = RoleManager()
        with pytest.raises(PermissionDeniedError):
            mgr.require("ghost", Permission.VIEW_REPORTS)

    # -- list_users --

    def test_list_users_empty(self):
        mgr = RoleManager()
        assert mgr.list_users() == []

    def test_list_users_sorted(self):
        mgr = RoleManager()
        mgr.assign("charlie", UserRole.VIEWER)
        mgr.assign("alice", UserRole.ADMIN)
        mgr.assign("bob", UserRole.OPERATOR)
        assert mgr.list_users() == ["alice", "bob", "charlie"]

    def test_list_users_after_revoke(self):
        mgr = RoleManager()
        mgr.assign("alice", UserRole.ADMIN)
        mgr.assign("bob", UserRole.VIEWER)
        mgr.revoke("alice")
        assert mgr.list_users() == ["bob"]

    # -- isolation between instances --

    def test_instances_are_independent(self):
        mgr1 = RoleManager()
        mgr2 = RoleManager()
        mgr1.assign("alice", UserRole.ADMIN)
        assert mgr2.role_of("alice") is None
