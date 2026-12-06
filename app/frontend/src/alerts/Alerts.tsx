// Screens 52 (history list) and 53 (empty state) for students and parents. Email is the only channel, so "Sent" means
// the mail service accepted the message, not that it reached the inbox. Each alert can be marked read.
import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { ApiError } from '../api/client'
import { Alert, Button, Spinner } from '../components/ui'
import { usePageTitle } from '../lib/a11y'
import { niceDate } from '../student/format'
import { PayerMenu } from '../student/Menu'
import { alertsApi, type AlertList, type AlertRow } from './api'

const messageOf = (e: unknown) => (e instanceof ApiError ? e.message : 'Something went wrong. Please try again.')

function Row({ a, onRead, busy }: { a: AlertRow; onRead: (id: number) => void; busy: boolean }) {
  return (
    <li className={`space-y-1 border-b border-line px-4 py-3 last:border-0 ${a.read ? '' : 'border-l-4 border-l-brand-600'}`}>
      <div className="flex items-start justify-between gap-3">
        <p className="min-w-0 font-semibold break-words">
          {a.label}
          {!a.read && <span className="ml-2 rounded-full bg-brand-600 px-2 py-0.5 text-xs font-semibold text-white">New</span>}
        </p>
        <span className="shrink-0 rounded-full bg-success-bg px-2.5 py-0.5 text-xs font-semibold text-success">Sent</span>
      </div>
      {a.message && a.message !== a.label && <p className="text-sm break-words">{a.message}</p>}
      <p className="text-xs text-muted">{a.sent_at || a.created_at ? niceDate((a.sent_at ?? a.created_at) as string) : ''}</p>
      <div className="flex flex-wrap items-center gap-4 pt-1 text-sm">
        {a.link && (
          <Link to={a.link} className="tap-link text-brand-600 underline">
            Open
          </Link>
        )}
        {!a.read && (
          <button
            type="button"
            disabled={busy}
            onClick={() => onRead(a.id)}
            aria-label={`Mark as read: ${a.label}`}
            className="tap-link text-brand-600 underline disabled:opacity-60"
          >
            Mark as read
          </button>
        )}
      </div>
    </li>
  )
}

export function AlertsPage() {
  usePageTitle('Alerts')
  const [data, setData] = useState<AlertList | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [actionError, setActionError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const load = useCallback(() => {
    setError(null)
    alertsApi.list().then(setData, (e) => setError(messageOf(e)))
  }, [])
  useEffect(load, [load])

  async function act(run: () => Promise<unknown>) {
    setActionError(null)
    setBusy(true)
    try {
      await run()
      setData(await alertsApi.list())
      window.dispatchEvent(new Event('tutomax:alerts-changed'))
    } catch (e) {
      setActionError(messageOf(e))
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="mx-auto max-w-xl space-y-5">
      <PayerMenu />
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h1 className="text-xl font-semibold">Alerts</h1>
        {data && data.unread > 0 && (
          <Button variant="secondary" disabled={busy} onClick={() => void act(() => alertsApi.markAll())}>
            Mark all as read
          </Button>
        )}
      </div>
      {actionError && <Alert>{actionError}</Alert>}
      {error ? (
        <div className="space-y-3">
          <Alert>{error}</Alert>
          <Button variant="secondary" onClick={load}>
            Try again
          </Button>
        </div>
      ) : !data ? (
        <Spinner label="Loading alerts" />
      ) : data.notifications.length === 0 ? (
        <section aria-labelledby="no-alerts" className="space-y-1 rounded-card border border-dashed border-control bg-surface p-6 text-center">
          <h2 id="no-alerts" className="text-sm font-semibold tracking-wide">
            NO ALERTS YET
          </h2>
          <p className="text-sm text-muted">You're all caught up - new attendance alerts, fee reminders and report notices will appear here.</p>
        </section>
      ) : (
        <>
          <ul aria-label="Alerts, newest first" className="rounded-card border border-line bg-surface">
            {data.notifications.map((a) => (
              <Row key={a.id} a={a} busy={busy} onRead={(id) => void act(() => alertsApi.markRead(id))} />
            ))}
          </ul>
          {data.total > data.notifications.length && (
            <p className="text-xs text-muted">
              Showing the newest {data.notifications.length} of {data.total}.
            </p>
          )}
        </>
      )}
    </div>
  )
}
