import { useCallback, useEffect, useState, type ReactNode } from 'react'
import { Link } from 'react-router-dom'
import { ApiError } from '../api/client'
import { Alert, Button, Spinner } from '../components/ui'
import { usePageTitle } from '../lib/a11y'
import { studentApi, type StudentDashboard } from './api'
import { money, MONTHS, niceDate } from './format'
import { PayerMenu } from './Menu'

const DAYS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat']

/** 2026-12-02 -> "Wed 2 Dec". The weekday comes from UTC arithmetic on the date only. */
const shortDay = (iso: string) => {
  const [y, m, d] = iso.split('-').map(Number)
  const wd = DAYS[new Date(Date.UTC(y, m - 1, d)).getUTCDay()]
  return `${wd} ${d} ${MONTHS[m - 1]}`
}
const two = (n: number) => String(n).padStart(2, '0')

/** The list keeps all of today's sessions (the API does not compare times); the tile skips the ones already over. */
export function nextClass(upcoming: StudentDashboard['upcoming'], now: Date) {
  const day = `${now.getFullYear()}-${two(now.getMonth() + 1)}-${two(now.getDate())}`
  const time = `${two(now.getHours())}:${two(now.getMinutes())}`
  return upcoming.find((u) => u.date !== day || u.end > time)
}

/** "Attendance history by term": consecutive rows of the newest-first list with the same term. No headings without terms. */
function byTerm(history: StudentDashboard['history']) {
  const groups: { term: string | null; rows: StudentDashboard['history'] }[] = []
  for (const h of history) {
    const term = h.term_name ?? null
    const last = groups[groups.length - 1]
    if (last && last.term === term) last.rows.push(h)
    else groups.push({ term, rows: [h] })
  }
  return groups
}

/** Screen 44: Date, Class, Status. A real table (three short columns fit 360 px); the status is a word, not only a colour. */
function HistoryList({ rows, label }: { rows: StudentDashboard['history']; label?: string }) {
  return (
    <div role="region" aria-label={label ? `${label} table` : 'Attendance history table'} tabIndex={0} className="overflow-x-auto rounded-card border border-line bg-surface">
      <table aria-label={label} className="w-full text-left text-sm">
        <thead className="border-b border-line text-xs text-muted">
          <tr>
            <th scope="col" className="px-3 py-2 font-medium">Date</th>
            <th scope="col" className="px-3 py-2 font-medium">Class</th>
            <th scope="col" className="px-3 py-2 font-medium">Status</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((h, i) => (
            <tr key={`${h.date}-${h.class_name}-${i}`} className="border-b border-line last:border-0">
              <td className="px-3 py-2 align-top">{niceDate(h.date)}</td>
              <td className="min-w-0 px-3 py-2 align-top break-words">{h.class_name}</td>
              <td className="px-3 py-2 align-top">
                <span className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${h.status === 'present' ? 'bg-success-bg text-success' : 'bg-canvas text-muted'}`}>
                  {h.status === 'present' ? 'Present' : 'Absent'}
                </span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function Tile({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="rounded-card border border-line bg-surface p-4">
      <p className="text-xs font-medium text-muted">{label}</p>
      <p className="mt-1 text-lg font-semibold break-words">{children}</p>
    </div>
  )
}

/** `heading` replaces the "Hi, name" title (the parent page puts the child's name there); `extra` is shown after the history (parent: grades). */
export function Dashboard({ d, heading, extra }: { d: StudentDashboard; heading?: ReactNode; extra?: ReactNode }) {
  const first = d.student.full_name.split(' ')[0]
  const next = nextClass(d.upcoming, new Date())
  const terms = byTerm(d.history)
  const hasTerms = terms.some((g) => g.term !== null)
  const ended = d.enrollments.filter((e) => e.status === 'Ended')
  const { attendance: a } = d
  return (
    <div className="space-y-6">
      {heading ?? <h1 className="text-xl font-semibold break-words">Hi, {first}</h1>}
      <div className="grid grid-cols-2 gap-3">
        <Tile label="Attendance">{a.percent === null ? 'No sessions marked yet' : `${a.percent}%`}</Tile>
        <Tile label="Next class">{next ? `${next.class_name}, ${shortDay(next.date)} ${next.start}` : 'No class coming up'}</Tile>
        <Tile label="Amount due">{d.amount_due.unpaid_invoices > 0 ? money(d.amount_due.currency, d.amount_due.amount) : 'Nothing to pay'}</Tile>
        <Tile label="Latest grade">{d.latest_grade ? `${d.latest_grade.score} (${d.latest_grade.class_name}, ${d.latest_grade.term_name})` : 'No grade yet'}</Tile>
      </div>
      {d.amount_due.unpaid_invoices > 0 && (
        <p className="text-sm text-muted">
          {d.amount_due.unpaid_invoices} unpaid {d.amount_due.unpaid_invoices === 1 ? 'invoice' : 'invoices'}.{' '}
          <Link to="/home/fees" className="tap-link text-brand-600 underline">
            Go to Fees
          </Link>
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
        ) : !hasTerms ? (
          <HistoryList rows={d.history} />
        ) : (
          terms.map((g, i) => {
            const name = g.term ?? 'Outside a term'
            return (
              <div key={`${name}-${i}`} className="space-y-2">
                <h3 className="text-sm font-semibold break-words">{name}</h3>
                <HistoryList rows={g.rows} label={`Attendance, ${name}`} />
              </div>
            )
          })
        )}
      </section>

      {extra}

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

/** /home for a student (S2-11). */
export function StudentHome() {
  usePageTitle('Home')
  const [data, setData] = useState<StudentDashboard | null>(null)
  const [error, setError] = useState<string | null>(null)
  const load = useCallback(() => {
    setError(null)
    studentApi.dashboard().then(setData, (e: unknown) => setError(e instanceof ApiError ? e.message : 'Something went wrong. Please try again.'))
  }, [])
  useEffect(load, [load])

  return (
    <div className="mx-auto max-w-xl space-y-5">
      <PayerMenu />
      {error && (
        <div className="space-y-3">
          <Alert>{error}</Alert>
          <p className="text-sm text-muted">Your invoices and payments are under Fees.</p>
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
