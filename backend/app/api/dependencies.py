"""Compatibility imports; authentication and authorization have independent owners."""

from app.modules.authentication.auth_session.dependencies.actor_dependencies import identity
from app.modules.authentication.auth_shared.types.records import Identity
from app.modules.authorization.authz_shared.types import Context
from app.modules.authorization.authz_tenant.dependencies import context

__all__ = ["Context", "Identity", "context", "identity"]
