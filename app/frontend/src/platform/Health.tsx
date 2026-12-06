import { useCallback, useEffect, useState } from 'react'
import { Button, Spinner } from '../components/ui'
import { usePageTitle } from '../lib/a11y'
import { platformUsersApi, type Health as HealthData } from './api'
import { LoadError, messageOf } from './parts'

const CHECK_LABEL: Record<string, string> = {
  database: 'Database',
  migrations: 'Database version',
  secret_key: 'Secret key',
  demo_mode: 'Demo clock',
  secure_cookie: 'Secure cookie',
  email: 'Email',
  payments: 'Payments',
}
const COUNT_LABEL: [string, string][] = [
  ['academies_active', 'Active academies'],
  ['academies_suspended', 'Suspended academies'],
  ['users', 'Users'],
  ['users_pending', 'Waiting for approval'],
  ['users_deactivated', 'Deactivated users'],
  ['logins_last_24h', 'Sign-ins in the last 24 hours'],
  ['locked_addresses', 'Addresses locked by wrong passwords'],
  ['notifications_failed', 'Emails that failed'],
  ['notifications_pending', 'Emails not finished'],
  ['invoices_unpaid', 'Unpaid invoices'],
  ['payments_failed_24h', 'Failed payments in the last 24 hours'],
]

/** System health (S2-22, FR-8.2). Words and counts only: no key, address or password is ever returned by the API. */
export function Health() {
  usePageTitle('System Health')
  const [data, setData] = useState<HealthData | null>(null)
  const [error, setError] = useState<string | null>(null)
  const load = useCallback(() => {
    setError(null)
    platformUsersApi.health().then(setData, (e) => setError(messageOf(e)))
  }, [])
  useEffect(load, [load])

  if (error) return <LoadError message={error} onRetry={load} />
  if (!data) return <Spinner label="Checking the system..." />
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-xl font-semibold">System Health</h1>
        <Button variant="secondary" onClick={load}>Check again</Button>
      </div>
      <p role="status" className={`rounded-lg border px-3 py-2 text-sm font-medium ${data.status === 'ok' ? 'border-success/30 bg-success-bg text-success' : 'border-danger/30 bg-danger-bg text-danger'}`}>
        {data.status === 'ok' ? 'Everything checked is in order.' : 'Something needs attention. See the lines marked "Needs attention".'}
      </p>
      <section aria-labelledby="checks-title" className="rounded-card border border-line bg-surface">
        <h2 id="checks-title" className="px-4 pt-3 text-base font-semibold">Checks</h2>
        <ul className="divide-y divide-line">
          {data.checks.map((c) => (
            <li key={c.name} className="flex flex-wrap items-baseline justify-between gap-2 px-4 py-2 text-sm">
              <span className="font-medium">{CHECK_LABEL[c.name] ?? c.name}</span>
              <span className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${c.ok ? 'bg-success-bg text-success' : 'bg-danger-bg text-danger'}`}>{c.ok ? 'OK' : 'Needs attention'}</span>
              <span className="basis-full text-xs break-words text-muted">{c.detail}</span>
            </li>
          ))}
        </ul>
      </section>
      <section aria-labelledby="counts-title" className="rounded-card border border-line bg-surface p-4">
        <h2 id="counts-title" className="text-base font-semibold">In numbers</h2>
        <dl className="mt-2 grid gap-x-6 gap-y-2 sm:grid-cols-2">
          {COUNT_LABEL.map(([key, label]) => (
            <div key={key} className="flex items-baseline justify-between gap-3 text-sm">
              <dt className="text-muted">{label}</dt>
              <dd className="font-semibold">{data.counts[key] ?? 0}</dd>
            </div>
          ))}
        </dl>
      </section>
      <p className="text-xs text-muted">Checked {data.checked_at.replace('T', ' ').slice(0, 16)} UTC. Version {data.version}.</p>
    </div>
  )
}
