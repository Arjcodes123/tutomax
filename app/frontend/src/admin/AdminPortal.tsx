import { NavLink, Navigate, Route, Routes } from 'react-router-dom'
import { ClassForm } from './ClassForm'
import { ClassList } from './ClassList'
import { Dashboard } from './Dashboard'
import { EnrollForm, EnrollmentList, TransferForm } from './Enrollment'
import { FeeFormPage, FeeListPage } from './Fees'
import { InvoiceDetailPage, InvoiceListPage } from './Invoices'
import { AdminGrades } from './GradeHistory'
import { AuditTrail } from './AuditTrail'
import { Invitations } from './Invitations'
import { JoinRequests } from './JoinRequests'
import { NotBuilt } from './NotBuilt'
import { Notifications } from './Notifications'
import { ReportForm, ReportResult } from './Reports'
import { Schedule } from './Schedule'
import { StudentDetail } from './StudentDetail'
import { Terms } from './Terms'
import { Tutors } from './Tutors'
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
          <Route path="join-requests" element={<JoinRequests />} />
          <Route path="notifications" element={<Notifications />} />
          <Route path="users" element={<Invitations />} />
          <Route path="classes" element={<ClassList />} />
          <Route path="classes/new" element={<ClassForm />} />
          <Route path="classes/:classId/edit" element={<ClassForm />} />
          <Route path="classes/:classId/schedule" element={<Schedule />} />
          <Route path="classes/tutors" element={<Tutors />} />
          <Route path="enrollment" element={<EnrollmentList />} />
          <Route path="enrollment/new" element={<EnrollForm />} />
          <Route path="enrollment/students/:studentId" element={<StudentDetail />} />
          <Route path="enrollment/:enrollmentId/transfer" element={<TransferForm />} />
          <Route path="enrollment/*" element={<Navigate to="/admin/enrollment" replace />} />
          <Route path="fees" element={<FeeListPage />} />
          <Route path="fees/new" element={<FeeFormPage />} />
          <Route path="fees/:feeId/edit" element={<FeeFormPage />} />
          <Route path="fees/invoices" element={<InvoiceListPage />} />
          <Route path="fees/invoices/:invoiceId" element={<InvoiceDetailPage />} />
          <Route path="fees/*" element={<Navigate to="/admin/fees" replace />} />
          <Route path="audit" element={<AuditTrail />} />
          <Route path="terms" element={<Terms />} />
          <Route path="grades" element={<AdminGrades />} />
          <Route path="reports" element={<ReportForm />} />
          <Route path="reports/:kind" element={<ReportResult />} />
          <Route path="reports/*" element={<Navigate to="/admin/reports" replace />} />
          <Route path="classes/*" element={<Navigate to="/admin/classes" replace />} />
          {ADMIN_PAGES.filter((p) => !['classes', 'enrollment', 'fees', 'join-requests', 'reports', 'users', 'terms', 'grades', 'notifications', 'audit'].includes(p.path)).map((p) => (
            <Route key={p.path} path={`${p.path}/*`} element={<NotBuilt key={p.path} title={p.label} about={p.about} />} />
          ))}
          <Route path="*" element={<Navigate to="/admin/dashboard" replace />} />
        </Routes>
      </div>
    </div>
  )
}
