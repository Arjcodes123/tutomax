import { Route, Routes } from 'react-router-dom'
import { AuthProvider } from './auth/AuthContext'
import { ProtectedRoute } from './auth/ProtectedRoute'
import { AuthLayout } from './layouts/AuthLayout'
import { AppLayout } from './layouts/AppLayout'
import { Login } from './pages/Login'
import { ForgotPassword } from './pages/ForgotPassword'
import { ResetPassword } from './pages/ResetPassword'
import { AcceptInvitation } from './pages/AcceptInvitation'
import { VerifyOtp } from './pages/VerifyOtp'
import { SessionExpired } from './pages/SessionExpired'
import { Signup } from './pages/Signup'
import { Pending } from './pages/Pending'
import { AccessDenied, Landing, NotFound } from './pages/Placeholders'
import { HomeRoute } from './pages/HomeRoute'
import { PayerFees } from './student/Fees'
import { AlertsPage } from './alerts/Alerts'
import { StudentGradesPage } from './student/Grades'
import { TeacherPortal } from './teacher/TeacherPortal'
import { AdminPortal } from './admin/AdminPortal'
import { PlatformPortal } from './platform/PlatformPortal'

export default function App() {
  return (
    <AuthProvider>
      <Routes>
        {/* Public auth screens (wireframes 01-08). S1-10 and S1-11 pages.
            /signup is for tutors with an academy code only (FR-1.9, CR-01). */}
        <Route element={<AuthLayout />}>
          <Route path="/login" element={<Login />} />
          <Route path="/signup" element={<Signup />} />
          <Route path="/forgot-password" element={<ForgotPassword />} />
          <Route path="/reset-password" element={<ResetPassword />} />
          <Route path="/invite/accept" element={<AcceptInvitation />} />
          <Route path="/session-expired" element={<SessionExpired />} />
          <Route path="/verify-otp" element={<VerifyOtp />} />
          <Route path="/403" element={<AccessDenied />} />
          <Route path="*" element={<NotFound />} />
        </Route>

        {/* Waiting for approval (CR-01 screen N3): the only page of a pending tutor. */}
        <Route element={<ProtectedRoute allowPending />}>
          <Route element={<AuthLayout />}>
            <Route path="/pending" element={<Pending />} />
          </Route>
        </Route>

        {/* Signed-in area. Portals are mounted per role. */}
        <Route element={<ProtectedRoute />}>
          <Route element={<AppLayout />}>
            <Route path="/" element={<Landing />} />
            {/* Sprint 2 portals: placeholders inside the shell so every role's login lands somewhere sensible */}
            <Route element={<ProtectedRoute roles={['academy_admin']} />}>
              <Route path="/admin/*" element={<AdminPortal />} />
            </Route>
            <Route element={<ProtectedRoute roles={['student']} />}>
              <Route path="/home/grades" element={<StudentGradesPage />} />
            </Route>
            <Route element={<ProtectedRoute roles={['parent', 'student']} />}>
              <Route path="/home" element={<HomeRoute />} />
              <Route path="/home/fees/*" element={<PayerFees />} />
              <Route path="/home/alerts" element={<AlertsPage />} />
            </Route>
            <Route element={<ProtectedRoute roles={['platform_admin']} />}>
              <Route path="/platform/*" element={<PlatformPortal />} />
            </Route>
            <Route element={<ProtectedRoute roles={['tutor']} />}>
              <Route path="/teacher/*" element={<TeacherPortal />} />
            </Route>
          </Route>
        </Route>
      </Routes>
    </AuthProvider>
  )
}
