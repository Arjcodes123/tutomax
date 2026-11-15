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
import { AccessDenied, Landing, NotFound } from './pages/Placeholders'
import { ComingSoon } from './pages/ComingSoon'
import { TeacherPortal } from './teacher/TeacherPortal'

export default function App() {
  return (
    <AuthProvider>
      <Routes>
        {/* Public auth screens (wireframes 01-08). S1-10 and S1-11 pages.
            There is deliberately no self-signup route (FR-1.3). */}
        <Route element={<AuthLayout />}>
          <Route path="/login" element={<Login />} />
          <Route path="/forgot-password" element={<ForgotPassword />} />
          <Route path="/reset-password" element={<ResetPassword />} />
          <Route path="/invite/accept" element={<AcceptInvitation />} />
          <Route path="/session-expired" element={<SessionExpired />} />
          <Route path="/verify-otp" element={<VerifyOtp />} />
          <Route path="/403" element={<AccessDenied />} />
          <Route path="*" element={<NotFound />} />
        </Route>

        {/* Signed-in area. Portals are mounted per role. */}
        <Route element={<ProtectedRoute />}>
          <Route element={<AppLayout />}>
            <Route path="/" element={<Landing />} />
            {/* Sprint 2 portals: placeholders inside the shell so every role's login lands somewhere sensible */}
            <Route element={<ProtectedRoute roles={['academy_admin']} />}>
              <Route path="/admin/*" element={<ComingSoon />} />
            </Route>
            <Route element={<ProtectedRoute roles={['parent', 'student']} />}>
              <Route path="/home" element={<ComingSoon />} />
            </Route>
            <Route element={<ProtectedRoute roles={['platform_admin']} />}>
              <Route path="/platform/*" element={<ComingSoon />} />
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
