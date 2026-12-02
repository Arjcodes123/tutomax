import { useEffect, useState, type FormEvent } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { flowApi } from '../api/auth'
import { ApiError } from '../api/client'
import { useAuth } from '../auth/AuthContext'
import { Alert, Button, Field } from '../components/ui'
import { PENDING_PATH, homeFor } from '../lib/roles'
import { usePageTitle } from '../lib/a11y'
import { formatWait } from '../lib/time'

// Wireframe 05, step 2: verify the email with the 6-digit code. Reached from accept-invitation or tutor sign-up (email in
// router state), or from login when the API says email_not_verified.
export function VerifyOtp() {
  const loc = useLocation()
  const navigate = useNavigate()
  const { setSessionUser } = useAuth()
  const st = loc.state as { email?: string; fromInvite?: boolean; emailSent?: boolean; signupMessage?: string } | null
  const stateEmail = st?.email ?? ''
  const fromInvite = !!st?.fromInvite
  // CR-01 rule 5: stays on screen while the code is typed (unlike `info`, which a submit or resend replaces).
  const signupMessage = st?.signupMessage
  // S2-20 (contract 3.3): the account exists but the code email failed. Say so and let Resend work at once.
  const notSent = fromInvite && st?.emailSent === false
  const codeJustSent = (fromInvite && !notSent) || !!signupMessage
  const [email, setEmail] = useState(stateEmail)
  const [code, setCode] = useState('')
  const [error, setError] = useState<string | null>(
    notSent ? 'Account activated, but we could not email your 6-digit code. Choose "Resend code" to try again.' : null,
  )
  const [info, setInfo] = useState<string | null>(
    fromInvite && !notSent ? 'Account activated. We emailed you a 6-digit code.' : null,
  )
  const [busy, setBusy] = useState(false)
  const [wait, setWait] = useState(codeJustSent ? 60 : 0)
  usePageTitle('Verify your email')

  useEffect(() => {
    if (wait <= 0) return
    const t = setTimeout(() => setWait((w) => w - 1), 1000)
    return () => clearTimeout(t)
  }, [wait])

  async function onSubmit(e: FormEvent) {
    e.preventDefault()
    setError(null)
    setInfo(null)
    if (!email.trim()) return setError('Enter the email the code was sent to.')
    if (!/^\d{6}$/.test(code)) return setError('Enter the 6-digit code from your email.')
    setBusy(true)
    try {
      const r = await flowApi.verifyOtp(email.trim(), code)
      if (r.user) {
        setSessionUser(r.user)
        // The user's status wins over redirect_to for a pending tutor (contract 2.7).
        navigate(r.user.status === 'pending' ? PENDING_PATH : r.redirect_to || homeFor(r.user), { replace: true })
      } else navigate('/login', { replace: true })
    } catch (err) {
      if (err instanceof ApiError) {
        if (err.code === 'otp_invalid')
          setError(
            err.attemptsLeft !== undefined
              ? `That code is not correct or has expired. ${err.attemptsLeft} attempt${err.attemptsLeft === 1 ? '' : 's'} left. You can request a new code below.`
              : 'That code is not correct or has expired. You can request a new code below.',
          )
        else if (err.code === 'otp_expired') setError('This code has expired. Request a new one below.')  // pre-S1-16 backends
        else if (err.code === 'rate_limited')
          // A locked code (60 s) is not unlocked by waiting: show the API text as it is (it says to request a new code).
          // Only a long wait (the per-device hourly limit) gets a time, in minutes.
          setError(err.retryAfter && err.retryAfter >= 120 ? `${err.message} Try again in about ${formatWait(err.retryAfter)}.` : err.message)
        // This form shows no per-field errors, so the field's own text goes into the alert.
        else setError(err.fields?.email ?? err.fields?.code ?? err.message)
      } else setError('Could not reach the server. Check your connection and try again.')
      setCode('')
    } finally {
      setBusy(false)
    }
  }

  async function resend() {
    setError(null)
    setInfo(null)
    if (!email.trim()) return setError('Enter your email first.')
    try {
      const r = await flowApi.resendOtp(email.trim())
      setWait(r.resend_available_in_seconds ?? 60)
      // S1-16: the API answers 202 even when it sent nothing (cooldown, hourly cap, unknown email), so never claim a send.
      setInfo('If this email is waiting for verification, a new code is on its way. It can take a minute.')
    } catch (err) {
      if (err instanceof ApiError && err.code === 'rate_limited') {
        const s = err.retryAfter ?? 60
        if (s < 120) setWait(s) // no countdown on the button for the hourly cap
        setError(`${err.message} Try again in ${formatWait(s)}.`)
      } else setError(err instanceof ApiError ? err.message : 'Could not reach the server.')
    }
  }

  return (
    <div className="space-y-5">
      <div className="space-y-1 text-center">
        <h1 className="text-lg font-semibold">Verify your email</h1>
        <p className="text-sm text-muted">
          {notSent
            ? `Enter the 6-digit code for ${stateEmail} once it arrives.`
            : stateEmail
              ? `Enter the 6-digit code we sent to ${stateEmail}.`
              : 'Enter your email and the 6-digit code we sent you.'}
        </p>
      </div>
      {signupMessage && <Alert tone="info">{signupMessage}</Alert>}
      <form onSubmit={onSubmit} noValidate className="space-y-4">
        {error && <Alert>{error}</Alert>}
        {info && <Alert tone="success">{info}</Alert>}
        {!stateEmail && (
          <Field label="Email" type="email" name="email" autoComplete="username" value={email} onChange={(e) => setEmail(e.target.value)} autoFocus />
        )}
        <Field
          label="Verification code"
          name="code"
          inputMode="numeric"
          autoComplete="one-time-code"
          maxLength={6}
          value={code}
          onChange={(e) => setCode(e.target.value.replace(/\D/g, ''))}
          placeholder="123456"
          autoFocus={!!stateEmail}
        />
        <Button type="submit" loading={busy}>
          Verify
        </Button>
      </form>
      <div className="flex items-center justify-between text-sm">
        <button type="button" onClick={resend} disabled={wait > 0} className="tap-link text-brand-600 hover:underline disabled:text-muted disabled:no-underline">
          {wait > 0 ? `Resend code in ${wait}s` : 'Resend code'}
        </button>
        <Link to="/login" className="tap-link text-brand-600 hover:underline">
          Back to Login
        </Link>
      </div>
    </div>
  )
}
