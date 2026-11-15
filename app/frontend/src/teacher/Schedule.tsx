import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { usePageTitle } from '../lib/a11y'
import { Alert, Button, Spinner } from '../components/ui'
import { ApiError } from '../api/client'
import { teacherApi, type Schedule as ScheduleData, type ScheduleSession, type Summary } from './api'
import { addDays, clock, dayMonth, dayName, toIso } from './dates'
import { readDemoToday } from './demo'

/** Screen 33 (weekly grid on desktop) and 41 (stacked day list on a phone), plus the dashboard summary tiles. */
export function Schedule() {
  usePageTitle('My Schedule')
  // Demo hook: /teacher/dashboard?today=2026-11-11 shows the dashboard as if it were that day (TeacherPortal stores it)
  const demoToday = readDemoToday()
  const [week, setWeek] = useState<string | undefined>(demoToday) // undefined = this week
  const [data, setData] = useState<ScheduleData | null>(null)
  const [summary, setSummary] = useState<Summary | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)

  const load = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const [s, sum] = await Promise.all([teacherApi.schedule(week), teacherApi.summary(demoToday)])
      setData(s)
      setSummary(sum)
    } catch (e) {
      setError(e instanceof ApiError ? e.message : 'Could not load your schedule.')
    } finally {
      setLoading(false)
    }
  }, [week, demoToday])

  useEffect(() => {
    void load()
  }, [load])

  const days = data ? Array.from({ length: 7 }, (_, i) => addDays(data.week_start, i)) : []
  const byDay = (d: string) => (data?.sessions ?? []).filter((s) => s.date === d)
  // Mon-Fri always, Sat/Sun only when they hold a session
  const gridDays = days.filter((d, i) => i < 5 || byDay(d).length > 0)
  const today = summary?.date ?? toIso(new Date())

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-semibold">My Schedule</h1>
        {summary && <p className="text-sm text-muted">Hello, {summary.tutor_name}.</p>}
      </div>

      {summary && (
        <>
          <dl className="grid grid-cols-2 gap-3 sm:grid-cols-4" aria-label="Summary">
            <Tile label="Sessions today" value={summary.sessions_today} />
            <Tile label="Sessions this week" value={summary.sessions_this_week} />
            <Tile label="Active classes" value={summary.active_classes} />
            <Tile label="Active students" value={summary.active_students} />
          </dl>
          <p className="text-sm text-muted">
            {summary.next_session ? (
              <>
                Next session:{' '}
                <Link className="tap-link text-brand-600 underline" to={`/teacher/sessions/${summary.next_session.id}`}>
                  {summary.next_session.class_name}
                </Link>
                , {dayName(summary.next_session.date)} {dayMonth(summary.next_session.date)} at{' '}
                {clock(summary.next_session.start_time)}
                {summary.next_session.room ? `, ${summary.next_session.room}` : ''}
              </>
            ) : (
              'No upcoming sessions.'
            )}
          </p>
        </>
      )}

      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-base font-semibold">
          {week === undefined ? 'This Week' : 'Week'}
          {data && (
            <span className="font-normal text-muted">
              {' '}
              {dayMonth(data.week_start)} to {dayMonth(data.week_end)}
            </span>
          )}
        </h2>
        <div className="flex gap-2">
          <Button variant="secondary" disabled={!data || loading} onClick={() => data && setWeek(addDays(data.week_start, -7))}>
            Previous week
          </Button>
          <Button variant="secondary" disabled={!data || loading || week === undefined} onClick={() => setWeek(undefined)}>
            This week
          </Button>
          <Button variant="secondary" disabled={!data || loading} onClick={() => data && setWeek(addDays(data.week_start, 7))}>
            Next week
          </Button>
        </div>
      </div>

      {error && (
        <div className="space-y-2">
          <Alert>{error}</Alert>
          <Button variant="secondary" onClick={() => void load()}>
            Try again
          </Button>
        </div>
      )}
      {loading && !data && <Spinner label="Loading your schedule" />}

      {data && (
        <div className={loading ? 'opacity-60' : ''}>
          {data.sessions.length === 0 && (
            <p className="rounded-lg border border-line bg-surface p-4 text-sm text-muted">No sessions this week.</p>
          )}

          {/* Screen 33: week grid from the md breakpoint up */}
          <div className="hidden gap-3 md:grid" style={{ gridTemplateColumns: `repeat(${gridDays.length}, minmax(0, 1fr))` }}>
            {gridDays.map((d) => (
              <section key={d} aria-label={`${dayName(d, 'long')} ${dayMonth(d)}`} className="space-y-2">
                <h3 className={`text-sm font-semibold ${d === today ? 'text-brand-600' : ''}`}>
                  {dayName(d)} <span className="font-normal text-muted">{dayMonth(d)}</span>
                </h3>
                {byDay(d).length === 0 && <p className="text-xs text-muted">No sessions</p>}
                {byDay(d).map((s) => (
                  <SessionCard key={s.id} s={s} />
                ))}
              </section>
            ))}
          </div>

          {/* Screen 41: stacked list for phones, one block per day that has sessions */}
          <div className="space-y-4 md:hidden">
            {days
              .filter((d) => byDay(d).length > 0)
              .map((d) => (
                <section key={d} aria-label={`${dayName(d, 'long')} ${dayMonth(d)}`} className="space-y-2">
                  <h3 className={`text-sm font-semibold ${d === today ? 'text-brand-600' : ''}`}>
                    {dayName(d, 'long')} <span className="font-normal text-muted">{dayMonth(d)}</span>
                  </h3>
                  {byDay(d).map((s) => (
                    <SessionCard key={s.id} s={s} wide />
                  ))}
                </section>
              ))}
          </div>
        </div>
      )}
    </div>
  )
}

function Tile({ label, value }: { label: string; value: number }) {
  return (
    <div className="rounded-xl border border-line bg-surface p-3">
      <dt className="text-xs text-muted">{label}</dt>
      <dd className="text-2xl font-semibold">{value}</dd>
    </div>
  )
}

function SessionCard({ s, wide }: { s: ScheduleSession; wide?: boolean }) {
  const cancelled = s.status === 'cancelled'
  return (
    <Link
      to={`/teacher/sessions/${s.id}`}
      className={`block rounded-xl border border-line bg-surface p-3 hover:border-brand-500 ${cancelled ? 'opacity-75' : ''}`}
    >
      <div className="flex items-start justify-between gap-2">
        <span className={`text-sm font-semibold ${cancelled ? 'line-through' : ''}`}>{s.class_name}</span>
        <span className="rounded-full bg-brand-50 px-2 py-0.5 text-xs text-brand-700" title="Students enrolled">
          {s.student_count} <span className="sr-only">students</span>
        </span>
      </div>
      <p className="text-xs text-muted">
        {clock(s.start_time)} to {clock(s.end_time)}
        {s.room ? `, ${s.room}` : ''}
      </p>
      {wide && <p className="text-xs text-muted">{s.subject}</p>}
      {cancelled && <p className="mt-1 text-xs font-medium text-danger">Cancelled</p>}
    </Link>
  )
}
