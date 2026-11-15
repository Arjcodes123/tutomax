import { Navigate, useLocation } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'
import { Alert } from '../components/ui'
import { LoginForm } from '../components/LoginForm'
import { ROLE_HOME } from '../lib/roles'
import { usePageTitle } from '../lib/a11y'

// Wireframes 01 (login) and 02 (invalid credentials: same page, error alert shown by LoginForm).
export function Login() {
  const { user, loading } = useAuth()
  usePageTitle('Sign in')
  const notice = (useLocation().state as { notice?: string } | null)?.notice
  if (!loading && user) return <Navigate to={ROLE_HOME[user.role]} replace />
  return (
    <div className="space-y-5">
      <h1 className="text-center text-lg font-semibold">Sign in to continue</h1>
      {notice === 'session_revoked' && <Alert tone="info">Your password was changed. Please sign in again.</Alert>}
      <LoginForm />
      <div className="space-y-2">
        <p className="text-xs font-medium uppercase tracking-wide text-muted">After sign-in, your role decides the portal</p>
        <ul className="flex flex-wrap gap-2 text-xs">
          {['Academy Admin', 'Tutor', 'Parent / Student', 'Platform Admin'].map((r) => (
            <li key={r} className="rounded-full border border-line bg-canvas px-2.5 py-1 text-muted">
              {r}
            </li>
          ))}
        </ul>
      </div>
      <p className="rounded-lg border border-dashed border-line px-3 py-2 text-xs text-muted">
        No self sign-up: accounts are created only by an Academy Admin invitation or by the platform team.
      </p>
    </div>
  )
}
