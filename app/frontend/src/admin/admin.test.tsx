import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it } from 'vitest'
import { ERR, NOT_LOGGED_IN, TUTOR, a11yViolations, mockApi, renderApp } from '../test/helpers'
import type { AdminDashboardData } from './api'
import { DashboardView } from './DashboardView'
import { greeting } from './greeting'

const ME = 'GET /api/auth/me'
const ADMIN = { ...TUTOR, id: 1, full_name: 'Nadia Admin', role: 'academy_admin' }
const DASH = 'GET /api/admin/dashboard'
const FIGURES: AdminDashboardData = {
  academy_name: 'Bright Minds Academy',
  active_classes: 4,
  enrolled_students: 8,
  pending_join_requests: 1,
  currency: 'PKR',
  revenue_mtd: '1250.50',
  overdue_invoices: 2,
}
const MENU: [string, string][] = [
  ['Dashboard', '/admin/dashboard'],
  ['Classes', '/admin/classes'],
  ['Enrollment', '/admin/enrollment'],
  ['Terms', '/admin/terms'],
  ['Grade History', '/admin/grades'],
  ['Fee Structures & Invoices', '/admin/fees'],
  ['Reports', '/admin/reports'],
  ['Notifications', '/admin/notifications'],
  ['Join Requests', '/admin/join-requests'],
  ['Settings & Audit Trail', '/admin/audit'],
  ['Users & Invitations', '/admin/users'],
]

const view = (over: Partial<AdminDashboardData>) =>
  render(
    <MemoryRouter>
      <DashboardView
        data={{ academy_name: 'Crescent Tutors', active_classes: 0, enrolled_students: 0, pending_join_requests: 0, currency: 'PKR', revenue_mtd: '0.00', overdue_invoices: 0, ...over }}
      />
    </MemoryRouter>,
  )

