import { useEffect, useState, type FormEvent } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { flowApi } from '../api/auth'
import { ApiError } from '../api/client'
import { Alert, Button, Field, FocusPanel, Spinner } from '../components/ui'
import { validatePasswordPair } from '../lib/validation'
import { useFocusOnErrors, usePageTitle } from '../lib/a11y'

type Phase = 'checking' | 'form' | 'invalid' | 'done'

// Wireframe 04 (step 2 of 2) and its alt flow: an expired or used link shows an inline error and a button to request a new one.
export function ResetPassword() {
  const [params] = useSearchParams()
  const token = params.get('token') ?? ''
  const navigate = useNavigate()
  const [phase, setPhase] = useState<Phase>(token ? 'checking' : 'invalid')
  const [password, setPassword] = useState('')
  const [confirm, setConfirm] = useState('')
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({})
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  usePageTitle('Set a new password')
  useFocusOnErrors(fieldErrors)

  useEffect(() => {
    if (!token) return
    let alive = true
    flowApi
      .checkResetToken(token)
      .then(() => alive && setPhase('form'))
      .catch((err) => {
        if (!alive) return
        if (err instanceof ApiError && err.status !== 410 && err.status !== 404) {
          setError(err.message)
          setPhase('form') // unknown problem: let the user try, the POST will report properly
        } else setPhase('invalid')
      })
    return () => {
      alive = false
    }
  }, [token])

  async function onSubmit(e: FormEvent) {
    e.preventDefault()
    setError(null)
    const fe = validatePasswordPair(password, confirm)
    setFieldErrors(fe)
    if (Object.keys(fe).length) return
    setBusy(true)
    try {
      await flowApi.resetPassword(token, password, confirm)
      setPhase('done')
    } catch (err) {
      if (err instanceof ApiError) {
        if (err.code === 'invalid_link') return setPhase('invalid')
        if (err.code === 'validation_error' && err.fields) setFieldErrors(err.fields)
        setError(err.message)
      } else setError('Could not reach the server. Check your connection and try again.')
    } finally {
      setBusy(false)
    }
  }

  if (phase === 'checking') return <Spinner label="Checking your link..." />

  if (phase === 'invalid')
    return (
      <FocusPanel className="space-y-4 text-center">
        <h1 className="text-lg font-semibold">This reset link isn't valid</h1>
        <Alert>This link has expired or was already used. Reset links expire after 24 hours.</Alert>
        <Button type="button" onClick={() => navigate('/forgot-password')}>
          Request a new link
        </Button>
        <Link to="/login" className="tap-link text-sm text-brand-600 hover:underline">
          Back to Login
        </Link>
      </FocusPanel>
    )

  if (phase === 'done')
    return (
      <FocusPanel className="space-y-4 text-center">
        <Alert tone="success">
          <strong>✓ Password updated</strong>
          <span className="block">You can now sign in with your new password.</span>
        </Alert>
        <Button type="button" onClick={() => navigate('/login')}>
          Go to Login
        </Button>
      </FocusPanel>
    )

  return (
    <div className="space-y-5">
      <div className="space-y-1 text-center">
        <h1 className="text-lg font-semibold">Set a new password</h1>
        <p className="text-xs text-muted">Step 2 of 2</p>
      </div>
      <form onSubmit={onSubmit} noValidate className="space-y-4">
        {error && <Alert>{error}</Alert>}
        <Field
          label="New Password"
          type="password"
          name="password"
          autoComplete="new-password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          error={fieldErrors.password}
          hint="At least 8 characters, with a letter and a number."
          autoFocus
        />
        <Field
          label="Confirm New Password"
          type="password"
          name="confirm_password"
          autoComplete="new-password"
          value={confirm}
          onChange={(e) => setConfirm(e.target.value)}
          error={fieldErrors.confirm_password}
        />
        <Button type="submit" loading={busy}>
          Update Password
        </Button>
      </form>
    </div>
  )
}
