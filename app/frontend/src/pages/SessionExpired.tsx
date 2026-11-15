import { LoginForm } from '../components/LoginForm'
import { usePageTitle } from '../lib/a11y'

// Wireframe 07
export function SessionExpired() {
  usePageTitle('Session expired')
  return (
    <div className="space-y-5">
      <div className="space-y-1 text-center">
        <h1 className="text-lg font-semibold">Your session has expired</h1>
        <p className="text-sm text-muted">For your security, you were signed out after a period of inactivity.</p>
      </div>
      <LoginForm submitLabel="Sign In Again" />
    </div>
  )
}
