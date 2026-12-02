// Typed wrappers for classes and tutors (contract 12.3).
import { api } from '../api/client'

export interface Slot {
  weekday: number // Monday = 0
  start: string
  end: string
}

export interface SessionsChanged {
  created: number
  updated: number
  removed: number
  kept: number
}

export interface AdminClass {
  id: number
  name: string
  subject: string
  code: string
  room: string | null
  start_date: string
  end_date: string | null
  is_active: boolean
  tutor: { id: number; full_name: string }
  schedule: Slot[]
  enrolled_count: number
}

export interface Tutor {
  id: number
  full_name: string
  email: string
  subjects: string[]
  linkedin_url: string | null
}

export interface ClassBody {
  name: string
  subject: string
  code: string
  room: string | null
  start_date: string
  end_date: string | null
  tutor_user_id: number
}

export const classesApi = {
  list: () => api<{ classes: AdminClass[] }>('/admin/classes'),
  get: (id: string) => api<AdminClass>(`/admin/classes/${id}`),
  tutors: () => api<{ tutors: Tutor[] }>('/admin/tutors'),
  create: (body: ClassBody) => api<AdminClass>('/admin/classes', { body }),
  update: (id: number, body: ClassBody) => api<AdminClass>(`/admin/classes/${id}`, { method: 'PUT', body }),
  setSchedule: (id: number, slots: Slot[]) =>
    api<AdminClass & { sessions_changed: SessionsChanged }>(`/admin/classes/${id}/schedule`, { method: 'PUT', body: { slots } }),
  setSubjects: (tutorId: number, subjects: string[]) =>
    api<Tutor>(`/admin/tutors/${tutorId}/subjects`, { method: 'PUT', body: { subjects } }),
  deactivate: (id: number) => api<AdminClass>(`/admin/classes/${id}/deactivate`, { method: 'POST' }),
}

const DAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']

export const scheduleText = (slots: Slot[]) =>
  slots.length ? slots.map((s) => `${DAYS[s.weekday]} ${s.start} to ${s.end}`).join(', ') : 'No weekly schedule yet'
