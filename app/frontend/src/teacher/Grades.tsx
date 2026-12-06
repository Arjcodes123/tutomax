import { useCallback, useEffect, useRef, useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { ApiError } from '../api/client'
import { niceDate } from '../admin/enrollmentApi'
import { Alert, Button, Field, Spinner } from '../components/ui'
import { usePageTitle } from '../lib/a11y'
import { gradesApi, type GradeSheet, type TermInfo, type TutorClass } from './gradesApi'

const messageOf = (e: unknown) => (e instanceof ApiError ? e.message : 'Something went wrong. Please try again.')
const DEFAULT_TITLE = 'Term grade'
const NEW = '__new__'
const OUT_OF_RANGE = 'Score must be between 0 and 100.'
const TOO_PRECISE = 'Use at most 2 decimals.'

/** The same range rule as the server (UC-4): a number from 0 to 100 with at most 2 decimals. Empty means "not graded". */
export function checkScore(text: string): string | null {
  const t = text.trim()
  if (t === '') return null
  if (!/^-?\d+(\.\d+)?$/.test(t)) return 'Enter a number, for example 78.5.'
  const n = Number(t)
  if (n < 0 || n > 100) return OUT_OF_RANGE
  if (!/^\d+(\.\d{1,2})?$/.test(t)) return TOO_PRECISE
  return null
}

const selectCls = 'block w-full rounded-lg border border-control bg-surface px-3 py-2.5 text-sm'

function Select({ id, label, value, onChange, children }: { id: string; label: string; value: string; onChange: (v: string) => void; children: React.ReactNode }) {
  return (
    <div className="space-y-1">
      <label htmlFor={id} className="block text-sm font-medium text-ink">
        {label}
      </label>
      <select id={id} value={value} onChange={(e) => onChange(e.target.value)} className={selectCls}>
        {children}
      </select>
    </div>
  )
}

/** Screens 38 and 39: /teacher/grades. One class, one term, one assessment: score and remark per student. */
export function Grades() {
  usePageTitle('Grades')
  const [classes, setClasses] = useState<TutorClass[] | null>(null)
  const [terms, setTerms] = useState<TermInfo[] | null>(null)
  const [loadError, setLoadError] = useState<string | null>(null)
  const [classId, setClassId] = useState('')
  const [termId, setTermId] = useState('')
  const [title, setTitle] = useState(DEFAULT_TITLE)
  const [pick, setPick] = useState(DEFAULT_TITLE) // the select; NEW opens the name field
  const [newName, setNewName] = useState('')
  const [sheet, setSheet] = useState<GradeSheet | null>(null)
  const [sheetError, setSheetError] = useState<string | null>(null)
  const [scores, setScores] = useState<Record<number, string>>({})
  const [remarks, setRemarks] = useState<Record<number, string>>({})
  const [rowErrors, setRowErrors] = useState<Record<number, string>>({})
  const [banner, setBanner] = useState<string | null>(null)
  const [saved, setSaved] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const bannerRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    Promise.all([gradesApi.classes(), gradesApi.terms()]).then(
      ([c, t]) => {
        const mine = c.classes.filter((x) => x.is_active)
        setClasses(mine)
        setTerms(t.terms)
        if (mine.length === 1) setClassId(String(mine[0].id))
        const current = t.terms.find((x) => x.is_current) ?? t.terms[0]
        if (current) setTermId(String(current.id))
      },
      (e) => setLoadError(messageOf(e)),
    )
  }, [])

  const fill = (s: GradeSheet) => {
    setSheet(s)
    setScores(Object.fromEntries(s.students.map((r) => [r.enrollment_id, r.grade ? String(r.grade.score) : ''])))
    setRemarks(Object.fromEntries(s.students.map((r) => [r.enrollment_id, r.grade?.remark ?? ''])))
    setRowErrors({})
    setBanner(null)
  }

  const loadSheet = useCallback(() => {
    if (!classId || !termId) return
    setSheet(null)
    setSheetError(null)
    gradesApi.sheet(Number(classId), Number(termId), title).then(fill, (e) => setSheetError(messageOf(e)))
  }, [classId, termId, title])
  useEffect(() => {
    setSaved(null)
    loadSheet()
  }, [loadSheet])

  function choosePick(v: string) {
    setPick(v)
    if (v !== NEW) setTitle(v)
  }
  function useNewName(ev: FormEvent) {
    ev.preventDefault()
    const t = newName.trim()
    if (t && t.length <= 60) {
      setTitle(t)
      setPick(t)
    }
  }

  function fail(rows: { enrollment_id: number; name: string; message: string }[], message?: string) {
    const errs: Record<number, string> = {}
    rows.forEach((r) => (errs[r.enrollment_id] = r.message))
    setRowErrors(errs)
    const first = rows[0]
    const index = sheet!.students.findIndex((s) => s.enrollment_id === first.enrollment_id) + 1
    setBanner(`${message ?? first.message} Row ${index} (${first.name}) was rejected.${rows.length > 1 ? ` ${rows.length - 1} more row(s) need a correction.` : ''} Nothing was saved.`)
    setTimeout(() => bannerRef.current?.focus(), 0)
  }

  async function save(ev: FormEvent) {
    ev.preventDefault()
    if (!sheet) return
    setSaved(null)
    setBanner(null)
    const bad = sheet.students
      .map((r) => ({ r, msg: checkScore(scores[r.enrollment_id] ?? '') }))
      .filter((x) => x.msg)
      .map((x) => ({ enrollment_id: x.r.enrollment_id, name: x.r.name, message: x.msg as string }))
    if (bad.length) return fail(bad, bad[0].message)
    const records = sheet.students
      .filter((r) => (scores[r.enrollment_id] ?? '').trim() !== '')
      .map((r) => ({ enrollment_id: r.enrollment_id, score: Number(scores[r.enrollment_id]), remark: (remarks[r.enrollment_id] ?? '').trim() || null }))
    if (records.length === 0) {
      setBanner('Enter at least one score to save.')
      return
    }
    setBusy(true)
    try {
      const next = await gradesApi.save(sheet.class_id, { term_id: sheet.term.id, title: sheet.title, records })
      fill(next)
      setSaved(`Grades saved for ${next.class_name}, ${next.term.name}, ${next.title}.`)
    } catch (e) {
      if (e instanceof ApiError && e.code === 'invalid_score' && e.rows?.length) fail(e.rows)
      else setBanner(messageOf(e))
    } finally {
      setBusy(false)
    }
  }

  if (loadError) return <Alert>{loadError}</Alert>
  if (!classes || !terms) return <Spinner label="Loading your classes" />
  if (classes.length === 0)
    return (
      <div className="max-w-2xl space-y-2">
        <h1 className="text-xl font-semibold">Grades</h1>
        <p className="rounded-lg border border-line bg-surface p-4 text-sm text-muted">You have no active class to grade. The Academy Admin assigns classes to tutors.</p>
      </div>
    )
  if (terms.length === 0)
    return (
      <div className="max-w-2xl space-y-2">
        <h1 className="text-xl font-semibold">Grades</h1>
        <p className="rounded-lg border border-line bg-surface p-4 text-sm text-muted">Your academy has no term yet. Ask the Academy Admin to add a term (Terms page), then grades can be entered.</p>
      </div>
    )

  return (
    <div className="max-w-3xl space-y-4">
      <h1 className="text-xl font-semibold">Grades</h1>
      <div className="grid gap-3 sm:grid-cols-3">
        <Select id="g-class" label="Class" value={classId} onChange={setClassId}>
          <option value="">Choose a class</option>
          {classes.map((c) => (
            <option key={c.id} value={c.id}>
              {c.name} ({c.code})
            </option>
          ))}
        </Select>
        <Select id="g-term" label="Term" value={termId} onChange={setTermId}>
          {terms.map((t) => (
            <option key={t.id} value={t.id}>
              {t.name}
              {t.is_current ? ' (current)' : ''}
            </option>
          ))}
        </Select>
        <Select id="g-title" label="Assessment" value={pick} onChange={choosePick}>
          {[...new Set([DEFAULT_TITLE, ...(sheet?.titles ?? []), title])].map((t) => (
            <option key={t} value={t}>
              {t}
            </option>
          ))}
          <option value={NEW}>+ New assessment</option>
        </Select>
      </div>
      {pick === NEW && (
        <form onSubmit={useNewName} className="flex flex-wrap items-end gap-3" aria-label="New assessment">
          <div className="min-w-0 flex-1">
            <Field label="Assessment name" value={newName} maxLength={60} hint="For example Test 1 or Final exam." onChange={(e) => setNewName(e.target.value)} />
          </div>
          <Button type="submit" variant="secondary">
            Use this name
          </Button>
        </form>
      )}
      {!classId && <p className="text-sm text-muted">Choose a class to see its students.</p>}
      {classId && sheetError && (
        <div className="space-y-3">
          <Alert>{sheetError}</Alert>
          <Button variant="secondary" onClick={loadSheet}>Try again</Button>
        </div>
      )}
      {classId && !sheetError && !sheet && <Spinner label="Loading students" />}
      {sheet && (
        <form onSubmit={save} noValidate aria-label="Grade entry" className="space-y-3">
          <h2 className="text-base font-semibold">
            {sheet.class_name} - {sheet.term.name} - {sheet.title}
          </h2>
          <p className="text-xs text-muted">
            Term runs {niceDate(sheet.term.start_date)} to {niceDate(sheet.term.end_date)}. A saved grade is never overwritten: a change adds a new row and the old value stays in the student's history.
          </p>
          {banner && (
            <div ref={bannerRef} tabIndex={-1} className="outline-none">
              <Alert>{banner}</Alert>
            </div>
          )}
          {saved && <Alert tone="success">{saved}</Alert>}
          {sheet.students.length === 0 ? (
            <p className="rounded-lg border border-dashed border-control bg-surface p-4 text-sm text-muted">No student is enrolled in this class during this term.</p>
          ) : (
            <>
              <div aria-hidden="true" className="hidden grid-cols-[minmax(0,2fr)_8rem_minmax(0,3fr)] gap-3 px-3 text-xs font-medium text-muted md:grid">
                <span>Student</span>
                <span>Score</span>
                <span>Remark</span>
              </div>
              <ul aria-label="Students" className="space-y-2">
                {sheet.students.map((r) => {
                  const err = rowErrors[r.enrollment_id]
                  return (
                    <li key={r.enrollment_id} className={`grid gap-2 rounded-card border bg-surface p-3 md:grid-cols-[minmax(0,2fr)_8rem_minmax(0,3fr)] md:items-start md:gap-3 ${err ? 'border-danger' : 'border-line'}`}>
                      <Link to={`/teacher/grades/students/${r.student_id}`} className="tap-link text-sm font-medium break-words text-brand-600 underline" aria-label={`Grade history of ${r.name}`}>
                        {r.name}
                      </Link>
                      <div className="space-y-1">
                        <label htmlFor={`s-${r.enrollment_id}`} className="block text-xs text-muted md:sr-only">
                          Score for {r.name}
                        </label>
                        <input
                          id={`s-${r.enrollment_id}`}
                          inputMode="decimal"
                          value={scores[r.enrollment_id] ?? ''}
                          onChange={(e) => setScores({ ...scores, [r.enrollment_id]: e.target.value })}
                          aria-invalid={!!err}
                          aria-describedby={err ? `s-${r.enrollment_id}-err` : undefined}
                          className={`block w-full rounded-lg border bg-surface px-3 py-2.5 text-sm ${err ? 'border-danger' : 'border-control'}`}
                        />
                        {err && (
                          <p id={`s-${r.enrollment_id}-err`} className="text-xs text-danger">
                            {err}
                          </p>
                        )}
                      </div>
                      <div className="space-y-1">
                        <label htmlFor={`r-${r.enrollment_id}`} className="block text-xs text-muted md:sr-only">
                          Remark for {r.name}
                        </label>
                        <input
                          id={`r-${r.enrollment_id}`}
                          value={remarks[r.enrollment_id] ?? ''}
                          maxLength={500}
                          onChange={(e) => setRemarks({ ...remarks, [r.enrollment_id]: e.target.value })}
                          className="block w-full rounded-lg border border-control bg-surface px-3 py-2.5 text-sm"
                        />
                      </div>
                    </li>
                  )
                })}
              </ul>
              <Button type="submit" loading={busy}>
                Save Grades
              </Button>
            </>
          )}
        </form>
      )}
    </div>
  )
}
