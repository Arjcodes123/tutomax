import { useCallback, useEffect, useRef, useState, type FormEvent } from 'react'
import { ApiError } from '../api/client'
import { Alert, Button, Field } from '../components/ui'
import { focusFirstInvalid, usePageTitle } from '../lib/a11y'
import { classesApi, type AdminClass } from './classesApi'
import { ParentLinks } from './ParentLinks'
import { inviteApi, type InviteRole, type PendingInvite } from './inviteApi'

const messageOf = (e: unknown) => (e instanceof ApiError ? e.message : 'Something went wrong. Please try again.')

const ROLES: { value: InviteRole; label: string }[] = [
  { value: 'tutor', label: 'Tutor' },
  { value: 'student', label: 'Student' },
  { value: 'parent', label: 'Parent' },
]
const roleLabel = (r: string) => ROLES.find((x) => x.value === r)?.label ?? r

const day = (iso: string) => {
  const d = new Date(iso)
  return Number.isNaN(d.getTime()) ? iso : d.toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' })
}

type Notice = { tone: 'success' | 'error'; text: string }

/** What an invite or a resend answered, in words. Never claims an email that was not sent. */
const sentNotice = (r: { email_sent: boolean }, name: string, email: string, className?: string | null): Notice =>
  r.email_sent
    ? {
        tone: 'success',
        text: `Invitation sent to ${name} (${email}). The link works for 7 days.${className ? ` ${name} joins ${className} when the invitation is accepted.` : ''}`,
      }
    : {
        tone: 'error',
        text: `The invitation for ${name} was created, but the email could not be sent. Use Resend in the list below to try again.`,
      }

/** The classes a student can still join: active and not ended. */
async function joinableClasses() {
  const today = new Date().toISOString().slice(0, 10)
  const r = await classesApi.list()
  return r.classes.filter((c) => c.is_active && (!c.end_date || c.end_date >= today))
}

/** Screen 11 area: invite a tutor, student or parent (contract 3.1). */
function InviteForm({ onInvited }: { onInvited: (n: Notice) => void }) {
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [role, setRole] = useState<InviteRole>('tutor')
  const [classId, setClassId] = useState('')
  const [classes, setClasses] = useState<AdminClass[] | 'failed' | undefined>()
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [error, setError] = useState<string>()
  const [busy, setBusy] = useState(false)
  const [bump, setBump] = useState(0)
  const formRef = useRef<HTMLFormElement>(null)

  useEffect(() => {
    if (bump) focusFirstInvalid(formRef.current ?? document)
  }, [bump])

  // The class list is fetched the first time Student is chosen, so the other roles never wait for it.
  useEffect(() => {
    if (role !== 'student' || classes) return
    let alive = true
    joinableClasses().then(
      (list) => alive && setClasses(list),
      () => alive && setClasses('failed'),
    )
    return () => {
      alive = false
    }
  }, [role, classes])

  async function submit(e: FormEvent) {
    e.preventDefault()
    setError(undefined)
    const found: Record<string, string> = {}
    if (!name.trim()) found.full_name = 'Enter the name.'
    if (!email.trim()) found.email = 'Enter the email address.'
    else if (!/^\S+@\S+$/.test(email.trim())) found.email = 'Enter a valid email address.'
    setErrors(found)
    if (Object.keys(found).length) return setBump((n) => n + 1)
    setBusy(true)
    try {
      const chosen = role === 'student' && Array.isArray(classes) ? classes.find((c) => String(c.id) === classId) : undefined
      const r = await inviteApi.create({ email: email.trim(), full_name: name.trim(), role, ...(chosen ? { class_id: chosen.id } : {}) })
      onInvited(sentNotice(r, name.trim(), r.email, chosen?.name))
      setName('')
      setEmail('')
      setClassId('')
      setErrors({})
    } catch (err) {
      const fields = err instanceof ApiError ? err.fields : undefined
      // The server refused the chosen class: the list on the page is out of date, so fetch it again and drop the choice
      // (Qurat ul Ain, finding F4). The old list stays until the new one is here; if that fails it stays too.
      if (fields?.class_id || (err instanceof ApiError && err.code === 'class_inactive')) {
        setClassId('')
        joinableClasses().then(setClasses, () => {})
      }
      if (fields && Object.keys(fields).length) {
        setErrors(fields)
        setBump((n) => n + 1)
      } else setError(messageOf(err))
    } finally {
      setBusy(false)
    }
  }

  return (
    <form ref={formRef} onSubmit={submit} noValidate className="max-w-lg space-y-4 rounded-card border border-line bg-surface p-4">
      <h2 className="text-base font-semibold">Invite someone</h2>
      {error && <Alert>{error}</Alert>}
      <Field label="Full Name" name="full_name" maxLength={200} value={name} error={errors.full_name} onChange={(e) => setName(e.target.value)} />
      <Field label="Email" name="email" type="email" autoComplete="off" value={email} error={errors.email} onChange={(e) => setEmail(e.target.value)} />
      <div className="space-y-1">
        <label htmlFor="invite-role" className="block text-sm font-medium text-ink">
          Role
        </label>
        <select
          id="invite-role"
          value={role}
          onChange={(e) => {
            setRole(e.target.value as InviteRole)
            setClassId('')
          }}
          aria-invalid={!!errors.role}
          className="block w-full rounded-lg border border-control bg-surface px-3 py-2.5 text-sm"
        >
          {ROLES.map((r) => (
            <option key={r.value} value={r.value}>
              {r.label}
            </option>
          ))}
        </select>
        {errors.role && <p className="text-xs text-danger">{errors.role}</p>}
      </div>
      {role === 'student' && (
        <div className="space-y-1">
          <label htmlFor="invite-class" className="block text-sm font-medium text-ink">
            Add to a class (optional)
          </label>
          {classes === undefined && <p className="text-sm text-muted">Loading classes...</p>}
          {classes === 'failed' && (
            <p className="text-sm text-muted">
              The classes could not be loaded. You can still send the invitation and enroll the student later under Enrollment.
            </p>
          )}
          {Array.isArray(classes) && (
            <>
              <select
                id="invite-class"
                value={classId}
                onChange={(e) => setClassId(e.target.value)}
                aria-invalid={!!errors.class_id}
                aria-describedby="invite-class-hint"
                className="block w-full rounded-lg border border-control bg-surface px-3 py-2.5 text-sm"
              >
                <option value="">No class yet</option>
                {classes.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name} ({c.code})
                  </option>
                ))}
              </select>
              <p id="invite-class-hint" className="text-xs text-muted">
                The student is enrolled when they accept the invitation, from that day (or from the class start date).
              </p>
            </>
          )}
          {errors.class_id && <p className="text-xs text-danger">{errors.class_id}</p>}
        </div>
      )}
      <Button type="submit" loading={busy}>
        Send Invitation
      </Button>
    </form>
  )
}

