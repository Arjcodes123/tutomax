// Join requests and the academy code (contract 11, S2-07). Academy Admin only, always the admin's own academy.
import { api } from '../api/client'

export interface JoinRequest {
  id: number
  full_name: string
  email: string
  /** Stored profile address (contract 10.2). */
  linkedin_url: string | null
  requested_at: string
}

export const joinApi = {
  list: () => api<{ requests: JoinRequest[] }>('/join-requests'),
  approve: (id: number) =>
    api<{ id: number; status: string; email_sent: boolean }>(`/join-requests/${id}/approve`, { method: 'POST' }),
  reject: (id: number) => api<null>(`/join-requests/${id}/reject`, { method: 'POST' }),
  code: () => api<{ join_code: string }>('/join-requests/code'),
  regenerate: () => api<{ join_code: string }>('/join-requests/code/regenerate', { method: 'POST' }),
}
