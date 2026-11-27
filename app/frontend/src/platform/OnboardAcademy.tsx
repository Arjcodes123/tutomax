import { useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { ApiError } from '../api/client'
import { Alert, Button, ConfirmationPanel, Field } from '../components/ui'
import { useFocusOnErrors, usePageTitle } from '../lib/a11y'
import { platformApi, type Academy, type InviteResult, type OnboardBody } from './api'
import { messageOf } from './parts'

const EMPTY: OnboardBody = { name: '', currency: 'PKR', tax_rate: '0', admin_full_name: '', admin_email: '' }

function check(v: OnboardBody): Record<string, string> {
  const e: Record<string, string> = {}
  if (!v.name.trim()) e.name = 'Enter the academy name.'
  if (!/^[A-Za-z]{3}$/.test(v.currency.trim())) e.currency = 'Use a 3-letter currency code, for example PKR.'
  const rate = v.tax_rate.trim()
  if (!/^\d{1,3}(\.\d{1,2})?$/.test(rate) || Number(rate) > 100) e.tax_rate = 'Enter a percentage from 0 to 100, at most 2 decimals.'
  if (!v.admin_full_name.trim()) e.admin_full_name = "Enter the admin's name."
  if (!/^[^@\s]+@[^@\s]+$/.test(v.admin_email.trim())) e.admin_email = 'Enter a valid email address.'
  return e
}

/** Screen 56, plus the first admin's name (an invitation needs one, open question 4). */
export function OnboardAcademy() {
  usePageTitle('Onboard new academy')
  const [values, setValues] = useState<OnboardBody>(EMPTY)
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const [done, setDone] = useState<(InviteResult & { academy: Academy }) | null>(null)
  useFocusOnErrors(errors)

  async function submit(e: FormEvent) {
    e.preventDefault()
    setError(null)
    const found = check(values)
    setErrors(found)
    if (Object.keys(found).length) return
    setBusy(true)
    try {
      setDone(await platformApi.onboard({ ...values, tax_rate: values.tax_rate.trim() }))
    } catch (err) {
      if (err instanceof ApiError && err.code === 'academy_exists') setErrors({ name: err.message })
      else if (err instanceof ApiError && err.code === 'email_exists') setErrors({ admin_email: err.message })
      else if (err instanceof ApiError && err.fields) {
        setErrors(err.fields)
        setError(err.message)
      } else setError(messageOf(err))
    } finally {
      setBusy(false)
    }
  }

  if (done) {
    return (
      <ConfirmationPanel
        title="Academy created"
        message={done.invitation_email_sent ? `An invitation was sent to ${done.admin_invitation.email}.` : undefined}
        stats={[{ label: 'Academy code', value: done.academy.join_code }]}
      >
        {!done.invitation_email_sent && (
          <Alert>
            The academy exists, but the invitation email to {done.admin_invitation.email} could not be sent. Send it again
            from the academy page.
          </Alert>
        )}
        <p className="flex flex-wrap gap-4 text-sm">
          <Link to={`/platform/academies/${done.academy.id}`} className="tap-link text-brand-600 underline">
            View {done.academy.name}
          </Link>
          <Link to="/platform" className="tap-link text-brand-600 underline">
            Back to all academies
          </Link>
        </p>
      </ConfirmationPanel>
    )
  }

  const field = (key: keyof OnboardBody) => ({
    name: key,
    value: values[key],
    error: errors[key],
    onChange: (e: { target: { value: string } }) => setValues((v) => ({ ...v, [key]: e.target.value })),
  })

  return (
    <div className="max-w-lg space-y-4">
      <h1 className="text-xl font-semibold">Onboard New Academy</h1>
      <form onSubmit={submit} noValidate className="space-y-4">
        {error && <Alert>{error}</Alert>}
        <Field label="Academy Name" maxLength={200} autoFocus {...field('name')} />
        <Field label="Currency" maxLength={3} hint="3-letter code, for example PKR" {...field('currency')} />
        <Field label="Tax Rate" inputMode="decimal" hint="Percent, applied to each invoice total" {...field('tax_rate')} />
        <Field label="First Academy Admin - Name" maxLength={200} {...field('admin_full_name')} />
        <Field label="First Academy Admin - Email" type="email" maxLength={254} {...field('admin_email')} />
        <div className="rounded-lg border border-line bg-canvas px-3 py-2 text-sm text-muted">
          <h2 className="font-medium text-ink">What happens next</h2>
          <p>
            The academy is created empty and an invitation email goes to the address above to set up its first Academy
            Admin account. From there, that admin invites their own tutors, parents and students.
          </p>
        </div>
        <Button type="submit" loading={busy}>
          Create Academy
        </Button>
        <p className="text-center text-sm">
          <Link to="/platform" className="tap-link text-brand-600 underline">
            Cancel
          </Link>
        </p>
      </form>
    </div>
  )
}
