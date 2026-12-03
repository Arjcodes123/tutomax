import { useCallback, useEffect, useState, type ReactNode } from 'react'
import { NavLink } from 'react-router-dom'
import { ApiError } from '../api/client'
import { useAuth } from '../auth/AuthContext'
import { Alert, Button, Spinner } from '../components/ui'
import { ComingSoon } from '../pages/ComingSoon'
import { usePageTitle } from '../lib/a11y'
import { studentApi, type StudentDashboard } from './api'

const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
const DAYS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat']

/** 2026-12-02 -> "2 Dec 2026". Plain text from the string, so no time zone can move the day. */
const niceDate = (iso: string) => {
  const [y, m, d] = iso.split('-')
  return `${Number(d)} ${MONTHS[Number(m) - 1] ?? m} ${y}`
}
/** 2026-12-02 -> "Wed 2 Dec". The weekday comes from UTC arithmetic on the date only. */
const shortDay = (iso: string) => {
  const [y, m, d] = iso.split('-').map(Number)
  const wd = DAYS[new Date(Date.UTC(y, m - 1, d)).getUTCDay()]
  return `${wd} ${d} ${MONTHS[m - 1]}`
}
const money = (a: { amount: string; currency: string }) => `${a.currency} ${a.amount}`

function Tile({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="rounded-card border border-line bg-surface p-4">
      <p className="text-xs font-medium text-muted">{label}</p>
      <p className="mt-1 text-lg font-semibold break-words">{children}</p>
    </div>
  )
}

function Menu() {
  const link = ({ isActive }: { isActive: boolean }) =>
    `rounded-lg px-3 py-1.5 text-sm font-medium ${isActive ? 'bg-brand-50 text-brand-700' : 'text-muted hover:text-ink'}`
  return (
    <nav aria-label="Student menu" className="flex flex-wrap items-center gap-1 border-b border-line pb-3">
      <NavLink to="/home" end className={link}>
        Home
      </NavLink>
      {['Fees', 'Alerts'].map((l) => (
        <span key={l} aria-disabled="true" className="cursor-not-allowed px-3 py-1.5 text-sm text-muted">
          {l} <span className="text-xs">(soon)</span>
        </span>
      ))}
    </nav>
  )
}

function Dashboard({ d }: { d: StudentDashboard }) {
  const first = d.student.full_name.split(' ')[0]
  const next = d.upcoming[0]
  const ended = d.enrollments.filter((e) => e.status === 'Ended')
  const { attendance: a } = d
  return (
    <div className="space-y-6">
      <h1 className="text-xl font-semibold break-words">Hi, {first}</h1>
      <div className="grid grid-cols-2 gap-3">
        <Tile label="Attendance">{a.percent === null ? 'No sessions marked yet' : `${a.percent}%`}</Tile>
        <Tile label="Next class">{next ? `${next.class_name}, ${shortDay(next.date)} ${next.start}` : 'No class coming up'}</Tile>
        <Tile label="Amount due">{d.amount_due.unpaid_invoices > 0 ? money(d.amount_due) : 'Nothing to pay'}</Tile>
        {d.latest_grade && <Tile label="Latest grade">{`${d.latest_grade.score} (${d.latest_grade.class_name}, ${d.latest_grade.term_name})`}</Tile>}
      </div>
      {d.amount_due.unpaid_invoices > 0 && (
        <p className="text-sm text-muted">
          {d.amount_due.unpaid_invoices} unpaid {d.amount_due.unpaid_invoices === 1 ? 'invoice' : 'invoices'}.
        </p>
      )}

      <section aria-labelledby="upcoming-title" className="space-y-2">
        <h2 id="upcoming-title" className="text-base font-semibold">
          Upcoming classes
        </h2>
        {d.upcoming.length === 0 ? (
          <p className="rounded-card border border-dashed border-control bg-surface p-4 text-sm text-muted">No class is scheduled for you in the next days.</p>
        ) : (
          <ul className="space-y-2">
            {d.upcoming.map((u, i) => (
              <li key={`${u.date}-${u.start}-${i}`} className="rounded-card border border-line bg-surface p-3 text-sm break-words">
                <span className="font-semibold">{u.class_name}</span>
                <br />
                {shortDay(u.date)}, {u.start} to {u.end}
                {u.room ? `, ${u.room}` : ''}
              </li>
            ))}
          </ul>
        )}
      </section>

      <section aria-labelledby="history-title" className="space-y-2">
        <h2 id="history-title" className="text-base font-semibold">
          Attendance history
        </h2>
        <p className="text-sm text-muted">
          {a.present} present, {a.absent} absent.
        </p>
        {d.history.length === 0 ? (
          <p className="rounded-card border border-dashed border-control bg-surface p-4 text-sm text-muted">No attendance has been marked yet.</p>
        ) : (
          <ul className="space-y-2">
            {d.history.map((h, i) => (
              <li key={`${h.date}-${h.class_name}-${i}`} className="flex flex-wrap items-center justify-between gap-2 rounded-card border border-line bg-surface p-3 text-sm">
                <span className="min-w-0 break-words">
                  {niceDate(h.date)}, {h.class_name}
                </span>
                {/* The status is a word, not only a colour. */}
                <span className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${h.status === 'present' ? 'bg-success-bg text-success' : 'bg-canvas text-muted'}`}>
                  {h.status === 'present' ? 'Present' : 'Absent'}
                </span>
              </li>
            ))}
          </ul>
        )}
      </section>

      {ended.length > 0 && (
        <section aria-labelledby="ended-title" className="space-y-2">
          <h2 id="ended-title" className="text-base font-semibold">
            Ended enrollments
          </h2>
          <p className="text-sm text-muted">Read-only. Attendance and past invoices stay visible. New sessions and new charges after the end date are not shown.</p>
          <ul className="space-y-2">
            {ended.map((e) => (
              <li key={e.id} className="rounded-card border border-line bg-surface p-3 text-sm break-words">
                <span className="font-semibold">
                  {e.class_name} ({e.subject})
                </span>
                <br />
                Enrollment ended {e.end_date ? niceDate(e.end_date) : ''}. Read-only access.
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  )
}

/** /home for a student (S2-11). A parent still sees the Sprint 1 placeholder: the parent dashboard is cut from Sprint 2. */
export function StudentHome() {
  usePageTitle('Home')
  const [data, setData] = useState<StudentDashboard | null>(null)
  const [error, setError] = useState<string | null>(null)
  const load = useCallback(() => {
    setError(null)
    studentApi.dashboard().then(setData, (e: unknown) =>
      setError(
        e instanceof ApiError && e.status === 404
          ? 'Your dashboard is not available yet. Please try again later.'
          : e instanceof ApiError
            ? e.message
            : 'Something went wrong. Please try again.',
      ),
    )
  }, [])
  useEffect(load, [load])

  return (
    <div className="max-w-lg space-y-5">
      <Menu />
      {error && (
        <div className="space-y-3">
          <Alert>{error}</Alert>
          <Button variant="secondary" onClick={load}>
            Try again
          </Button>
        </div>
      )}
      {!error && !data && <Spinner label="Loading your dashboard..." />}
      {data && <Dashboard d={data} />}
    </div>
  )
}

/** What /home shows: the dashboard for a student, the Sprint 1 placeholder for a parent. */
export function HomeRoute() {
  const { user } = useAuth()
  return user?.role === 'student' ? <StudentHome /> : <ComingSoon />
}
