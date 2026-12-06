// Alerts of a student or parent (S2-19, FR-6.1 to 6.3, screens 52 and 53). Contract section 23 (Javeria, round 2).
// Only messages the mail service accepted are listed ("sent"); the person reads them in the app as well.
import { api } from '../api/client'

export interface AlertRow {
  id: number
  event_type: string
  /** "Fee due soon", "Attendance alert", "Report ready"... */
  label: string
  /** One sentence about it; falls back to the label on the server. Never an address. */
  message: string
  /** Where it leads inside the app, or null. */
  link: string | null
  status: string
  created_at: string
  sent_at: string | null
  read: boolean
  read_at: string | null
}

export interface AlertList {
  total: number
  unread: number
  notifications: AlertRow[]
}

export const alertsApi = {
  list: (limit = 50, offset = 0) => api<AlertList>(`/me/notifications?limit=${limit}&offset=${offset}`),
  unread: () => api<{ unread: number }>('/me/notifications/unread-count'),
  markRead: (id: number) => api<AlertRow>(`/me/notifications/${id}/read`, { method: 'POST' }),
  markAll: () => api<{ marked: number }>('/me/notifications/read-all', { method: 'POST' }),
}
