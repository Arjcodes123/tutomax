import { NavLink, Navigate, Route, Routes, useSearchParams } from 'react-router-dom'
import { Attendance } from './Attendance'
import { AttendanceHome } from './AttendanceHome'
import { isIsoDay, readDemoToday, storeDemoToday } from './demo'
import { longDate } from './dates'
import { Schedule } from './Schedule'
import { SessionDetail } from './SessionDetail'

/** Teacher area mounted at /teacher/* (S1-14, S1-17). Menu follows wireframes 33/34/35: My Schedule, Attendance, Grades. */
export function TeacherPortal() {
  const link = ({ isActive }: { isActive: boolean }) =>
    `rounded-lg px-3 py-1.5 text-sm font-medium ${isActive ? 'bg-brand-50 text-brand-700' : 'text-muted hover:text-ink'}`

  // Demo date: any /teacher/... URL with ?today=YYYY-MM-DD switches it on for this browser tab (idempotent, so it is
  // safe to do while rendering and the children below already see it).
  const [params] = useSearchParams()
  const asked = params.get('today')
  if (isIsoDay(asked)) storeDemoToday(asked)
  const demo = readDemoToday()

  return (
    <div className="space-y-5">
      <nav aria-label="Teacher menu" className="flex flex-wrap items-center gap-1 border-b border-line pb-3">
        <NavLink to="/teacher/dashboard" className={link}>
          My Schedule
        </NavLink>
        <NavLink to="/teacher/attendance" className={link}>
          Attendance
        </NavLink>
        {/* Grade entry is Sprint 2 scope (scope-change-day04.md): shown disabled so the menu matches the wireframe */}
        <span aria-disabled="true" className="cursor-not-allowed px-3 py-1.5 text-sm text-muted">
          Grades <span className="text-xs">(soon)</span>
        </span>
      </nav>
      {demo && (
        <div role="status" className="flex flex-wrap items-center gap-x-3 rounded-lg border border-line bg-canvas px-3 py-2 text-sm text-muted">
          <span>
            Demo date: {longDate(demo)}. The server date is not used.
          </span>
          <a
            className="tap-link text-brand-600 underline"
            href="/teacher/dashboard"
            onClick={() => storeDemoToday(undefined)}
          >
            Use the real date
          </a>
        </div>
      )}
      <Routes>
        <Route path="dashboard" element={<Schedule />} />
        <Route path="sessions/:id" element={<SessionDetail />} />
        <Route path="sessions/:id/attendance" element={<Attendance />} />
        <Route path="attendance" element={<AttendanceHome />} />
        <Route path="*" element={<Navigate to="/teacher/dashboard" replace />} />
      </Routes>
    </div>
  )
}
