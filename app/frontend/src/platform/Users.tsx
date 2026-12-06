import { useCallback, useEffect, useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { Alert, Button, Field, Spinner } from '../components/ui'
import { usePageTitle } from '../lib/a11y'
import { platformUsersApi, type PlatformUser, type UserFilter, type UserPage } from './api'
import { LoadError, messageOf } from './parts'

const NONE: UserFilter = { q: '', role: '', status: '', academy_id: '' }
export const ROLE_WORD: Record<PlatformUser['role'], string> = {
  platform_admin: 'Platform Admin',
  academy_admin: 'Academy Admin',
  tutor: 'Tutor',
  student: 'Student',
  parent: 'Parent',
}

function stateOf(u: PlatformUser): string {
  if (!u.is_active) return 'Deactivated'
  if (u.status === 'pending') return 'Waiting for approval'
  return u.email_verified ? 'Active' : 'Not verified yet'
}

const day = (iso: string | null) => (iso ? iso.slice(0, 10) : 'Never')

/** Users of every academy (S2-22, FR-8.1). Read only: the Platform Admin looks, the academies manage their own people. */
export function Users() {
  usePageTitle('Users')
  const [filter, setFilter] = useState<UserFilter>(NONE)
  const [applied, setApplied] = useState<UserFilter>(NONE)
  const [page, setPage] = useState<UserPage | null>(null)
  const [rows, setRows] = useState<PlatformUser[]>([])
  const [error, setError] = useState<string | null>(null)
  const [more, setMore] = useState(false)

  const load = useCallback((f: UserFilter, offset: number) => {
    setError(null)
    setMore(offset > 0)
    platformUsersApi.users(f, offset).then(
      (p) => {
        setPage(p)
        setRows((old) => (offset > 0 ? [...old, ...p.users] : p.users))
        setMore(false)
      },
      (e) => {
        setError(messageOf(e))
        setMore(false)
      },
    )
  }, [])
  useEffect(() => load(applied, 0), [applied, load])

  const search = (e: FormEvent) => {
    e.preventDefault()
    setApplied(filter)
  }
  const set = (k: keyof UserFilter) => (e: { target: { value: string } }) => setFilter({ ...filter, [k]: e.target.value } as UserFilter)
  const select = 'block w-full rounded-lg border border-control bg-surface px-3 py-2.5 text-sm'

  return (
    <div className="space-y-4">
      <h1 className="text-xl font-semibold">Users</h1>
      <p className="text-sm text-muted">Everyone with an account, in every academy. This list is read only.</p>
      <form onSubmit={search} role="search" aria-label="Search users" className="grid gap-3 rounded-card border border-line bg-surface p-3 sm:grid-cols-2 lg:grid-cols-4">
        <Field label="Name or email" type="search" value={filter.q} onChange={set('q')} />
        <div className="space-y-1">
          <label htmlFor="user-role" className="block text-sm font-medium text-ink">Role</label>
          <select id="user-role" value={filter.role} onChange={set('role')} className={select}>
            <option value="">All roles</option>
            {Object.entries(ROLE_WORD).map(([v, l]) => <option key={v} value={v}>{l}</option>)}
          </select>
        </div>
        <div className="space-y-1">
          <label htmlFor="user-status" className="block text-sm font-medium text-ink">State</label>
          <select id="user-status" value={filter.status} onChange={set('status')} className={select}>
            <option value="">Any</option>
            <option value="active">Active</option>
            <option value="pending">Waiting for approval</option>
            <option value="deactivated">Deactivated</option>
          </select>
        </div>
        <Field label="Academy number" inputMode="numeric" value={filter.academy_id} onChange={set('academy_id')} hint="Shown in the address of an academy page." />
        <div className="flex gap-2 sm:col-span-2 lg:col-span-4">
          <Button type="submit" className="sm:max-w-40">Search</Button>
          <Button type="button" variant="secondary" onClick={() => { setFilter(NONE); setApplied(NONE) }}>Clear</Button>
        </div>
      </form>
      {error && <LoadError message={error} onRetry={() => load(applied, 0)} />}
      {!error && !page && <Spinner label="Loading users..." />}
      {page && !error && rows.length === 0 && (
        <p className="rounded-card border border-dashed border-control bg-surface p-6 text-center text-sm text-muted">No user matches this search.</p>
      )}
      {rows.length > 0 && (
        <>
          <p className="text-sm text-muted" role="status">Showing {rows.length} of {page?.total ?? rows.length}.</p>
          <div className="overflow-x-auto rounded-card border border-line bg-surface">
            <table className="w-full min-w-[34rem] text-left text-sm">
              <caption className="sr-only">Users of all academies</caption>
              <thead className="text-xs text-muted">
                <tr>
                  <th scope="col" className="px-3 py-2">Person</th>
                  <th scope="col" className="px-2 py-2">Role</th>
                  <th scope="col" className="px-2 py-2">Academy</th>
                  <th scope="col" className="px-2 py-2">State</th>
                  <th scope="col" className="px-2 py-2">Last sign-in</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((u) => (
                  <tr key={u.id} className="border-t border-line align-top">
                    <th scope="row" className="px-3 py-2 font-normal break-words">
                      <span className="font-medium">{u.full_name}</span>
                      <span className="block text-xs break-all text-muted">{u.email}</span>
                    </th>
                    <td className="px-2 py-2">{ROLE_WORD[u.role]}</td>
                    <td className="px-2 py-2 break-words">
                      {u.academy_id ? (
                        <Link to={`/platform/academies/${u.academy_id}`} className="tap-link text-brand-600 underline">{u.academy_name}</Link>
                      ) : (
                        <span className="text-muted">None</span>
                      )}
                    </td>
                    <td className="px-2 py-2">{stateOf(u)}</td>
                    <td className="px-2 py-2 whitespace-nowrap">{day(u.last_login_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {page && rows.length < page.total && (
            <Button variant="secondary" loading={more} onClick={() => load(applied, rows.length)}>Show more</Button>
          )}
        </>
      )}
      <Alert tone="info">Passwords and sign-in codes are never shown here.</Alert>
    </div>
  )
}
