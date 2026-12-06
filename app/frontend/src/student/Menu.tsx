import { useEffect, useState } from 'react'
import { NavLink } from 'react-router-dom'
import { alertsApi } from '../alerts/api'
import { useAuth } from '../auth/AuthContext'

/** The Home / Fees / Alerts row of screens 43 to 51, used by students and parents. */
export function PayerMenu() {
  const link = ({ isActive }: { isActive: boolean }) =>
    `rounded-lg px-3 py-1.5 text-sm font-medium ${isActive ? 'bg-brand-50 text-brand-700' : 'text-muted hover:text-ink'}`
  const { user } = useAuth()
  const [unread, setUnread] = useState(0)
  // The count is a courtesy: if it cannot be read the menu simply shows no number.
  useEffect(() => {
    let live = true
    const read = () => alertsApi.unread().then((r) => live && setUnread(r.unread), () => undefined)
    read()
    window.addEventListener('tutomax:alerts-changed', read)
    return () => {
      live = false
      window.removeEventListener('tutomax:alerts-changed', read)
    }
  }, [])
  return (
    <nav aria-label="Student and parent menu" className="flex flex-wrap items-center gap-1 border-b border-line pb-3">
      <NavLink to="/home" end className={link}>
        Home
      </NavLink>
      <NavLink to="/home/fees" className={link}>
        Fees
      </NavLink>
      {user?.role === 'student' && (
        <NavLink to="/home/grades" className={link}>
          Grades
        </NavLink>
      )}
      <NavLink to="/home/alerts" className={link}>
        Alerts{' '}
        {unread > 0 && (
          <span className="ml-1 rounded-full bg-brand-600 px-1.5 py-0.5 text-xs font-semibold text-white">
            {unread}
            <span className="sr-only"> unread</span>
          </span>
        )}
      </NavLink>
    </nav>
  )
}
