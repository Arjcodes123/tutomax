import { api } from './client'
import type { Role } from '../lib/roles'

// Shapes per docs/api-contract.md v0.1 section 2.
export interface User {
  id: number
  email: string
  full_name: string
  role: Role
  academy_id: number | null
  academy_name?: string | null
  email_verified?: boolean
  idle_timeout_minutes?: number
}

export interface LoginResult {
  user: User
  redirect_to: string
}

export const authApi = {
  me: () => api<User>('/auth/me', { silent: true }),
  login: (email: string, password: string) =>
    api<LoginResult>('/auth/login', { body: { email, password }, silent: true }),
  logout: () => api('/auth/logout', { method: 'POST', silent: true }),
}

// ---- S1-11: invitations, OTP, forgot/reset (contract sections 3-5) ----
export interface InvitationInfo {
  full_name: string
  email: string
  role: Role
  academy_name: string
  invited_by_name?: string | null
}

export interface OtpVerifyResult {
  verified: boolean
  user?: User
  redirect_to?: string
}

export const flowApi = {
  getInvitation: (token: string) =>
    api<InvitationInfo>(`/invitations/${encodeURIComponent(token)}`, { silent: true }),
  acceptInvitation: (token: string, password: string, confirm_password: string) =>
    api<{ email: string; otp_required: boolean }>(`/invitations/${encodeURIComponent(token)}/accept`, {
      body: { password, confirm_password },
      silent: true,
    }),
  verifyOtp: (email: string, code: string) =>
    api<OtpVerifyResult>('/otp/verify', { body: { email, code }, silent: true }),
  resendOtp: (email: string) =>
    api<{ resend_available_in_seconds: number }>('/otp/resend', { body: { email }, silent: true }),
  forgotPassword: (email: string) =>
    api<{ message: string }>('/auth/forgot-password', { body: { email }, silent: true }),
  checkResetToken: (token: string) =>
    api<{ valid: boolean }>(`/auth/reset-password/${encodeURIComponent(token)}`, { silent: true }),
  resetPassword: (token: string, password: string, confirm_password: string) =>
    api<{ message: string }>('/auth/reset-password', { body: { token, password, confirm_password }, silent: true }),
}
