"""
Role-Based Access Control (RBAC) implementation.
Provides fine-grained permissions for police assistant system.
"""

from enum import Enum
from typing import Optional, List, Set
from functools import wraps

from fastapi import HTTPException, status
import structlog

from app.models.user import User


logger = structlog.get_logger()


class Role(str, Enum):
    """User roles in the system."""

    ADMIN = "admin"
    SUPERVISOR = "supervisor"
    INVESTIGATOR = "investigator"
    OFFICER = "officer"
    ANALYST = "analyst"


class Permission(str, Enum):
    """Permissions in the system."""

    # Case permissions
    CASE_READ = "case:read"
    CASE_CREATE = "case:create"
    CASE_UPDATE = "case:update"
    CASE_DELETE = "case:delete"

    # Document permissions
    DOCUMENT_READ = "document:read"
    DOCUMENT_CREATE = "document:create"
    DOCUMENT_UPDATE = "document:update"
    DOCUMENT_DELETE = "document:delete"

    # User management permissions
    USER_READ = "user:read"
    USER_CREATE = "user:create"
    USER_UPDATE = "user:update"
    USER_DELETE = "user:delete"

    # Report permissions
    REPORT_READ = "report:read"
    REPORT_CREATE = "report:create"
    REPORT_UPDATE = "report:update"
    REPORT_DELETE = "report:delete"

    # Analytics permissions
    ANALYTICS_READ = "analytics:read"
    ANALYTICS_CREATE = "analytics:create"

    # Settings permissions
    SETTINGS_READ = "settings:read"
    SETTINGS_UPDATE = "settings:update"

    # Zone permissions
    ZONE_READ = "zone:read"
    ZONE_MANAGE = "zone:manage"

    # CCTV permissions
    CCTV_READ = "cctv:read"
    CCTV_MANAGE = "cctv:manage"

    # Audit permissions
    AUDIT_READ = "audit:read"


# Role to permissions mapping
ROLE_PERMISSIONS: dict[Role, Set[Permission]] = {
    Role.ADMIN: {
        # Full access
        Permission.CASE_READ, Permission.CASE_CREATE, Permission.CASE_UPDATE, Permission.CASE_DELETE,
        Permission.DOCUMENT_READ, Permission.DOCUMENT_CREATE, Permission.DOCUMENT_UPDATE, Permission.DOCUMENT_DELETE,
        Permission.USER_READ, Permission.USER_CREATE, Permission.USER_UPDATE, Permission.USER_DELETE,
        Permission.REPORT_READ, Permission.REPORT_CREATE, Permission.REPORT_UPDATE, Permission.REPORT_DELETE,
        Permission.ANALYTICS_READ, Permission.ANALYTICS_CREATE,
        Permission.SETTINGS_READ, Permission.SETTINGS_UPDATE,
        Permission.ZONE_READ, Permission.ZONE_MANAGE,
        Permission.CCTV_READ, Permission.CCTV_MANAGE,
        Permission.AUDIT_READ,
    },
    Role.SUPERVISOR: {
        # Read all, manage team cases and documents, read reports and analytics
        Permission.CASE_READ, Permission.CASE_CREATE, Permission.CASE_UPDATE,
        Permission.DOCUMENT_READ, Permission.DOCUMENT_CREATE, Permission.DOCUMENT_UPDATE,
        Permission.USER_READ, Permission.USER_UPDATE,
        Permission.REPORT_READ, Permission.REPORT_CREATE, Permission.REPORT_UPDATE,
        Permission.ANALYTICS_READ,
        Permission.SETTINGS_READ,
        Permission.ZONE_READ, Permission.ZONE_MANAGE,
        Permission.CCTV_READ,
        Permission.AUDIT_READ,
    },
    Role.INVESTIGATOR: {
        # Read/write assigned cases and documents
        Permission.CASE_READ, Permission.CASE_CREATE, Permission.CASE_UPDATE,
        Permission.DOCUMENT_READ, Permission.DOCUMENT_CREATE, Permission.DOCUMENT_UPDATE,
        Permission.REPORT_READ, Permission.REPORT_CREATE, Permission.REPORT_UPDATE,
        Permission.ANALYTICS_READ,
        Permission.ZONE_READ,
        Permission.CCTV_READ,
    },
    Role.OFFICER: {
        # Read assigned cases, create reports and documents
        Permission.CASE_READ, Permission.CASE_CREATE,
        Permission.DOCUMENT_READ, Permission.DOCUMENT_CREATE,
        Permission.REPORT_READ, Permission.REPORT_CREATE,
        Permission.ANALYTICS_READ,
        Permission.ZONE_READ,
    },
    Role.ANALYST: {
        # Read-only access to cases, documents, reports, and analytics
        Permission.CASE_READ,
        Permission.DOCUMENT_READ,
        Permission.REPORT_READ,
        Permission.ANALYTICS_READ, Permission.ANALYTICS_CREATE,
        Permission.ZONE_READ,
        Permission.CCTV_READ,
        Permission.AUDIT_READ,
    },
}


