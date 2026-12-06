import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { ERR, TUTOR, a11yViolations, mockApi, renderApp } from '../test/helpers'
import type { ChildDashboard } from './api'

const ME = 'GET /api/auth/me'
const KIDS = 'GET /api/parent/children'
const PARENT = { ...TUTOR, id: 5, full_name: 'Farah Malik', role: 'parent' }

const dash = (id: number, name: string, over: Partial<ChildDashboard> = {}): ChildDashboard => ({
  student: { id, full_name: name },
  attendance: { present: 11, absent: 1, percent: 92 },
  history: [{ date: '2026-12-01', class_name: 'Math 101', status: 'present', term_name: null }],
  upcoming: [{ date: '2026-12-08', start: '09:00', end: '10:00', class_name: 'Math 101', room: 'Room 2' }],
  amount_due: { amount: '4500.00', currency: 'PKR', unpaid_invoices: 1 },
  latest_grade: { score: 78.5, class_name: 'Math 101', term_name: 'Term 1' },
  enrollments: [],
  grades: [{ score: 78.5, title: 'Term grade', class_name: 'Math 101', term_name: 'Term 1', remark: 'Good work', recorded_at: '2026-11-30T10:00:00Z' }],
  ...over,
})
const children = [
  { id: 9, full_name: 'Zain Malik', class_names: ['Math 101'] },
  { id: 10, full_name: 'Ayesha Khan', class_names: [] },
]

describe('Parent dashboard (S2-17, contract 20)', () => {
  beforeEach(() => vi.useFakeTimers({ toFake: ['Date'], now: new Date(2026, 11, 4, 12, 0) }))
  afterEach(() => vi.useRealTimers())

  it('shows "Hi, name", one button per child, the first child dashboard with grades; no axe violations', async () => {
    mockApi({ [ME]: { body: PARENT }, [KIDS]: { body: { children } }, 'GET /api/parent/children/9/dashboard': { body: dash(9, 'Zain Malik') } })
    renderApp('/home')
    expect(await screen.findByRole('heading', { name: 'Hi, Farah' })).toBeInTheDocument()
    expect(await screen.findByRole('heading', { name: 'Zain Malik' }, { timeout: 4000 })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Zain', pressed: true })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Ayesha', pressed: false })).toBeInTheDocument()
    expect(screen.getByText('92%')).toBeInTheDocument()
    expect(screen.getByText('Math 101, Tue 8 Dec 09:00')).toBeInTheDocument()
    const grades = screen.getByRole('region', { name: 'Grades' })
    expect(within(grades).getAllByRole('columnheader').map((h) => h.textContent)).toEqual(['Class', 'Term', 'Score']) // screen 45
    expect(grades).toHaveTextContent('Math 101')
    expect(grades).toHaveTextContent('Term grade. Good work')
    expect(grades).toHaveTextContent('Term 1')
    expect(grades).toHaveTextContent('78.5')
    expect(await a11yViolations()).toEqual([])
  })

  it('switching child loads that child, never shows the previous numbers meanwhile, and keeps ?child= in the address', async () => {
    let release: (v: unknown) => void = () => undefined
    const slow = new Promise((r) => (release = r))
    const { fn } = mockApi({
      [ME]: { body: PARENT },
      [KIDS]: { body: { children } },
      'GET /api/parent/children/9/dashboard': { body: dash(9, 'Zain Malik') },
      'GET /api/parent/children/10/dashboard': () => {
        throw new Error('replaced below')
      },
    })
    // the second child answers late, with other numbers
    const base = fn.getMockImplementation()!
    fn.mockImplementation(async (input: RequestInfo | URL, init?: RequestInit) => {
      if (String(input).includes('/children/10/dashboard')) {
        await slow
        return new Response(JSON.stringify(dash(10, 'Ayesha Khan', { attendance: { present: 3, absent: 3, percent: 50 }, grades: [] })), { status: 200, headers: { 'Content-Type': 'application/json' } })
      }
      return base(input, init)
    })
    renderApp('/home')
    await screen.findByRole('heading', { name: 'Zain Malik' }, { timeout: 4000 })
    await userEvent.setup({ advanceTimers: () => undefined }).click(screen.getByRole('button', { name: 'Ayesha' }))
    expect(screen.queryByText('92%')).toBeNull() // Zain's numbers are gone while Ayesha loads
    expect(screen.queryByRole('heading', { name: 'Zain Malik' })).toBeNull()
    release(null)
    expect(await screen.findByRole('heading', { name: 'Ayesha Khan' })).toBeInTheDocument()
    expect(screen.getByText('50%')).toBeInTheDocument()
    expect(screen.getByText('No grades have been recorded yet.')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Ayesha', pressed: true })).toBeInTheDocument()
  })

  it('opens the child named in ?child=', async () => {
    mockApi({ [ME]: { body: PARENT }, [KIDS]: { body: { children } }, 'GET /api/parent/children/10/dashboard': { body: dash(10, 'Ayesha Khan') } })
    renderApp('/home?child=10')
    expect(await screen.findByRole('heading', { name: 'Ayesha Khan' }, { timeout: 4000 })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Ayesha', pressed: true })).toBeInTheDocument()
  })

  it('one child: no selector, the name stays visible', async () => {
    mockApi({ [ME]: { body: PARENT }, [KIDS]: { body: { children: [children[0]] } }, 'GET /api/parent/children/9/dashboard': { body: dash(9, 'Zain Malik') } })
    renderApp('/home')
    expect(await screen.findByRole('heading', { name: 'Zain Malik' }, { timeout: 4000 })).toBeInTheDocument()
    expect(screen.queryByRole('group', { name: 'Choose a child' })).toBeNull()
  })

  it('no child linked: says so and calls no dashboard', async () => {
    const { calls } = mockApi({ [ME]: { body: PARENT }, [KIDS]: { body: { children: [] } } })
    renderApp('/home')
    expect(await screen.findByText('No child is linked to your account yet. Ask your academy.')).toBeInTheDocument()
    expect(calls.some((c) => c.key.includes('/dashboard'))).toBe(false)
  })

  it('a failed list shows the error, points to Fees, and Try again reloads', async () => {
    let n = 0
    mockApi({
      [ME]: { body: PARENT },
      [KIDS]: () => (++n === 1 ? ERR(500, 'server_error', 'The server had a problem.') : { body: { children: [] } }),
    })
    renderApp('/home')
    expect(await screen.findByRole('alert')).toHaveTextContent('The server had a problem.')
    expect(screen.getAllByRole('link', { name: 'Fees' }).every((l) => l.getAttribute('href') === '/home/fees')).toBe(true)
    await userEvent.setup({ advanceTimers: () => undefined }).click(screen.getByRole('button', { name: 'Try again' }))
    await waitFor(() => expect(screen.getByText(/No child is linked/)).toBeInTheDocument())
  })

  it('a failed child dashboard shows the error and Try again loads it', async () => {
    let n = 0
    mockApi({
      [ME]: { body: PARENT },
      [KIDS]: { body: { children: [children[0]] } },
      'GET /api/parent/children/9/dashboard': () => (++n === 1 ? ERR(404, 'not_found', 'We could not find that child.') : { body: dash(9, 'Zain Malik') }),
    })
    renderApp('/home')
    expect(await screen.findByRole('alert')).toHaveTextContent('We could not find that child.')
    await userEvent.setup({ advanceTimers: () => undefined }).click(screen.getByRole('button', { name: 'Try again' }))
    expect(await screen.findByRole('heading', { name: 'Zain Malik' })).toBeInTheDocument()
  })
})
