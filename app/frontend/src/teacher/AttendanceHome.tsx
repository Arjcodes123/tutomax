import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Alert, Spinner } from '../components/ui'
import { ApiError } from '../api/client'
import { usePageTitle } from '../lib/a11y'
import { teacherApi, type Schedule } from './api'
import { clock, dayMonth, dayName, toIso } from './dates'
import { readDemoToday } from './demo'

/** Menu entry "Attendance": this week's sessions that have started, newest first, each linking to screen 35. */
export function AttendanceHome() {
  usePageTitle('Attendance')
  const demo = readDemoToday()
  const [data, setData] = useState<Schedule | null>(null)
  const [error, setError] = useState<string | null>(null)
  const today = demo ?? toIso(new Date())

  useEffect(() => {
    let alive = true
    teacherApi
      .schedule(demo)
      .then((d) => alive && setData(d))
      .catch((e) => alive && setError(e instanceof ApiError ? e.message : 'Could not load your sessions.'))
    return () => {
      alive = false
    }
  }, [demo])

  if (error) return <Alert>{error}</Alert>
  if (!data) return <Spinner label="Loading sessions" />
  const sessions = data.sessions.filter((s) => s.date <= today).reverse()
  return (
    <div className="max-w-2xl space-y-4">
      <div>
        <h1 className="text-xl font-semibold">Attendance</h1>
        <p className="text-sm text-muted">Sessions of this week up to today, newest first. Today&apos;s sessions are listed from the start of the day, even if the class is later. Pick one to mark who was present.</p>
      </div>
      {sessions.length === 0 ? (
        <p className="rounded-lg border border-line bg-surface p-4 text-sm text-muted">No sessions to mark yet this week.</p>
      ) : (
        <ul className="space-y-2">
          {sessions.map((s) => (
            <li key={s.id} className="flex items-center justify-between gap-3 rounded-xl border border-line bg-surface p-3">
              <div>
                <p className={`text-sm font-semibold ${s.status === 'cancelled' ? 'line-through' : ''}`}>{s.class_name}</p>
                <p className="text-xs text-muted">
                  {s.date === today ? 'Today' : dayName(s.date)} {dayMonth(s.date)}, {clock(s.start_time)}
                </p>
              </div>
              {s.status === 'cancelled' ? (
                <span className="text-xs text-muted">Cancelled</span>
              ) : (
                <Link
                  to={`/teacher/sessions/${s.id}/attendance`}
                  className="inline-flex items-center rounded-lg border border-line bg-surface px-3 py-2 text-sm font-medium hover:bg-canvas"
                  aria-label={`Take attendance for ${s.class_name}, ${dayName(s.date)} ${dayMonth(s.date)}`}
                >
                  Take Attendance
                </Link>
              )}
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
