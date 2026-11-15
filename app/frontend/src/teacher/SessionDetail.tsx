import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { Alert, Button, Spinner } from '../components/ui'
import { ApiError } from '../api/client'
import { teacherApi, type SessionDetailData } from './api'
import { clock, longDate } from './dates'
import { usePageTitle } from '../lib/a11y'

const STATUS_STYLE: Record<string, string> = {
  Active: 'bg-success-bg text-success',
  Ended: 'bg-canvas text-muted',
  Upcoming: 'bg-brand-50 text-brand-700',
}

/** Screen 34: session detail and roster. A 403 is redirected to Access Denied (screen 08) by the API client. */
export function SessionDetail() {
  const { id } = useParams()
  usePageTitle('Session roster')
  const [data, setData] = useState<SessionDetailData | null>(null)
  const [error, setError] = useState<{ status: number; message: string } | null>(null)
  const [attempt, setAttempt] = useState(0) // bumped by "Try again"

  useEffect(() => {
    let alive = true
    setData(null)
    setError(null)
    teacherApi
      .session(id ?? '')
      .then((d) => {
        if (alive) setData(d)
      })
      .catch((e) => {
        if (alive)
          setError({
            status: e instanceof ApiError ? e.status : 0,
            message: e instanceof ApiError ? e.message : 'Could not load this session.',
          })
      })
    return () => {
      alive = false
    }
  }, [id, attempt])

  const back = (
    <Link className="tap-link text-sm text-brand-600 underline" to="/teacher/dashboard">
      Back to My Schedule
    </Link>
  )

  if (error) {
    return (
      <div className="space-y-3">
        {back}
        {/* 404 and 422 (a hand-typed id such as /abc or /0) both mean "no such session" for this user */}
        <Alert>
          {error.status === 404 || error.status === 422 ? 'This session does not exist or is not available to you.' : error.message}
        </Alert>
        {error.status !== 404 && error.status !== 422 && (
          <Button variant="secondary" className="w-auto" onClick={() => setAttempt((n) => n + 1)}>
            Try again
          </Button>
        )}
      </div>
    )
  }
  if (!data) return <Spinner label="Loading session" />

  return (
    <div className="space-y-4">
      {back}
      <div>
        <h1 className="text-xl font-semibold">
          {data.class_name} - {longDate(data.date)}, {clock(data.start_time)}
        </h1>
        <p className="text-sm text-muted">
          {data.subject}, {clock(data.start_time)} to {clock(data.end_time)}
          {data.room ? `, ${data.room}` : ''}
        </p>
      </div>
      {data.status === 'cancelled' && <Alert tone="info">This session was cancelled.</Alert>}
      {!data.class_active && <Alert tone="info">This class is no longer active.</Alert>}

      {data.roster.length === 0 ? (
        <p className="rounded-lg border border-line bg-surface p-4 text-sm text-muted">No students are enrolled in this class.</p>
      ) : (
        <div className="overflow-hidden rounded-xl border border-line bg-surface">
          <table className="w-full text-left text-sm">
            <caption className="sr-only">Roster for {data.class_name}</caption>
            <thead className="bg-canvas text-xs text-muted">
              <tr>
                <th scope="col" className="px-3 py-2 font-medium">
                  Student
                </th>
                <th scope="col" className="px-3 py-2 font-medium">
                  Enrollment Status
                </th>
              </tr>
            </thead>
            <tbody>
              {data.roster.map((r) => (
                <tr key={r.enrollment_id} className="border-t border-line">
                  <td className="px-3 py-2">{r.name}</td>
                  <td className="px-3 py-2">
                    <span className={`rounded-full px-2 py-0.5 text-xs ${STATUS_STYLE[r.enrollment_status] ?? ''}`}>
                      {r.enrollment_status}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Screen 34 "Take Attendance" (S1-17). Not offered for a cancelled session or an inactive class. */}
      <div className="max-w-xs space-y-1">
        {data.status === 'cancelled' || !data.class_active ? (
          <p className="text-sm text-muted">Attendance cannot be taken for this session.</p>
        ) : (
          <Link
            to={`/teacher/sessions/${data.id}/attendance`}
            className="inline-flex w-full items-center justify-center rounded-lg bg-brand-600 px-4 py-2.5 text-sm font-medium text-white transition hover:bg-brand-700"
          >
            Take Attendance
          </Link>
        )}
      </div>
    </div>
  )
}
