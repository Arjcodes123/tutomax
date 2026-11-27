import { Navigate, Outlet, useLocation } from 'react-router-dom'
import { PENDING_PATH, type Role } from '../lib/roles'
import { useAuth } from './AuthContext'
import { Spinner } from '../components/ui'

/**
 * Requires a signed-in user; optionally restricts to roles (else goes to the 403 screen).
 * A pending user is sent to the waiting page from everywhere (checked before the role, like the API).
 * `allowPending` is only for the waiting page itself.
 */
export function ProtectedRoute({ roles, allowPending }: { roles?: Role[]; allowPending?: boolean }) {
  const { user, loading, expired, revoked } = useAuth()
  const loc = useLocation()
  if (loading) return <Spinner label="Loading..." />
  if (!user && expired) return <Navigate to="/session-expired" replace state={{ from: loc.pathname + loc.search }} />
  if (!user) return <Navigate to="/login" replace state={{ from: loc.pathname + loc.search, notice: revoked ? 'session_revoked' : undefined }} />
  if (user.status === 'pending' && !allowPending) return <Navigate to={PENDING_PATH} replace />
  if (roles && !roles.includes(user.role)) return <Navigate to="/403" replace />
  return <Outlet />
}
