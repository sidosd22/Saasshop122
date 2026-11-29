"""
Process-wide holder for the currently authenticated user.

Frigo Manager is a single-session desktop application: one operator is
logged in at a time per running process. `AuthService.authenticate()`
populates this holder on successful login and `AuthService.logout()`
clears it. `require_permission` (see security/permissions.py) consults
this holder so that service-layer methods can be enforced without every
UI call site needing to explicitly thread the current user through.
"""
from typing import Any, Optional

_current_user: Optional[Any] = None


def set_current_user(user: Any) -> None:
    """Registers the authenticated user for the running session."""
    global _current_user
    _current_user = user


def get_current_user() -> Optional[Any]:
    """Returns the currently authenticated user, or None if nobody is logged in."""
    return _current_user


def clear_current_user() -> None:
    """Clears the session on logout."""
    global _current_user
    _current_user = None
