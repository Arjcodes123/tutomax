// Delivery status of notifications and the demo email preview (contract 21 and 22). Academy Admin only.
import { api } from '../api/client'

export type NotifyStatus = 'sent' | 'failed' | 'pending'

export interface NotificationRow {
  id: number
  event_type: string
  event_label: string
  channel: string
  status: NotifyStatus
  recipient: { id: number; full_name: string; email: string }
  reference: string
  attempts: number
  last_error: string | null
  created_at: string
  sent_at: string | null
  last_attempt_at: string | null
  can_retry: boolean
}

export interface NotificationList {
  total: number
  counts: Record<NotifyStatus, number>
  event_types: { value: string; label: string }[]
  notifications: NotificationRow[]
}

export interface OutboxMessage {
  id: string
  created_at: string
  kind: string
  kind_label: string
  to: string
  subject: string
  body_text: string
  links: { url: string; path: string }[]
}

export interface Outbox {
  backend: string
  enabled: boolean
  note: string | null
  brevo: { key_set: boolean; sender_set: boolean }
  total: number
  kinds: string[]
  messages: OutboxMessage[]
}

const qs = (p: Record<string, string | number | undefined>) => {
  const s = new URLSearchParams()
  Object.entries(p).forEach(([k, v]) => v !== undefined && v !== '' && s.set(k, String(v)))
  const t = s.toString()
  return t ? `?${t}` : ''
}

export const notificationsApi = {
  list: (status?: string, eventType?: string) =>
    api<NotificationList>(`/admin/notifications${qs({ status, event_type: eventType })}`),
  retry: (id: number) => api<NotificationRow>(`/admin/notifications/${id}/retry`, { method: 'POST' }),
  outbox: (kind?: string, to?: string) => api<Outbox>(`/email/outbox${qs({ kind, to, limit: 100 })}`),
}
