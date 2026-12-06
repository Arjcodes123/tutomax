import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { ApiError } from '../api/client'
import { Alert, Spinner } from '../components/ui'
import { usePageTitle } from '../lib/a11y'
import { enrollmentApi, type StudentRow } from './enrollmentApi'
import { gradesApi } from './gradesApi'
import type { GradeHistoryRow } from './GradeHistoryTable'
import { GradeHistoryTable } from './GradeHistoryTable'

const messageOf = (e: unknown) => (e instanceof ApiError ? e.message : 'Something went wrong. Please try again.')

/** /admin/grades: pick a student, read every grade ever saved for them (FR-3.5, screens 40 and 45 for the admin). */
export function AdminGrades() {
  usePageTitle('Grade history')
  const [students, setStudents] = useState<StudentRow[] | null>(null)
  const [chosen, setChosen] = useState('')
  const [rows, setRows] = useState<GradeHistoryRow[] | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    enrollmentApi.students().then(
      (r) => setStudents(r.students),
      (e) => setError(messageOf(e)),
    )
  }, [])

  function choose(id: string) {
    setChosen(id)
    setRows(null)
    setError(null)
    if (!id) return
    gradesApi.history(Number(id)).then(
      (r) => id === String(r.student.id) && setRows(r.grades),
      (e) => setError(messageOf(e)),
    )
  }

  const name = students?.find((s) => String(s.id) === chosen)?.full_name

  return (
    <div className="space-y-4">
      <h1 className="text-xl font-semibold">Grade History</h1>
      <p className="text-sm text-muted">Grades are never overwritten. A change adds a row, and earlier values stay visible here.</p>
      {error && <Alert>{error}</Alert>}
      {!students && !error && <Spinner label="Loading students..." />}
      {students && students.length === 0 && <p className="text-sm">There is no active student yet.</p>}
      {students && students.length > 0 && (
        <div className="max-w-md space-y-1">
          <label htmlFor="grade-student" className="block text-sm font-medium text-ink">
            Student
          </label>
          <select id="grade-student" value={chosen} onChange={(e) => choose(e.target.value)} className="block w-full rounded-lg border border-control bg-surface px-3 py-2.5 text-sm">
            <option value="">Choose a student</option>
            {students.map((s) => (
              <option key={s.id} value={s.id}>
                {s.full_name} ({s.email})
              </option>
            ))}
          </select>
        </div>
      )}
      {chosen && !rows && !error && <Spinner label="Loading grades..." />}
      {chosen && rows && name && (
        <div className="space-y-3">
          <h2 className="text-base font-semibold">{name} - Grade History</h2>
          <GradeHistoryTable rows={rows} label={`Grade history of ${name}`} />
          <Link to={`/admin/enrollment/students/${chosen}`} className="tap-link text-sm text-brand-600 underline">
            Open the student's full record
          </Link>
        </div>
      )}
    </div>
  )
}
