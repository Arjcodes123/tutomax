// Typed wrappers for the real /api/tutor/* endpoints (contract section 6, v0.5).
import { api } from '../api/client'

export interface ScheduleSession {
  id: number
  class_id: number
  class_name: string
  subject: string
  date: string // YYYY-MM-DD
  start_time: string // HH:MM
  end_time: string
  room: string | null
  status: 'scheduled' | 'cancelled'
  student_count: number
}

export interface Schedule {
  week_start: string
  week_end: string
  tutor: { id: number; name: string }
  sessions: ScheduleSession[]
}

export interface RosterEntry {
  enrollment_id: number
  student_id: number
  name: string
  enrollment_status: 'Active' | 'Ended' | 'Upcoming'
  start_date: string | null
  end_date: string | null
}

export interface SessionDetailData extends Omit<ScheduleSession, 'student_count'> {
  class_active: boolean
  roster: RosterEntry[]
}

export interface Summary {
  date: string
  tutor_name: string
  sessions_today: number
  sessions_this_week: number
  active_classes: number
  active_students: number
  next_session: { id: number; class_name: string; date: string; start_time: string; room: string | null } | null
}

export type Mark = 'present' | 'absent'

export interface AttendanceRecord {
  student_id: number
  name: string
  status: Mark | null // null = not marked yet
}

export interface AttendanceData {
  session_id: number
  class_name: string
  date: string
  start_time: string
  status: 'scheduled' | 'cancelled'
  class_active: boolean
  submitted: boolean
  present: number
  absent: number
  total: number
  records: AttendanceRecord[]
}

export const teacherApi = {
  schedule: (weekStart?: string) => api<Schedule>(`/tutor/schedule${weekStart ? `?week_start=${weekStart}` : ''}`),
  session: (id: string | number) => api<SessionDetailData>(`/tutor/sessions/${id}`),
  // `today` is the demo date (?today=YYYY-MM-DD in the page URL); without it the server date is used.
  // skipForbidden: a 403 here is screen 37 (shown in place), not the generic Access denied page. A 401 still goes to the global session handler.
  attendance: (id: string | number) => api<AttendanceData>(`/tutor/sessions/${id}/attendance`, { skipForbidden: true }),
  submitAttendance: (id: string | number, records: { student_id: number; status: Mark; was?: Mark | null }[], today?: string) =>
    api<AttendanceData>(`/tutor/sessions/${id}/attendance${today ? `?today=${today}` : ''}`, {
      method: 'PUT',
      body: { records },
      skipForbidden: true,
    }),
  summary: (today?: string) => api<Summary>(`/tutor/dashboard${today ? `?today=${today}` : ''}`),
}
