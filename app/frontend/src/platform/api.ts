// Typed wrappers for /api/platform/* (contract section 9).
import { api } from '../api/client'

export type AdminState = 'joined' | 'invited' | 'invite_expired'

export interface Academy {
  id: number
  name: string
  currency: string
  tax_rate: number
  join_code: string
  is_active: boolean
  created_at: string
}

export interface FirstAdmin {
  full_name: string
  email: string
  state: AdminState
}

export interface AcademyRow extends Academy {
  user_count: number
  admin: FirstAdmin | null
}

export interface AcademyDetail extends AcademyRow {
  class_count: number
  student_count: number
  tutor_count: number
}

export interface AdminInvitation {
  id: number
  email: string
  full_name: string
  expires_at: string
}

export interface OnboardBody {
  name: string
  currency: string
  tax_rate: string // sent as text so 16.50 is not changed by floating point; the API reads it as a decimal
  admin_email: string
  admin_full_name: string
}

export interface InviteResult {
  admin_invitation: AdminInvitation
  invitation_email_sent: boolean
}

export const platformApi = {
  list: () => api<{ academies: AcademyRow[] }>('/platform/academies'),
  detail: (id: string) => api<AcademyDetail>(`/platform/academies/${encodeURIComponent(id)}`),
  onboard: (body: OnboardBody) => api<InviteResult & { academy: Academy }>('/platform/academies', { body }),
  setActive: (id: number, active: boolean) =>
    api<Academy>(`/platform/academies/${id}/${active ? 'reactivate' : 'suspend'}`, { method: 'POST' }),
  resendAdmin: (id: number, body: { email: string; full_name: string }) =>
    api<InviteResult>(`/platform/academies/${id}/admin-invitation`, { body }),
}
