import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { ERR, TUTOR, a11yViolations, mockApi, renderApp } from '../test/helpers'
import type { StudentDashboard } from './api'
import { nextClass } from './StudentHome'

const ME = 'GET /api/auth/me'
const DASH = 'GET /api/student/dashboard'
const STUDENT = { ...TUTOR, id: 9, full_name: 'Zain Malik', role: 'student' }

const data = (over: Partial<StudentDashboard> = {}): StudentDashboard => ({
  student: { id: 9, full_name: 'Zain Malik' },
  attendance: { present: 11, absent: 1, percent: 92 },
  history: [
    { date: '2026-12-01', class_name: 'Math 101', status: 'present' },
    { date: '2026-11-26', class_name: 'Chem 2', status: 'absent' },
  ],
  upcoming: [
    { date: '2026-12-08', start: '09:00', end: '10:00', class_name: 'Math 101', room: 'Room 2' },
    { date: '2026-12-09', start: '11:00', end: '12:00', class_name: 'Chem 2', room: null },
  ],
  amount_due: { amount: '5243.08', currency: 'PKR', unpaid_invoices: 2 },
  latest_grade: null,
  enrollments: [
    { id: 1, class_name: 'Math 101', subject: 'Mathematics', start_date: '2026-11-02', end_date: null, status: 'Active' },
    { id: 2, class_name: 'Old Class', subject: 'Biology', start_date: '2026-06-01', end_date: '2026-11-20', status: 'Ended' },
  ],
  ...over,
})

const open = async (body: unknown = data(), extra: Parameters<typeof mockApi>[0] = {}) => {
  const api = mockApi({ [ME]: { body: STUDENT }, [DASH]: { body }, ...extra })
  renderApp('/home')
  await screen.findByRole('heading', { name: 'Hi, Zain' }, { timeout: 4000 })
  return api
}

