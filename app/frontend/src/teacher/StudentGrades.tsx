import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { GradeHistoryTable, type GradeHistoryRow } from '../admin/GradeHistoryTable'
import { ApiError } from '../api/client'
import { Alert, Spinner } from '../components/ui'
import { usePageTitle } from '../lib/a11y'
import { gradesApi } from './gradesApi'

/** Screen 40: /teacher/grades/students/:studentId. Only the rows of the tutor's own classes (FR-3.3, FR-3.5). */
export function StudentGrades() {
  const { studentId } = useParams()
  const [data, setData] = useState<{ name: string; rows: GradeHistoryRow[] } | null>(null)
  const [error, setError] = useState<string | null>(null)
  usePageTitle(data ? `${data.name} grade history` : 'Grade history')
  useEffect(() => {
    if (!studentId || !/^[1-9]\d{0,8}$/.test(studentId)) {
      setError('We could not find that student.')
      return
    }
    gradesApi.history(studentId).then(
      (r) => setData({ name: r.student.full_name, rows: r.grades }),
      (e) => setError(e instanceof ApiError && e.status === 403 ? "You can only see students of your own classes." : e instanceof ApiError ? e.message : 'Something went wrong.'),
    )
  }, [studentId])

  return (
    <div className="max-w-3xl space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-xl font-semibold">{data ? `${data.name} - Grade History` : 'Grade History'}</h1>
        <Link to="/teacher/grades" className="tap-link text-sm text-brand-600 underline">
          Back to Grades
        </Link>
      </div>
      {error && <Alert>{error}</Alert>}
      {!data && !error && <Spinner label="Loading grade history" />}
      {data && (
        <>
          <p className="text-sm text-muted">Grades are kept per term, not overwritten. Earlier terms and earlier values stay visible. Only your own classes are shown.</p>
          <GradeHistoryTable rows={data.rows} label={`Grade history of ${data.name}`} />
        </>
      )}
    </div>
  )
}
