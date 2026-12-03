// Student dashboard (S2-11, FR-5.2, FR-5.4, FR-5.5, screens 43, 44, 46, 47).
// PROPOSED shape: the endpoint is the Product Owner's and is not built yet (Sprint 2 Day 5). The page is written against this
// proposal and tested with mocks only; it has never talked to a real server. Dates are 'YYYY-MM-DD', times 'HH:MM'.
import { api } from '../api/client'

export interface StudentDashboard {
  student: { id: number; full_name: string }
  attendance: { present: number; absent: number; percent: number | null }
  /** Newest first, every enrollment including ended ones (read-only, FR-5.5). */
  history: { date: string; class_name: string; status: 'present' | 'absent' }[]
  /** Sessions of enrollments that have not ended, soonest first. */
  upcoming: { date: string; start: string; end: string; class_name: string; room: string | null }[]
  amount_due: { amount: string; currency: string; unpaid_invoices: number }
  latest_grade: { score: number; class_name: string; term_name: string } | null
  enrollments: { id: number; class_name: string; subject: string; start_date: string; end_date: string | null; status: 'Active' | 'Ended' | 'Upcoming' }[]
}

export const studentApi = {
  dashboard: () => api<StudentDashboard>('/student/dashboard'),
}
