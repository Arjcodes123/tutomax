import { useCallback, useEffect, useState, type FormEvent } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { ApiError } from '../api/client'
import { Alert, Button, Field, Spinner } from '../components/ui'
import { useFocusOnErrors, usePageTitle } from '../lib/a11y'
import { classesApi, type AdminClass, type Tutor } from './classesApi'

const messageOf = (e: unknown) => (e instanceof ApiError ? e.message : 'Something went wrong. Please try again.')

interface Values {
  name: string
  subject: string
  code: string
  room: string
  start_date: string
  end_date: string
  tutor: string
}

const EMPTY: Values = { name: '', subject: '', code: '', room: '', start_date: '', end_date: '', tutor: '' }

const fromClass = (c: AdminClass): Values => ({
  name: c.name,
  subject: c.subject,
  code: c.code,
  room: c.room ?? '',
  start_date: c.start_date,
  end_date: c.end_date ?? '',
  tutor: String(c.tutor.id),
})

function check(v: Values): Record<string, string> {
  const e: Record<string, string> = {}
  if (!v.name.trim()) e.name = 'Enter a class name.'
  if (!v.subject.trim()) e.subject = 'Enter a subject.'
  if (!v.code.trim()) e.code = 'Enter a class code.'
  if (!v.start_date) e.start_date = 'Enter the start date.'
  if (v.end_date && v.start_date && v.end_date < v.start_date) e.end_date = 'The end date cannot be before the start date.'
  if (!v.tutor) e.tutor_user_id = 'Choose a tutor from the list.'
  return e
}

const back = (
  <Link to="/admin/classes" className="tap-link text-sm text-brand-600 underline">
    Back to classes
  </Link>
)

function Form({ existing, tutors }: { existing?: AdminClass; tutors: Tutor[] }) {
  const navigate = useNavigate()
  const [values, setValues] = useState<Values>(existing ? fromClass(existing) : EMPTY)
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  useFocusOnErrors(errors)

  // The current tutor of a class stays selectable after that account was deactivated (contract 12.3).
  const options = tutors.map((t) => ({
    id: t.id,
    label: t.subjects.length ? `${t.full_name} (${t.subjects.join(', ')})` : t.full_name,
  }))
  if (existing && !options.some((o) => o.id === existing.tutor.id))
    options.unshift({ id: existing.tutor.id, label: `${existing.tutor.full_name} (current, cannot take new classes)` })

  const set = (key: keyof Values) => (e: { target: { value: string } }) =>
    setValues((v) => ({ ...v, [key]: e.target.value }))
  const field = (key: Exclude<keyof Values, 'tutor'>) => ({
    name: key,
    value: values[key],
    error: errors[key],
    onChange: set(key),
  })

  async function submit(e: FormEvent) {
    e.preventDefault()
    setError(null)
    const found = check(values)
    setErrors(found)
    if (Object.keys(found).length) return
    setBusy(true)
    const body = {
      name: values.name,
      subject: values.subject,
      code: values.code,
      room: values.room.trim() || null,
      start_date: values.start_date,
      end_date: values.end_date || null,
      tutor_user_id: Number(values.tutor),
    }
    try {
      const saved = existing ? await classesApi.update(existing.id, body) : await classesApi.create(body)
      navigate('/admin/classes', { state: { notice: `${saved.name} was saved.` } })
    } catch (err) {
      if (err instanceof ApiError && err.fields) setErrors(err.fields)
      setError(
        err instanceof ApiError && err.status === 404
          ? 'That tutor or class is no longer available. Reload the page and try again.'
          : messageOf(err),
      )
      setBusy(false)
    }
  }

  return (
    <form onSubmit={submit} noValidate className="space-y-4">
      {error && <Alert>{error}</Alert>}
      <Field label="Class Name" maxLength={120} {...field('name')} />
      <Field label="Subject" maxLength={120} {...field('subject')} />
      <Field label="Class Code" maxLength={30} hint="Short and unique in your academy, for example MATH-101" {...field('code')} />
      <Field label="Room (optional)" maxLength={60} {...field('room')} />
      <Field label="Start Date" type="date" {...field('start_date')} />
      <Field label="End Date (optional)" type="date" {...field('end_date')} />
      <div className="space-y-1">
        <label htmlFor="class-tutor" className="block text-sm font-medium text-ink">
          Assign Tutor
        </label>
        <select
          id="class-tutor"
          value={values.tutor}
          onChange={set('tutor')}
          aria-invalid={!!errors.tutor_user_id}
          aria-describedby={errors.tutor_user_id ? 'class-tutor-error' : undefined}
          className={`block w-full rounded-lg border bg-surface px-3 py-2.5 text-sm ${errors.tutor_user_id ? 'border-danger' : 'border-control'}`}
        >
          <option value="">Choose a tutor</option>
          {options.map((o) => (
            <option key={o.id} value={o.id}>
              {o.label}
            </option>
          ))}
        </select>
        {errors.tutor_user_id && (
          <p id="class-tutor-error" className="text-xs text-danger">
            {errors.tutor_user_id}
          </p>
        )}
      </div>
      <Button type="submit" loading={busy}>
        Save Class
      </Button>
      <p className="text-center text-sm">
        <Link to="/admin/classes" className="tap-link text-brand-600 underline">
          Cancel
        </Link>
      </p>
    </form>
  )
}

/** Screen 13: /admin/classes/new and /admin/classes/:classId/edit. */
export function ClassForm() {
  const { classId } = useParams()
  const title = classId ? 'Edit Class' : 'Add Class'
  usePageTitle(title)
  const [data, setData] = useState<{ existing?: AdminClass; tutors: Tutor[] } | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [missing, setMissing] = useState(false)

  const load = useCallback(() => {
    setError(null)
    // Only digits are a class id: anything else is simply not found.
    if (classId !== undefined && !/^[1-9]\d{0,8}$/.test(classId)) {
      setMissing(true)
      return
    }
    Promise.all([classId ? classesApi.get(classId) : undefined, classesApi.tutors()]).then(
      ([existing, t]) => setData({ existing, tutors: t.tutors }),
      (e) => {
        if (e instanceof ApiError && e.status === 404) setMissing(true)
        else setError(messageOf(e))
      },
    )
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
      <h1 className="text-xl font-semibold">{title}</h1>
      {error && (
        <div className="space-y-3">
          <Alert>{error}</Alert>
          <Button variant="secondary" onClick={load}>
            Try again
          </Button>
        </div>
      )}
      {!error && !data && <Spinner label="Loading..." />}
      {data &&
        (data.existing && !data.existing.is_active ? (
          <>
            <p className="text-sm">{data.existing.name} is deactivated and can no longer be changed.</p>
            {back}
          </>
        ) : !data.existing && data.tutors.length === 0 ? (
          <>
            <p className="text-sm">
              A class needs a tutor, and your academy has no active tutor yet. Invite one, or approve a tutor under{' '}
              <Link to="/admin/join-requests" className="tap-link text-brand-600 underline">
                Join Requests
              </Link>
              .
            </p>
            {back}
          </>
        ) : (
          <Form existing={data.existing} tutors={data.tutors} />
        ))}
    </div>
  )
}
