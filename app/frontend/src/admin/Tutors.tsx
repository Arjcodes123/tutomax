import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { ApiError } from '../api/client'
import { Alert, Button, Field, Spinner } from '../components/ui'
import { usePageTitle } from '../lib/a11y'
import { classesApi, type Tutor } from './classesApi'

const messageOf = (e: unknown) => (e instanceof ApiError ? e.message : 'Something went wrong. Please try again.')

function TutorCard({ tutor, onSaved }: { tutor: Tutor; onSaved: (t: Tutor) => void }) {
  const [text, setText] = useState(tutor.subjects.join(', '))
  const [error, setError] = useState<string | null>(null)
  const [done, setDone] = useState(false)
  const [busy, setBusy] = useState(false)

  async function save() {
    setError(null)
    setDone(false)
    const subjects = text.split(',').map((s) => s.trim()).filter(Boolean)
    if (subjects.length > 20) return setError('Enter at most 20 subjects.')
    if (subjects.some((s) => s.length > 120)) return setError('Each subject must be at most 120 characters.')
    setBusy(true)
    try {
      const t = await classesApi.setSubjects(tutor.id, subjects)
      setText(t.subjects.join(', '))
      onSaved(t)
      setDone(true)
    } catch (e) {
      setError(e instanceof ApiError && e.status === 404 ? 'This tutor is no longer available. Reload the page.' : messageOf(e))
    } finally {
      setBusy(false)
    }
  }

  return (
    <li className="space-y-3 rounded-card border border-line bg-surface p-4">
      <div>
        <h2 className="text-base font-semibold break-words">{tutor.full_name}</h2>
        <p className="text-sm break-all text-muted">{tutor.email}</p>
      </div>
      <Field
        label={`Subjects of ${tutor.full_name}`}
        hint="Separate subjects with commas, for example Mathematics, Physics. They describe the tutor; any tutor can still be given any class."
        maxLength={2500}
        value={text}
        onChange={(e) => {
          setDone(false)
          setText(e.target.value)
        }}
      />
      {error && <Alert>{error}</Alert>}
      {done && <Alert tone="success">Subjects saved.</Alert>}
      <Button variant="secondary" loading={busy} aria-label={`Save subjects of ${tutor.full_name}`} onClick={() => void save()}>
        Save Subjects
      </Button>
    </li>
  )
}

/** Tutor subjects (FR-2.2): /admin/classes/tutors. Assigning a tutor to a class stays on the class form (screen 13). */
export function Tutors() {
  usePageTitle('Tutors and subjects')
  const [tutors, setTutors] = useState<Tutor[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const load = useCallback(() => {
    setError(null)
    classesApi.tutors().then(
      (r) => setTutors(r.tutors),
      (e) => setError(messageOf(e)),
    )
  }, [])
  useEffect(load, [load])

  return (
    <div className="max-w-lg space-y-4">
      <h1 className="text-xl font-semibold">Tutors and Subjects</h1>
      {error && (
        <div className="space-y-3">
          <Alert>{error}</Alert>
          <Button variant="secondary" onClick={load}>
            Try again
          </Button>
        </div>
      )}
      {!error && !tutors && <Spinner label="Loading tutors..." />}
      {tutors && tutors.length === 0 && (
        <p className="rounded-card border border-dashed border-control bg-surface p-6 text-center text-sm text-muted">
          No active tutor yet. Invite one, or approve a tutor under Join Requests.
        </p>
      )}
      {tutors && tutors.length > 0 && (
        <ul aria-label="Tutors" className="space-y-3">
          {tutors.map((t) => (
            <TutorCard key={t.id} tutor={t} onSaved={(n) => setTutors((all) => all?.map((x) => (x.id === n.id ? n : x)) ?? null)} />
          ))}
        </ul>
      )}
      <Link to="/admin/classes" className="tap-link text-sm text-brand-600 underline">
        Back to classes
      </Link>
    </div>
  )
}
