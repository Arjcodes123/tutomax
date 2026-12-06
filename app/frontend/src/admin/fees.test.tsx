import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import { ERR, TUTOR, a11yViolations, mockApi, renderApp } from '../test/helpers'
import type { AdminClass } from './classesApi'
import type { Fee, InvoiceDetail, Invoice } from './feesApi'

const ME = 'GET /api/auth/me'
const ADMIN = { ...TUTOR, id: 1, full_name: 'Nadia Admin', role: 'academy_admin' }
const FEES_URL = 'GET /api/admin/fee-structures'
const MATH: AdminClass = {
  id: 4, name: 'Math 101', subject: 'Mathematics', code: 'MATH-101', room: null, start_date: '2026-09-01', end_date: null,
  is_active: true, tutor: { id: 2, full_name: 'Sana Rahim' }, schedule: [], enrolled_count: 1,
}
const OLDCLS: AdminClass = { ...MATH, id: 6, name: 'Chem 2', code: 'CHEM-2', is_active: false }
const FEE: Fee = { id: 7, name: 'Maths fee', class_id: 4, class_name: 'Math 101', amount: '4500.50', billing_cycle: 'monthly', is_active: true }
const WIDE: Fee = { id: 8, name: 'Registration', class_id: null, class_name: null, amount: '1000.00', billing_cycle: 'quarterly', is_active: false }
const LIST = { currency: 'PKR', tax_rate: '16.50', fee_structures: [FEE, WIDE] }

const INV: Invoice = {
  id: 12, number: 'INV-00012', student: { id: 8, full_name: 'Zain Malik' }, class_name: 'Math 101', description: 'Maths fee, Dec 2026',
  period_start: '2026-12-01', period_end: '2026-12-31', due_date: '2026-12-16', currency: 'PKR', subtotal: '4500.50', tax_rate: '16.50',
  tax_amount: '742.58', total: '5243.08', status: 'unpaid', paid_at: null, issued_at: '2026-12-02T08:00:00Z',
}
const LATE: Invoice = { ...INV, id: 13, number: 'INV-00013', student: { id: 9, full_name: 'Hira Noor' }, status: 'overdue' }
const DETAIL: InvoiceDetail = { ...INV, lines: [{ description: 'Maths fee, Dec 2026', amount: '4500.50' }], payments: [] }
const COUNTS = { paid: 3, unpaid: 1, overdue: 1 }

