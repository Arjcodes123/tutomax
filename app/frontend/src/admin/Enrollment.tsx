import { useCallback, useEffect, useMemo, useState, type FormEvent, type ReactNode } from 'react'
import { Link, useLocation, useNavigate, useParams } from 'react-router-dom'
import { ApiError } from '../api/client'
import { Alert, Button, Field, Spinner } from '../components/ui'
import { useFocusOnErrors, usePageTitle } from '../lib/a11y'
import { classesApi, type AdminClass } from './classesApi'
import { enrollmentApi, niceDate, type Enrollment, type StudentRow } from './enrollmentApi'

const messageOf = (e: unknown) => (e instanceof ApiError ? e.message : 'Something went wrong. Please try again.')

const backLink = (
  <Link
    to="/admin/enrollment"
    className="inline-flex w-full items-center justify-center rounded-lg border border-line bg-surface px-4 py-2.5 text-sm font-medium text-ink hover:bg-canvas"
  >
    Cancel
  </Link>
)

function Select({
  id,
  label,
  value,
  onChange,
  error,
  placeholder,
  children,
}: {
  id: string
  label: string
  value: string
  onChange: (v: string) => void
  error?: string
  placeholder: string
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
        <option value="">{placeholder}</option>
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

function Retry({ error, onRetry }: { error: string; onRetry: () => void }) {
  return (
    <div className="space-y-3">
      <Alert>{error}</Alert>
      <Button variant="secondary" onClick={onRetry}>
        Try again
      </Button>
    </div>
  )
}

/** Screen 17: every enrollment, with Transfer for those that can still move. */
export function EnrollmentList() {
  usePageTitle('Enrollment')
  const notice = (useLocation().state as { notice?: string } | null)?.notice
  const [items, setItems] = useState<Enrollment[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const load = useCallback(() => {
    setError(null)
    enrollmentApi.list().then(
      (r) => setItems(r.enrollments),
      (e) => setError(messageOf(e)),
    )
  }, [])
  useEffect(load, [load])

  // Filters work on the loaded list (one academy is small); the API also accepts class_id and student_user_id.
  const [fClass, setFClass] = useState('')
  const [fStatus, setFStatus] = useState('')
  const [fName, setFName] = useState('')
  const classOptions = useMemo(() => {
    const seen = new Map<number, string>()
    items?.forEach((e) => seen.set(e.class_id, e.class_name))
    return [...seen.entries()].sort((a, b) => a[1].localeCompare(b[1]))
  }, [items])
  const shown = useMemo(
    () =>
      (items ?? []).filter(
        (e) =>
          (!fClass || String(e.class_id) === fClass) &&
          (!fStatus || e.status === fStatus) &&
          (!fName.trim() || e.student_name.toLowerCase().includes(fName.trim().toLowerCase())),
      ),
    [items, fClass, fStatus, fName],
  )
  const filtered = !!(fClass || fStatus || fName.trim())

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-xl font-semibold">Enrollments</h1>
        <Link to="/admin/enrollment/new" className="inline-flex rounded-lg bg-brand-600 px-4 py-2.5 text-sm font-medium text-white hover:bg-brand-700">
          + Enroll Student
        </Link>
      </div>
      {notice && <Alert tone="success">{notice}</Alert>}
      {error && <Retry error={error} onRetry={load} />}
      {!error && !items && <Spinner label="Loading enrollments..." />}
      {items && items.length === 0 && (
        <p className="rounded-card border border-dashed border-control bg-surface p-6 text-center text-sm text-muted">
          No enrollments yet. Enroll the first student.
        </p>
      )}
      {items && items.length > 0 && (
        <form aria-label="Filter enrollments" onSubmit={(ev) => ev.preventDefault()} className="grid gap-3 sm:grid-cols-3">
          <div className="space-y-1">
            <label htmlFor="f-name" className="block text-sm font-medium text-ink">Student name</label>
            <input id="f-name" type="search" value={fName} onChange={(e) => setFName(e.target.value)} className="block w-full rounded-lg border border-control bg-surface px-3 py-2.5 text-sm" />
          </div>
          <div className="space-y-1">
            <label htmlFor="f-class" className="block text-sm font-medium text-ink">Class</label>
            <select id="f-class" value={fClass} onChange={(e) => setFClass(e.target.value)} className="block w-full rounded-lg border border-control bg-surface px-3 py-2.5 text-sm">
              <option value="">All classes</option>
              {classOptions.map(([id, name]) => (
                <option key={id} value={id}>{name}</option>
              ))}
            </select>
          </div>
          <div className="space-y-1">
            <label htmlFor="f-status" className="block text-sm font-medium text-ink">Status</label>
            <select id="f-status" value={fStatus} onChange={(e) => setFStatus(e.target.value)} className="block w-full rounded-lg border border-control bg-surface px-3 py-2.5 text-sm">
              <option value="">All statuses</option>
              <option value="Active">Active</option>
              <option value="Upcoming">Upcoming</option>
              <option value="Ended">Ended</option>
            </select>
          </div>
        </form>
      )}
      {items && items.length > 0 && filtered && (
        <p role="status" className="text-sm text-muted">
          {shown.length === 0 ? 'No enrollment matches these filters.' : `Showing ${shown.length} of ${items.length} enrollments.`}
        </p>
      )}
      {items && items.length > 0 && (
        <ul aria-label="All enrollments" className="space-y-3">
          {shown.map((e) => {
            const canMove = e.status !== 'Ended' && e.transferred_to_id === null && e.class_active
            return (
              <li key={e.id} className="space-y-2 rounded-card border border-line bg-surface p-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h2 className="min-w-0 text-base font-semibold break-words">
                    <Link to={`/admin/enrollment/students/${e.student_user_id}`} aria-label={`Open record of ${e.student_name}`} className="underline decoration-line hover:text-brand-700">
                      {e.student_name}
                    </Link>
                  </h2>
                  <span
                    className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${e.status === 'Active' ? 'bg-success-bg text-success' : 'bg-canvas text-muted'}`}
                  >
                    {e.status}
                  </span>
                </div>
                <dl className="grid grid-cols-[auto_minmax(0,1fr)] gap-x-4 gap-y-1 text-sm break-words">
                  <dt className="text-muted">Class</dt>
                  <dd>
                    {e.class_name} ({e.subject})
                  </dd>
                  <dt className="text-muted">Start date</dt>
                  <dd>{niceDate(e.start_date)}</dd>
                  <dt className="text-muted">End date</dt>
                  <dd>{e.end_date ? niceDate(e.end_date) : 'Open'}</dd>
                  <dt className="text-muted">Attendance</dt>
                  <dd>
                    {e.present_count} present, {e.absent_count} absent
                  </dd>
                </dl>
                {e.transferred_from_id !== null && <p className="text-xs text-muted">Moved here from another class.</p>}
                {e.transferred_to_id !== null && <p className="text-xs text-muted">Moved to another class.</p>}
                {canMove && (
                  <Link
                    to={`/admin/enrollment/${e.id}/transfer`}
                    aria-label={`Transfer ${e.student_name} from ${e.class_name}`}
                    className="tap-link inline-block text-sm text-brand-600 underline"
                  >
                    Transfer
                  </Link>
                )}
              </li>
            )
          })}
        </ul>
      )}
    </div>
  )
}

function EnrollFormBody({ classes, students }: { classes: AdminClass[]; students: StudentRow[] }) {
  const navigate = useNavigate()
  const [student, setStudent] = useState('')
  const [cls, setCls] = useState('')
  const [start, setStart] = useState('')
  const [end, setEnd] = useState('')
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  useFocusOnErrors(errors)

  const chosen = classes.find((c) => String(c.id) === cls)
  // Screen 20: joining after the class began is normal; say how attendance will count.
  const midTerm = !!chosen && !!start && start > chosen.start_date

  async function submit(ev: FormEvent) {
    ev.preventDefault()
    setError(null)
    const found: Record<string, string> = {}
    if (!student) found.student_user_id = 'Choose a student from the list.'
    if (!cls) found.class_id = 'Choose a class from the list.'
    if (!start) found.start_date = 'Enter the start date.'
    if (end && start && end < start) found.end_date = 'The end date cannot be before the start date.'
    setErrors(found)
    if (Object.keys(found).length) return
    setBusy(true)
    try {
      const saved = await enrollmentApi.enroll({
        class_id: Number(cls),
        student_user_id: Number(student),
        start_date: start,
        ...(end ? { end_date: end } : {}),
      })
      navigate('/admin/enrollment', { state: { notice: `${saved.student_name} is enrolled in ${saved.class_name}.` } })
    } catch (e) {
      if (e instanceof ApiError && e.fields) setErrors(e.fields)
      setError(
        e instanceof ApiError && e.status === 404
          ? 'That student or class is no longer available. Reload the page and try again.'
          : messageOf(e),
      )
      setBusy(false)
    }
  }

  return (
    <form onSubmit={submit} noValidate className="space-y-4">
      {error && <Alert>{error}</Alert>}
      <Select id="enroll-student" label="Student" value={student} onChange={setStudent} error={errors.student_user_id} placeholder="Choose a student">
        {students.map((s) => (
          <option key={s.id} value={s.id}>
            {s.full_name} ({s.email})
          </option>
        ))}
      </Select>
      <Select id="enroll-class" label="Class" value={cls} onChange={setCls} error={errors.class_id} placeholder="Choose a class">
        {classes.map((c) => (
          <option key={c.id} value={c.id}>
            {c.name} ({c.code})
          </option>
        ))}
      </Select>
      {chosen && (
        <p className="text-xs text-muted">
          {chosen.name} runs from {niceDate(chosen.start_date)}
          {chosen.end_date ? ` to ${niceDate(chosen.end_date)}` : ''}.
        </p>
      )}
      <Field label="Start Date" type="date" value={start} error={errors.start_date} onChange={(e) => setStart(e.target.value)} />
      <Field label="End Date (optional)" type="date" value={end} error={errors.end_date} onChange={(e) => setEnd(e.target.value)} />
      {midTerm && chosen && (
        <Alert tone="info">
          Joining partway through ({niceDate(start)}, the class started {niceDate(chosen.start_date)}). Attendance counts only from the start date, not
          from the start of the class.
        </Alert>
      )}
      <Button type="submit" loading={busy}>
        Save Enrollment
      </Button>
      <div>{backLink}</div>
    </form>
  )
}

/** Screens 18 and 20: /admin/enrollment/new. */
export function EnrollForm() {
  usePageTitle('Enroll student')
  const [data, setData] = useState<{ classes: AdminClass[]; students: StudentRow[] } | null>(null)
  const [error, setError] = useState<string | null>(null)
  const load = useCallback(() => {
    setError(null)
    Promise.all([classesApi.list(), enrollmentApi.students()]).then(
      ([c, s]) => setData({ classes: c.classes.filter((x) => x.is_active), students: s.students }),
      (e) => setError(messageOf(e)),
    )
  }, [])
  useEffect(load, [load])

  return (
    <div className="max-w-lg space-y-4">
      <h1 className="text-xl font-semibold">Enroll Student</h1>
      {error && <Retry error={error} onRetry={load} />}
      {!error && !data && <Spinner label="Loading..." />}
      {data && data.classes.length === 0 && (
        <>
          <p className="text-sm">There is no active class yet. Add a class first.</p>
          <Link to="/admin/classes/new" className="tap-link text-sm text-brand-600 underline">
            Add a class
          </Link>
        </>
      )}
      {data && data.classes.length > 0 && data.students.length === 0 && (
        <p className="text-sm">
          There is no active student yet. Students appear here after they accept an invitation.
        </p>
      )}
      {data && data.classes.length > 0 && data.students.length > 0 && <EnrollFormBody classes={data.classes} students={data.students} />}
    </div>
  )
}

function TransferBody({ current, classes }: { current: Enrollment; classes: AdminClass[] }) {
  const navigate = useNavigate()
  const [target, setTarget] = useState('')
  const [date, setDate] = useState('')
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  useFocusOnErrors(errors)
  const options = classes.filter((c) => c.is_active && c.id !== current.class_id)

  async function submit(ev: FormEvent) {
    ev.preventDefault()
    setError(null)
    const found: Record<string, string> = {}
    if (!target) found.new_class_id = 'Choose the new class from the list.'
    if (!date) found.transfer_date = 'Enter the transfer date.'
    else if (date < current.start_date) found.transfer_date = 'The transfer date cannot be before the enrollment started.'
    setErrors(found)
    if (Object.keys(found).length) return
    setBusy(true)
    try {
      const r = await enrollmentApi.transfer(current.id, { new_class_id: Number(target), transfer_date: date })
      navigate('/admin/enrollment', {
        state: { notice: `${r.created.student_name} moved from ${r.ended.class_name} to ${r.created.class_name}. The new enrollment starts on ${niceDate(r.created.start_date)}.` },
      })
    } catch (e) {
      if (e instanceof ApiError && e.fields) setErrors(e.fields)
      setError(
        e instanceof ApiError && e.status === 404 ? 'That enrollment or class is no longer available. Reload the page and try again.' : messageOf(e),
      )
      setBusy(false)
    }
  }

  return (
    <form onSubmit={submit} noValidate className="space-y-4">
      {error && <Alert>{error}</Alert>}
      <div className="space-y-1">
        <p className="text-sm font-medium text-ink">Current Enrollment</p>
        <p className="text-sm break-words">
          {current.student_name}: {current.class_name} - since {niceDate(current.start_date)}
        </p>
      </div>
      <Select id="transfer-class" label="New Class" value={target} onChange={setTarget} error={errors.new_class_id} placeholder="Choose the new class">
        {options.map((c) => (
          <option key={c.id} value={c.id}>
            {c.name} ({c.code})
          </option>
        ))}
      </Select>
      <Field label="Transfer Date" type="date" value={date} error={errors.transfer_date} onChange={(e) => setDate(e.target.value)} />
      <div className="rounded-card border border-line bg-canvas p-3 text-sm">
        <h2 className="font-semibold">What happens next</h2>
        <p>
          The original enrollment ends on the transfer date; a new one starts the next day. Attendance and grade history stay attached to the original
          enrollment.
        </p>
      </div>
      <Button type="submit" loading={busy}>
        Confirm Transfer
      </Button>
      <div>{backLink}</div>
    </form>
  )
}

/** Screen 19: /admin/enrollment/:enrollmentId/transfer. There is no GET for one enrollment, so it is found in the list. */
export function TransferForm() {
  const { enrollmentId } = useParams()
  usePageTitle('Transfer student')
  const [data, setData] = useState<{ current: Enrollment | null; classes: AdminClass[] } | null>(null)
  const [error, setError] = useState<string | null>(null)
  const load = useCallback(() => {
    setError(null)
    Promise.all([enrollmentApi.list(), classesApi.list()]).then(
      ([e, c]) => setData({ current: e.enrollments.find((x) => String(x.id) === enrollmentId) ?? null, classes: c.classes }),
      (err) => setError(messageOf(err)),
    )
  }, [enrollmentId])
  useEffect(load, [load])

  const cannot = data?.current && (data.current.status === 'Ended' || data.current.transferred_to_id !== null || !data.current.class_active)
  return (
    <div className="max-w-lg space-y-4">
      <h1 className="text-xl font-semibold">Transfer Student to New Class</h1>
      {error && <Retry error={error} onRetry={load} />}
      {!error && !data && <Spinner label="Loading..." />}
      {data && !data.current && (
        <>
          <p className="text-sm">We could not find that enrollment.</p>
          {backLink}
        </>
      )}
      {data?.current && cannot && (
        <>
          <p className="text-sm">
            This enrollment has ended, was already moved, or belongs to a deactivated class, so it cannot be transferred.
          </p>
          {backLink}
        </>
      )}
      {data?.current && !cannot && <TransferBody current={data.current} classes={data.classes} />}
    </div>
  )
}
