import { useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { flowApi } from '../api/auth'
import { ApiError } from '../api/client'
import { Alert, Button, Field } from '../components/ui'
import { isEmail } from '../lib/validation'
import { useFocusOnErrors, useFocusOnMount, usePageTitle } from '../lib/a11y'
import { formatWait } from '../lib/time'

// Wireframe 03: step 1 of 2. The API always answers 202 (no account enumeration), so the UI always says "emailed".
export function ForgotPassword() {
  const [email, setEmail] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [fieldError, setFieldError] = useState<string | undefined>()
  const [busy, setBusy] = useState(false)
  const [sent, setSent] = useState(false)
  usePageTitle('Reset your password')
  useFocusOnErrors(fieldError)

  async function onSubmit(e: FormEvent) {
    e.preventDefault()
    setError(null)
    if (!isEmail(email.trim())) {
      setFieldError('Enter a valid email address.')
      return
    }
    setFieldError(undefined)
    setBusy(true)
    try {
      await flowApi.forgotPassword(email.trim())
      setSent(true)
    } catch (err) {
      if (err instanceof ApiError && err.code === 'rate_limited') {
        setError(`Too many requests. Try again in ${formatWait(err.retryAfter ?? 60)}.`)
      } else if (err instanceof ApiError && err.fields?.email) {
        setFieldError(err.fields.email) // the server is stricter than the check above
      } else if (err instanceof ApiError) {
        setError(err.message)
      } else {
        setError('Could not reach the server. Check your connection and try again.')
      }
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="space-y-5">
      <div className="space-y-1 text-center">
        <h1 className="text-lg font-semibold">Reset your password</h1>
        <p className="text-xs text-muted">Step 1 of 2</p>
      </div>
      {sent ? (
        <SentPanel email={email.trim()} />
      ) : (
        <form onSubmit={onSubmit} noValidate className="space-y-4">
          {error && <Alert>{error}</Alert>}
          <Field
            label="Account Email"
            type="email"
            name="email"
            autoComplete="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            error={fieldError}
            placeholder="you@academy.com"
            autoFocus
          />
          <Button type="submit" loading={busy}>
            Send Reset Link
          </Button>
          <p className="text-center text-sm">
            <Link to="/login" className="tap-link text-brand-600 hover:underline">
              Back to Login
            </Link>
          </p>
        </form>
      )}
    </div>
  )
}

function SentPanel({ email }: { email: string }) {
  const ref = useFocusOnMount<HTMLDivElement>()
  return (
    <div className="space-y-4">
      <div ref={ref} tabIndex={-1} className="outline-none">
        <Alert tone="success">
          <strong>✓ Reset link emailed</strong>
          <span className="block">If an account exists for {email}, a link is on its way. It works for 24 hours.</span>
        </Alert>
      </div>
      <p className="text-center text-sm">
        <Link to="/login" className="tap-link text-brand-600 hover:underline">
          Back to Login
        </Link>
      </p>
    </div>
  )
}
