// Typed wrappers for the payer routes (contract 16, Javeria). Money arrives as strings with 2 decimals.
import { api } from '../api/client'

export type InvoiceStatus = 'paid' | 'unpaid' | 'overdue'
export type PaymentStatus = 'pending' | 'succeeded' | 'failed'

export interface PayerInvoice {
  id: number
  number: string
  student: { id: number; full_name: string }
  class_name: string | null
  description: string
  period_start: string
  period_end: string
  due_date: string
  currency: string
  subtotal: string
  tax_rate: string
  tax_amount: string
  total: string
  status: InvoiceStatus
  paid_at: string | null
  issued_at: string
  payable: boolean
}

export interface Payment {
  id: number
  invoice_id: number
  invoice_number: string
  gateway: string
  reference: string
  amount: string
  currency: string
  status: PaymentStatus
  failure_code: string | null
  failure_message: string | null
  created_at: string
  completed_at: string | null
}

export interface PayerInvoiceList {
  currency: string
  amount_owed: string
  invoices: PayerInvoice[]
}

export interface PayerInvoiceDetail extends PayerInvoice {
  lines: { description: string; amount: string }[]
  /** Every attempt, newest first. */
  payments: Payment[]
}

export interface StartedPayment extends Payment {
  checkout: { provider: string; reference: string; charge_url?: string }
}

export type PaymentResult = Payment & { invoice_status: InvoiceStatus }

export interface Card {
  card_number: string
  expiry: string
  cvc: string
}

export const payApi = {
  invoices: () => api<PayerInvoiceList>('/me/invoices'),
  invoice: (id: string) => api<PayerInvoiceDetail>(`/me/invoices/${id}`),
  start: (invoiceId: number) => api<StartedPayment>(`/me/invoices/${invoiceId}/payments`, { method: 'POST' }),
  /** The fake gateway's card page. The path is built here from the reference; no address from a reply is followed. */
  charge: (reference: string, card: Card) => api<PaymentResult>(`/payments/fake/${encodeURIComponent(reference)}/charge`, { body: card }),
  payment: (id: string) => api<PaymentResult>(`/me/payments/${id}`),
}
