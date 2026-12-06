import { NavLink, Navigate, Route, Routes, useLocation, useParams } from 'react-router-dom'
import { AcademyDetail } from './AcademyDetail'
import { AcademyList } from './AcademyList'
import { Health } from './Health'
import { OnboardAcademy } from './OnboardAcademy'
import { Users } from './Users'

const LATER = ['Audit Trail'] // per academy it is in the Academy Admin area (S2-21); a platform-wide view is not built

/** A new academy id starts a fresh page, so nothing of the previous one is shown while loading. */
function Detail() {
  const { id } = useParams()
  return <AcademyDetail key={id} />
}

/** Platform Admin area mounted at /platform/* (S2-04, wireframes 55-58). */
export function PlatformPortal() {
  const { pathname } = useLocation()
  const onAcademies = pathname === '/platform' || pathname.startsWith('/platform/academies')
  return (
    <div className="flex flex-col gap-5 md:flex-row md:items-start">
      <nav aria-label="Platform Admin menu" className="border-b border-line pb-3 md:w-48 md:shrink-0 md:border-r md:border-b-0 md:pr-3 md:pb-0">
        <ul className="flex flex-wrap gap-1 md:flex-col">
          <li>
            <NavLink
              to="/platform"
              aria-current={onAcademies ? 'page' : undefined}
              className={`block rounded-lg px-3 py-1.5 text-sm font-medium ${onAcademies ? 'bg-brand-50 text-brand-700' : 'text-muted hover:text-ink'}`}
            >
              Academies
            </NavLink>
          </li>
          {[['/platform/users', 'Users'], ['/platform/health', 'System Health']].map(([to, label]) => (
            <li key={to}>
              <NavLink to={to} className={({ isActive }) => `block rounded-lg px-3 py-1.5 text-sm font-medium ${isActive ? 'bg-brand-50 text-brand-700' : 'text-muted hover:text-ink'}`}>
                {label}
              </NavLink>
            </li>
          ))}
          {LATER.map((label) => (
            <li key={label}>
              <span className="block px-3 py-1.5 text-sm text-muted">
                {label} <span className="text-xs">(not built yet)</span>
              </span>
            </li>
          ))}
        </ul>
      </nav>
      <div className="min-w-0 flex-1">
        <Routes>
          <Route index element={<AcademyList />} />
          <Route path="users" element={<Users />} />
          <Route path="health" element={<Health />} />
          <Route path="academies" element={<Navigate to="/platform" replace />} />
          <Route path="academies/new" element={<OnboardAcademy />} />
          <Route path="academies/:id" element={<Detail />} />
          <Route path="*" element={<Navigate to="/platform" replace />} />
        </Routes>
      </div>
    </div>
  )
}
