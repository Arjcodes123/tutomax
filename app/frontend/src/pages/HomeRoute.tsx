import { useAuth } from '../auth/AuthContext'
import { ParentHome } from '../parent/ParentHome'
import { StudentHome } from '../student/StudentHome'

/** What /home shows: the dashboard for a student (S2-11), the child selector and dashboard for a parent (S2-17). */
export function HomeRoute() {
  const { user } = useAuth()
  return user?.role === 'student' ? <StudentHome /> : <ParentHome />
}
