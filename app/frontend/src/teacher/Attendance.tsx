import { useCallback, useEffect, useRef, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { Alert, Button, ConfirmationPanel, FocusPanel, SegmentedControl, Spinner } from '../components/ui'
import { ApiError } from '../api/client'
import { usePageTitle } from '../lib/a11y'
import { teacherApi, type AttendanceData, type Mark } from './api'
import { clock, longDate, toIso } from './dates'
import { readDemoToday } from './demo'

type View = 'loading' | 'sheet' | 'saved' | 'denied' | 'missing' | 'failed'

const backLink = (text: string) => (
  <Link className="tap-link text-sm text-brand-600 underline" to="/teacher/dashboard">
    {text}
  </Link>
)

/**
 * Screens 35 (mark present/absent), 36 (saved confirmation) and 37 (access denied) in one page, because they are
 * three states of the same URL in the wireframes. Wired to GET/PUT /api/tutor/sessions/{id}/attendance (contract 6).
 */
export function Attendance() {
  const { id } = useParams()
  const [view, setView] = useState<View>('loading')
  const [data, setData] = useState<AttendanceData | null>(null)
  const [marks, setMarks] = useState<Record<number, Mark>>({})
  const [message, setMessage] = useState<string | null>(null) // load error text or submit error text
  const [submitting, setSubmitting] = useState(false)
  const errorRef = useRef<HTMLDivElement>(null)
  const headingRef = useRef<HTMLHeadingElement>(null)
  const focusHeading = useRef(false)
  usePageTitle(view === 'saved' ? 'Attendance saved' : view === 'denied' ? 'Not assigned to this class' : 'Take attendance')

  /** Shared error handling. 403 is screen 37 in place (skipForbidden); a 401 goes to the global session handler. */
  const handle = useCallback(
    (e: unknown, whenLoading: boolean) => {
      if (e instanceof ApiError && e.status === 401) return
      if (e instanceof ApiError && e.status === 403) return setView('denied')
      if (e instanceof ApiError && e.status === 404 && whenLoading) return setView('missing')
      const text = e instanceof ApiError ? e.message : 'Something went wrong. Please try again.'
      setMessage(text)
      if (whenLoading) setView('failed')
    },
    [],
  )

  const load = useCallback(() => {
    let alive = true
    setView('loading')
    setMessage(null)
    teacherApi
      .attendance(id ?? '')
      .then((d) => {
        if (!alive) return
        setData(d)
        // Default every student to Present (screen 35); a saved mark wins.
        setMarks(Object.fromEntries(d.records.map((r) => [r.student_id, r.status ?? 'present'])))
        setView('sheet')
      })
      .catch((e) => alive && handle(e, true))
    return () => {
      alive = false
    }
  }, [id, handle])

  useEffect(() => load(), [load])

  useEffect(() => {
    if (message && view === 'sheet') errorRef.current?.focus()
  }, [message, view])

  // After "Correct marks" put focus on the sheet heading, so a keyboard user does not restart from the top (Maneeha review).
  useEffect(() => {
    if (view === 'sheet' && focusHeading.current) {
      focusHeading.current = false
      headingRef.current?.focus()
    }
  }, [view])

  async function submit() {
    if (!data) return
    setSubmitting(true)
    setMessage(null)
    try {
      const saved = await teacherApi.submitAttendance(
        data.session_id,
        data.records.map((r) => ({ student_id: r.student_id, status: marks[r.student_id] ?? 'present', was: r.status })),
        readDemoToday(),
      )
      setData(saved)
      setView('saved')
    } catch (e) {
      handle(e, false)
    } finally {
      setSubmitting(false)
    }
  }

  if (view === 'loading') return <Spinner label="Loading attendance" />

  if (view === 'denied') {
    // Screen 37
    return (
      <FocusPanel className="max-w-xl space-y-3">
        <h1 className="text-xl font-semibold">Attendance</h1>
        <Alert>You&apos;re not assigned to this class.</Alert>
        <p className="text-sm text-muted">
          Tutors can only mark attendance or enter grades for classes they are assigned to (FR-3.3).
        </p>
        {backLink('Back to My Schedule')}
      </FocusPanel>
    )
  }

  if (view === 'missing' || view === 'failed' || !data) {
    return (
      <div className="max-w-xl space-y-3">
        {backLink('Back to My Schedule')}
        <Alert>
          {view === 'missing' ? 'This session does not exist or is not available to you.' : (message ?? 'Could not load attendance.')}
        </Alert>
        {view === 'failed' && (
          <Button variant="secondary" className="w-auto" onClick={() => load()}>
            Try again
          </Button>
        )}
      </div>
    )
  }

  if (view === 'saved') {
    // Screen 36
    return (
      <div className="max-w-xl space-y-3">
        <ConfirmationPanel
          title="Attendance Saved"
          message="Saved to term history"
          stats={[
            { label: 'Present', value: data.present },
            { label: 'Absent', value: data.absent },
          ]}
        >
          <p className="text-sm text-muted">
            {data.class_name}, {longDate(data.date)}, {clock(data.start_time)}
          </p>
          <div className="flex flex-wrap items-center gap-3">
            <Link
              to="/teacher/dashboard"
              className="inline-flex items-center justify-center rounded-lg bg-brand-600 px-4 py-2.5 text-sm font-medium text-white hover:bg-brand-700"
            >
              Back to Schedule
            </Link>
            <Button variant="secondary" className="w-auto" onClick={() => {
                focusHeading.current = true
                setView('sheet')
              }}>
              Correct marks
            </Button>
          </div>
        </ConfirmationPanel>
      </div>
    )
  }

  // Screen 35
  // Maneeha finding 3: say it up front. Same rule as the server (dates only, demo date if set); the server stays the judge.
  const future = data.date > (readDemoToday() ?? toIso(new Date()))
  const blocked = data.status === 'cancelled' || !data.class_active || future
  const present = data.records.filter((r) => (marks[r.student_id] ?? 'present') === 'present').length
  const absent = data.records.length - present
  return (
    <div className="max-w-2xl space-y-4">
      <div className="flex flex-wrap gap-x-4">
        {backLink('Back to My Schedule')}
        <Link className="tap-link text-sm text-brand-600 underline" to={`/teacher/sessions/${data.session_id}`}>
          Session roster
        </Link>
      </div>
      <div>
        <h1 ref={headingRef} tabIndex={-1} className="text-xl font-semibold outline-none">
          {data.class_name}
        </h1>
        <p className="text-sm text-muted">
          Session: {longDate(data.date)}, {clock(data.start_time)}
        </p>
      </div>
      {data.status === 'cancelled' && <Alert tone="info">This session was cancelled, so attendance cannot be taken.</Alert>}
      {future && data.status !== 'cancelled' && (
        <Alert tone="info">
          This session has not happened yet ({longDate(data.date)}), so attendance cannot be taken until that day.
        </Alert>
      )}
      {!data.class_active && <Alert tone="info">This class is no longer active.</Alert>}
      {data.submitted && !blocked && (
        <Alert tone="info">Attendance was already submitted for this session. You can correct the marks and submit again.</Alert>
      )}
      {message && (
        <div ref={errorRef} tabIndex={-1} className="outline-none">
          <Alert>{message}</Alert>
        </div>
      )}

      {data.records.length === 0 ? (
        <p className="rounded-lg border border-line bg-surface p-4 text-sm text-muted">
          No students are enrolled on the date of this session, so there is nothing to mark.
        </p>
      ) : (
        <form
          className="space-y-4"
          onSubmit={(e) => {
            e.preventDefault()
            void submit()
          }}
        >
          <div className="flex flex-wrap items-center justify-between gap-2">
            <p className="text-sm text-muted" role="status">
              {present} present, {absent} absent
            </p>
            <Button
              type="button"
              variant="secondary"
              className="w-auto"
              disabled={blocked || submitting}
              onClick={() => setMarks(Object.fromEntries(data.records.map((r) => [r.student_id, 'present' as Mark])))}
            >
              Mark all present
            </Button>
          </div>
          <div className="overflow-hidden rounded-xl border border-line bg-surface">
            <table className="w-full text-left text-sm">
              <caption className="sr-only">Attendance for {data.class_name}</caption>
              <thead className="bg-canvas text-xs text-muted">
                <tr>
                  <th scope="col" className="px-3 py-2 font-medium">
                    Student
                  </th>
                  <th scope="col" className="px-3 py-2 font-medium">
                    Present / Absent
                  </th>
                </tr>
              </thead>
              <tbody>
                {data.records.map((r) => (
                  <tr key={r.student_id} className="border-t border-line">
                    <th scope="row" className="px-3 py-2 font-normal">
                      {r.name}
                    </th>
                    <td className="px-3 py-1.5">
                      <SegmentedControl
                        label={`Attendance for ${r.name}`}
                        name={`mark-${r.student_id}`}
                        value={marks[r.student_id] ?? 'present'}
                        disabled={blocked || submitting}
                        onChange={(v) => setMarks((cur) => ({ ...cur, [r.student_id]: v }))}
                        options={[
                          { value: 'present', label: 'Present', tone: 'success' },
                          { value: 'absent', label: 'Absent', tone: 'danger' },
                        ]}
                      />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="max-w-xs">
            <Button type="submit" disabled={blocked} loading={submitting}>
              Submit Attendance
            </Button>
          </div>
        </form>
      )}
    </div>
  )
}
