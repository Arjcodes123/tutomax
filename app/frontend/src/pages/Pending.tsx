import { useState } from 'react'
import { Navigate } from 'react-router-dom'
import { authApi } from '../api/auth'
import { ApiError } from '../api/client'
import { useAuth } from '../auth/AuthContext'
import { Alert, Button, FocusPanel } from '../components/ui'
import { homeFor } from '../lib/roles'
import { usePageTitle } from '../lib/a11y'

// CR-01 screen N3: the only page of a pending tutor. Privacy (rule 6): it names no academy, whatever the user object
// holds, so nothing from the academy is ever rendered here.
export function Pending() {
  const { user, setSessionUser, logout } = useAuth()
  const [error, setError] = useState<string | null>(null)
  const [stillWaiting, setStillWaiting] = useState(false)
  const [checking, setChecking] = useState(false)
  usePageTitle('Waiting for approval')

  if (!user) return null // ProtectedRoute already redirects
  if (user.status !== 'pending') return <Navigate to={homeFor(user)} replace />

  async function checkAgain() {
    setError(null)
    setStillWaiting(false)
    setChecking(true)
    try {
      const u = await authApi.recheck() // approved: the redirect above takes over
      setSessionUser(u)
      if (u.status === 'pending') setStillWaiting(true)
    } catch (err) {
      // A 401 (for example after a rejection) is handled globally and leaves this page.
      if (!(err instanceof ApiError && err.status === 401))
        setError(err instanceof ApiError ? err.message : 'Could not reach the server. Check your connection and try again.')
    } finally {
      setChecking(false)
    }
  }

  async function signOut() {
    setError(null)
    try {
      await logout()
    } catch {
      setError('Could not sign out. Check your connection and try again.')
    }
  }

  return (
    <div className="space-y-5 text-center">
      <FocusPanel className="space-y-3">
        <h1 className="text-lg font-semibold">Waiting for approval</h1>
        <p className="text-sm text-ink">Your application will be accepted or rejected based on the academy's approval.</p>
        <p className="text-sm text-muted">
          We will email the decision to {user.email}. Until then the tutor pages are not available.
        </p>
      </FocusPanel>
      {error && <Alert>{error}</Alert>}
      {stillWaiting && <Alert tone="info">Still waiting. No decision has been made yet.</Alert>}
      <Button type="button" loading={checking} onClick={() => void checkAgain()}>
        Check again
      </Button>
      <p>
        <Button type="button" variant="link" onClick={() => void signOut()}>
          Sign out
        </Button>
      </p>
    </div>
  )
}
