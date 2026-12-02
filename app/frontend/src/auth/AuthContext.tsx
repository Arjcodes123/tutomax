import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { authApi, type LoginResult, type User } from '../api/auth'
import { ApiError, BLOCKED_CODES, setApiHandlers } from '../api/client'
import { PENDING_PATH } from '../lib/roles'

interface AuthState {
  user: User | null
  loading: boolean
  /** true when /me said the idle timeout hit (so ProtectedRoute shows screen 07) */
  expired: boolean
  /** true when the API said session_revoked (password changed elsewhere): /login shows an explanation */
  revoked: boolean
  /** The API's text when it refused the signed-in user (account deactivated, academy suspended): shown on /login. */
  blocked: string | null
  /** The text of a failed first check of the session when the server could not be reached or broke (not a 401). */
  loadError: string | null
  login: (email: string, password: string) => Promise<LoginResult>
  logout: () => Promise<void>
  /** Used when the API hands us a fresh user object (OTP verify, which also sets the cookie, and the waiting page). */
  setSessionUser: (u: User) => void
  refresh: () => Promise<void>
}

const Ctx = createContext<AuthState | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(true)
  const [expired, setExpired] = useState(false)
  const [revoked, setRevoked] = useState(false)
  const [blocked, setBlocked] = useState<string | null>(null)
  const [loadError, setLoadError] = useState<string | null>(null)
  const navigate = useNavigate()
  // The global 401 handler needs the page the user was on (to send them back after sign-in), but must not be
  // re-registered on every navigation, so the current location lives in a ref.
  const loc = useLocation()
  const here = useRef('/')
  here.current = loc.pathname + loc.search

  const refresh = useCallback(async () => {
    try {
      setUser(await authApi.me())
      setLoadError(null)
    } catch (e) {
      // No answer or a server error is not "signed out": say so, so a reload during an outage does not look like a logout.
      setLoadError(e instanceof ApiError && (e.status === 0 || e.status >= 500) ? e.message : null)
      if (e instanceof ApiError && e.code && BLOCKED_CODES.includes(e.code)) setBlocked(e.message)
      else if (!(e instanceof ApiError) || e.status !== 401) console.error(e)
      if (e instanceof ApiError && e.code === 'session_expired') setExpired(true)
      if (e instanceof ApiError && e.code === 'session_revoked') setRevoked(true)
      setUser(null)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void refresh()
  }, [refresh])

  // Global 401 on a normal call = idle timeout -> screen 07; 403 -> screen 08.
  useEffect(() => {
    setApiHandlers({
      unauthorized: (code) => {
        // Set `expired` together with clearing the user: otherwise ProtectedRoute sees "no user, not expired" and
        // redirects to /login before this navigate lands (found by the S1-18 test, screen 07 was skipped).
        setExpired(code === 'session_expired')
        setRevoked(code === 'session_revoked')
        setUser(null)
        // Remember the page the user was on (Abdul Rehman Javaid S1-10 finding 2), unless it is itself an auth page.
        const back = here.current
        const from = ['/login', '/session-expired', '/403'].some((p) => back.startsWith(p)) ? undefined : back
        navigate(code === 'session_expired' ? '/session-expired' : '/login', {
          replace: true,
          state: { from, notice: code === 'session_revoked' ? 'session_revoked' : undefined },
        })
      },
      forbidden: () => navigate('/403'),
      // No logout call: the server already refuses every request, and a suspended academy's session may be used again
      // after reactivation (contract 9.5). The message lives here, so it survives whichever redirect to /login wins.
      blocked: (message) => {
        setBlocked(message)
        setExpired(false)
        setRevoked(false)
        setUser(null)
        navigate('/login', { replace: true })
      },
      pending: () => {
        // Mark the user pending as well, so /pending does not send them straight back to the portal.
        setUser((u) => (u ? { ...u, status: 'pending', academy_id: null, academy_name: null } : u))
        navigate(PENDING_PATH, { replace: true })
      },
    })
  }, [navigate])

  const value = useMemo<AuthState>(
    () => ({
      user,
      loading,
      expired,
      revoked,
      blocked,
      loadError,
      refresh,
      setSessionUser: (u) => {
        setBlocked(null)
        setUser(u)
        setExpired(false)
        setRevoked(false)
      },
      login: async (email, password) => {
        setBlocked(null) // the form shows the answer to this attempt itself
        const r = await authApi.login(email, password)
        setUser(r.user)
        setExpired(false)
        setRevoked(false)
        return r
      },
      logout: async () => {
        // Only forget the user when the server really ended the session. If the call failed (network, 5xx) the
        // cookie is still valid and a reload would sign the user back in, so the error goes to the caller (Abdul Rehman Javaid S1-10 finding 3).
        // A 401 means the session was already over, so that counts as signed out.
        try {
          await authApi.logout()
        } catch (e) {
          if (!(e instanceof ApiError && e.status === 401)) throw e
        }
        setUser(null)
      },
    }),
    [user, loading, expired, revoked, blocked, loadError, refresh],
  )
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>
}

export function useAuth() {
  const v = useContext(Ctx)
  if (!v) throw new Error('useAuth must be used inside AuthProvider')
  return v
}
