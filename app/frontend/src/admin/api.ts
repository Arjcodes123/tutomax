// Typed wrappers for the Academy Admin endpoints (contract 12.1).
import { api } from '../api/client'

export interface AdminDashboardData {
  academy_name: string
  active_classes: number
  enrolled_students: number
  pending_join_requests: number
}

export const adminApi = {
  dashboard: () => api<AdminDashboardData>('/admin/dashboard'),
}
