import { act, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import { ERR, TUTOR, a11yViolations, mockApi, renderApp } from '../test/helpers'
import type { PayerInvoice, PayerInvoiceDetail, PaymentResult } from './payApi'

const ME = 'GET /api/auth/me'
const LIST = 'GET /api/me/invoices'
const ONE = 'GET /api/me/invoices/7'
const START = 'POST /api/me/invoices/7/payments'
const CHARGE = 'POST /api/payments/fake/FAKE-ABC/charge'
const RESULT = 'GET /api/me/payments/31'
const STUDENT = { ...TUTOR, id: 9, full_name: 'Zain Malik', role: 'student' }
const PARENT = { ...TUTOR, id: 12, full_name: 'Fatima Malik', role: 'parent' }
const SLOW = { timeout: 4000 }

const invoice = (over: Partial<PayerInvoice> = {}): PayerInvoice => ({
  id: 7,
  number: 'INV-00007',
  student: { id: 9, full_name: 'Zain Malik' },
  class_name: 'Math 101',
  description: 'Math 101 monthly, Dec 2026',
  period_start: '2026-12-01',
  period_end: '2026-12-31',
  due_date: '2026-12-15',
  currency: 'PKR',
  subtotal: '5000.00',
  tax_rate: '16.50',
  tax_amount: '825.00',
  total: '5825.00',
  status: 'unpaid',
  paid_at: null,
  issued_at: '2026-12-01T08:00:00Z',
  payable: true,
  ...over,
})
const detail = (over: Partial<PayerInvoiceDetail> = {}): PayerInvoiceDetail => ({
  ...invoice(),
  lines: [{ description: 'Math 101 monthly, Dec 2026', amount: '5000.00' }],
  payments: [],
  ...over,
})
const payment = (over: Partial<PaymentResult> = {}): PaymentResult => ({
  id: 31,
  invoice_id: 7,
  invoice_number: 'INV-00007',
  gateway: 'fake',
  reference: 'FAKE-ABC',
  amount: '5825.00',
  currency: 'PKR',
  status: 'succeeded',
  failure_code: null,
  failure_message: null,
  created_at: '2026-12-03T10:00:00Z',
  completed_at: '2026-12-03T10:00:01Z',
  invoice_status: 'paid',
  ...over,
})
const started = {
  status: 201,
  body: { ...payment({ status: 'pending' }), checkout: { provider: 'fake', reference: 'FAKE-ABC', charge_url: '/api/payments/fake/FAKE-ABC/charge' } },
}

async function fillCard(number = '4242 4242 4242 4242') {
  const u = userEvent.setup()
  await u.type(await screen.findByLabelText('Card Number (Test)', {}, SLOW), number)
  await u.type(screen.getByLabelText('Expiry'), '12/30')
  await u.type(screen.getByLabelText('CVC'), '123')
  await u.click(screen.getByRole('button', { name: 'Pay PKR 5825.00' }))
  return u
}

describe('Fee pages for students and parents (S2-15, screens 48 to 51)', () => {
  it('screen 48: amount owed, status words, Pay Now only on payable invoices; no axe violations', async () => {
    mockApi({
      [ME]: { body: STUDENT },
      [LIST]: {
        body: {
          currency: 'PKR',
          amount_owed: '5825.00',
          invoices: [invoice(), invoice({ id: 6, number: 'INV-00006', status: 'paid', paid_at: '2026-11-04T09:00:00Z', payable: false })],
        },
      },
    })
    renderApp('/home/fees')
    expect(await screen.findByRole('link', { name: 'Pay Now, INV-00007' }, SLOW)).toHaveAttribute('href', '/home/fees/7/pay')
    expect(screen.queryByRole('link', { name: 'Pay Now, INV-00006' })).not.toBeInTheDocument()
    expect(screen.getByText('Unpaid')).toBeInTheDocument()
    expect(screen.getByText('4 Nov 2026')).toBeInTheDocument()
    expect(screen.getByText(/Amount owed/)).toHaveTextContent('PKR 5825.00')
    expect(screen.queryByText('Student')).not.toBeInTheDocument()
    expect(await a11yViolations()).toEqual([])
  })

  it('a parent sees whose invoice it is', async () => {
    mockApi({ [ME]: { body: PARENT }, [LIST]: { body: { currency: 'PKR', amount_owed: '5825.00', invoices: [invoice()] } } })
    renderApp('/home/fees')
    expect(await screen.findByText('Zain Malik', {}, SLOW)).toBeInTheDocument()
  })

  it('a parent with nothing listed is told about the link to the child', async () => {
    mockApi({ [ME]: { body: PARENT }, [LIST]: { body: { currency: 'PKR', amount_owed: '0.00', invoices: [] } } })
    renderApp('/home/fees')
    expect(await screen.findByText(/account is linked to your child/, {}, SLOW)).toBeInTheDocument()
    expect(screen.getByText(/Amount owed/)).toHaveTextContent('Nothing to pay')
  })

  it('screen 49 to 50: an empty form sends nothing; a good card starts, charges and shows the confirmation', async () => {
    const { calls } = mockApi({ [ME]: { body: STUDENT }, [ONE]: { body: detail() }, [START]: started, [CHARGE]: { body: payment() }, [RESULT]: { body: payment() } })
    renderApp('/home/fees/7/pay')
    await userEvent.setup().click(await screen.findByRole('button', { name: 'Pay PKR 5825.00' }, SLOW))
    expect(screen.getByText('Enter the test card number.')).toBeInTheDocument()
    expect(calls.some((c) => c.key === START)).toBe(false)
    expect(screen.getByText('Sandbox - no real charge')).toBeInTheDocument()
    expect(screen.getByLabelText('Card Number (Test)')).toHaveAttribute('autocomplete', 'off')
    expect(await a11yViolations()).toEqual([])
    await fillCard()
    expect(await screen.findByRole('heading', { name: 'Payment Confirmed' }, SLOW)).toBeInTheDocument()
    expect(screen.getByText('Paid')).toBeInTheDocument()
    expect(calls.find((c) => c.key === CHARGE)?.body).toEqual({ card_number: '4242 4242 4242 4242', expiry: '12/30', cvc: '123' })
    expect(screen.queryByRole('link', { name: 'Try Again' })).not.toBeInTheDocument()
    expect(await a11yViolations()).toEqual([])
  })

  it('screen 51: a declined card shows the reason, the invoice stays unpaid and Try Again goes back to the form', async () => {
    const declined = payment({ status: 'failed', failure_code: 'card_declined', failure_message: 'Your card was declined. No charge was made.', invoice_status: 'unpaid' })
    mockApi({ [ME]: { body: STUDENT }, [ONE]: { body: detail() }, [START]: started, [CHARGE]: { body: declined }, [RESULT]: { body: declined } })
    renderApp('/home/fees/7/pay')
    const u = await fillCard('4000 0000 0000 0002')
    expect(await screen.findByRole('heading', { name: 'Payment Failed' }, SLOW)).toBeInTheDocument()
    expect(await screen.findByRole('alert')).toHaveTextContent('Your card was declined. No charge was made.')
    expect(screen.getByText('Unpaid')).toBeInTheDocument()
    expect(await a11yViolations()).toEqual([])
    await u.click(screen.getByRole('link', { name: 'Try Again' }))
    expect(await screen.findByLabelText('Card Number (Test)')).toHaveValue('')
  })

  it('the server refusing the card form shows its field message, keeps what was typed and focuses the field', async () => {
    mockApi({
      [ME]: { body: STUDENT },
      [ONE]: { body: detail() },
      [START]: started,
      [CHARGE]: ERR(422, 'validation_error', 'Please check the highlighted fields.', { fields: { card_number: 'Enter the card number, digits only.' } }),
    })
    renderApp('/home/fees/7/pay')
    await fillCard('abcd')
    expect(await screen.findByText('Enter the card number, digits only.')).toBeInTheDocument()
    expect(screen.getByLabelText('Card Number (Test)')).toHaveValue('abcd')
    await waitFor(() => expect(screen.getByLabelText('Card Number (Test)')).toHaveFocus())
  })

  it('an answer lost after the card was sent is not guessed: the result page asks the server', async () => {
    mockApi({
      [ME]: { body: STUDENT },
      [ONE]: { body: detail() },
      [START]: started,
      [CHARGE]: ERR(500, 'server_error', 'Something went wrong on our side.'),
      [RESULT]: { body: payment({ status: 'pending', invoice_status: 'unpaid', completed_at: null }) },
    })
    renderApp('/home/fees/7/pay')
    await fillCard()
    expect(await screen.findByRole('heading', { name: 'Payment Not Finished' }, SLOW)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Check again' })).toBeInTheDocument()
  })

  it('two submits in the same instant start one payment only', async () => {
    const { calls } = mockApi({ [ME]: { body: STUDENT }, [ONE]: { body: detail() }, [START]: started, [CHARGE]: { body: payment() }, [RESULT]: { body: payment() } })
    renderApp('/home/fees/7/pay')
    const u = userEvent.setup()
    await u.type(await screen.findByLabelText('Card Number (Test)', {}, SLOW), '4242424242424242')
    await u.type(screen.getByLabelText('Expiry'), '12/30')
    await u.type(screen.getByLabelText('CVC'), '123')
    const form = screen.getByLabelText('CVC').closest('form') as HTMLFormElement
    act(() => {
      form.requestSubmit()
      form.requestSubmit()
    })
    expect(await screen.findByRole('heading', { name: 'Payment Confirmed' }, SLOW)).toBeInTheDocument()
    expect(calls.filter((c) => c.key === START)).toHaveLength(1)
    expect(calls.filter((c) => c.key === CHARGE)).toHaveLength(1)
  })

  it('409 invoice_paid on start: says so and sends no card', async () => {
    const { calls } = mockApi({ [ME]: { body: STUDENT }, [ONE]: { body: detail() }, [START]: ERR(409, 'invoice_paid', 'This invoice is already paid.') })
    renderApp('/home/fees/7/pay')
    await fillCard()
    expect(await screen.findByText(/already paid/)).toBeInTheDocument()
    expect(calls.some((c) => c.key === CHARGE)).toBe(false)
  })

  it('a paid invoice has no card form', async () => {
    mockApi({ [ME]: { body: STUDENT }, [ONE]: { body: detail({ status: 'paid', payable: false }) } })
    renderApp('/home/fees/7/pay')
    expect(await screen.findByText(/already paid/, {}, SLOW)).toBeInTheDocument()
    expect(screen.queryByLabelText('CVC')).not.toBeInTheDocument()
  })

  it('another gateway than the fake one: no card is sent anywhere', async () => {
    const { calls } = mockApi({
      [ME]: { body: STUDENT },
      [ONE]: { body: detail() },
      [START]: { status: 201, body: { ...payment({ status: 'pending' }), checkout: { provider: 'paddle', reference: 'x' } } },
    })
    renderApp('/home/fees/7/pay')
    await fillCard()
    expect(await screen.findByRole('alert')).toHaveTextContent('not available in this app yet')
    expect(calls.filter((c) => c.key.includes('/charge'))).toEqual([])
  })

  it('invoice page: lines, tax, total and a failed attempt; no axe violations', async () => {
    mockApi({ [ME]: { body: STUDENT }, [ONE]: { body: detail({ payments: [payment({ status: 'failed', failure_message: 'Your card was declined. No charge was made.' })] }) } })
    renderApp('/home/fees/7')
    expect(await screen.findByText('Tax (16.50 %)', {}, SLOW)).toBeInTheDocument()
    expect(screen.getByRole('region', { name: 'Payment attempts' })).toHaveTextContent('Failed, 3 Dec 2026, PKR 5825.00')
    expect(screen.getByRole('link', { name: 'Pay Now' })).toHaveAttribute('href', '/home/fees/7/pay')
    expect(await a11yViolations()).toEqual([])
  })

  it("another person's invoice (404) is not found", async () => {
    mockApi({ [ME]: { body: STUDENT }, 'GET /api/me/invoices/99': ERR(404, 'not_found', 'We could not find that invoice.') })
    renderApp('/home/fees/99')
    expect(await screen.findByRole('heading', { name: 'Invoice not found' }, SLOW)).toBeInTheDocument()
  })

  it('typed rubbish in the address is not found without asking the server', async () => {
    const { calls } = mockApi({ [ME]: { body: STUDENT } })
    renderApp('/home/fees/payments/abc')
    expect(await screen.findByRole('heading', { name: 'Payment not found' }, SLOW)).toBeInTheDocument()
    expect(calls.map((c) => c.key).filter((k) => !k.includes('/me/notifications'))).toEqual([ME]) // the menu's unread number may ask
  })

  it('a tutor is refused', async () => {
    mockApi({ [ME]: { body: TUTOR } })
    renderApp('/home/fees')
    expect(await screen.findByRole('heading', { name: 'Access denied' }, SLOW)).toBeInTheDocument()
  })
})
