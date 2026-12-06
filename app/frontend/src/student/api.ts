// Student dashboard (S2-11, FR-5.2, FR-5.4, FR-5.5, screens 43, 44, 46, 47).
// Contract section 19 (Qurat ul Ain, built Day 7, `app/student/`). Dates are 'YYYY-MM-DD', times 'HH:MM'.
import { api } from '../api/client'

export interface StudentDashboard {
  student: { id: number; full_name: string }
  attendance: { present: number; absent: number; percent: number | null }
  /** Newest first, every enrollment including ended ones (read-only, FR-5.5). */
  history: { date: string; class_name: string; status: 'present' | 'absent'; term_name?: string | null }[]
  /** Today and the next 13 days, soonest first; nothing after an enrollment's end date. */
  upcoming: { date: string; start: string; end: string; class_name: string; room: string | null }[]
  amount_due: { amount: string; currency: string; unpaid_invoices: number }
  latest_grade: { score: number; class_name: string; term_name: string } | null
  enrollments: { id: number; class_name: string; subject: string; start_date: string; end_date: string | null; status: 'Active' | 'Ended' | 'Upcoming' }[]
}

export const studentApi = {
  dashboard: () => api<StudentDashboard>('/student/dashboard'),
}