describe('Student dashboard (S2-11, contract 19)', () => {
  // Only the date is faked, so "next class" does not depend on the day the tests run.
  beforeEach(() => vi.useFakeTimers({ toFake: ['Date'], now: new Date(2026, 11, 4, 12, 0) }))
  afterEach(() => vi.useRealTimers())

  it('shows the facts in words, upcoming classes, attendance history and the ended enrollment read-only; no axe violations', async () => {
    await open()
    expect(screen.getByText('92%')).toBeInTheDocument()
    expect(screen.getByText('Math 101, Tue 8 Dec 09:00')).toBeInTheDocument()
    expect(screen.getByText('PKR 5243.08')).toBeInTheDocument()
    expect(screen.getByText('2 unpaid invoices.')).toBeInTheDocument()
    expect(screen.queryByText('Latest grade')).not.toBeInTheDocument()
    const up = screen.getByRole('region', { name: 'Upcoming classes' })
    expect(up).toHaveTextContent('Tue 8 Dec, 09:00 to 10:00, Room 2')
    expect(up).toHaveTextContent('Wed 9 Dec, 11:00 to 12:00')
    const hist = screen.getByRole('region', { name: 'Attendance history' })
    expect(hist).toHaveTextContent('11 present, 1 absent.')
    expect(hist).toHaveTextContent('1 Dec 2026, Math 101')
    expect(hist).toHaveTextContent('Present')
    expect(hist).toHaveTextContent('Absent')
    const ended = screen.getByRole('region', { name: 'Ended enrollments' })
    expect(ended).toHaveTextContent('Old Class (Biology)')
    expect(ended).toHaveTextContent('Enrollment ended 20 Nov 2026. Read-only access.')
    expect(ended).not.toHaveTextContent('Math 101')
    await waitFor(() => expect(document.title).toBe('Home | Tutomax'))
    expect(await a11yViolations()).toEqual([])
  })

  it('empty student: honest empty words, no ended section, nothing to pay', async () => {
    await open(
      data({
        attendance: { present: 0, absent: 0, percent: null },
        history: [],
        upcoming: [],
        amount_due: { amount: '0.00', currency: 'PKR', unpaid_invoices: 0 },
        enrollments: [],
      }),
    )
    expect(screen.getByText('No sessions marked yet')).toBeInTheDocument()
    expect(screen.getByText('No class coming up')).toBeInTheDocument()
    expect(screen.getByText('Nothing to pay')).toBeInTheDocument()
    expect(screen.getByText('No attendance has been marked yet.')).toBeInTheDocument()
    expect(screen.getByText(/No class is scheduled for you/)).toBeInTheDocument()
    expect(screen.queryByRole('region', { name: 'Ended enrollments' })).not.toBeInTheDocument()
    expect(await a11yViolations()).toEqual([])
  })

  it('shows the latest grade tile when the API sends one, and a singular invoice', async () => {
    await open(data({ latest_grade: { score: 87.5, class_name: 'Math 101', term_name: 'Current Term' }, amount_due: { amount: '100.00', currency: 'PKR', unpaid_invoices: 1 } }))
    expect(screen.getByText('87.5 (Math 101, Current Term)')).toBeInTheDocument()
    expect(screen.getByText('1 unpaid invoice.')).toBeInTheDocument()
  })

  it('a very long class name is shown in full (wrapping is a style rule, checked in the browser run)', async () => {
    const long = 'Advanced Mathematics and Statistics for Pre-University Students Section Alpha-Beta'
    await open(data({ history: [{ date: '2026-12-01', class_name: long, status: 'present' }] }))
    expect(screen.getByRole('region', { name: 'Attendance history' })).toHaveTextContent(long)
  })

  it('groups the history by term when the API names one; marks outside a term get their own heading', async () => {
    await open(
      data({
        history: [
          { date: '2026-12-01', class_name: 'Math 101', status: 'present', term_name: 'Winter Term' },
          { date: '2026-11-26', class_name: 'Chem 2', status: 'absent', term_name: 'Winter Term' },
          { date: '2026-08-03', class_name: 'Math 101', status: 'present', term_name: null },
        ],
      }),
    )
    expect(screen.getByRole('heading', { level: 3, name: 'Winter Term' })).toBeInTheDocument()
    expect(screen.getByRole('list', { name: 'Attendance, Winter Term' }).children).toHaveLength(2)
    expect(screen.getByRole('list', { name: 'Attendance, Outside a term' })).toHaveTextContent('3 Aug 2026, Math 101')
    expect(await a11yViolations()).toEqual([])
  })

  it('the next class tile skips a session of today that is already over; the list keeps it', () => {
    const rows = [
      { date: '2026-12-04', start: '09:00', end: '10:00', class_name: 'Morning', room: null },
      { date: '2026-12-04', start: '20:00', end: '21:00', class_name: 'Evening', room: null },
    ]
    expect(nextClass(rows, new Date(2026, 11, 4, 8, 0))?.class_name).toBe('Morning')
    expect(nextClass(rows, new Date(2026, 11, 4, 9, 30))?.class_name).toBe('Morning')
    expect(nextClass(rows, new Date(2026, 11, 4, 10, 0))?.class_name).toBe('Evening')
    expect(nextClass(rows, new Date(2026, 11, 4, 22, 0))).toBeUndefined()
  })

  it('a failed load shows the server text with Try again, and Try again loads it', async () => {
    let n = 0
    mockApi({ [ME]: { body: STUDENT }, [DASH]: () => (++n === 1 ? ERR(404, 'not_found', 'Not found.') : { body: data() }) })
    renderApp('/home')
    expect(await screen.findByRole('alert')).toHaveTextContent('Not found.')
    await userEvent.setup().click(screen.getByRole('button', { name: 'Try again' }))
    expect(await screen.findByRole('heading', { name: 'Hi, Zain' })).toBeInTheDocument()
  })

  it('a server error shows its message; Fees is a link, Alerts is marked soon', async () => {
    mockApi({ [ME]: { body: STUDENT }, [DASH]: ERR(500, 'server_error', 'Something went wrong on our side.') })
    renderApp('/home')
    expect(await screen.findByRole('alert')).toHaveTextContent('Something went wrong on our side.')
    expect(screen.getByRole('link', { name: 'Fees' })).toHaveAttribute('href', '/home/fees')
    expect(screen.queryByRole('link', { name: 'Alerts' })).not.toBeInTheDocument()
  })

  it('a parent gets the pointer to Fees and no dashboard call', async () => {
    const { calls } = mockApi({ [ME]: { body: { ...STUDENT, role: 'parent' } } })
    renderApp('/home')
    expect(await screen.findByText(/Your child's invoices are under Fees/)).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Go to Fees' })).toHaveAttribute('href', '/home/fees')
    expect(calls.map((c) => c.key)).toEqual([ME])
  })
})
