import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Spinner } from '../components/ui'
import { usePageTitle } from '../lib/a11y'
import { platformApi, type AcademyRow } from './api'
import { ADMIN_STATE, LoadError, StatusBadge, messageOf } from './parts'

/** Screen 55. */
export function AcademyList() {
  usePageTitle('Academies')
  const [rows, setRows] = useState<AcademyRow[] | null>(null)
  const [error, setError] = useState<string | null>(null)

  const load = useCallback(() => {
    setError(null)
    platformApi.list().then(
      (r) => setRows(r.academies),
      (e) => setError(messageOf(e)),
    )
  }, [])
  useEffect(load, [load])

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-xl font-semibold">Academies</h1>
        <Link to="/platform/academies/new" className="inline-flex rounded-lg bg-brand-600 px-4 py-2.5 text-sm font-medium text-white hover:bg-brand-700">
          + Onboard Academy
        </Link>
      </div>
      {error && <LoadError message={error} onRetry={load} />}
      {!error && !rows && <Spinner label="Loading academies..." />}
      {rows && rows.length === 0 && (
        <p className="rounded-card border border-dashed border-control bg-surface p-6 text-center text-sm text-muted">
          No academies yet. Onboard the first one.
        </p>
      )}
      {rows && rows.length > 0 && (
        <div className="rounded-card border border-line bg-surface">
          <table className="w-full table-fixed text-left text-sm">
            <caption className="sr-only">All academies</caption>
            <thead className="text-xs text-muted">
              <tr>
                <th scope="col" className="px-3 py-2">Academy and admin</th>
                <th scope="col" className="w-16 px-2 py-2">Users</th>
                <th scope="col" className="w-28 px-2 py-2">Status</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((a) => (
                <tr key={a.id} className="border-t border-line align-top">
                  <th scope="row" className="px-3 py-2 font-normal break-words">
                    <Link to={`/platform/academies/${a.id}`} className="tap-link font-medium text-brand-600 underline">
                      {a.name}
                    </Link>
                    <span className="block text-xs text-muted">
                      {a.admin ? `${a.admin.full_name}: ${ADMIN_STATE[a.admin.state]}` : 'No admin'}
                    </span>
                  </th>
                  <td className="px-2 py-2">{a.user_count}</td>
                  <td className="px-2 py-2">
                    <StatusBadge active={a.is_active} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
