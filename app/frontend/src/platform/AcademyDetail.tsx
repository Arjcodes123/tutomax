import { useCallback, useEffect, useState, type FormEvent } from 'react'
import { Link, useParams } from 'react-router-dom'
import { ApiError } from '../api/client'
import { Alert, Button, Field, FocusPanel, Spinner } from '../components/ui'
import { useFocusOnErrors, usePageTitle } from '../lib/a11y'
import { platformApi, type AcademyDetail as Detail } from './api'
import { ADMIN_STATE, LoadError, StatusBadge, messageOf } from './parts'

function Figure({ label, value }: { label: string; value: number }) {
  return (
    <div className="rounded-card border border-line bg-surface p-4">
      <dt className="text-xs text-muted">{label}</dt>
      <dd className="mt-1 text-2xl font-semibold">{value}</dd>
    </div>
  )
}

/** Send the first admin's invitation again (contract 9.4). Shown only while no admin has joined. */
function ResendInvite({ academy, onSent }: { academy: Detail; onSent: () => void }) {
  const [email, setEmail] = useState(academy.admin?.email ?? '')
  const [name, setName] = useState(academy.admin?.full_name ?? '')
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [result, setResult] = useState<{ tone: 'success' | 'error'; text: string } | null>(null)
  const [busy, setBusy] = useState(false)
  useFocusOnErrors(errors)

  async function submit(e: FormEvent) {
    e.preventDefault()
    setResult(null)
    const found: Record<string, string> = {}
    if (!name.trim()) found.full_name = "Enter the admin's name."
    if (!/^[^@\s]+@[^@\s]+$/.test(email.trim())) found.email = 'Enter a valid email address.'
    setErrors(found)
    if (Object.keys(found).length) return
    setBusy(true)
    try {
      const r = await platformApi.resendAdmin(academy.id, { email, full_name: name })
      setResult(
        r.invitation_email_sent
          ? { tone: 'success', text: `Invitation sent to ${r.admin_invitation.email}. Older links no longer work.` }
          : { tone: 'error', text: 'The new invitation was saved but the email could not be sent. Try again.' },
      )
      onSent()
    } catch (err) {
      if (err instanceof ApiError && err.code === 'email_exists') setErrors({ email: err.message })
      else if (err instanceof ApiError && err.fields) setErrors(err.fields)
      else setResult({ tone: 'error', text: messageOf(err) })
    } finally {
      setBusy(false)
    }
  }

  return (
    <section aria-labelledby="resend-title" className="max-w-lg space-y-3">
      <h2 id="resend-title" className="text-base font-semibold">
        Send the admin invitation again
      </h2>
      <form onSubmit={submit} noValidate className="space-y-3">
        {result && <Alert tone={result.tone}>{result.text}</Alert>}
        <Field label="Admin name" name="full_name" maxLength={200} value={name} error={errors.full_name} onChange={(e) => setName(e.target.value)} />
        <Field label="Admin email" name="email" type="email" maxLength={254} value={email} error={errors.email} onChange={(e) => setEmail(e.target.value)} />
        <Button type="submit" variant="secondary" loading={busy}>
          Send invitation
        </Button>
      </form>
    </section>
  )
}

/** Screen 57, with the suspend confirmation of screen 58. The Users and Settings tabs belong to later stories. */
export function AcademyDetail() {
  const { id = '' } = useParams()
  const [academy, setAcademy] = useState<Detail | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [missing, setMissing] = useState(false)
  const [confirming, setConfirming] = useState(false)
  const [busy, setBusy] = useState(false)
  const [actionError, setActionError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)
  usePageTitle(academy?.name ?? 'Academy')

  const load = useCallback(() => {
    setError(null)
    // Only digits are an academy id: anything else is simply not found.
    if (!/^[1-9]\d{0,8}$/.test(id)) {
      setMissing(true)
      return
    }
    platformApi.detail(id).then(setAcademy, (e) => {
      if (e instanceof ApiError && e.status === 404) setMissing(true)
      else setError(messageOf(e))
    })
  }, [id])
  useEffect(load, [load])

  async function setActive(active: boolean) {
    if (!academy) return
    setBusy(true)
    setActionError(null)
    setNotice(null)
    try {
      const updated = await platformApi.setActive(academy.id, active)
      setAcademy({ ...academy, ...updated })
      setConfirming(false)
      setNotice(active ? `${academy.name} is active again.` : `${academy.name} is suspended.`)
    } catch (e) {
      setActionError(messageOf(e))
    } finally {
      setBusy(false)
    }
  }

  const back = (
    <Link to="/platform" className="tap-link text-sm text-brand-600 underline">
      Back to all academies
    </Link>
  )
  if (missing)
    return (
      <div className="space-y-3">
        <h1 className="text-xl font-semibold">Academy not found</h1>
        {back}
      </div>
    )
  if (error) return <LoadError message={error} onRetry={load} />
  if (!academy) return <Spinner label="Loading academy..." />

  return (
    <div className="space-y-5">
      {back}
      <div className="flex flex-wrap items-center gap-3">
        <h1 className="text-xl font-semibold break-words">{academy.name}</h1>
        <StatusBadge active={academy.is_active} />
      </div>
      {notice && <Alert tone="success">{notice}</Alert>}
      <dl className="grid grid-cols-1 gap-3 sm:grid-cols-3">
        <Figure label="Classes" value={academy.class_count} />
        <Figure label="Students" value={academy.student_count} />
        <Figure label="Tutors" value={academy.tutor_count} />
      </dl>
      <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 rounded-card border border-line bg-surface p-4 text-sm">
        <dt className="text-muted">Academy code</dt>
        <dd className="font-mono">{academy.join_code}</dd>
        <dt className="text-muted">Currency</dt>
        <dd>{academy.currency}</dd>
        <dt className="text-muted">Tax rate</dt>
        <dd>{academy.tax_rate}%</dd>
        <dt className="text-muted">All accounts</dt>
        <dd>{academy.user_count}</dd>
        <dt className="text-muted">First admin</dt>
        <dd className="break-all">
          {academy.admin ? `${academy.admin.full_name} (${academy.admin.email}): ${ADMIN_STATE[academy.admin.state]}` : 'None'}
        </dd>
      </dl>

      {academy.is_active && academy.admin?.state !== 'joined' && <ResendInvite academy={academy} onSent={load} />}

      {actionError && <Alert>{actionError}</Alert>}
      {!academy.is_active ? (
        <div className="space-y-2">
          <p className="text-sm text-muted">Users of this academy cannot sign in, and its academy code does not work.</p>
          <Button variant="secondary" loading={busy} onClick={() => void setActive(true)}>
            Reactivate Academy
          </Button>
        </div>
      ) : confirming ? (
        <FocusPanel className="max-w-lg space-y-3 rounded-card border border-danger/40 bg-danger-bg p-4">
          <h2 className="text-base font-semibold">Suspend {academy.name}?</h2>
          <p className="text-sm">
            Users at this academy lose access immediately. Data is kept and the academy can be reactivated later.
          </p>
          <div className="flex flex-wrap gap-2">
            <Button variant="secondary" className="border-danger! text-danger!" loading={busy} onClick={() => void setActive(false)}>
              Suspend Academy
            </Button>
            <Button variant="secondary" disabled={busy} onClick={() => setConfirming(false)}>
              Cancel
            </Button>
          </div>
        </FocusPanel>
      ) : (
        <Button
          variant="secondary"
          onClick={() => {
            setNotice(null)
            setConfirming(true)
          }}
        >
          Suspend Academy...
        </Button>
      )}
    </div>
  )
}
