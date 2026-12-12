"""
Role-Based Access Control and Permissions System
"""
import enum
from functools import wraps
from typing import Callable, Dict, List, Set, Any

from frigo_gestion_pro.app.security import session as _session


class Permissions(str, enum.Enum):
    # Customer Permissions
    CUSTOMERS_VIEW = "customers.view"
    CUSTOMERS_CREATE = "customers.create"
    CUSTOMERS_EDIT = "customers.edit"
    CUSTOMERS_DELETE = "customers.delete"

    # Chamber Permissions
    CHAMBERS_VIEW = "chambers.view"
    CHAMBERS_CREATE = "chambers.create"
    CHAMBERS_EDIT = "chambers.edit"
    CHAMBERS_DELETE = "chambers.delete"

    # Product Permissions
    PRODUCTS_VIEW = "products.view"
    PRODUCTS_CREATE = "products.create"
    PRODUCTS_EDIT = "products.edit"
    PRODUCTS_DELETE = "products.delete"

    # Storage Operations
    STORAGE_VIEW = "storage.view"
    STORAGE_ENTRY = "storage.entry"
    STORAGE_EXIT = "storage.exit"
    STORAGE_CANCEL = "storage.cancel"

    # Financial Operations
    PAYMENTS_VIEW = "payments.view"
    PAYMENTS_CREATE = "payments.create"
    PAYMENTS_CANCEL = "payments.cancel"

    INVOICES_VIEW = "invoices.view"
    INVOICES_CREATE = "invoices.create"
    INVOICES_EDIT = "invoices.edit"
    INVOICES_CANCEL = "invoices.cancel"

    EXPENSES_VIEW = "expenses.view"
    EXPENSES_CREATE = "expenses.create"
    EXPENSES_DELETE = "expenses.delete"

    ACCOUNTING_VIEW = "accounting.view"

    # Temperature Logs
    TEMPERATURE_VIEW = "temperature.view"
    TEMPERATURE_RECORD = "temperature.record"

    # Reports
    REPORTS_VIEW = "reports.view"
    REPORTS_EXPORT = "reports.export"

    # Employees & User Management
    EMPLOYEES_VIEW = "employees.view"
    EMPLOYEES_MANAGE = "employees.manage"

    # System & Administration
    SETTINGS_VIEW = "settings.view"
    SETTINGS_EDIT = "settings.edit"
    BACKUP_CREATE = "backup.create"
    BACKUP_RESTORE = "backup.restore"
    LICENSE_VIEW = "license.view"
    LICENSE_ACTIVATE = "license.activate"
    AUDIT_VIEW = "audit.view"

    # Wildcard Superuser
    ALL = "*"


ROLE_PERMISSIONS_MATRIX: Dict[str, List[Permissions]] = {
    "OWNER": [Permissions.ALL],
    "MANAGER": [
        Permissions.CUSTOMERS_VIEW,
        Permissions.CUSTOMERS_CREATE,
        Permissions.CUSTOMERS_EDIT,
        Permissions.CHAMBERS_VIEW,
        Permissions.CHAMBERS_CREATE,
        Permissions.CHAMBERS_EDIT,
        Permissions.PRODUCTS_VIEW,
        Permissions.PRODUCTS_CREATE,
        Permissions.PRODUCTS_EDIT,
        Permissions.STORAGE_VIEW,
        Permissions.STORAGE_ENTRY,
        Permissions.STORAGE_EXIT,
        Permissions.PAYMENTS_VIEW,
        Permissions.PAYMENTS_CREATE,
        Permissions.INVOICES_VIEW,
        Permissions.INVOICES_CREATE,
        Permissions.INVOICES_EDIT,
        Permissions.EXPENSES_VIEW,
        Permissions.EXPENSES_CREATE,
        Permissions.ACCOUNTING_VIEW,
        Permissions.TEMPERATURE_VIEW,
        Permissions.TEMPERATURE_RECORD,
        Permissions.REPORTS_VIEW,
        Permissions.REPORTS_EXPORT,
        Permissions.EMPLOYEES_VIEW,
        Permissions.BACKUP_CREATE,
        Permissions.LICENSE_VIEW,
    ],
    "EMPLOYEE": [
        Permissions.CUSTOMERS_VIEW,
        Permissions.CHAMBERS_VIEW,
        Permissions.PRODUCTS_VIEW,
        Permissions.STORAGE_VIEW,
        Permissions.STORAGE_ENTRY,
        Permissions.STORAGE_EXIT,
        Permissions.TEMPERATURE_VIEW,
        Permissions.TEMPERATURE_RECORD,
        Permissions.REPORTS_VIEW,
    ],
}


class PermissionDeniedError(Exception):
    """Raised when an operation is attempted without sufficient authorization."""
    def __init__(self, required_permission, message: str = "Permission denied"):
        code = getattr(required_permission, "value", required_permission)
        super().__init__(f"{message}: Requires permission '{code}'")
        self.required_permission = code


def require_permission(permission_code: str):
    """
    Method decorator enforcing security permissions at service/business level.
    Expects `user` or `current_user` in arguments or instance context.
    Fail-closed: Rejects operation if user is not authenticated or lacks permission.
    """
    def decorator(fn: Callable) -> Callable:
        @wraps(fn)
        def wrapper(self, *args, **kwargs):
            # The only authority is the operator authenticated for this process.
            # Caller-supplied objects (a `user=` kwarg, an instance attribute,
            # a user_id lookup) are not proof of identity: accepting them would
            # let any caller elevate itself by passing a richer user object.
            user = _session.get_current_user()

            if user is None:
                # Never bypass authorization based on a caller-controlled
                # operator_username. Audit labels are not an authentication
                # mechanism. Internal/system operations must establish an
                # authenticated context explicitly before calling services.
                raise PermissionDeniedError(
                    permission_code,
                    "Authentication required: No authenticated user context provided for this operation."
                )

            if not user.has_permission(permission_code):
                raise PermissionDeniedError(
                    permission_code,
                    f"User '{getattr(user, 'username', 'Unknown')}' is not authorized for this action"
                )
            return fn(self, *args, **kwargs)
        return wrapper
    return decorator
