import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import { ERR, TUTOR, a11yViolations, mockApi, renderApp } from '../test/helpers'
import { periodName, reportQuery } from './reportsApi'

const ME = 'GET /api/auth/me'
const ADMIN = { ...TUTOR, id: 1, full_name: 'Nadia Admin', role: 'academy_admin' }
const ATT = 'GET /api/admin/reports/attendance'
const REV = 'GET /api/admin/reports/revenue'
const CLASSES = 'GET /api/admin/classes'
const STUDENTS = 'GET /api/admin/students'

const ROW = { label: 'Math 101', sessions: 3, present: 2, absent: 1, present_percent: '66.67', absent_percent: '33.33' }
const ATTENDANCE = {
  type: 'attendance', scope: 'academy', period_start: '2026-11-01', period_end: '2026-11-30', row_label: 'Class',
  rows: [ROW], total: { ...ROW, label: 'Total' }, empty: false,
}
const MONEY = { label: 'Math 101', invoices: 3, billed: '15729.24', paid_invoices: 1, collected: '5243.08', outstanding: '10486.16', overdue: '5243.08' }
const REVENUE = {
  type: 'revenue', scope: 'academy', period_start: '2026-10-01', period_end: '2026-12-31', row_label: 'Class', currency: 'PKR',
  rows: [MONEY], total: { ...MONEY, label: 'Total' }, empty: false,
}

describe('Report form (screen 27)', () => {
  it('offers attendance and revenue only and opens the result with the chosen period', async () => {
    const { fn } = mockApi({ [ME]: { body: ADMIN }, [ATT]: { body: ATTENDANCE } })
    renderApp('/admin/reports')
    const user = userEvent.setup()
    expect(await screen.findByRole('heading', { name: 'Generate a Report' })).toBeInTheDocument()
    expect(within(screen.getByLabelText('Report Type')).getAllByRole('option').map((o) => o.textContent)).toEqual(['Attendance', 'Revenue'])
    expect(await a11yViolations()).toEqual([])
    const day = screen.getByLabelText('Any day in the month')
    await user.clear(day)
    await user.type(day, '2026-11-17')
    await user.click(screen.getByRole('button', { name: 'Generate Report' }))
    expect(await screen.findByRole('heading', { name: 'Attendance Report - Nov 2026' })).toBeInTheDocument()
    expect(fn.mock.calls.map((c) => String(c[0]))).toContain('/api/admin/reports/attendance?scope=academy&period=monthly&start_date=2026-11-17')
  })

  it('asks for a class and for both days of a custom range before sending anything', async () => {
    const { calls } = mockApi({ [ME]: { body: ADMIN }, [CLASSES]: { body: { classes: [] } } })
    renderApp('/admin/reports')
    const user = userEvent.setup()
    await user.selectOptions(await screen.findByLabelText('Scope'), 'class')
    await user.selectOptions(screen.getByLabelText('Period'), 'custom')
    await user.clear(screen.getByLabelText('From'))
    await user.click(screen.getByRole('button', { name: 'Generate Report' }))
    expect(screen.getByText('Choose a class from the list.')).toBeInTheDocument()
    expect(screen.getByText('Enter the first day.')).toBeInTheDocument()
    expect(screen.getByText('Enter the last day.')).toBeInTheDocument()
    expect(calls.filter((c) => c.key.includes('/reports/'))).toHaveLength(0)
  })

  it.each([
    ['2026-11-30', '2026-11-01', 'The end date cannot be before the start date.'],
    ['2025-01-01', '2026-01-02', 'A report can cover at most 366 days.'],
  ])('refuses the range %s to %s', async (from, to, message) => {
    mockApi({ [ME]: { body: ADMIN } })
    renderApp('/admin/reports')
    const user = userEvent.setup()
    await user.selectOptions(await screen.findByLabelText('Period'), 'custom')
    await user.clear(screen.getByLabelText('From'))
    await user.type(screen.getByLabelText('From'), from)
    await user.type(screen.getByLabelText('To'), to)
    await user.click(screen.getByRole('button', { name: 'Generate Report' }))
    expect(screen.getByText(message)).toBeInTheDocument()
  })

  it('sends the chosen student', async () => {
    const { fn } = mockApi({
      [ME]: { body: ADMIN },
      [STUDENTS]: { body: { students: [{ id: 8, full_name: 'Zain Malik', email: 'zain@example.test' }] } },
      [REV]: { body: { ...REVENUE, scope: 'student' } },
    })
    renderApp('/admin/reports')
    const user = userEvent.setup()
    await user.selectOptions(await screen.findByLabelText('Report Type'), 'revenue')
    await user.selectOptions(screen.getByLabelText('Scope'), 'student')
    await screen.findByRole('option', { name: 'Zain Malik (zain@example.test)' })
    await user.selectOptions(screen.getByLabelText('Student'), '8')
    await user.selectOptions(screen.getByLabelText('Period'), 'quarterly')
    await user.click(screen.getByRole('button', { name: 'Generate Report' }))
    await screen.findByRole('list', { name: 'Revenue by class' })
    expect(fn.mock.calls.map((c) => String(c[0])).some((u) => u.startsWith('/api/admin/reports/revenue?scope=student&student_user_id=8&period=quarterly'))).toBe(true)
  })
})

