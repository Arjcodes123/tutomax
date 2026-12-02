import { useEffect, useState, type FormEvent } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { flowApi, type InvitationInfo } from '../api/auth'
import { ApiError } from '../api/client'
import { Alert, Button, Field, FocusPanel, Spinner } from '../components/ui'
import { ROLE_LABEL } from '../lib/roles'
import { LINKEDIN_HINT, LINKEDIN_MESSAGE, isLinkedInProfile, validatePasswordPair } from '../lib/validation'
import { useFocusOnErrors, usePageTitle } from '../lib/a11y'

type Phase = 'loading' | 'form' | 'invalid' | 'error'

// Wireframe 05 (accept invitation) and 06 (link expired or already used).
export function AcceptInvitation() {
  const [params] = useSearchParams()
  // Decision (Abdul Rehman Javaid, Day 4): the token stays in the address bar. Stripping it with replaceState would break a refresh.
  // The Referer leak is covered by <meta name="referrer" content="no-referrer"> in index.html.
  const token = params.get('token') ?? ''
  const navigate = useNavigate()
  const [phase, setPhase] = useState<Phase>(token ? 'loading' : 'invalid')
  const [invite, setInvite] = useState<InvitationInfo | null>(null)
  const [password, setPassword] = useState('')
  const [confirm, setConfirm] = useState('')
  const [linkedin, setLinkedin] = useState('')
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({})
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const isTutor = invite?.role === 'tutor' // FR-1.12: only tutors give a LinkedIn profile
  usePageTitle(phase === 'invalid' ? 'Invitation not valid' : 'Accept your invitation')
  useFocusOnErrors(fieldErrors)

  useEffect(() => {
    if (!token) return
    let alive = true
    flowApi
      .getInvitation(token)
      .then((i) => {
        if (!alive) return
        setInvite(i)
        setPhase('form')
      })
      .catch((err) => {
        if (!alive) return
        if (err instanceof ApiError && (err.status === 410 || err.status === 404)) setPhase('invalid')
        else {
          setError(err instanceof ApiError ? err.message : 'Could not reach the server.')
          setPhase('error')
        }
      })
    return () => {
      alive = false
    }
  }, [token])

  async function onSubmit(e: FormEvent) {
    e.preventDefault()
    setError(null)
    const fe = validatePasswordPair(password, confirm)
    if (isTutor && !isLinkedInProfile(linkedin)) fe.linkedin_url = LINKEDIN_MESSAGE
    setFieldErrors(fe)
    if (Object.keys(fe).length) return
    setBusy(true)
    try {
      const r = await flowApi.acceptInvitation(token, password, confirm, isTutor ? linkedin.trim() : undefined)
      navigate('/verify-otp', { replace: true, state: { email: r.email, fromInvite: true, emailSent: r.email_sent } })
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

  if (phase === 'loading') return <Spinner label="Opening your invitation..." />

  if (phase === 'invalid')
    return (
      <FocusPanel className="space-y-4 text-center">
        <h1 className="text-lg font-semibold">This invitation isn't valid</h1>
        <Alert>This link has expired or was already used.</Alert>
        <p className="text-sm text-muted">Please ask your Academy Admin to send you a new invitation.</p>
        <Link to="/login" className="tap-link text-sm text-brand-600 hover:underline">
          Back to Login
        </Link>
      </FocusPanel>
    )

  if (phase === 'error')
    return (
      <div className="space-y-4 text-center">
        <Alert>{error}</Alert>
        <Button type="button" variant="secondary" onClick={() => window.location.reload()}>
          Try again
        </Button>
        {/* A suspended academy's link keeps failing, so there must be another way out. */}
        <p>
          <Link to="/login" className="tap-link text-sm text-brand-600 hover:underline">
            Back to Login
          </Link>
        </p>
      </div>
    )

  return (
    <div className="space-y-5">
      <div className="space-y-1 text-center">
        <h1 className="text-lg font-semibold">You're invited</h1>
        <p className="text-sm text-muted">
          {invite?.invited_by_name ? `${invite.invited_by_name} has` : 'You have been'} invited you to join{' '}
          <strong className="text-ink">{invite?.academy_name}</strong> as{' '}
          <strong className="text-ink">{invite ? (ROLE_LABEL[invite.role] ?? invite.role) : ''}</strong>.
        </p>
      </div>
      <form onSubmit={onSubmit} noValidate className="space-y-4">
        {error && <Alert>{error}</Alert>}
        <Field label="Full Name (from invitation)" value={invite?.full_name ?? ''} readOnly disabled />
        <Field
          label="Create Password"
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
          label="Confirm Password"
          type="password"
          name="confirm_password"
          autoComplete="new-password"
          value={confirm}
          onChange={(e) => setConfirm(e.target.value)}
          error={fieldErrors.confirm_password}
        />
        {isTutor && (
          <Field
            label="LinkedIn profile"
            name="linkedin_url"
            inputMode="url"
            autoComplete="url"
            autoCapitalize="none"
            spellCheck={false}
            value={linkedin}
            onChange={(e) => setLinkedin(e.target.value)}
            error={fieldErrors.linkedin_url}
            hint={LINKEDIN_HINT}
          />
        )}
        <Button type="submit" loading={busy}>
          Activate Account
        </Button>
      </form>
    </div>
  )
}
