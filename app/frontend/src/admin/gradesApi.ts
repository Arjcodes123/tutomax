// Terms, grade history and student detail for the Academy Admin (contract 15.2, 15.4, 12.4, 12.5).
import { api } from '../api/client'
import type { GradeHistoryRow } from './GradeHistoryTable'
import type { Enrollment } from './enrollmentApi'

export interface Term {
  id: number
  name: string
  start_date: string
  end_date: string
  is_current: boolean
}
export interface TermBody {
  name: string
  start_date: string
  end_date: string
}

export interface InvoiceRow {
  id: number
  number: string
  status: 'paid' | 'unpaid' | 'overdue'
  total: string
  due_date: string
  period_start: string
  period_end: string
  class_name: string | null
  description: string
  currency: string
}

export interface StudentDetail {
  student: { id: number; full_name: string; email: string; is_active: boolean }
  status: 'Active' | 'Upcoming' | 'Ended' | 'Not enrolled' | 'Account off'
  attendance: { present: number; absent: number; percent: number | null }
  history: { date: string; class_name: string; status: 'present' | 'absent'; term_name: string | null }[]
  history_truncated: boolean
  enrollments: Enrollment[]
  latest_grade: { score: number; class_name: string; term_name: string } | null
  grades: GradeHistoryRow[]
  invoices: { currency: string; amount_owed: string; list: InvoiceRow[] }
}

export const gradesApi = {
  terms: () => api<{ terms: Term[] }>('/terms'),
  createTerm: (body: TermBody) => api<Term>('/admin/terms', { body }),
  updateTerm: (id: number, body: TermBody) => api<Term>(`/admin/terms/${id}`, { method: 'PUT', body }),
  history: (studentId: number) => api<{ student: { id: number; full_name: string }; grades: GradeHistoryRow[] }>(`/admin/grades?student_user_id=${studentId}`),
  student: (id: string | number) => api<StudentDetail>(`/admin/students/${id}`),
  leave: (id: number, leave_date: string) =>
    api<{ student_id: number; leave_date: string; enrollments_ended: number; amount_owed: string; currency: string }>(`/admin/students/${id}/leave`, {
      body: { leave_date },
    }),
}
