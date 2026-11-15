// Role strings and landing routes per docs/api-contract.md v0.1 (login redirect_to).
export type Role = 'academy_admin' | 'tutor' | 'parent' | 'student' | 'platform_admin'

export const ROLE_HOME: Record<Role, string> = {
  tutor: '/teacher/dashboard',
  academy_admin: '/admin/dashboard', // Sprint 2
  parent: '/home', // Sprint 2
  student: '/home', // Sprint 2
  platform_admin: '/platform', // later
}

export const ROLE_LABEL: Record<Role, string> = {
  tutor: 'Tutor',
  academy_admin: 'Academy Admin',
  parent: 'Parent',
  student: 'Student',
  platform_admin: 'Platform Admin',
}
