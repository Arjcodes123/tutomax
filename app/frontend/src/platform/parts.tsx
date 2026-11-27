import { ApiError } from '../api/client'
import { Alert, Button } from '../components/ui'
import type { AdminState } from './api'

export const ADMIN_STATE: Record<AdminState, string> = {
  joined: 'Joined',
  invited: 'Invited, not joined yet',
  invite_expired: 'Invitation expired',
}

export const messageOf = (e: unknown) => (e instanceof ApiError ? e.message : 'Something went wrong. Please try again.')

/** Status as a word, not only a colour. */
export function StatusBadge({ active }: { active: boolean }) {
  return (
    <span
      className={`inline-block rounded-full px-2.5 py-0.5 text-xs font-semibold ${active ? 'bg-success-bg text-success' : 'bg-danger-bg text-danger'}`}
    >
      {active ? 'Active' : 'Suspended'}
    </span>
  )
}

export function LoadError({ message, onRetry }: { message: string; onRetry: () => void }) {
  return (
    <div className="space-y-3">
      <Alert>{message}</Alert>
      <Button variant="secondary" onClick={onRetry}>
        Try again
      </Button>
    </div>
  )
}
