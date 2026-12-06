import { useCallback, useEffect, useState, type FormEvent } from 'react'
import { Link, useParams } from 'react-router-dom'
import { ApiError } from '../api/client'
import { Alert, Button, Field, Spinner } from '../components/ui'
import { useFocusOnErrors, usePageTitle } from '../lib/a11y'
import { niceDate } from './enrollmentApi'
import { gradesApi, type StudentDetail as Detail } from './gradesApi'
import { GradeHistoryTable } from './GradeHistoryTable'

const messageOf = (e: unknown) => (e instanceof ApiError ? e.message : 'Something went wrong. Please try again.')
const SECTIONS = ['Overview', 'Attendance', 'Grades', 'Invoices'] as const
type Section = (typeof SECTIONS)[number]
const isId = (v: string | undefined): v is string => !!v && /^[1-9]\d{0,8}$/.test(v)
const INVOICE_TONE = { paid: 'bg-success-bg text-success', unpaid: 'bg-canvas text-ink', overdue: 'bg-danger-bg text-danger' }

function Leave({ data, onDone }: { data: Detail; onDone: (msg: string) => void }) {
  const [open, setOpen] = useState(false)
  const [date, setDate] = useState('')
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  useFocusOnErrors(errors)

  async function submit(ev: FormEvent) {
    ev.preventDefault()
    setError(null)
    if (!date) {
      setErrors({ leave_date: 'Enter the last day at this academy.' })
      return
    }
    setErrors({})
    setBusy(true)
    try {
      const r = await gradesApi.leave(data.student.id, date)
      const owed = Number(r.amount_owed) > 0 ? ` ${r.currency} ${r.amount_owed} is still unpaid; those invoices stay on record.` : ''
      onDone(`${data.student.full_name} left on ${niceDate(r.leave_date)}. ${r.enrollments_ended} enrollment(s) ended and the account is switched off.${owed}`)
    } catch (e) {
      if (e instanceof ApiError && e.fields) setErrors(e.fields)
      setError(messageOf(e))
      setBusy(false)
    }
  }

  return (
    <section aria-labelledby="leave-h" className="space-y-3 rounded-card border border-line bg-surface p-4">
      <h2 id="leave-h" className="text-base font-semibold">Student is moving to another academy or leaving</h2>
      <p className="text-sm text-muted">
        An email address belongs to one academy, so a student cannot be moved between academies. Instead: end their time here, then the new academy invites them
        with a different email address. Nothing is deleted: attendance, grades and invoices stay with this academy.
      </p>
      {!open && (
        <Button type="button" variant="secondary" onClick={() => setOpen(true)}>
          End enrollments and switch the account off
        </Button>
      )}
      {open && (
        <form onSubmit={submit} noValidate aria-label="Leave the academy" className="max-w-md space-y-3">
          {error && <Alert>{error}</Alert>}
          <Field label="Last day at this academy" type="date" value={date} error={errors.leave_date} onChange={(e) => setDate(e.target.value)} />
          <Alert tone="info">
            Open enrollments end on this day and {data.student.full_name} can no longer sign in. This cannot be undone on this screen.
          </Alert>
          <div className="flex flex-wrap gap-3">
            <Button type="submit" loading={busy}>
              Confirm and switch off
            </Button>
            <Button type="button" variant="secondary" onClick={() => setOpen(false)}>
              Cancel
            </Button>
          </div>
        </form>
      )}
    </section>
  )
}

