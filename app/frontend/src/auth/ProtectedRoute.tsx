import { Navigate, Outlet, useLocation } from 'react-router-dom'
import type { Role } from '../lib/roles'
import { useAuth } from './AuthContext'
import { Spinner } from '../components/ui'

/** Requires a signed-in user; optionally restricts to roles (else goes to the 403 screen). */
export function ProtectedRoute({ roles }: { roles?: Role[] }) {
  const { user, loading, expired, revoked } = useAuth()
  const loc = useLocation()
  if (loading) return <Spinner label="Loading..." />
  if (!user && expired) return <Navigate to="/session-expired" replace state={{ from: loc.pathname + loc.search }} />
  if (!user) return <Navigate to="/login" replace state={{ from: loc.pathname + loc.search, notice: revoked ? 'session_revoked' : undefined }} />
  if (roles && !roles.includes(user.role)) return <Navigate to="/403" replace />
  return <Outlet />
}
