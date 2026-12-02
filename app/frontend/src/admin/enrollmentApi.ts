// Typed wrappers for students and enrollment (contract 12.4).
import { api } from '../api/client'

export interface Enrollment {
  id: number
  class_id: number
  class_name: string
  subject: string
  class_active: boolean
  student_user_id: number
  student_name: string
  start_date: string
  end_date: string | null
  status: 'Active' | 'Ended' | 'Upcoming'
  present_count: number
  absent_count: number
  transferred_from_id: number | null
  transferred_to_id: number | null
}

export interface StudentRow {
  id: number
  full_name: string
  email: string
}

export const enrollmentApi = {
  list: () => api<{ enrollments: Enrollment[] }>('/admin/enrollments'),
  students: () => api<{ students: StudentRow[] }>('/admin/students'),
  enroll: (body: { class_id: number; student_user_id: number; start_date: string; end_date?: string }) =>
    api<Enrollment>('/admin/enrollments', { body }),
  transfer: (id: number, body: { new_class_id: number; transfer_date: string }) =>
    api<{ ended: Enrollment; created: Enrollment }>(`/admin/enrollments/${id}/transfer`, { body }),
}

/** 2026-10-15 -> "15 Oct 2026". Dates stay plain text so no time zone can move them. */
export function niceDate(iso: string): string {
  const [y, m, d] = iso.split('-')
  const M = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
  return `${Number(d)} ${M[Number(m) - 1] ?? m} ${y}`
}