def get_role_permissions(role: Role) -> Set[Permission]:
    """Get all permissions for a given role."""
    return ROLE_PERMISSIONS.get(role, set())


def has_permission(user: User, permission: Permission) -> bool:
    """Check if a user has a specific permission."""
    try:
        role = Role(user.role)
    except ValueError:
        logger.warning(f"Unknown role: {user.role}")
        return False

    permissions = get_role_permissions(role)
    return permission in permissions


def has_any_permission(user: User, permissions: List[Permission]) -> bool:
    """Check if a user has any of the specified permissions."""
    return any(has_permission(user, p) for p in permissions)


def has_all_permissions(user: User, permissions: List[Permission]) -> bool:
    """Check if a user has all of the specified permissions."""
    return all(has_permission(user, p) for p in permissions)


def require_permission(permission: Permission):
    """
    Decorator to require a specific permission for an endpoint.
    Usage:
        @require_permission(Permission.CASE_READ)
        async def get_case(...):
            ...
    """
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, current_user: User = None, **kwargs):
            if current_user is None:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Not authenticated",
                )

            if not has_permission(current_user, permission):
                logger.warning(
                    "Permission denied",
                    user_id=current_user.id,
                    role=current_user.role,
                    permission=permission,
                )
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Permission '{permission.value}' required",
                )

            return await func(*args, current_user=current_user, **kwargs)

        return wrapper

    return decorator


def require_permissions(permissions: List[Permission], require_all: bool = False):
    """
    Decorator to require multiple permissions.
    Args:
        permissions: List of permissions required
        require_all: If True, user must have all permissions; if False, any permission is sufficient
    """
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, current_user: User = None, **kwargs):
            if current_user is None:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Not authenticated",
                )

            has_required = (
                has_all_permissions(current_user, permissions)
                if require_all
                else has_any_permission(current_user, permissions)
            )

            if not has_required:
                logger.warning(
                    "Permissions denied",
                    user_id=current_user.id,
                    role=current_user.role,
                    permissions=[p.value for p in permissions],
                    require_all=require_all,
                )
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Required permissions: {[p.value for p in permissions]}",
                )

            return await func(*args, current_user=current_user, **kwargs)

        return wrapper

    return decorator


class ResourceAccess:
    """
    Check resource-level access based on user assignments.
    Used for cases and documents that may be restricted to specific officers.
    """

    @staticmethod
    async def can_access_case(
        user: User,
        case_id: str,
        db,
    ) -> bool:
        """
        Check if user can access a specific case.
        Admins and supervisors can access all cases.
        Officers/investigators can only access assigned cases or cases in their zone.
        """
        from sqlalchemy import select
        from app.models.case import Case
        from app.models.zone import ZoneAssignment

        # Admins and supervisors have full access
        if user.role in [Role.ADMIN.value, Role.SUPERVISOR.value, Role.ANALYST.value]:
            return True

        # Get the case
        result = await db.execute(select(Case).where(Case.id == case_id))
        case = result.scalar_one_or_none()

        if not case:
            return False

        # Check if user is assigned to the case
        if case.assigned_officer_id == user.id:
            return True

        # Check if case is in user's zone
        if case.zone_id:
            result = await db.execute(
                select(ZoneAssignment).where(
                    ZoneAssignment.user_id == user.id,
                    ZoneAssignment.zone_id == case.zone_id,
                )
            )
            if result.scalar_one_or_none():
                return True

        return False

    @staticmethod
    async def can_access_document(
        user: User,
        document_id: str,
        db,
    ) -> bool:
        """
        Check if user can access a specific document.
        Follows case access if document is linked to a case.
        """
        from sqlalchemy import select
        from app.models.document import Document

        # Admins and supervisors have full access
        if user.role in [Role.ADMIN.value, Role.SUPERVISOR.value, Role.ANALYST.value]:
            return True

        # Get the document
        result = await db.execute(select(Document).where(Document.id == document_id))
        document = result.scalar_one_or_none()

        if not document:
            return False

        # If document is linked to a case, check case access
        if document.case_id:
            return await ResourceAccess.can_access_case(user, document.case_id, db)

        # If document was uploaded by the user
        if document.uploaded_by == user.id:
            return True

        return False