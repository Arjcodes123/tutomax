import { useCallback, useEffect, useState } from 'react'
import { useAuth } from '../auth/AuthContext'
import { adminApi, type AdminDashboardData } from './api'
import { DashboardView } from './DashboardView'

/** /admin/dashboard: loads GET /api/admin/dashboard. Until it answers (or if it fails) no figure is shown. */
export function Dashboard() {
  const { user } = useAuth()
  const [data, setData] = useState<AdminDashboardData>()
  const [error, setError] = useState<string>()

  const load = useCallback(() => {
    setError(undefined)
    adminApi.dashboard().then(setData, (e: unknown) =>
      setError(e instanceof Error ? e.message : 'Something went wrong'),
    )
  }, [])
  useEffect(load, [load])

  return <DashboardView academyName={user?.academy_name} data={data} error={error} onRetry={load} />
}