describe('Fee structures (screens 22, 23)', () => {
  it('lists active and deactivated fees with words for status, academy-wide and the money as sent', async () => {
    mockApi({ [ME]: { body: ADMIN }, [FEES_URL]: { body: LIST } })
    renderApp('/admin/fees')
    expect(await screen.findByRole('heading', { name: 'Fee Structures' })).toBeInTheDocument()
    const cards = within(await screen.findByRole('list', { name: 'All fee structures' })).getAllByRole('listitem')
    expect(cards).toHaveLength(2)
    expect(within(cards[0]).getByText('PKR 4500.50')).toBeInTheDocument()
    expect(within(cards[0]).getByText('Active')).toBeInTheDocument()
    expect(within(cards[0]).getByText('Monthly')).toBeInTheDocument()
    expect(within(cards[1]).getByText('Academy-wide')).toBeInTheDocument()
    expect(within(cards[1]).getByText('Deactivated')).toBeInTheDocument()
    expect(within(cards[1]).queryByRole('link', { name: /Edit/ })).toBeNull()
    expect(screen.getByRole('link', { name: '+ Add Fee Structure' })).toHaveAttribute('href', '/admin/fees/new')
    expect(await a11yViolations()).toEqual([])
  })

  it('shows the empty state', async () => {
    mockApi({ [ME]: { body: ADMIN }, [FEES_URL]: { body: { ...LIST, fee_structures: [] } } })
    renderApp('/admin/fees')
    expect(await screen.findByText(/No fee structures yet/)).toBeInTheDocument()
  })

  it('asks before deactivating, Cancel changes nothing, confirm deactivates', async () => {
    const { calls } = mockApi({
      [ME]: { body: ADMIN },
      [FEES_URL]: { body: LIST },
      'POST /api/admin/fee-structures/7/deactivate': { body: { ...FEE, is_active: false } },
    })
    renderApp('/admin/fees')
    const user = userEvent.setup()
    await user.click(await screen.findByRole('button', { name: 'Deactivate Maths fee' }))
    expect(screen.getByText('Deactivate Maths fee?')).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Cancel' }))
    expect(calls.filter((c) => c.key.startsWith('POST'))).toHaveLength(0)
    await user.click(screen.getByRole('button', { name: 'Deactivate Maths fee' }))
    await user.click(screen.getByRole('button', { name: 'Deactivate Fee' }))
    expect(await screen.findByText('Maths fee is deactivated.')).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Deactivate Maths fee' })).toBeNull()
  })

  it('add: checks the fields before sending, then sends class, amount and cycle, and lists the notice', async () => {
    const { calls } = mockApi({
      [ME]: { body: ADMIN },
      [FEES_URL]: { body: LIST },
      'GET /api/admin/classes': { body: { classes: [MATH, OLDCLS] } },
      'POST /api/admin/fee-structures': (b) => ({ status: 201, body: { ...FEE, id: 9, name: b.name, amount: '4500.00' } }),
    })
    renderApp('/admin/fees/new')
    const user = userEvent.setup()
    expect(await screen.findByRole('heading', { name: 'Add Fee Structure' })).toBeInTheDocument()
    await screen.findByLabelText('Name')
    expect(screen.getByText(/16\.50 % \(set for the whole academy, read only here\)/)).toBeInTheDocument()
    // the deactivated class is not offered for a new fee
    expect(screen.queryByRole('option', { name: /Chem 2/ })).toBeNull()
    await user.click(screen.getByRole('button', { name: 'Save' }))
    expect(screen.getByLabelText('Name')).toHaveAccessibleDescription('Enter a name for the fee.')
    expect(screen.getByLabelText(/^Amount/)).toHaveAccessibleDescription('Enter the amount.')
    expect(screen.getByLabelText('Billing Cycle')).toHaveAccessibleDescription('Choose monthly or quarterly.')
    await user.type(screen.getByLabelText('Name'), '  Physics fee ')
    await user.type(screen.getByLabelText(/^Amount/), '12.345')
    await user.selectOptions(screen.getByLabelText('Billing Cycle'), 'Quarterly')
    await user.click(screen.getByRole('button', { name: 'Save' }))
    expect(screen.getByLabelText(/^Amount/)).toHaveAccessibleDescription(/at most 2 decimals/)
    expect(calls.filter((c) => c.key.startsWith('POST'))).toHaveLength(0)
    await user.clear(screen.getByLabelText(/^Amount/))
    await user.type(screen.getByLabelText(/^Amount/), '4500')
    await user.selectOptions(screen.getByLabelText('Applies To'), 'Math 101 (MATH-101)')
    await user.click(screen.getByRole('button', { name: 'Save' }))
    expect(await screen.findByText('Physics fee was saved.')).toBeInTheDocument()
    expect(calls.find((c) => c.key.startsWith('POST'))?.body).toEqual({
      name: 'Physics fee', class_id: 4, amount: '4500', billing_cycle: 'quarterly',
    })
  })

  it('shows the API field error for a name that is taken', async () => {
    mockApi({
      [ME]: { body: ADMIN },
      [FEES_URL]: { body: LIST },
      'GET /api/admin/classes': { body: { classes: [MATH] } },
      'POST /api/admin/fee-structures': ERR(409, 'fee_exists', 'An active fee with this name already exists.', { fields: { name: 'This name is already used.' } }),
    })
    renderApp('/admin/fees/new')
    const user = userEvent.setup()
    await user.type(await screen.findByLabelText('Name'), 'Maths fee')
    await user.type(screen.getByLabelText(/^Amount/), '10')
    await user.selectOptions(screen.getByLabelText('Billing Cycle'), 'Monthly')
    await user.click(screen.getByRole('button', { name: 'Save' }))
    await waitFor(() => expect(screen.getByLabelText('Name')).toHaveAccessibleDescription('This name is already used.'))
    expect(screen.getByRole('alert')).toHaveTextContent('An active fee with this name already exists.')
  })

  it('edit: pre-filled, and a fee in use cannot change its class or cycle (the server text is shown)', async () => {
    const { calls } = mockApi({
      [ME]: { body: ADMIN },
      [FEES_URL]: { body: LIST },
      'GET /api/admin/classes': { body: { classes: [MATH] } },
      'PUT /api/admin/fee-structures/7': ERR(409, 'fee_in_use', 'Invoices already use this fee, so its billing cycle cannot change.', {
        fields: { billing_cycle: 'Cannot change after invoices exist.' },
      }),
    })
    renderApp('/admin/fees/7/edit')
    const user = userEvent.setup()
    expect(await screen.findByRole('heading', { name: 'Edit Fee Structure' })).toBeInTheDocument()
    expect(await screen.findByLabelText('Name')).toHaveValue('Maths fee')
    expect(screen.getByLabelText(/^Amount/)).toHaveValue('4500.50')
    expect(screen.getByLabelText('Applies To')).toHaveValue('4')
    expect(screen.getByLabelText('Billing Cycle')).toHaveValue('monthly')
    await user.selectOptions(screen.getByLabelText('Billing Cycle'), 'Quarterly')
    await user.click(screen.getByRole('button', { name: 'Save' }))
    await waitFor(() => expect(screen.getByLabelText('Billing Cycle')).toHaveAccessibleDescription('Cannot change after invoices exist.'))
    expect(screen.getByRole('alert')).toHaveTextContent('Invoices already use this fee, so its billing cycle cannot change.')
    expect(calls.find((c) => c.key.startsWith('PUT'))?.body).toEqual({ name: 'Maths fee', class_id: 4, amount: '4500.50', billing_cycle: 'quarterly' })
  })

  it('a deactivated fee and an unknown fee have no form', async () => {
    mockApi({ [ME]: { body: ADMIN }, [FEES_URL]: { body: LIST }, 'GET /api/admin/classes': { body: { classes: [MATH] } } })
    renderApp('/admin/fees/8/edit')
    expect(await screen.findByText(/Registration is deactivated and can no longer be changed/)).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Save' })).toBeNull()
  })

  it('an unknown fee id says so', async () => {
    mockApi({ [ME]: { body: ADMIN }, [FEES_URL]: { body: LIST }, 'GET /api/admin/classes': { body: { classes: [MATH] } } })
    renderApp('/admin/fees/99999/edit')
    expect(await screen.findByText('We could not find that fee structure.')).toBeInTheDocument()
  })

  it('an API failure offers Try again', async () => {
    mockApi({ [ME]: { body: ADMIN }, [FEES_URL]: ERR(500, 'server_error', 'Something went wrong on our side.') })
    renderApp('/admin/fees')
    expect(await screen.findByText('Something went wrong on our side.')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Try again' })).toBeInTheDocument()
  })
})

describe('Invoices (screens 24, 25, and the reminder of 26)', () => {
  it('lists invoices with counts, status words and the total with currency', async () => {
    const { calls } = mockApi({ [ME]: { body: ADMIN }, 'GET /api/admin/invoices': { body: { counts: COUNTS, invoices: [INV, LATE] } } })
    renderApp('/admin/fees/invoices')
    expect(await screen.findByRole('heading', { name: 'Invoices & Payments' })).toBeInTheDocument()
    const filter = screen.getByRole('navigation', { name: 'Filter invoices by status' })
    await waitFor(() => expect(within(filter).getByRole('link', { name: /Overdue/ })).toHaveTextContent('Overdue(1)'))
    expect(within(filter).getByRole('link', { name: /Paid/ })).toHaveTextContent('Paid(3)')
    expect(within(filter).getByRole('link', { name: 'All' })).toHaveAttribute('aria-current', 'page')
    const cards = within(screen.getByRole('list', { name: 'Invoices' })).getAllByRole('listitem')
    expect(within(cards[0]).getByRole('heading', { name: 'INV-00012 - Zain Malik' })).toBeInTheDocument()
    expect(within(cards[0]).getByText('PKR 5243.08')).toBeInTheDocument()
    expect(within(cards[0]).getByText('Unpaid')).toBeInTheDocument()
    expect(within(cards[1]).getByText('Overdue')).toBeInTheDocument()
    expect(within(cards[0]).getByText('1 Dec 2026 to 31 Dec 2026')).toBeInTheDocument()
    expect(within(cards[0]).getByRole('link', { name: 'Open INV-00012' })).toHaveAttribute('href', '/admin/fees/invoices/12')
    expect(calls.filter((c) => c.key.includes('invoices'))).toHaveLength(1)
    expect(await a11yViolations()).toEqual([])
  })

  it('the status filter asks the API for that status, an unknown status in the address means all', async () => {
    const { fn } = mockApi({ [ME]: { body: ADMIN }, 'GET /api/admin/invoices': { body: { counts: COUNTS, invoices: [LATE] } } })
    renderApp('/admin/fees/invoices?status=overdue')
    expect(await screen.findByText('INV-00013 - Hira Noor')).toBeInTheDocument()
    expect(fn.mock.calls.map((c) => String(c[0]))).toContain('/api/admin/invoices?status=overdue')
    expect(screen.getByRole('link', { name: /Overdue/ })).toHaveAttribute('aria-current', 'page')
  })

  it('Resend Reminders to All Overdue (screen 26) sends one reminder per invoice and says how many went; not on other filters', async () => {
    const LATE2 = { ...LATE, id: 14, number: 'INV-00014', student: { id: 10, full_name: 'Omar Khan' } }
    const { calls } = mockApi({
      [ME]: { body: ADMIN },
      'GET /api/admin/invoices': { body: { counts: COUNTS, invoices: [LATE, LATE2] } },
      'POST /api/admin/invoices/13/reminder': { body: { email_sent: true } },
      'POST /api/admin/invoices/14/reminder': ERR(409, 'invoice_paid', 'Paid.'),
    })
    renderApp('/admin/fees/invoices?status=overdue')
    await userEvent.setup().click(await screen.findByRole('button', { name: 'Resend Reminders to All Overdue' }))
    expect(await screen.findByText(/Reminder resent: 1 of 2 overdue invoices\. 1 had been paid meanwhile\./)).toBeInTheDocument()
    expect(calls.filter((c) => c.key.startsWith('POST')).map((c) => c.key)).toEqual([
      'POST /api/admin/invoices/13/reminder',
      'POST /api/admin/invoices/14/reminder',
    ])
  })

  it('has no resend-all button on the unfiltered list', async () => {
    mockApi({ [ME]: { body: ADMIN }, 'GET /api/admin/invoices': { body: { counts: COUNTS, invoices: [LATE] } } })
    renderApp('/admin/fees/invoices')
    expect(await screen.findByText('INV-00013 - Hira Noor')).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /Resend Reminders/ })).toBeNull()
  })

  it('an unknown status in the address asks for all invoices', async () => {
    const { fn } = mockApi({ [ME]: { body: ADMIN }, 'GET /api/admin/invoices': { body: { counts: COUNTS, invoices: [INV] } } })
    renderApp('/admin/fees/invoices?status=bogus')
    expect(await screen.findByText('INV-00012 - Zain Malik')).toBeInTheDocument()
    expect(fn.mock.calls.map((c) => String(c[0]))).toContain('/api/admin/invoices')
  })

  it('empty states: none at all, none with a status', async () => {
    mockApi({ [ME]: { body: ADMIN }, 'GET /api/admin/invoices': { body: { counts: { paid: 0, unpaid: 0, overdue: 0 }, invoices: [] } } })
    renderApp('/admin/fees/invoices')
    expect(await screen.findByText(/No invoices yet/)).toBeInTheDocument()
  })

  it('empty state with a filter', async () => {
    mockApi({ [ME]: { body: ADMIN }, 'GET /api/admin/invoices': { body: { counts: COUNTS, invoices: [] } } })
    renderApp('/admin/fees/invoices?status=paid')
    expect(await screen.findByText('No paid invoices.')).toBeInTheDocument()
  })

  it('detail: lists every payment attempt with its result and reason (screen 25)', async () => {
    const base = { date: '2026-12-03T09:00:00Z', gateway: 'fake', amount: '5243.08', currency: 'PKR' }
    const payments = [
      { ...base, id: 2, reference: 'ref-two', result: 'succeeded', failure_message: null },
      { ...base, id: 1, reference: 'ref-one', result: 'failed', failure_message: 'The card was declined.' },
    ]
    mockApi({ [ME]: { body: ADMIN }, 'GET /api/admin/invoices/12': { body: { ...DETAIL, status: 'paid', paid_at: '2026-12-03T09:00:00Z', payments } } })
    renderApp('/admin/fees/invoices/12')
    const rows = within(await screen.findByRole('list', { name: 'Payment Attempts' })).getAllByRole('listitem')
    expect(rows).toHaveLength(2)
    expect(rows[0]).toHaveTextContent('Succeeded')
    expect(rows[0]).toHaveTextContent('ref-two')
    expect(rows[1]).toHaveTextContent('Failed')
    expect(rows[1]).toHaveTextContent('3 Dec 2026')
    expect(rows[1]).toHaveTextContent('PKR 5243.08')
    expect(rows[1]).toHaveTextContent('The card was declined.')
    expect(await a11yViolations()).toEqual([])
  })

  it('detail: lines, tax once on the subtotal, total, no payment attempts yet', async () => {
    mockApi({ [ME]: { body: ADMIN }, 'GET /api/admin/invoices/12': { body: DETAIL } })
    renderApp('/admin/fees/invoices/12')
    expect(await screen.findByRole('heading', { name: 'Invoice INV-00012 - Zain Malik' })).toBeInTheDocument()
    const table = screen.getByRole('table', { name: 'Amounts on invoice INV-00012' })
    expect(within(table).getByText('Tax (16.50 %)').nextElementSibling).toHaveTextContent('PKR 742.58')
    expect(within(table).getByText('Total').nextElementSibling).toHaveTextContent('PKR 5243.08')
    expect(within(table).getByText('Subtotal').nextElementSibling).toHaveTextContent('PKR 4500.50')
    expect(screen.getByText('No payment attempts yet.')).toBeInTheDocument()
    expect(screen.getByText('Unpaid')).toBeInTheDocument()
    expect(await a11yViolations()).toEqual([])
  })

  it('reminder: sent, then email not sent, then the invoice was paid meanwhile', async () => {
    let n = 0
    mockApi({
      [ME]: { body: ADMIN },
      'GET /api/admin/invoices/12': () => ({ body: n < 3 ? DETAIL : { ...DETAIL, status: 'paid', paid_at: '2026-12-02T09:00:00Z' } }),
      'POST /api/admin/invoices/12/reminder': () => {
        n += 1
        if (n === 1) return { body: { email_sent: true } }
        if (n === 2) return { body: { email_sent: false } }
        n = 3
        return ERR(409, 'invoice_paid', 'This invoice is already paid.')
      },
    })
    renderApp('/admin/fees/invoices/12')
    const user = userEvent.setup()
    await user.click(await screen.findByRole('button', { name: 'Resend Reminder' }))
    expect(await screen.findByText('Reminder sent to Zain Malik.')).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Resend Reminder' }))
    expect(await screen.findByText(/reminder email could not be sent/)).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Resend Reminder' }))
    expect(await screen.findByText('This invoice has been paid, so no reminder was sent.')).toBeInTheDocument()
    await waitFor(() => expect(screen.queryByRole('button', { name: 'Resend Reminder' })).toBeNull())
  })

  it('a paid invoice has no reminder button, a student who was deactivated gets the server text', async () => {
    mockApi({
      [ME]: { body: ADMIN },
      'GET /api/admin/invoices/12': { body: DETAIL },
      'POST /api/admin/invoices/12/reminder': ERR(409, 'student_inactive', 'This student account is deactivated, so no email is sent.'),
    })
    renderApp('/admin/fees/invoices/12')
    const user = userEvent.setup()
    await user.click(await screen.findByRole('button', { name: 'Resend Reminder' }))
    expect(await screen.findByText('This student account is deactivated, so no email is sent.')).toBeInTheDocument()
  })

  it('a paid invoice shows the paid date and no button', async () => {
    mockApi({ [ME]: { body: ADMIN }, 'GET /api/admin/invoices/12': { body: { ...DETAIL, status: 'paid', paid_at: '2026-12-02T09:00:00Z' } } })
    renderApp('/admin/fees/invoices/12')
    expect(await screen.findByText('Paid', { selector: 'dt' })).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Resend Reminder' })).toBeNull()
  })

  it('unknown or malformed invoice ids are not found, another academy answers 404 the same way', async () => {
    mockApi({ [ME]: { body: ADMIN }, 'GET /api/admin/invoices/99': ERR(404, 'not_found', 'x') })
    renderApp('/admin/fees/invoices/99')
    expect(await screen.findByRole('heading', { name: 'Invoice not found' })).toBeInTheDocument()
  })

  it('an address that is not a number is not found without asking the server', async () => {
    const { calls } = mockApi({ [ME]: { body: ADMIN } })
    renderApp('/admin/fees/invoices/abc')
    expect(await screen.findByRole('heading', { name: 'Invoice not found' })).toBeInTheDocument()
    expect(calls.map((c) => c.key)).toEqual([ME])
  })
})
