import { useAuth } from '../auth/AuthContext'
import { DashboardView } from './DashboardView'

/**
 * /admin/dashboard. GET /api/admin/dashboard (contract 12.1) does not exist yet, so no data is passed and the view
 * says the figures are not connected: no made-up numbers, and no empty state we cannot know is true.
 */
export function Dashboard() {
  const { user } = useAuth()
  return <DashboardView academyName={user?.academy_name} />
}
