import { useCallback, useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { ApiError } from '../api/client'
import { Alert, Button, Field, Spinner } from '../components/ui'
import { usePageTitle } from '../lib/a11y'
import { classesApi, type AdminClass, type SessionsChanged, type Slot } from './classesApi'

const messageOf = (e: unknown) => (e instanceof ApiError ? e.message : 'Something went wrong. Please try again.')
const DAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
const MAX_SLOTS = 21

interface Row {
  weekday: string
  start: string
  end: string
}

const toRows = (slots: Slot[]): Row[] => slots.map((s) => ({ weekday: String(s.weekday), start: s.start, end: s.end }))

/** Same rules as the API (contract 12.3), so the common mistakes are caught before sending. */
export function checkRows(rows: Row[]): Record<string, string> {
  const e: Record<string, string> = {}
  if (rows.length > MAX_SLOTS) e.slots = `A class can have at most ${MAX_SLOTS} weekly sessions.`
  rows.forEach((r, i) => {
    if (!r.start) e[`slots.${i}.start`] = 'Enter the start time.'
    if (!r.end) e[`slots.${i}.end`] = 'Enter the end time.'
    else if (r.start && r.end <= r.start) e[`slots.${i}.end`] = 'The end time must be after the start time.'
  })
  rows.forEach((a, i) =>
    rows.forEach((b, j) => {
      if (j > i && a.weekday === b.weekday && a.start && b.start && a.end > a.start && b.end > b.start && a.start < b.end && b.start < a.end)
        e[`slots.${j}.start`] ||= `This overlaps session ${i + 1} on the same day.`
    }),
  )
  return e
}

function Editor({ cls }: { cls: AdminClass }) {
  const [rows, setRows] = useState<Row[]>(toRows(cls.schedule))
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [error, setError] = useState<string | null>(null)
  const [saved, setSaved] = useState<SessionsChanged | null>(null)
  const [busy, setBusy] = useState(false)

  const change = (i: number, key: keyof Row, value: string) => {
    setSaved(null)
    setRows((all) => all.map((r, k) => (k === i ? { ...r, [key]: value } : r)))
  }

  async function save() {
    setError(null)
    setSaved(null)
    const found = checkRows(rows)
    setErrors(found)
    if (Object.keys(found).length) {
      setError('Please check the highlighted sessions.')
      return
    }
    setBusy(true)
    try {
      const r = await classesApi.setSchedule(
        cls.id,
        rows.map((x) => ({ weekday: Number(x.weekday), start: x.start, end: x.end })),
      )
      setRows(toRows(r.schedule))
      setSaved(r.sessions_changed)
    } catch (e) {
      if (e instanceof ApiError && e.fields) setErrors(e.fields)
      setError(messageOf(e))
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="space-y-4">
      {error && <Alert>{error}</Alert>}
      {errors.slots && <Alert>{errors.slots}</Alert>}
      {saved && (
        <Alert tone="success">
          Schedule saved. Future sessions: {saved.created} added, {saved.updated} changed, {saved.removed} removed, {saved.kept} kept
          (past, marked and cancelled sessions are never changed).
        </Alert>
      )}
      {rows.length === 0 && (
        <p className="rounded-card border border-dashed border-control bg-surface p-4 text-sm text-muted">
          No weekly sessions yet. Add one, or save an empty schedule to remove the future sessions.
        </p>
      )}
      <ul aria-label="Weekly sessions" className="space-y-3">
        {rows.map((r, i) => (
          <li key={i} className="space-y-3 rounded-card border border-line bg-surface p-4">
            <div className="space-y-1">
              <label htmlFor={`day-${i}`} className="block text-sm font-medium text-ink">
                {`Day (session ${i + 1})`}
              </label>
              <select
                id={`day-${i}`}
                value={r.weekday}
                onChange={(e) => change(i, 'weekday', e.target.value)}
                className="block w-full rounded-lg border border-control bg-surface px-3 py-2.5 text-sm"
              >
                {DAYS.map((d, k) => (
                  <option key={d} value={k}>
                    {d}
                  </option>
                ))}
              </select>
            </div>
            <div className="grid grid-cols-2 gap-3">
              <Field label={`Start (session ${i + 1})`} type="time" value={r.start} error={errors[`slots.${i}.start`]} onChange={(e) => change(i, 'start', e.target.value)} />
              <Field label={`End (session ${i + 1})`} type="time" value={r.end} error={errors[`slots.${i}.end`]} onChange={(e) => change(i, 'end', e.target.value)} />
            </div>
            <Button
              variant="link"
              aria-label={`Remove session ${i + 1}`}
              onClick={() => {
                setSaved(null)
                setErrors({})
                setRows((all) => all.filter((_, k) => k !== i))
              }}
            >
              Remove
            </Button>
          </li>
        ))}
      </ul>
      <Button
        variant="secondary"
        disabled={rows.length >= MAX_SLOTS}
        onClick={() => {
          setSaved(null)
          setRows((all) => [...all, { weekday: '0', start: '', end: '' }])
        }}
      >
        + Add Session
      </Button>
      <Button loading={busy} onClick={() => void save()}>
        Save Schedule
      </Button>
    </div>
  )
}

/** Screen 15: /admin/classes/:classId/schedule. */
export function Schedule() {
  const { classId } = useParams()
  usePageTitle('Weekly schedule')
  const [cls, setCls] = useState<AdminClass | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [missing, setMissing] = useState(false)
  const back = (
    <Link to="/admin/classes" className="tap-link text-sm text-brand-600 underline">
      Back to classes
    </Link>
  )

  const load = useCallback(() => {
    setError(null)
    if (!classId || !/^[1-9]\d{0,8}$/.test(classId)) {
      setMissing(true)
      return
    }
    classesApi.get(classId).then(setCls, (e) => {
      if (e instanceof ApiError && e.status === 404) setMissing(true)
      else setError(messageOf(e))
    })
  }, [classId])
  useEffect(load, [load])

  if (missing)
    return (
      <div className="space-y-3">
        <h1 className="text-xl font-semibold">Class not found</h1>
        {back}
      </div>
    )
  return (
    <div className="max-w-lg space-y-4">
      <h1 className="text-xl font-semibold break-words">{cls ? `Weekly Schedule - ${cls.name}` : 'Weekly Schedule'}</h1>
      {error && (
        <div className="space-y-3">
          <Alert>{error}</Alert>
          <Button variant="secondary" onClick={load}>
            Try again
          </Button>
        </div>
      )}
      {!error && !cls && <Spinner label="Loading..." />}
      {cls && !cls.is_active && <p className="text-sm">{cls.name} is deactivated and its schedule can no longer be changed.</p>}
      {cls && cls.is_active && (
        <>
          <p className="text-sm text-muted">
            Sessions are created from today until the class ends (at most a year ahead). Saving again extends them.
          </p>
          <Editor cls={cls} />
        </>
      )}
      {back}
    </div>
  )
}
