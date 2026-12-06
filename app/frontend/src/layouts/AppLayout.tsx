import { useState } from 'react'
import { Link, Outlet } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'
import { ROLE_LABEL } from '../lib/roles'
import { Alert, Button } from '../components/ui'
import { PwaBar } from '../pwa/PwaBar'
import { LogoutDialog } from '../components/LogoutDialog'

/** Signed-in shell: top bar plus content slot. Role-specific nav is added per portal. */
export function AppLayout() {
  const { user, logout } = useAuth()
  const [logoutError, setLogoutError] = useState<string | null>(null)
  const [signingOut, setSigningOut] = useState(false)
  const [confirming, setConfirming] = useState(false)

  async function signOut() {
    setLogoutError(null)
    setSigningOut(true)
    try {
      await logout()
    } catch {
      // The session is still active on the server, so stay signed in and say so.
      setLogoutError('Could not sign out. Check your connection and try again.')
      setSigningOut(false)
      setConfirming(false)
    }
  }
  return (
    <div className="min-h-screen">
      <header className="border-b border-line bg-surface">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3">
          <Link to="/" className="tap-link text-sm font-bold tracking-[0.3em] text-brand-600">
            TUTOMAX
          </Link>
          <div className="flex items-center gap-3 text-sm">
            <span className="hidden text-muted sm:inline">
              {user?.full_name} ({user && ROLE_LABEL[user.role]})
            </span>
            <Button variant="secondary" aria-haspopup="dialog" onClick={() => setConfirming(true)}>
              Sign out
            </Button>
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-6xl px-4 py-6">
        {logoutError && (
          <div className="mb-4">
            <Alert>{logoutError}</Alert>
          </div>
        )}
        <PwaBar />
        <Outlet />
      </main>
      {confirming && <LogoutDialog busy={signingOut} onConfirm={() => void signOut()} onCancel={() => setConfirming(false)} />}
    </div>
  )
}
