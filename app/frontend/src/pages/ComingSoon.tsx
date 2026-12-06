import { Link, NavLink } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'
import { usePageTitle } from '../lib/a11y'
import { ROLE_LABEL, type Role } from '../lib/roles'

interface MenuItem {
  label: string
  to?: string // only the landing item is a real link
}

// Menus copied from the wireframes: admin 11-32, parent/student 43 onwards, platform admin 56.
const MENU: Record<Exclude<Role, 'tutor'>, MenuItem[]> = {
  academy_admin: [
    { label: 'Dashboard', to: '/admin/dashboard' },
    { label: 'Classes' },
    { label: 'Enrollment' },
    { label: 'Fee Structures & Invoices' },
    { label: 'Reports' },
    { label: 'Notifications' },
  ],
  parent: [{ label: 'Home', to: '/home' }, { label: 'Fees', to: '/home/fees' }, { label: 'Alerts' }],
  student: [{ label: 'Home', to: '/home' }, { label: 'Fees' }, { label: 'Alerts' }],
  platform_admin: [
    { label: 'Academies', to: '/platform' },
    { label: 'Users' },
    { label: 'System Health' },
    { label: 'Audit Trail' },
  ],
}

const TITLE: Record<Exclude<Role, 'tutor'>, string> = {
  academy_admin: 'Academy dashboard',
  parent: 'Home',
  student: 'Home',
  platform_admin: 'Academies',
}

/** Home of a portal that is not built (today: the parent). Uses the signed-in shell (AppLayout) so logout works. */
export function ComingSoon() {
  const { user } = useAuth()
  const role = user?.role
  const items = role && role !== 'tutor' ? MENU[role] : []
  const title = role && role !== 'tutor' ? TITLE[role] : 'Home'
  usePageTitle(title)
  const link = ({ isActive }: { isActive: boolean }) =>
    `rounded-lg px-3 py-1.5 text-sm font-medium ${isActive ? 'bg-brand-50 text-brand-700' : 'text-muted hover:text-ink'}`
  return (
    <div className="space-y-5">
      <nav aria-label={`${role ? ROLE_LABEL[role] : 'Main'} menu`} className="flex flex-wrap items-center gap-1 border-b border-line pb-3">
        {items.map((m) =>
          m.to ? (
            <NavLink key={m.label} to={m.to} end className={link}>
              {m.label}
            </NavLink>
          ) : (
            <span key={m.label} aria-disabled="true" className="cursor-not-allowed px-3 py-1.5 text-sm text-muted">
              {m.label} <span className="text-xs">(soon)</span>
            </span>
          ),
        )}
      </nav>
      <section className="rounded-card border border-line bg-surface p-6 text-center">
        <h1 className="text-xl font-semibold">{title}</h1>
        <p className="mt-2 inline-block rounded-full bg-brand-50 px-3 py-1 text-xs font-semibold text-brand-700">
          Not available yet
        </p>
        <p className="mt-3 text-sm text-muted">
          Welcome, {user?.full_name}. You are signed in as {role ? ROLE_LABEL[role] : ''}
          {user?.academy_name ? ` at ${user.academy_name}` : ''}.{' '}
          {role === 'parent'
            ? "A dashboard with your child's attendance and grades is not built. Your child's invoices are under Fees."
            : 'This part of Tutomax is not built yet.'}
        </p>
        {role === 'parent' && (
          <p className="mt-3 text-sm">
            <Link to="/home/fees" className="tap-link text-brand-600 underline">
              Go to Fees
            </Link>
          </p>
        )}
      </section>
    </div>
  )
}
