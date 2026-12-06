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

// Users across academies and the system health view (contract 25, S2-22).
export interface PlatformUser {
  id: number
  full_name: string
  email: string
  role: 'platform_admin' | 'academy_admin' | 'tutor' | 'student' | 'parent'
  status: 'active' | 'pending'
  is_active: boolean
  email_verified: boolean
  academy_id: number | null
  academy_name: string | null
  last_login_at: string | null
  created_at: string
}

export interface UserPage {
  total: number
  limit: number
  offset: number
  users: PlatformUser[]
}

export interface UserFilter {
  q: string
  role: '' | PlatformUser['role']
  status: '' | 'active' | 'pending' | 'deactivated'
  academy_id: string
}

export interface HealthCheck {
  name: string
  ok: boolean
  detail: string
}

export interface Health {
  status: 'ok' | 'attention'
  checked_at: string
  version: string
  checks: HealthCheck[]
  counts: Record<string, number>
  users_by_role: Record<string, number>
}

export const USER_PAGE = 25

export function userQuery(f: UserFilter, offset: number): string {
  const p = new URLSearchParams({ limit: String(USER_PAGE), offset: String(offset) })
  if (f.q.trim()) p.set('q', f.q.trim())
  if (f.role) p.set('role', f.role)
  if (f.status) p.set('status', f.status)
  if (/^\d+$/.test(f.academy_id.trim())) p.set('academy_id', f.academy_id.trim())
  return p.toString()
}

export const platformUsersApi = {
  users: (f: UserFilter, offset = 0) => api<UserPage>(`/platform/users?${userQuery(f, offset)}`),
  health: () => api<Health>('/platform/health'),
}
