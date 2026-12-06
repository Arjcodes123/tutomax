import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import { ERR, TUTOR, a11yViolations, mockApi, renderApp } from '../test/helpers'
import type { Health, PlatformUser, UserPage } from './api'

const ME = 'GET /api/auth/me'
const BOSS = { ...TUTOR, id: 9, full_name: 'Platform Admin', role: 'platform_admin', academy_id: null, academy_name: null }
const USERS = 'GET /api/platform/users'
const HEALTH = 'GET /api/platform/health'
const U = (over: Partial<PlatformUser>): PlatformUser => ({
  id: 1, full_name: 'Sana Rahim', email: 'sana@crescent.test', role: 'tutor', status: 'active', is_active: true, email_verified: true,
  academy_id: 3, academy_name: 'Crescent Tutors', last_login_at: '2026-12-04T09:00:00Z', created_at: '2026-11-01T09:00:00Z', ...over,
})
const PAGE = (users: PlatformUser[], total = users.length): { body: UserPage } => ({ body: { total, limit: 25, offset: 0, users } })
const HEALTHY: Health = {
  status: 'attention', checked_at: '2026-12-05T10:00:00Z', version: '0.1.0',
  checks: [
    { name: 'database', ok: true, detail: 'sqlite reachable' },
    { name: 'secret_key', ok: false, detail: 'still the public development key' },
  ],
  counts: { academies_active: 2, users: 14, emails_unknown: 0, notifications_failed: 3 }, users_by_role: {},
}

describe('Platform Admin users (S2-22, FR-8.1)', () => {
  it('lists users of every academy with role, academy and state in words', async () => {
    mockApi({
      [ME]: { body: BOSS },
      [USERS]: PAGE([
        U({}),
        U({ id: 2, full_name: 'Zain Malik', email: 'zain@north.test', role: 'student', academy_id: 4, academy_name: 'Northside', last_login_at: null }),
        U({ id: 3, full_name: 'Waiting Tutor', status: 'pending', email_verified: true }),
        U({ id: 4, full_name: 'Gone Student', role: 'student', is_active: false }),
        U({ id: 5, full_name: 'Platform Admin', role: 'platform_admin', academy_id: null, academy_name: null }),
      ]),
    })
    renderApp('/platform/users')
    const table = await screen.findByRole('table', { name: 'Users of all academies' })
    expect(within(table).getByRole('link', { name: 'Northside' })).toHaveAttribute('href', '/platform/academies/4')
    expect(within(screen.getByRole('row', { name: /Zain Malik/ })).getByText('Never')).toBeInTheDocument()
    expect(within(screen.getByRole('row', { name: /Waiting Tutor/ })).getByText('Waiting for approval')).toBeInTheDocument()
    expect(within(screen.getByRole('row', { name: /Gone Student/ })).getByText('Deactivated')).toBeInTheDocument()
    expect(within(screen.getByRole('row', { name: /Platform Admin/ })).getByText('None')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Users' })).toHaveAttribute('aria-current', 'page')
    expect(await a11yViolations()).toEqual([])
  })

  it('searches and filters by sending them to the API', async () => {
    mockApi({ [ME]: { body: BOSS }, [USERS]: (_b, url) => (url.includes('role=student') ? PAGE([U({ id: 2, role: 'student' })]) : PAGE([U({}), U({ id: 2, role: 'student' })])) })
    renderApp('/platform/users')
    await screen.findByRole('table')
    const user = userEvent.setup()
    await user.type(screen.getByLabelText('Name or email'), 'zain')
    await user.selectOptions(screen.getByLabelText('Role'), 'student')
    await user.type(screen.getByLabelText('Academy number'), '4')
    await user.click(screen.getByRole('button', { name: 'Search' }))
    await waitFor(() => expect(screen.getByText(/Showing 1 of 1/)).toBeInTheDocument())
    const last = String((globalThis.fetch as unknown as { mock: { calls: unknown[][] } }).mock.calls.at(-1)?.[0])
    expect(last).toBe('/api/platform/users?limit=25&offset=0&q=zain&role=student&academy_id=4')
  })

  it('shows an empty result, a load error with retry, and loads more', async () => {
    let n = 0
    mockApi({ [ME]: { body: BOSS }, [USERS]: (_b, url) => (n++ === 0 ? ERR(500, 'server_error', 'Users are down') : url.includes('offset=1') ? PAGE([U({ id: 8, full_name: 'Second Page' })], 2) : PAGE([U({})], 2)) })
    renderApp('/platform/users')
    expect(await screen.findByText('Users are down')).toBeInTheDocument()
    const user = userEvent.setup()
    await user.click(screen.getByRole('button', { name: 'Try again' }))
    await screen.findByText(/Showing 1 of 2/)
    await user.click(screen.getByRole('button', { name: 'Show more' }))
    expect(await screen.findByText('Second Page')).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Show more' })).toBeNull()
  })

  it('says so when nobody matches', async () => {
    mockApi({ [ME]: { body: BOSS }, [USERS]: PAGE([]) })
    renderApp('/platform/users')
    expect(await screen.findByText('No user matches this search.')).toBeInTheDocument()
  })
})

describe('Platform Admin system health (S2-22, FR-8.2)', () => {
  it('shows each check in words, the counts and the overall state', async () => {
    mockApi({ [ME]: { body: BOSS }, [HEALTH]: { body: HEALTHY } })
    renderApp('/platform/health')
    expect(await screen.findByText(/Something needs attention/)).toBeInTheDocument()
    const checks = within(screen.getByRole('heading', { name: 'Checks' }).closest('section')!)
    expect(checks.getByText('Database')).toBeInTheDocument()
    expect(checks.getByText('Needs attention')).toBeInTheDocument()
    expect(checks.getByText('still the public development key')).toBeInTheDocument()
    expect(screen.getByText('Emails that failed').nextElementSibling).toHaveTextContent('3')
    expect(screen.getByText('Users', { selector: 'dt' }).nextElementSibling).toHaveTextContent('14')
    expect(screen.getByRole('link', { name: 'System Health' })).toHaveAttribute('aria-current', 'page')
    expect(await a11yViolations()).toEqual([])
  })

  it('says everything is in order when it is, and can check again', async () => {
    let n = 0
    mockApi({ [ME]: { body: BOSS }, [HEALTH]: () => ({ body: { ...HEALTHY, status: 'ok' as const, checks: [{ name: 'database', ok: true, detail: 'x' }], counts: { users: ++n } } }) })
    renderApp('/platform/health')
    expect(await screen.findByText('Everything checked is in order.')).toBeInTheDocument()
    await userEvent.setup().click(screen.getByRole('button', { name: 'Check again' }))
    await waitFor(() => expect(screen.getByText('Users', { selector: 'dt' }).nextElementSibling).toHaveTextContent('2'))
  })

  it('shows a load error with Try again', async () => {
    let n = 0
    mockApi({ [ME]: { body: BOSS }, [HEALTH]: () => (n++ ? { body: HEALTHY } : ERR(500, 'server_error', 'Health is down')) })
    renderApp('/platform/health')
    expect(await screen.findByText('Health is down')).toBeInTheDocument()
    await userEvent.setup().click(screen.getByRole('button', { name: 'Try again' }))
    expect(await screen.findByText(/Something needs attention/)).toBeInTheDocument()
  })
})