describe('Academy Admin shell (S2-10)', () => {
  it('shows the menu and the figures of the dashboard API', async () => {
    const { calls } = mockApi({ [ME]: { body: ADMIN }, [DASH]: { body: FIGURES } })
    renderApp('/admin/dashboard')
    expect(
      await screen.findByRole('heading', { name: /^Good (morning|afternoon|evening), Bright Minds Academy$/ }),
    ).toBeInTheDocument()
    const menu = screen.getByRole('navigation', { name: 'Academy Admin menu' })
    expect(within(menu).getAllByRole('link').map((a) => [a.textContent, a.getAttribute('href')])).toEqual(MENU)
    expect(within(menu).getByRole('link', { name: 'Dashboard' })).toHaveAttribute('aria-current', 'page')
    await waitFor(() => expect(screen.getByText('Active Classes').nextElementSibling).toHaveTextContent('4'))
    expect(screen.getByText('Enrolled Students').nextElementSibling).toHaveTextContent('8')
    // billing figures come from the API (Day 5), money as the server sent it
    expect(screen.getByText('Revenue (MTD)').nextElementSibling).toHaveTextContent('PKR 1250.50')
    expect(screen.getByText('Overdue Invoices').nextElementSibling).toHaveTextContent('2')
    expect(screen.getByRole('link', { name: 'See invoices' })).toHaveAttribute('href', '/admin/fees/invoices?status=overdue')
    expect(screen.getByRole('link', { name: 'Tutor join requests waiting: 1' })).toBeInTheDocument()
    expect(screen.queryByText('Welcome to Tutomax')).toBeNull()
    expect(screen.getByRole('button', { name: 'Sign out' })).toBeInTheDocument()
    expect(calls.map((c) => c.key)).toEqual([ME, DASH])
    expect(await a11yViolations()).toEqual([])
  })

  it('a new academy gets the empty state of screen 10 from the API', async () => {
    mockApi({
      [ME]: { body: ADMIN },
      [DASH]: { body: { ...FIGURES, active_classes: 0, enrolled_students: 0, pending_join_requests: 0 } },
    })
    renderApp('/admin/dashboard')
    expect(await screen.findByRole('heading', { name: 'Welcome to Tutomax' })).toBeInTheDocument()
    expect(screen.queryByText('Active Classes')).toBeNull()
    expect(await a11yViolations()).toEqual([])
  })

  it('a failed load shows the message, no figures, and Try again loads them', async () => {
    let tries = 0
    mockApi({
      [ME]: { body: ADMIN },
      [DASH]: () => (++tries === 1 ? ERR(500, 'error', 'The figures could not be loaded.') : { body: FIGURES }),
    })
    renderApp('/admin/dashboard')
    expect(await screen.findByText('The figures could not be loaded.')).toHaveAttribute('role', 'status')
    expect(screen.getByText('Active Classes').nextElementSibling).toHaveTextContent('No figure')
    expect(screen.queryByText('Welcome to Tutomax')).toBeNull()
    expect(await a11yViolations()).toEqual([])
    await userEvent.setup().click(screen.getByRole('button', { name: 'Try again' }))
    await waitFor(() => expect(screen.getByText('Active Classes').nextElementSibling).toHaveTextContent('4'))
    expect(screen.queryByText('The figures could not be loaded.')).toBeNull()
  })

  // Join Requests (S2-07, join-requests.test.tsx) and Classes (S2-09, classes.test.tsx) are built.
  it.each(MENU.slice(1).filter(([label]) => !['Classes', 'Enrollment', 'Terms', 'Grade History', 'Fee Structures & Invoices', 'Join Requests', 'Reports', 'Users & Invitations', 'Settings & Audit Trail', 'Notifications'].includes(label)))('%s has its own route that says it is not built', async (label, path) => {
    mockApi({ [ME]: { body: ADMIN } })
    renderApp(path)
    expect(await screen.findByRole('heading', { name: label })).toBeInTheDocument()
    expect(screen.getByText('Not built yet')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: label })).toHaveAttribute('aria-current', 'page')
    await waitFor(() => expect(document.title).toBe(`${label} | Tutomax`)) // title is set in an effect
    expect(await a11yViolations()).toEqual([])
  })

  it('moves between pages from the menu', async () => {
    mockApi({ [ME]: { body: ADMIN }, [DASH]: { body: FIGURES } })
    renderApp('/admin/dashboard')
    await userEvent.setup().click(await screen.findByRole('link', { name: 'Join Requests' }))
    expect(screen.getByRole('heading', { name: 'Join Requests' })).toBeInTheDocument()
  })

  it.each(['/admin', '/admin/nothing-here'])('%s goes to the dashboard', async (path) => {
    mockApi({ [ME]: { body: ADMIN }, [DASH]: { body: FIGURES } })
    renderApp(path)
    expect(await screen.findByText('Academy dashboard')).toBeInTheDocument()
  })

  it.each(['tutor', 'parent', 'student', 'platform_admin'])('role %s gets Access denied', async (role) => {
    mockApi({ [ME]: { body: { ...TUTOR, role } } })
    renderApp('/admin/join-requests')
    expect(await screen.findByRole('heading', { name: 'Access denied' })).toBeInTheDocument()
    expect(screen.queryByRole('navigation', { name: 'Academy Admin menu' })).toBeNull()
  })

  it('a signed-out visitor is sent to sign in', async () => {
    mockApi({ [ME]: NOT_LOGGED_IN })
    renderApp('/admin/dashboard')
    expect(await screen.findByRole('heading', { name: 'Sign in to continue' })).toBeInTheDocument()
  })
})

describe('Admin dashboard view (screens 09, 10)', () => {
  it('screen 10: a new academy sees the empty state and the way to the first class', () => {
    view({})
    expect(screen.getByRole('heading', { name: 'Welcome to Tutomax' })).toBeInTheDocument()
    expect(screen.getByText('Your academy is set up - start by creating your first class.')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: '+ Create Your First Class' })).toHaveAttribute('href', '/admin/classes')
    expect(screen.queryByText(/join requests waiting/)).toBeNull()
  })

  it('screen 10: a waiting tutor is still visible before the first class exists', () => {
    view({ pending_join_requests: 2 })
    expect(screen.getByRole('link', { name: 'Tutor join requests waiting: 2' })).toHaveAttribute('href', '/admin/join-requests')
  })

  it('screen 09: shows the counts it is given', () => {
    view({ active_classes: 4, enrolled_students: 8, pending_join_requests: 1 })
    expect(screen.getByRole('heading', { name: /Crescent Tutors$/ })).toBeInTheDocument()
    expect(screen.getByText('Active Classes').nextElementSibling).toHaveTextContent('4')
    expect(screen.getByText('Enrolled Students').nextElementSibling).toHaveTextContent('8')
    expect(screen.queryByText(/Loading figures/)).toBeNull()
    expect(screen.getByRole('link', { name: 'Tutor join requests waiting: 1' })).toBeInTheDocument()
  })

  it('greets by time of day', () => {
    expect([0, 11, 12, 16, 17, 23].map(greeting)).toEqual([
      'Good morning', 'Good morning', 'Good afternoon', 'Good afternoon', 'Good evening', 'Good evening',
    ])
  })
})
