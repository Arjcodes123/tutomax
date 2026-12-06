import { useCallback, useEffect, useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { ApiError } from '../api/client'
import { Alert, Button, FocusPanel, Spinner } from '../components/ui'
import { usePageTitle } from '../lib/a11y'
import { classesApi, scheduleText, type AdminClass } from './classesApi'

const messageOf = (e: unknown) => (e instanceof ApiError ? e.message : 'Something went wrong. Please try again.')

function ClassCard({ item, onChanged }: { item: AdminClass; onChanged: (c: AdminClass) => void }) {
  const [confirming, setConfirming] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function deactivate() {
    setBusy(true)
    setError(null)
    try {
      onChanged(await classesApi.deactivate(item.id))
      setConfirming(false)
    } catch (e) {
      setError(messageOf(e))
    } finally {
      setBusy(false)
    }
  }

  return (
    <li className="space-y-2 rounded-card border border-line bg-surface p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="min-w-0 text-base font-semibold break-words">{item.name}</h2>
        {/* Status as a word, not only a colour. */}
        <span
          className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${item.is_active ? 'bg-success-bg text-success' : 'bg-canvas text-muted'}`}
        >
          {item.is_active ? 'Active' : 'Inactive'}
        </span>
      </div>
      <dl className="grid grid-cols-[auto_minmax(0,1fr)] gap-x-4 gap-y-1 text-sm break-words">
        <dt className="text-muted">Subject</dt>
        <dd>
          {item.subject} ({item.code}){item.room ? `, ${item.room}` : ''}
        </dd>
        <dt className="text-muted">Tutor</dt>
        <dd>{item.tutor.full_name}</dd>
        <dt className="text-muted">Schedule</dt>
        <dd>{scheduleText(item.schedule)}</dd>
        <dt className="text-muted">Students today</dt>
        <dd>{item.enrolled_count}</dd>
      </dl>
      {error && <Alert>{error}</Alert>}
      {item.is_active &&
        (confirming ? (
          // Screen 16
          <FocusPanel className="space-y-3 rounded-lg border border-danger/40 bg-danger-bg p-3">
            <h3 className="text-sm font-semibold break-words">Deactivate {item.name}?</h3>
            <p className="text-sm">Students stay enrolled and history is kept, but no new sessions will be scheduled.</p>
            <div className="flex flex-wrap gap-2">
              <Button variant="secondary" className="border-danger! text-danger!" loading={busy} onClick={() => void deactivate()}>
                Deactivate Class
              </Button>
              <Button variant="secondary" disabled={busy} onClick={() => setConfirming(false)}>
                Cancel
              </Button>
            </div>
          </FocusPanel>
        ) : (
          <div className="flex flex-wrap items-center gap-4 text-sm">
            <Link to={`/admin/classes/${item.id}/edit`} aria-label={`Edit ${item.name}`} className="tap-link text-brand-600 underline">
              Edit
            </Link>
            <Link to={`/admin/classes/${item.id}/schedule`} aria-label={`Schedule of ${item.name}`} className="tap-link text-brand-600 underline">
              Schedule
            </Link>
            <Button variant="link" aria-label={`Deactivate ${item.name}`} onClick={() => setConfirming(true)}>
              Deactivate
            </Button>
          </div>
        ))}
    </li>
  )
}

/** Screen 12, with the deactivate confirmation of screen 16. */
export function ClassList() {
  usePageTitle('Classes')
  const notice = (useLocation().state as { notice?: string } | null)?.notice
  const [classes, setClasses] = useState<AdminClass[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [done, setDone] = useState<string | undefined>(notice)

  const load = useCallback(() => {
    setError(null)
    classesApi.list().then(
      (r) => setClasses(r.classes),
      (e) => setError(messageOf(e)),
    )
  }, [])
  useEffect(load, [load])

  function changed(c: AdminClass) {
    setClasses((all) => all?.map((x) => (x.id === c.id ? c : x)) ?? null)
    setDone(`${c.name} is deactivated.`)
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-xl font-semibold">Classes</h1>
        <Link to="/admin/classes/new" className="inline-flex rounded-lg bg-brand-600 px-4 py-2.5 text-sm font-medium text-white hover:bg-brand-700">
          + Add Class
        </Link>
      </div>
      <Link to="/admin/classes/tutors" className="tap-link inline-block text-sm text-brand-600 underline">
        Tutors and subjects
      </Link>
      {done && <Alert tone="success">{done}</Alert>}
      {error && (
        <div className="space-y-3">
          <Alert>{error}</Alert>
          <Button variant="secondary" onClick={load}>
            Try again
          </Button>
        </div>
      )}
      {!error && !classes && <Spinner label="Loading classes..." />}
      {classes && classes.length === 0 && (
        <p className="rounded-card border border-dashed border-control bg-surface p-6 text-center text-sm text-muted">
          No classes yet. Add the first one.
        </p>
      )}
      {classes && classes.length > 0 && (
        <ul aria-label="All classes" className="grid gap-3 lg:grid-cols-2">
          {classes.map((c) => (
            <ClassCard key={c.id} item={c} onChanged={changed} />
          ))}
        </ul>
      )}
    </div>
  )
}