describe('Report results (screens 28, 30, 31)', () => {
  const NOV = '/admin/reports/attendance?scope=academy&period=monthly&start_date=2026-11-01'

  it('shows the attendance rows, the total and a CSV link for the same report', async () => {
    mockApi({ [ME]: { body: ADMIN }, [ATT]: { body: ATTENDANCE } })
    renderApp(NOV)
    const rows = within(await screen.findByRole('table')).getAllByRole('row')
    expect(rows).toHaveLength(3)
    expect(rows[1]).toHaveTextContent('Math 101366.67 % (2)33.33 % (1)')
    expect(rows[2]).toHaveTextContent('Total')
    expect(screen.getByRole('link', { name: 'Export CSV' })).toHaveAttribute(
      'href',
      '/api/admin/reports/attendance?scope=academy&period=monthly&start_date=2026-11-01&format=csv',
    )
    expect(await a11yViolations()).toEqual([])
  })

  it('shows revenue totals and money as the server sent it', async () => {
    mockApi({ [ME]: { body: ADMIN }, [REV]: { body: REVENUE } })
    renderApp('/admin/reports/revenue?period=quarterly&start_date=2026-11-17')
    expect(await screen.findByRole('heading', { name: 'Revenue Report - Q4 2026' })).toBeInTheDocument()
    expect(screen.getByText('Total Collected').nextElementSibling).toHaveTextContent('PKR 5243.08')
    expect(screen.getByRole('list', { name: 'Revenue by class' })).toHaveTextContent('PKR 15729.24 (3 issued)')
    expect(await a11yViolations()).toEqual([])
  })

  it('says there is no data for an empty period and offers no export (screen 31)', async () => {
    mockApi({ [ME]: { body: ADMIN }, [ATT]: { body: { ...ATTENDANCE, rows: [], empty: true } } })
    renderApp(NOV)
    expect(await screen.findByText('No records found for the selected period.')).toBeInTheDocument()
    expect(screen.queryByRole('table')).toBeNull()
    expect(screen.queryByRole('link', { name: 'Export CSV' })).toBeNull()
    expect(await a11yViolations()).toEqual([])
  })

  it('shows the server message and retries', async () => {
    let n = 0
    mockApi({ [ME]: { body: ADMIN }, [ATT]: () => (n++ === 0 ? ERR(404, 'not_found', 'We could not find that class.') : { body: ATTENDANCE }) })
    renderApp(NOV)
    expect(await screen.findByText('We could not find that class.')).toBeInTheDocument()
    await userEvent.setup().click(screen.getByRole('button', { name: 'Try again' }))
    await waitFor(() => expect(screen.getByRole('table')).toBeInTheDocument())
  })

  it('sends an unknown report name back to the form', async () => {
    mockApi({ [ME]: { body: ADMIN } })
    renderApp('/admin/reports/grades')
    expect(await screen.findByRole('heading', { name: 'Generate a Report' })).toBeInTheDocument()
  })
})

describe('report helpers', () => {
  it('passes only the documented keys on, never a typed format', () => {
    expect(reportQuery(new URLSearchParams('start_date=2026-11-01&format=csv&x=1&scope=academy'))).toBe('scope=academy&start_date=2026-11-01')
  })
  it('names the periods', () => {
    expect(periodName('monthly', '2026-09-01', '2026-09-30')).toBe('Sep 2026')
    expect(periodName(null, '2026-09-01', '2026-09-30')).toBe('Sep 2026')
    expect(periodName('quarterly', '2026-07-01', '2026-09-30')).toBe('Q3 2026')
    expect(periodName('custom', '2026-11-25', '2026-11-26')).toBe('25 Nov 2026 to 26 Nov 2026')
  })
})
