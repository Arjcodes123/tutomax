// Typed wrappers for grade entry and history (contract 15.3, 15.4; terms 15.2).
import { api } from '../api/client'
import type { GradeHistoryRow } from '../admin/GradeHistoryTable'

export interface TermInfo {
  id: number
  name: string
  start_date: string
  end_date: string
  is_current: boolean
}
export interface TutorClass {
  id: number
  name: string
  subject: string
  code: string
  is_active: boolean
}
export interface GradeRow {
  enrollment_id: number
  student_id: number
  name: string
  grade: { score: number; remark: string | null; recorded_at: string } | null
}
export interface GradeSheet {
  class_id: number
  class_name: string
  term: TermInfo
  title: string
  titles: string[]
  students: GradeRow[]
}

export const gradesApi = {
  terms: () => api<{ terms: TermInfo[] }>('/terms'),
  classes: () => api<{ classes: TutorClass[] }>('/tutor/classes'),
  sheet: (classId: number, termId: number, title: string) =>
    api<GradeSheet>(`/tutor/classes/${classId}/grades?term_id=${termId}&title=${encodeURIComponent(title)}`, { skipForbidden: true }),
  save: (classId: number, body: { term_id: number; title: string; records: { enrollment_id: number; score: number; remark: string | null }[] }) =>
    api<GradeSheet>(`/tutor/classes/${classId}/grades`, { method: 'PUT', body, skipForbidden: true }),
  history: (studentId: string | number) =>
    api<{ student: { id: number; full_name: string }; grades: GradeHistoryRow[] }>(`/tutor/students/${studentId}/grades`, { skipForbidden: true }),
}
