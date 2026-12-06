/** Admin menu entries after Dashboard, in menu order. `path` is relative to /admin. */
export const ADMIN_PAGES = [
  { path: 'classes', label: 'Classes', about: 'Creating classes, assigning tutors and building the weekly schedule.' },
  { path: 'enrollment', label: 'Enrollment', about: 'Enrolling and transferring students.' },
  { path: 'terms', label: 'Terms', about: 'Creating and editing the academy terms.' },
  { path: 'grades', label: 'Grade History', about: 'Every grade saved for a student, earlier values included.' },
  { path: 'fees', label: 'Fee Structures & Invoices', about: 'Fee structures, invoices and payment status.' },
  { path: 'reports', label: 'Reports', about: 'Attendance, grade and revenue reports.' },
  { path: 'notifications', label: 'Notifications', about: 'Delivery status of reminders and alerts.' },
  { path: 'join-requests', label: 'Join Requests', about: 'Approving or rejecting tutor sign-ups and showing your academy code.' },
  { path: 'audit', label: 'Settings & Audit Trail', about: 'Academy settings and who changed what, and when.' },
  { path: 'users', label: 'Users & Invitations', about: 'Inviting tutors, parents and students.' },
] as const
