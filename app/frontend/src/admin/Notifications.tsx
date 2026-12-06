import { useCallback, useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { ApiError } from '../api/client'
import { Alert, Button } from '../components/ui'
import { usePageTitle } from '../lib/a11y'
import { notificationsApi, type NotificationList, type NotificationRow, type Outbox } from './notificationsApi'

const messageOf = (e: unknown) => (e instanceof ApiError ? e.message : 'Something went wrong. Please try again.')

const when = (iso: string | null) => {
  if (!iso) return '-'
  const d = new Date(iso)
  return Number.isNaN(d.getTime())
    ? iso
    : d.toLocaleString('en-GB', { day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' })
}

// "Sent" and not "Delivered" (screen 32): the mail service accepted the message, we cannot know the inbox.
const STATUS = {
  sent: { label: 'Sent', cls: 'bg-success-bg text-success' },
  failed: { label: 'Failed', cls: 'bg-danger-bg text-danger' },
  pending: { label: 'Pending', cls: 'bg-brand-50 text-brand-700' },
} as const

const select = 'rounded-lg border border-line bg-surface px-3 py-2 text-sm'

function DeliveryStatus() {
  const [status, setStatus] = useState('')
  const [eventType, setEventType] = useState('')
  const [data, setData] = useState<NotificationList>()
  const [error, setError] = useState<string>()
  const [notice, setNotice] = useState<{ tone: 'success' | 'error'; text: string }>()
  const [busyId, setBusyId] = useState<number>()

  const load = useCallback(() => {
    setError(undefined)
    notificationsApi.list(status || undefined, eventType || undefined).then(setData, (e: unknown) => setError(messageOf(e)))
  }, [status, eventType])
  useEffect(load, [load])

  async function retry(row: NotificationRow) {
    setBusyId(row.id)
    setNotice(undefined)
    try {
      const done = await notificationsApi.retry(row.id)
      setNotice(
        done.status === 'sent'
          ? { tone: 'success', text: `Sent to ${row.recipient.email}.` }
          : { tone: 'error', text: `It could not be sent to ${row.recipient.email} this time. Try again later.` },
      )
    } catch (e) {
      setNotice({ tone: 'error', text: messageOf(e) })
    } finally {
      setBusyId(undefined)
      load()
    }
  }

  return (
    <section aria-label="Delivery status" className="space-y-4">
      <h2 className="text-base font-semibold">Notification Status</h2>
      <div className="flex flex-wrap items-end gap-3">
        <label className="space-y-1 text-sm">
          <span className="block font-medium">Status</span>
          <select className={select} value={status} onChange={(e) => setStatus(e.target.value)}>
            <option value="">All statuses</option>
            <option value="sent">Sent</option>
            <option value="failed">Failed</option>
            <option value="pending">Pending</option>
          </select>
        </label>
        <label className="space-y-1 text-sm">
          <span className="block font-medium">Event type</span>
          <select className={select} value={eventType} onChange={(e) => setEventType(e.target.value)}>
            <option value="">All events</option>
            {data?.event_types.map((t) => (
              <option key={t.value} value={t.value}>
                {t.label}
              </option>
            ))}
          </select>
        </label>
        <p className="text-sm text-muted" data-testid="counts">
          {data ? `${data.counts.sent} sent, ${data.counts.failed} failed, ${data.counts.pending} pending` : ''}
        </p>
      </div>
      {notice && <Alert tone={notice.tone}>{notice.text}</Alert>}
      {error ? (
        <div className="space-y-2">
          <Alert>{error}</Alert>
          <Button variant="secondary" onClick={load}>
            Try again
          </Button>
        </div>
      ) : !data ? (
        <p role="status" className="text-sm text-muted">
          Loading...
        </p>
      ) : data.notifications.length === 0 ? (
        <p className="rounded-card border border-line bg-surface p-4 text-sm text-muted">
          No notifications yet. Absence alerts, fee reminders, receipts and report notices appear here once they are sent.
        </p>
      ) : (
        <ul className="space-y-2">
          {data.notifications.map((n) => (
            <li key={n.id} aria-label={`${n.event_label} to ${n.recipient.full_name}`} className="space-y-1 rounded-card border border-line bg-surface p-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <p className="min-w-0 text-sm font-semibold break-words">
                  {n.event_label} <span className="font-normal text-muted">to {n.recipient.full_name}</span>
                </p>
                <span className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${STATUS[n.status].cls}`}>{STATUS[n.status].label}</span>
              </div>
              <p className="text-sm break-words text-muted">
                {n.recipient.email} · {n.channel} · {n.attempts} {n.attempts === 1 ? 'try' : 'tries'} · {when(n.sent_at ?? n.last_attempt_at ?? n.created_at)}
              </p>
              {n.status === 'failed' && (
                <p className="text-sm text-danger">
                  {n.last_error === 'cannot_build' ? 'What it was about no longer exists.' : 'The mail service did not accept it.'}
                </p>
              )}
              {n.can_retry && (
                <Button variant="secondary" loading={busyId === n.id} onClick={() => void retry(n)} aria-label={`Send again to ${n.recipient.email}`}>
                  Send again
                </Button>
              )}
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}

function EmailPreview() {
  const [kind, setKind] = useState('')
  const [data, setData] = useState<Outbox>()
  const [error, setError] = useState<string>()

  const load = useCallback(() => {
    setError(undefined)
    notificationsApi.outbox(kind || undefined).then(setData, (e: unknown) => setError(messageOf(e)))
  }, [kind])
  useEffect(load, [load])

  return (
    <section aria-label="Email preview" className="space-y-4">
      <p className="text-sm text-muted">
        Every email the system sends for your academy: sign-up codes, invitations, password resets, approvals, receipts, fee
        reminders and absence alerts. In the demo they are kept here instead of being sent to an inbox.
      </p>
      <div className="flex flex-wrap items-end gap-3">
        <label className="space-y-1 text-sm">
          <span className="block font-medium">Kind of email</span>
          <select className={select} value={kind} onChange={(e) => setKind(e.target.value)}>
            <option value="">All emails</option>
            {data?.kinds.map((k) => (
              <option key={k} value={k}>
                {k.replace(/_/g, ' ')}
              </option>
            ))}
          </select>
        </label>
        <Button variant="secondary" onClick={load}>
          Refresh
        </Button>
      </div>
      {error ? (
        <Alert>{error}</Alert>
      ) : !data ? (
        <p role="status" className="text-sm text-muted">
          Loading...
        </p>
      ) : !data.enabled ? (
        <Alert tone="info">{data.note}</Alert>
      ) : data.messages.length === 0 ? (
        <p className="rounded-card border border-line bg-surface p-4 text-sm text-muted">No emails yet.</p>
      ) : (
        <ul className="space-y-2">
          {data.messages.map((m) => (
            <li key={m.id} aria-label={m.subject} className="space-y-1 rounded-card border border-line bg-surface p-3">
              <p className="text-xs font-semibold text-brand-700">{m.kind_label}</p>
              <p className="text-sm font-semibold break-words">{m.subject}</p>
              <p className="text-sm break-words text-muted">
                To {m.to} · {when(m.created_at)}
              </p>
              <details className="text-sm">
                <summary className="tap-link cursor-pointer text-brand-600">Read the message</summary>
                <pre className="mt-2 overflow-x-auto rounded-lg bg-canvas p-3 text-xs break-words whitespace-pre-wrap">{m.body_text}</pre>
              </details>
              {m.links.map((l) => (
                <p key={l.url} className="text-sm break-all">
                  Link in the email:{' '}
                  <a className="tap-link text-brand-600 underline" href={l.url}>
                    {l.path}
                  </a>
                </p>
              ))}
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}

/** Screen 32 (delivery status) and the demo email preview. Academy Admin only (contracts 21 and 22). */
export function Notifications() {
  usePageTitle('Notifications')
  const [params] = useSearchParams()
  const tab = params.get('tab') === 'email' ? 'email' : 'status'
  const cls = (on: boolean) =>
    `tap-link inline-flex rounded-lg px-3 py-1.5 text-sm font-medium ${on ? 'bg-brand-50 text-brand-700' : 'text-muted hover:text-ink'}`
  return (
    <div className="space-y-4">
      <h1 className="text-xl font-semibold">Notifications</h1>
      <nav aria-label="Notification views" className="flex flex-wrap gap-1">
        <Link to="/admin/notifications" aria-current={tab === 'status' ? 'page' : undefined} className={cls(tab === 'status')}>
          Delivery status
        </Link>
        <Link to="/admin/notifications?tab=email" aria-current={tab === 'email' ? 'page' : undefined} className={cls(tab === 'email')}>
          Email preview
        </Link>
      </nav>
      {tab === 'email' ? <EmailPreview /> : <DeliveryStatus />}
    </div>
  )
}
