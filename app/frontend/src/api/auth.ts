import { api } from './client'
import type { Role } from '../lib/roles'

// Shapes per docs/api-contract.md section 2.
export type UserStatus = 'active' | 'pending'

export interface User {
  id: number
  email: string
  full_name: string
  role: Role
  /** v0.7 (contract 2.7). A missing value is treated as active. */
  status?: UserStatus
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
  /** Same call with the global handlers on, so an ended session goes to /login or screen 07 (waiting page). */
  recheck: () => api<User>('/auth/me'),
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

/** CR-01 tutor sign-up (contract 10.1). There is deliberately no role field. */
export interface TutorSignup {
  full_name: string
  email: string
  password: string
  confirm_password: string
  linkedin_url: string
  academy_code: string
}

export interface OtpVerifyResult {
  verified: boolean
  user?: User
  redirect_to?: string
}

export const flowApi = {
  getInvitation: (token: string) =>
    api<InvitationInfo>(`/invitations/${encodeURIComponent(token)}`, { silent: true }),
  acceptInvitation: (token: string, password: string, confirm_password: string, linkedin_url?: string) =>
    api<{ email: string; otp_required: boolean; email_sent?: boolean }>(`/invitations/${encodeURIComponent(token)}/accept`, {
      body: { password, confirm_password, linkedin_url }, // undefined (not a tutor) is left out of the JSON
      silent: true,
    }),
  signupTutor: (body: TutorSignup) =>
    api<{ email: string; otp_required: boolean; message: string }>('/signup/tutor', { body, silent: true }),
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