/** Invitations not used yet, with Resend (contract 12.2). */
function Pending({ reloadKey, onNotice }: { reloadKey: number; onNotice: (n: Notice) => void }) {
  const [list, setList] = useState<PendingInvite[]>()
  const [loadError, setLoadError] = useState<string>()
  const [busyId, setBusyId] = useState<number>()
  const latest = useRef(0)

  const load = useCallback(() => {
    const mine = ++latest.current
    setLoadError(undefined)
    inviteApi.list().then(
      (r) => mine === latest.current && setList(r.invitations),
      (e: unknown) => mine === latest.current && setLoadError(messageOf(e)),
    )
  }, [])
  useEffect(load, [load, reloadKey])

  async function resend(i: PendingInvite) {
    setBusyId(i.id)
    try {
      onNotice(sentNotice(await inviteApi.resend(i.id), i.full_name, i.email, i.class_name))
    } catch (e) {
      onNotice({
        tone: 'error',
        text:
          e instanceof ApiError && e.status === 404
            ? `The invitation for ${i.full_name} is no longer open. It may already have been accepted.`
            : messageOf(e),
      })
    } finally {
      setBusyId(undefined)
      load() // a resend replaces the old invitation, so the list changes
    }
  }

  return (
    <section aria-labelledby="pending-title" className="space-y-3">
      <h2 id="pending-title" className="text-base font-semibold">
        Waiting for an answer{list ? ` (${list.length})` : ''}
      </h2>
      {loadError && (
        <div className="space-y-2">
          <Alert>{loadError}</Alert>
          <Button variant="secondary" onClick={load}>
            Try again
          </Button>
        </div>
      )}
      {!list ? (
        !loadError && (
          <p role="status" className="text-sm text-muted">
            Loading invitations...
          </p>
        )
      ) : list.length === 0 ? (
        <p className="rounded-card border border-dashed border-control bg-surface p-6 text-center text-sm text-muted">
          No invitation is waiting. Everyone you invited has accepted.
        </p>
      ) : (
        <ul className="space-y-3">
          {list.map((i) => (
            <li key={i.id} aria-label={i.full_name} className="space-y-2 rounded-card border border-line bg-surface p-4 text-sm">
              <div className="space-y-1 break-words">
                <p className="font-semibold">
                  {i.full_name} <span className="font-normal text-muted">({roleLabel(i.role)})</span>
                </p>
                <p className="break-all text-muted">{i.email}</p>
                {/* The state is a word, not only a colour. */}
                <p className="text-xs text-muted">
                  Sent {day(i.created_at)}.{' '}
                  {i.state === 'expired' ? `Expired on ${day(i.expires_at)}.` : `Valid until ${day(i.expires_at)}.`}
                </p>
                {i.class_name && <p className="text-xs text-muted">Will join {i.class_name} when the invitation is accepted.</p>}
              </div>
              <Button
                variant="secondary"
                aria-label={`Resend to ${i.full_name}`}
                loading={busyId === i.id}
                disabled={busyId !== undefined}
                onClick={() => void resend(i)}
              >
                Resend
              </Button>
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}

/** /admin/users: Users & Invitations (S2-08). A student can be added to a class (contract 12.2); a parent with an account is linked to a child in the block "Link a parent to a child" (contract 20.1). */
export function Invitations() {
  usePageTitle('Users & Invitations')
  const [notice, setNotice] = useState<Notice>()
  const [reloadKey, setReloadKey] = useState(0)
  const noticeRef = useRef<HTMLDivElement>(null)
  useEffect(() => {
    if (notice) noticeRef.current?.focus()
  }, [notice])

  return (
    <div className="space-y-5">
      <h1 className="text-xl font-semibold">Users &amp; Invitations</h1>
      {notice && (
        <div ref={noticeRef} tabIndex={-1} className="max-w-lg outline-none [overflow-wrap:anywhere]">
          <Alert tone={notice.tone}>{notice.text}</Alert>
        </div>
      )}
      <InviteForm
        onInvited={(n) => {
          setNotice(n)
          setReloadKey((k) => k + 1)
        }}
      />
      <Pending reloadKey={reloadKey} onNotice={setNotice} />
      <ParentLinks />
    </div>
  )
}
