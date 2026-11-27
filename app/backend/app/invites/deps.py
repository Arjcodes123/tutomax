"""Auth dependency for the invitation endpoints: Abdul Rehman Javaid's RBAC (app.deps.require_roles), academy admins only."""
from __future__ import annotations

from app.deps import require_roles
from app.models import Role

academy_admin_required = require_roles(Role.ACADEMY_ADMIN)
