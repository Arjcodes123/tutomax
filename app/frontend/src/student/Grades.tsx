import { useEffect, useState } from 'react'
import { GradeHistoryTable, type GradeHistoryRow } from '../admin/GradeHistoryTable'
import { ApiError } from '../api/client'
import { Alert, Spinner } from '../components/ui'
import { usePageTitle } from '../lib/a11y'
import { api } from '../api/client'
import { PayerMenu } from './Menu'

/** Screen 45: /home/grades. The student's own grades, every term, earlier values marked "Replaced" (FR-3.5, FR-5.5). */
export function StudentGradesPage() {
  usePageTitle('My grades')
  const [data, setData] = useState<{ name: string; rows: GradeHistoryRow[] } | null>(null)
  const [error, setError] = useState<string | null>(null)
  useEffect(() => {
    api<{ student: { full_name: string }; grades: GradeHistoryRow[] }>('/student/grades').then(
      (r) => setData({ name: r.student.full_name, rows: r.grades }),
      (e) => setError(e instanceof ApiError ? e.message : 'Something went wrong. Please try again.'),
    )
  }, [])
  return (
    <div className="space-y-4">
      <PayerMenu />
      <h1 className="text-xl font-semibold">My Grades</h1>
      {error && <Alert>{error}</Alert>}
      {!data && !error && <Spinner label="Loading grades..." />}
      {data && <GradeHistoryTable rows={data.rows} showWho={false} label={`Grades of ${data.name}`} />}
    </div>
  )
}
