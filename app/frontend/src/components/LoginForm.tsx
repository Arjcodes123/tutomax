import { useState, type FormEvent } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'
import { ApiError } from '../api/client'
import { PENDING_PATH, homeFor } from '../lib/roles'
import { useFocusOnErrors } from '../lib/a11y'
import { formatWait } from '../lib/time'
import { Alert, Button, Field } from './ui'

/** Shared by screen 01/02 (login, with error state) and screen 07 (re-authenticate). */
export function LoginForm({ submitLabel = 'Sign In' }: { submitLabel?: string }) {
  const { login } = useAuth()
  const navigate = useNavigate()
  const loc = useLocation()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({})
  const [busy, setBusy] = useState(false)
  useFocusOnErrors(fieldErrors)

  async function onSubmit(e: FormEvent) {
    e.preventDefault()
    setError(null)
    const fe: Record<string, string> = {}
    if (!email.trim()) fe.email = 'Enter your email.'
    if (!password) fe.password = 'Enter your password.'
    setFieldErrors(fe)
    if (Object.keys(fe).length) return

    setBusy(true)
    try {
      const { user, redirect_to } = await login(email.trim(), password)
      const from = (loc.state as { from?: string } | null)?.from
      const back = from && from !== '/' && !from.startsWith('/login') ? from : undefined
      // A pending tutor has one page, whatever they were looking at before.
      navigate(user.status === 'pending' ? PENDING_PATH : (back ?? (redirect_to || homeFor(user))), { replace: true })
    } catch (err) {
      if (err instanceof ApiError) {
        if (err.code === 'email_not_verified') {
          // Password set but OTP pending: continue on the OTP step (S1-11 page).
          navigate('/verify-otp', { state: { email: email.trim() } })
          return
        }
        if (err.code === 'validation_error' && err.fields) setFieldErrors(err.fields)
        setError(
          err.code === 'rate_limited' && err.retryAfter
            ? `Too many attempts. Try again in ${formatWait(err.retryAfter)}.`
            : err.message,
        )
      } else {
        setError('Could not reach the server. Check your connection and try again.')
      }
      setPassword('')
    } finally {
      setBusy(false)
    }
  }

  return (
    <form onSubmit={onSubmit} noValidate className="space-y-4">
      {error && <Alert>{error}</Alert>}
      <Field
        label="Email"
        type="email"
        name="email"
        autoComplete="username"
        value={email}
        onChange={(e) => setEmail(e.target.value)}
        error={fieldErrors.email}
        placeholder="you@academy.com"
        autoFocus
      />
      <Field
        label="Password"
        type="password"
        name="password"
        autoComplete="current-password"
        value={password}
        onChange={(e) => setPassword(e.target.value)}
        error={fieldErrors.password}
      />
      <Button type="submit" loading={busy}>
        {submitLabel}
      </Button>
      <p className="text-center text-sm">
        <Link to="/forgot-password" className="tap-link text-brand-600 hover:underline">
          Forgot password?
        </Link>
      </p>
    </form>
  )
}
