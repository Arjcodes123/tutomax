import { NavLink, Navigate, Route, Routes } from 'react-router-dom'
import { Dashboard } from './Dashboard'
import { NotBuilt } from './NotBuilt'
import { ADMIN_PAGES } from './pages'

/**
 * Academy Admin area mounted at /admin/* (S2-10). Menu follows wireframes 09 and 10, plus the two SRS v1.1 admin
 * screens that have no entry there (Join Requests, Users & Invitations). Side menu on wide screens, wrapped row on phones.
 * A page that is built later gets its own Route here in place of the NotBuilt one.
 */
export function AdminPortal() {
  const link = ({ isActive }: { isActive: boolean }) =>
    `block rounded-lg px-3 py-1.5 text-sm font-medium ${isActive ? 'bg-brand-50 text-brand-700' : 'text-muted hover:text-ink'}`

  return (
    <div className="flex flex-col gap-5 md:flex-row md:items-start">
      <nav aria-label="Academy Admin menu" className="border-b border-line pb-3 md:w-56 md:shrink-0 md:border-r md:border-b-0 md:pr-3 md:pb-0">
        <ul className="flex flex-wrap gap-1 md:flex-col">
          <li>
            <NavLink to="/admin/dashboard" className={link}>
              Dashboard
            </NavLink>
          </li>
          {ADMIN_PAGES.map((p) => (
            <li key={p.path}>
              <NavLink to={`/admin/${p.path}`} className={link}>
                {p.label}
              </NavLink>
            </li>
          ))}
        </ul>
      </nav>
      <div className="min-w-0 flex-1">
        <Routes>
          <Route path="dashboard" element={<Dashboard />} />
          {ADMIN_PAGES.map((p) => (
            <Route key={p.path} path={`${p.path}/*`} element={<NotBuilt key={p.path} title={p.label} about={p.about} />} />
          ))}
          <Route path="*" element={<Navigate to="/admin/dashboard" replace />} />
        </Routes>
      </div>
    </div>
  )
}