/** Screen 21: /admin/enrollment/students/:studentId. Overview, Attendance, Grades and Invoices of one student. */
export function StudentDetail() {
  const { studentId } = useParams()
  const [data, setData] = useState<Detail | null>(null)
  const [missing, setMissing] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [section, setSection] = useState<Section>('Overview')
  const [notice, setNotice] = useState<string | null>(null)
  usePageTitle(data ? data.student.full_name : 'Student')
  const load = useCallback(() => {
    if (!isId(studentId)) {
      setMissing(true)
      return
    }
    setError(null)
    gradesApi.student(studentId).then(setData, (e) => (e instanceof ApiError && e.status === 404 ? setMissing(true) : setError(messageOf(e))))
  }, [studentId])
  useEffect(load, [load])

  const back = (
    <Link to="/admin/enrollment" className="tap-link text-sm text-brand-600 underline">
      Back to enrollments
    </Link>
  )
  if (missing)
    return (
      <div className="space-y-3">
        <h1 className="text-xl font-semibold">Student</h1>
        <p className="text-sm">We could not find that student.</p>
        {back}
      </div>
    )
  if (error)
    return (
      <div className="space-y-3">
        <Alert>{error}</Alert>
        <Button variant="secondary" onClick={load}>Try again</Button>
      </div>
    )
  if (!data) return <Spinner label="Loading student..." />

  const { student, attendance } = data
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="min-w-0 text-xl font-semibold break-words">{student.full_name}</h1>
        {back}
      </div>
      {notice && <Alert tone="success">{notice}</Alert>}
      <nav aria-label="Student sections" className="flex flex-wrap gap-1 border-b border-line pb-2">
        {SECTIONS.map((s) => (
          <button
            key={s}
            type="button"
            aria-pressed={section === s}
            onClick={() => setSection(s)}
            className={`rounded-lg px-3 py-1.5 text-sm font-medium ${section === s ? 'bg-brand-50 text-brand-700' : 'text-muted hover:text-ink'}`}
          >
            {s}
          </button>
        ))}
      </nav>

      {section === 'Overview' && (
        <div className="space-y-4">
          <dl className="grid grid-cols-2 gap-3 sm:grid-cols-4">
            <div className="rounded-card border border-line bg-surface p-3">
              <dt className="text-xs text-muted">Attendance</dt>
              <dd className="text-lg font-semibold">{attendance.percent === null ? 'No marks yet' : `${attendance.percent}%`}</dd>
            </div>
            <div className="rounded-card border border-line bg-surface p-3">
              <dt className="text-xs text-muted">Latest Grade</dt>
              <dd className="text-lg font-semibold">{data.latest_grade ? data.latest_grade.score : 'None yet'}</dd>
            </div>
            <div className="rounded-card border border-line bg-surface p-3">
              <dt className="text-xs text-muted">Status</dt>
              <dd className="text-lg font-semibold">{data.status}</dd>
            </div>
            <div className="rounded-card border border-line bg-surface p-3">
              <dt className="text-xs text-muted">Amount owed</dt>
              <dd className="text-lg font-semibold">
                {data.invoices.currency} {data.invoices.amount_owed}
              </dd>
            </div>
          </dl>
          <p className="text-sm break-words text-muted">{student.email}</p>
          <h2 className="text-base font-semibold">Enrollments</h2>
          {data.enrollments.length === 0 ? (
            <p className="text-sm text-muted">Not enrolled in any class.</p>
          ) : (
            <ul aria-label="Enrollments of this student" className="space-y-2">
              {data.enrollments.map((e) => (
                <li key={e.id} className="rounded-card border border-line bg-surface p-3 text-sm break-words">
                  <span className="font-medium">{e.class_name}</span> ({e.subject}): {niceDate(e.start_date)} to {e.end_date ? niceDate(e.end_date) : 'open'},{' '}
                  {e.status}
                </li>
              ))}
            </ul>
          )}
          {student.is_active && <Leave data={data} onDone={(m) => { setNotice(m); load() }} />}
        </div>
      )}

      {section === 'Attendance' && (
        <div className="space-y-3">
          <p className="text-sm">
            {attendance.present} present, {attendance.absent} absent.
          </p>
          {data.history.length === 0 ? (
            <p className="rounded-card border border-dashed border-control bg-surface p-6 text-center text-sm text-muted">No attendance has been marked yet.</p>
          ) : (
            <div className="overflow-x-auto rounded-card border border-line bg-surface">
              <table aria-label="Attendance history" className="w-full min-w-[22rem] text-left text-sm">
                <thead className="bg-canvas text-xs text-muted">
                  <tr>
                    <th scope="col" className="px-3 py-2 font-medium">Date</th>
                    <th scope="col" className="px-3 py-2 font-medium">Session</th>
                    <th scope="col" className="px-3 py-2 font-medium">Status</th>
                  </tr>
                </thead>
                <tbody>
                  {data.history.map((h, i) => (
                    <tr key={i} className="border-t border-line">
                      <td className="px-3 py-2 whitespace-nowrap">{niceDate(h.date)}</td>
                      <td className="px-3 py-2 break-words">{h.class_name}</td>
                      <td className="px-3 py-2">{h.status === 'present' ? 'Present' : 'Absent'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          {data.history_truncated && <p className="text-xs text-muted">Only the newest 300 marks are shown.</p>}
        </div>
      )}

      {section === 'Grades' && <GradeHistoryTable rows={data.grades} label={`Grade history of ${student.full_name}`} />}

      {section === 'Invoices' &&
        (data.invoices.list.length === 0 ? (
          <p className="rounded-card border border-dashed border-control bg-surface p-6 text-center text-sm text-muted">No invoices for this student.</p>
        ) : (
          <ul aria-label="Invoices of this student" className="space-y-2">
            {data.invoices.list.map((i) => (
              <li key={i.id} className="flex flex-wrap items-center justify-between gap-2 rounded-card border border-line bg-surface p-3 text-sm">
                <div className="min-w-0 break-words">
                  <Link to={`/admin/fees/invoices/${i.id}`} className="tap-link font-medium text-brand-600 underline">
                    {i.number}
                  </Link>{' '}
                  {i.class_name ?? ''} due {niceDate(i.due_date)}
                </div>
                <div className="flex items-center gap-2">
                  <span>
                    {i.currency} {i.total}
                  </span>
                  <span className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${INVOICE_TONE[i.status]}`}>{i.status[0].toUpperCase() + i.status.slice(1)}</span>
                </div>
              </li>
            ))}
          </ul>
        ))}
    </div>
  )
}
