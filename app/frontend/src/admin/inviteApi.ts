// Invitations from the admin side (contract 3.1 built, 12.2 list and resend: outline until Javeria's API lands, S2-08).
import { api } from '../api/client'

export type InviteRole = 'tutor' | 'parent' | 'student'

export interface InviteResult {
  id: number
  email: string
  role: InviteRole
  expires_at: string
  email_sent: boolean
}

export interface PendingInvite {
  id: number
  email: string
  full_name: string
  role: InviteRole
  created_at: string
  expires_at: string
  state: 'open' | 'expired'
}

export const inviteApi = {
  create: (body: { email: string; full_name: string; role: InviteRole }) =>
    api<InviteResult>('/invitations', { body }),
  list: () => api<{ invitations: PendingInvite[] }>('/invitations'),
  resend: (id: number) => api<InviteResult>(`/invitations/${id}/resend`, { method: 'POST' }),
}
