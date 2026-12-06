import { useCallback, useEffect, useState, type FormEvent } from 'react'
import { ApiError } from '../api/client'
import { Alert, Button, Field, Spinner } from '../components/ui'
import { useFocusOnErrors, usePageTitle } from '../lib/a11y'
import { niceDate } from './enrollmentApi'
import { gradesApi, type Term } from './gradesApi'

const messageOf = (e: unknown) => (e instanceof ApiError ? e.message : 'Something went wrong. Please try again.')

function TermForm({ term, onDone, onCancel }: { term: Term | null; onDone: (t: Term, created: boolean) => void; onCancel: () => void }) {
  const [name, setName] = useState(term?.name ?? '')
  const [start, setStart] = useState(term?.start_date ?? '')
  const [end, setEnd] = useState(term?.end_date ?? '')
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  useFocusOnErrors(errors)

  async function submit(ev: FormEvent) {
    ev.preventDefault()
    setError(null)
    const found: Record<string, string> = {}
    if (!name.trim()) found.name = 'Enter a name for the term.'
    else if (name.trim().length > 60) found.name = 'Must be at most 60 characters.'
    if (!start) found.start_date = 'Enter the start date.'
    if (!end) found.end_date = 'Enter the end date.'
    else if (start && end < start) found.end_date = 'The end date cannot be before the start date.'
    setErrors(found)
    if (Object.keys(found).length) return
    setBusy(true)
    try {
      const body = { name: name.trim(), start_date: start, end_date: end }
      const saved = term ? await gradesApi.updateTerm(term.id, body) : await gradesApi.createTerm(body)
      onDone(saved, !term)
    } catch (e) {
      if (e instanceof ApiError && e.fields) setErrors(e.fields)
      setError(messageOf(e))
      setBusy(false)
    }
  }

  return (
    <form onSubmit={submit} noValidate aria-label={term ? `Edit ${term.name}` : 'Add term'} className="max-w-lg space-y-4 rounded-card border border-line bg-surface p-4">
      <h2 className="text-base font-semibold">{term ? `Edit ${term.name}` : 'Add Term'}</h2>
      {error && <Alert>{error}</Alert>}
      <Field label="Term name" value={name} error={errors.name} maxLength={80} onChange={(e) => setName(e.target.value)} />
      <Field label="Start Date" type="date" value={start} error={errors.start_date} onChange={(e) => setStart(e.target.value)} />
      <Field label="End Date" type="date" value={end} error={errors.end_date} onChange={(e) => setEnd(e.target.value)} />
      <div className="flex flex-wrap gap-3">
        <Button type="submit" loading={busy}>
          {term ? 'Save Term' : 'Add Term'}
        </Button>
        <Button type="button" variant="secondary" onClick={onCancel}>
          Cancel
        </Button>
      </div>
    </form>
  )
}

/** /admin/terms: the academy's terms. Grades and attendance belong to the term that contains their date (FR-3.4). */
export function Terms() {
  usePageTitle('Terms')
  const [terms, setTerms] = useState<Term[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)
  const [editing, setEditing] = useState<Term | 'new' | null>(null)
  const load = useCallback(() => {
    setError(null)
    gradesApi.terms().then(
      (r) => setTerms(r.terms),
      (e) => setError(messageOf(e)),
    )
  }, [])
  useEffect(load, [load])

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-xl font-semibold">Terms</h1>
        {editing === null && (
          <Button type="button" onClick={() => { setNotice(null); setEditing('new') }}>
            + Add Term
          </Button>
        )}
      </div>
      <p className="text-sm text-muted">
        Tutors enter grades per term, so add a term before grades are due. Terms cannot overlap. Renaming or moving a term never loses a saved grade.
      </p>
      {notice && <Alert tone="success">{notice}</Alert>}
      {error && (
        <div className="space-y-3">
          <Alert>{error}</Alert>
          <Button variant="secondary" onClick={load}>Try again</Button>
        </div>
      )}
      {editing !== null && (
        <TermForm
          key={editing === 'new' ? 'new' : editing.id}
          term={editing === 'new' ? null : editing}
          onCancel={() => setEditing(null)}
          onDone={(t, created) => {
            setEditing(null)
            setNotice(created ? `${t.name} was added.` : `${t.name} was saved.`)
            load()
          }}
        />
      )}
      {!error && !terms && <Spinner label="Loading terms..." />}
      {terms && terms.length === 0 && (
        <p className="rounded-card border border-dashed border-control bg-surface p-6 text-center text-sm text-muted">
          No terms yet. Add the first term so tutors can enter grades.
        </p>
      )}
      {terms && terms.length > 0 && (
        <ul aria-label="All terms" className="space-y-3">
          {terms.map((t) => (
            <li key={t.id} className="flex flex-wrap items-center justify-between gap-2 rounded-card border border-line bg-surface p-4">
              <div className="min-w-0">
                <h2 className="text-base font-semibold break-words">
                  {t.name}
                  {t.is_current && <span className="ml-2 rounded-full bg-success-bg px-2.5 py-0.5 text-xs font-semibold text-success">Current</span>}
                </h2>
                <p className="text-sm text-muted">
                  {niceDate(t.start_date)} to {niceDate(t.end_date)}
                </p>
              </div>
              <button
                type="button"
                aria-label={`Edit ${t.name}`}
                onClick={() => { setNotice(null); setEditing(t) }}
                className="tap-link text-sm text-brand-600 underline"
              >
                Edit
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
