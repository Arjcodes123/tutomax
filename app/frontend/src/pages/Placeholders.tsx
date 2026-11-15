import { Link, Navigate } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'
import { usePageTitle } from '../lib/a11y'
import { ROLE_HOME } from '../lib/roles'

export function Landing() {
  const { user } = useAuth()
  return <Navigate to={user ? ROLE_HOME[user.role] : '/login'} replace />
}

/** Stand-in for pages owned by later tasks (S1-10/11, Quratulayn's teacher UI). */
export function Todo({ name }: { name: string }) {
  return <p className="text-sm text-muted">{name} (coming soon)</p>
}

// Wireframe 08
export function AccessDenied() {
  const { user } = useAuth()
  usePageTitle('Access denied')
  return (
    <div className="space-y-3 text-center">
      <h1 className="text-xl font-semibold">Access denied</h1>
      <p className="text-sm text-muted">You don't have permission to view this page.</p>
      <Link className="tap-link text-sm text-brand-600 underline" to={user ? ROLE_HOME[user.role] : '/login'}>
        {user ? 'Back to My Dashboard' : 'Back to Login'}
      </Link>
    </div>
  )
}

export function NotFound() {
  return (
    <div className="space-y-3 text-center">
      <h1 className="text-xl font-semibold">Page not found</h1>
      <Link className="tap-link text-sm text-brand-600 underline" to="/">
        Go home
      </Link>
    </div>
  )
}
