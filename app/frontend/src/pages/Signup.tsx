import { useState, type FormEvent } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import { flowApi, type TutorSignup } from '../api/auth'
import { ApiError } from '../api/client'
import { useAuth } from '../auth/AuthContext'
import { Alert, Button, Field } from '../components/ui'
import { homeFor } from '../lib/roles'
import { LINKEDIN_HINT, LINKEDIN_MESSAGE, isEmail, isLinkedInProfile, validatePasswordPair } from '../lib/validation'
import { useFocusOnErrors, usePageTitle } from '../lib/a11y'
import { formatWait } from '../lib/time'

/** CR-01 rule 5. The API sends the same sentence; this is the fallback. */
export const APPLICATION_MESSAGE = "Your application will be accepted or rejected based on the academy's approval."

const EMPTY: TutorSignup = {
  full_name: '',
  email: '',
  password: '',
  confirm_password: '',
  linkedin_url: '',
  academy_code: '',
}

function check(f: TutorSignup): Record<string, string> {
  const fe = validatePasswordPair(f.password, f.confirm_password)
  if (!f.full_name.trim()) fe.full_name = 'Name is required.'
  if (!isEmail(f.email.trim())) fe.email = 'Enter a valid email address.'
  if (!isLinkedInProfile(f.linkedin_url)) fe.linkedin_url = LINKEDIN_MESSAGE
  if (!f.academy_code.trim()) fe.academy_code = 'Enter your academy code.'
  return fe
}

// CR-01 screen N1 (no wireframe; styled like screens 01 and 05). Tutors only: there is no role field (rule 2).
export function Signup() {
  const { user, loading } = useAuth()
  const navigate = useNavigate()
  const [form, setForm] = useState<TutorSignup>(EMPTY)
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({})
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  usePageTitle('Sign up as a tutor')
  useFocusOnErrors(fieldErrors)

  if (!loading && user) return <Navigate to={homeFor(user)} replace />

  const bind = (name: keyof TutorSignup) => ({
    name,
    value: form[name],
    onChange: (e: { target: { value: string } }) => setForm((f) => ({ ...f, [name]: e.target.value })),
    error: fieldErrors[name],
  })

  async function onSubmit(e: FormEvent) {
    e.preventDefault()
    setError(null)
    const fe = check(form)
    setFieldErrors(fe)
    if (Object.keys(fe).length) return
    setBusy(true)
    try {
      const r = await flowApi.signupTutor({
        ...form,
        full_name: form.full_name.trim(),
        email: form.email.trim(),
        linkedin_url: form.linkedin_url.trim(),
        academy_code: form.academy_code.trim(),
      })
      // Same screen whether the email is new or already registered (rule 9): we only pass on what the API said.
      navigate('/verify-otp', { state: { email: r.email, signupMessage: r.message || APPLICATION_MESSAGE } })
    } catch (err) {
      if (err instanceof ApiError) {
        if (err.code === 'invalid_academy_code') setFieldErrors({ academy_code: err.message })
        else if (err.code === 'validation_error' && err.fields) setFieldErrors(err.fields)
        setError(
          err.code === 'rate_limited' && err.retryAfter
            ? `Too many sign-up attempts. Try again in ${formatWait(err.retryAfter)}.`
            : err.message,
        )
      } else setError('Could not reach the server. Check your connection and try again.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="space-y-5">
      <div className="space-y-1 text-center">
        <h1 className="text-lg font-semibold">Sign up as a tutor</h1>
        <p className="text-sm text-muted">
          You need the code of your academy. Parents and students join by invitation only.
        </p>
      </div>
      <form onSubmit={onSubmit} noValidate className="space-y-4">
        {error && <Alert>{error}</Alert>}
        <Field label="Full name" autoComplete="name" {...bind('full_name')} autoFocus />
        <Field label="Email" type="email" autoComplete="email" {...bind('email')} />
        <Field
          label="Password"
          type="password"
          autoComplete="new-password"
          hint="At least 8 characters, with a letter and a number."
          {...bind('password')}
        />
        <Field label="Confirm password" type="password" autoComplete="new-password" {...bind('confirm_password')} />
        <Field
          label="LinkedIn profile"
          inputMode="url"
          autoComplete="url"
          autoCapitalize="none"
          spellCheck={false}
          hint={LINKEDIN_HINT}
          {...bind('linkedin_url')}
        />
        <Field
          label="Academy code"
          autoComplete="off"
          autoCapitalize="characters"
          spellCheck={false}
          hint="8 characters. Ask your academy for it."
          {...bind('academy_code')}
        />
        <Button type="submit" loading={busy}>
          Sign Up
        </Button>
      </form>
      <p className="text-center text-sm">
        <Link to="/login" className="tap-link text-brand-600 hover:underline">
          Back to Login
        </Link>
      </p>
    </div>
  )
}
