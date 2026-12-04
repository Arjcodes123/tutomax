import { NavLink } from 'react-router-dom'

/** The Home / Fees / Alerts row of screens 43 to 51, used by students and parents. Alerts is not built. */
export function PayerMenu() {
  const link = ({ isActive }: { isActive: boolean }) =>
    `rounded-lg px-3 py-1.5 text-sm font-medium ${isActive ? 'bg-brand-50 text-brand-700' : 'text-muted hover:text-ink'}`
  return (
    <nav aria-label="Student and parent menu" className="flex flex-wrap items-center gap-1 border-b border-line pb-3">
      <NavLink to="/home" end className={link}>
        Home
      </NavLink>
      <NavLink to="/home/fees" className={link}>
        Fees
      </NavLink>
      <span aria-disabled="true" className="cursor-not-allowed px-3 py-1.5 text-sm text-muted">
        Alerts <span className="text-xs">(soon)</span>
      </span>
    </nav>
  )
}
