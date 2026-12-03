import { Link } from 'react-router-dom'
import { Button } from '../components/ui'
import { usePageTitle } from '../lib/a11y'
import type { AdminDashboardData } from './api'
import { greeting } from './greeting'

function Tile({ label, value, note, to }: { label: string; value?: number | string; note?: string; to?: string }) {
  return (
    <div className="rounded-card border border-line bg-surface p-4">
      <dt className="text-xs text-muted">{label}</dt>
      <dd className="mt-1 text-2xl font-semibold text-ink">
        {value ?? (
          <>
            <span aria-hidden="true">-</span>
            <span className="sr-only">No figure</span>
          </>
        )}
      </dd>
      {note && <dd className="mt-1 text-xs text-muted">{note}</dd>}
      {to && (
        <dd className="mt-1 text-xs">
          <Link to={to} className="tap-link text-brand-600 underline">
            See invoices
          </Link>
        </dd>
      )}
    </div>
  )
}

function JoinRequestsLink({ count }: { count: number }) {
  return (
    <p className="text-sm">
      <Link to="/admin/join-requests" className="tap-link text-brand-600 underline">
        Tutor join requests waiting: {count}
      </Link>
    </p>
  )
}

/** Wireframe 10: a new academy before its first class. */
function EmptyState({ pending }: { pending: number }) {
  return (
    <section className="space-y-3 rounded-card border border-dashed border-control bg-surface p-8 text-center">
      <h1 className="text-xl font-semibold">Welcome to Tutomax</h1>
      <p className="text-sm text-muted">Your academy is set up - start by creating your first class.</p>
      <Link
        to="/admin/classes"
        className="inline-flex rounded-lg bg-brand-600 px-4 py-2.5 text-sm font-medium text-white hover:bg-brand-700"
      >
        + Create Your First Class
      </Link>
      {pending > 0 && <JoinRequestsLink count={pending} />}
    </section>
  )
}

interface Props {
  academyName?: string | null
  /** Contract 12.1. Undefined while loading and after a failed load. */
  data?: AdminDashboardData
  error?: string
  onRetry?: () => void
}

/** Wireframes 09 and 10. The empty state shows only when the server says there is no active class. */
export function DashboardView({ academyName, data, error, onRetry }: Props) {
  usePageTitle('Academy dashboard')
  if (data && data.active_classes === 0) return <EmptyState pending={data.pending_join_requests} />
  const name = data?.academy_name ?? academyName
  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-semibold">
          {greeting(new Date().getHours())}
          {name ? `, ${name}` : ''}
        </h1>
        <p className="text-sm text-muted">Academy dashboard</p>
      </div>
      {!data && !error && (
        <p role="status" className="text-sm text-muted">
          Loading figures...
        </p>
      )}
      {error && (
        <div className="space-y-3">
          {/* A polite status, not an alert: the page itself still works, and a sign-out error keeps the only alert. */}
          <p role="status" className="rounded-lg border border-danger/30 bg-danger-bg px-3 py-2 text-sm text-danger">
            {error}
          </p>
          <Button variant="secondary" onClick={onRetry}>
            Try again
          </Button>
        </div>
      )}
      <dl className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <Tile label="Active Classes" value={data?.active_classes} />
        <Tile label="Enrolled Students" value={data?.enrolled_students} />
        <Tile
          label="Revenue (MTD)"
          value={data ? `${data.currency} ${data.revenue_mtd}` : undefined}
          note="Invoices paid since the 1st of this month"
        />
        <Tile label="Overdue Invoices" value={data?.overdue_invoices} to="/admin/fees/invoices?status=overdue" />
      </dl>
      {data && <JoinRequestsLink count={data.pending_join_requests} />}
    </div>
  )
}
