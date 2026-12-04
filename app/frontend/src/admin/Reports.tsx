import { useCallback, useEffect, useRef, useState, type FormEvent, type ReactNode } from 'react'
import { Link, Navigate, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { ApiError } from '../api/client'
import { Alert, Button, Field, Spinner } from '../components/ui'
import { useFocusOnErrors, usePageTitle } from '../lib/a11y'
import { classesApi, type AdminClass } from './classesApi'
import { enrollmentApi, type StudentRow } from './enrollmentApi'
import {
  periodName,
  reportQuery,
  reportsApi,
  type AnyReport,
  type AttendanceReport,
  type Period,
  type ReportKind,
  type RevenueReport,
  type Scope,
} from './reportsApi'

const messageOf = (e: unknown) => (e instanceof ApiError ? e.message : 'Something went wrong. Please try again.')

function Select({ id, label, value, onChange, error, children }: {
  id: string
  label: string
  value: string
  onChange: (v: string) => void
  error?: string
  children: ReactNode
}) {
  return (
    <div className="space-y-1">
      <label htmlFor={id} className="block text-sm font-medium text-ink">
        {label}
      </label>
      <select
        id={id}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        aria-invalid={!!error}
        aria-describedby={error ? `${id}-error` : undefined}
        className={`block w-full rounded-lg border bg-surface px-3 py-2.5 text-sm ${error ? 'border-danger' : 'border-control'}`}
      >
        {children}
      </select>
      {error && (
        <p id={`${id}-error`} className="text-xs text-danger">
          {error}
        </p>
      )}
    </div>
  )
}

const DAY = 86_400_000
const todayText = () => {
  const d = new Date()
  const two = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${two(d.getMonth() + 1)}-${two(d.getDate())}`
}

/** Screen 27: /admin/reports. The choice becomes the address of the result page, so a report can be reloaded. */
export function ReportForm() {
  usePageTitle('Reports')
  const navigate = useNavigate()
  const [kind, setKind] = useState<ReportKind>('attendance')
  const [scope, setScope] = useState<Scope>('academy')
  const [target, setTarget] = useState('')
  const [period, setPeriod] = useState<Period>('monthly')
  const [start, setStart] = useState(todayText)
  const [end, setEnd] = useState('')
  const [classes, setClasses] = useState<AdminClass[] | null>(null)
  const [students, setStudents] = useState<StudentRow[] | null>(null)
  const [listError, setListError] = useState<string | null>(null)
  const [errors, setErrors] = useState<Record<string, string>>({})
  useFocusOnErrors(errors)

  const loadList = useCallback(() => {
    setListError(null)
    if (scope === 'class') classesApi.list().then((r) => setClasses(r.classes), (e) => setListError(messageOf(e)))
    if (scope === 'student') enrollmentApi.students().then((r) => setStudents(r.students), (e) => setListError(messageOf(e)))
  }, [scope])
  useEffect(loadList, [loadList])

  function submit(ev: FormEvent) {
    ev.preventDefault()
    const found: Record<string, string> = {}
    if (scope !== 'academy' && !target) found.target = scope === 'class' ? 'Choose a class from the list.' : 'Choose a student from the list.'
    if (!start) found.start_date = period === 'custom' ? 'Enter the first day.' : 'Enter a date.'
    if (period === 'custom') {
      if (!end) found.end_date = 'Enter the last day.'
      else if (start && end < start) found.end_date = 'The end date cannot be before the start date.'
      else if (start && (Date.parse(end) - Date.parse(start)) / DAY + 1 > 366) found.end_date = 'A report can cover at most 366 days.'
    }
    setErrors(found)
    if (Object.keys(found).length) return
    const q = new URLSearchParams({ scope })
    if (scope === 'class') q.set('class_id', target)
    if (scope === 'student') q.set('student_user_id', target)
    q.set('period', period)
    q.set('start_date', start)
    if (period === 'custom') q.set('end_date', end)
    navigate(`/admin/reports/${kind}?${q}`)
  }

  const startLabel = { monthly: 'Any day in the month', quarterly: 'Any day in the quarter', custom: 'From' }[period]

  return (
    <div className="max-w-lg space-y-4">
      <h1 className="text-xl font-semibold">Reports</h1>
      <h2 className="text-base font-semibold">Generate a Report</h2>
      <form onSubmit={submit} noValidate className="space-y-4">
        <Select id="report-kind" label="Report Type" value={kind} onChange={(v) => setKind(v as ReportKind)}>
          <option value="attendance">Attendance</option>
          <option value="revenue">Revenue</option>
        </Select>
        <p className="text-xs text-muted">Grade reports are not available yet.</p>
        <Select
          id="report-scope"
          label="Scope"
          value={scope}
          onChange={(v) => {
            setScope(v as Scope)
            setTarget('')
            setErrors({})
          }}
        >
          <option value="academy">Whole academy</option>
          <option value="class">One class</option>
          <option value="student">One student</option>
        </Select>
        {scope !== 'academy' && listError && (
          <div className="space-y-2">
            <Alert>{listError}</Alert>
            <Button type="button" variant="secondary" onClick={loadList}>
              Try again
            </Button>
          </div>
        )}
        {scope === 'class' && (
          <Select id="report-class" label="Class" value={target} onChange={setTarget} error={errors.target}>
            <option value="">{classes ? 'Choose a class' : 'Loading classes...'}</option>
            {classes?.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name} ({c.code}){c.is_active ? '' : ', deactivated'}
              </option>
            ))}
          </Select>
        )}
        {scope === 'student' && (
          <Select id="report-student" label="Student" value={target} onChange={setTarget} error={errors.target}>
            <option value="">{students ? 'Choose a student' : 'Loading students...'}</option>
            {students?.map((s) => (
              <option key={s.id} value={s.id}>
                {s.full_name} ({s.email})
              </option>
            ))}
          </Select>
        )}
        <Select id="report-period" label="Period" value={period} onChange={(v) => setPeriod(v as Period)}>
          <option value="monthly">Monthly</option>
          <option value="quarterly">Quarterly</option>
          <option value="custom">Custom date range</option>
        </Select>
        <Field label={startLabel} type="date" name="start_date" value={start} error={errors.start_date} onChange={(e) => setStart(e.target.value)} />
        {period === 'custom' && (
          <Field label="To" type="date" name="end_date" value={end} error={errors.end_date} onChange={(e) => setEnd(e.target.value)} />
        )}
        <Button type="submit">Generate Report</Button>
      </form>
    </div>
  )
}

const percent = (value: string | null, count: number) => (value === null ? 'No marks' : `${value} % (${count})`)

function AttendanceTable({ report }: { report: AttendanceReport }) {
  return (
    <table className="w-full table-fixed text-sm break-words">
      <caption className="sr-only">Attendance by {report.row_label.toLowerCase()}, with the number of marks in brackets</caption>
      <thead>
        <tr className="border-b border-line text-left align-bottom text-muted">
          <th scope="col" className="w-1/3 py-1.5 pr-2 font-medium">{report.row_label}</th>
          <th scope="col" className="w-1/5 py-1.5 pr-2 font-medium">Sessions</th>
          <th scope="col" className="py-1.5 pr-2 font-medium">Present %</th>
          <th scope="col" className="py-1.5 font-medium">Absent %</th>
        </tr>
      </thead>
      <tbody>
        {[...report.rows, report.total].map((r, n) => (
          <tr key={n} className={`border-b border-line align-top ${n === report.rows.length ? 'font-semibold' : ''}`}>
            <th scope="row" className="py-1.5 pr-2 text-left font-[inherit]">{r.label}</th>
            <td className="py-1.5 pr-2">{r.sessions}</td>
            <td className="py-1.5 pr-2">{percent(r.present_percent, r.present)}</td>
            <td className="py-1.5">{percent(r.absent_percent, r.absent)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}

function RevenueView({ report }: { report: RevenueReport }) {
  const m = (v: string) => `${report.currency} ${v}`
  const t = report.total
  return (
    <>
      <dl aria-label="Totals" className="grid gap-3 sm:grid-cols-3">
        {[
          ['Total Billed', t.billed],
          ['Total Collected', t.collected],
          ['Outstanding', t.outstanding],
        ].map(([name, value]) => (
          <div key={name} className="rounded-card border border-line bg-surface p-4">
            <dt className="text-xs text-muted">{name}</dt>
            <dd className="text-lg font-semibold break-words">{m(value)}</dd>
          </div>
        ))}
      </dl>
      <p className="text-xs text-muted">
        Billed: invoices issued in the period. Collected: payments received in the period. Outstanding: billed in the period and not yet
        paid, of which overdue {m(t.overdue)}. All amounts include tax.
      </p>
      <ul aria-label={`Revenue by ${report.row_label.toLowerCase()}`} className="space-y-3">
        {report.rows.map((r, n) => (
          <li key={n} className="space-y-2 rounded-card border border-line bg-surface p-4">
            <h2 className="text-base font-semibold break-words">{r.label}</h2>
            <dl className="grid grid-cols-[auto_minmax(0,1fr)] gap-x-4 gap-y-1 text-sm break-words">
              <dt className="text-muted">Billed</dt>
              <dd>{m(r.billed)} ({r.invoices} issued)</dd>
              <dt className="text-muted">Collected</dt>
              <dd>{m(r.collected)} ({r.paid_invoices} paid)</dd>
              <dt className="text-muted">Outstanding</dt>
              <dd>{m(r.outstanding)}</dd>
              <dt className="text-muted">Of which overdue</dt>
              <dd>{m(r.overdue)}</dd>
            </dl>
          </li>
        ))}
      </ul>
    </>
  )
}

function Result({ kind }: { kind: ReportKind }) {
  const [params] = useSearchParams()
  const query = reportQuery(params)
  const period = params.get('period')
  const title = kind === 'attendance' ? 'Attendance Report' : 'Revenue Report'
  usePageTitle(title)
  const [report, setReport] = useState<AnyReport | null>(null)
  const [error, setError] = useState<string | null>(null)
  const latest = useRef(0)

  const load = useCallback(() => {
    const mine = ++latest.current
    setReport(null)
    setError(null)
    reportsApi.get(kind, query).then(
      (r) => mine === latest.current && setReport(r),
      (e) => mine === latest.current && setError(messageOf(e)),
    )
  }, [kind, query])
  useEffect(load, [load])

  return (
    <div className="max-w-3xl space-y-4">
      <h1 className="text-xl font-semibold break-words">
        {report ? `${title} - ${periodName(period, report.period_start, report.period_end)}` : title}
      </h1>
      <p>
        <Link to="/admin/reports" className="tap-link text-sm text-brand-600 underline">
          New report
        </Link>
      </p>
      {error && (
        <div className="space-y-3">
          <Alert>{error}</Alert>
          <Button variant="secondary" onClick={load}>
            Try again
          </Button>
        </div>
      )}
      {!error && !report && <Spinner label="Building the report..." />}
      {/* Screen 31, UC-8 alternative flow: say there is nothing instead of showing a blank report. */}
      {report?.empty && (
        <div role="status" className="space-y-1 rounded-card border border-dashed border-control bg-surface p-6 text-center">
          <p className="text-sm font-semibold">No data</p>
          <p className="text-sm text-muted">No records found for the selected period.</p>
        </div>
      )}
      {report && !report.empty && (
        <>
          {/* A plain link: the browser saves the file the API sends (FR-7.4). */}
          <a href={reportsApi.csvUrl(kind, query)} className="inline-flex rounded-lg bg-brand-600 px-4 py-2.5 text-sm font-medium text-white hover:bg-brand-700">
            Export CSV
          </a>
          {report.type === 'attendance' ? <AttendanceTable report={report} /> : <RevenueView report={report} />}
        </>
      )}
    </div>
  )
}

/** Screens 28, 30 and 31: /admin/reports/attendance and /admin/reports/revenue. */
export function ReportResult() {
  const { kind } = useParams()
  if (kind !== 'attendance' && kind !== 'revenue') return <Navigate to="/admin/reports" replace />
  return <Result key={kind} kind={kind} />
}
