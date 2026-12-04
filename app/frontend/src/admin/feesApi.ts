// Typed wrappers for fee structures and invoices (contract 13.4). Money and the tax rate arrive as strings with 2 decimals.
import { api } from '../api/client'

export type BillingCycle = 'monthly' | 'quarterly'
export type InvoiceStatus = 'paid' | 'unpaid' | 'overdue'

export interface Fee {
  id: number
  name: string
  class_id: number | null
  class_name: string | null
  amount: string
  billing_cycle: BillingCycle
  is_active: boolean
}

export interface FeeList {
  currency: string
  tax_rate: string
  fee_structures: Fee[]
}

export interface FeeBody {
  name: string
  class_id: number | null
  amount: string
  billing_cycle: BillingCycle
}

export interface Invoice {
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
}

/** One payment attempt of contract 13.4, failed ones included. */
export interface PaymentRow {
  id: number
  date: string
  gateway: string
  reference: string
  amount: string
  currency: string
  result: 'pending' | 'succeeded' | 'failed'
  failure_message: string | null
}

export interface InvoiceDetail extends Invoice {
  lines: { description: string; amount: string }[]
  payments: PaymentRow[]
}

export interface InvoiceList {
  counts: Record<InvoiceStatus, number>
  invoices: Invoice[]
}

export const feesApi = {
  list: () => api<FeeList>('/admin/fee-structures'),
  create: (body: FeeBody) => api<Fee>('/admin/fee-structures', { body }),
  update: (id: number, body: FeeBody) => api<Fee>(`/admin/fee-structures/${id}`, { method: 'PUT', body }),
  deactivate: (id: number) => api<Fee>(`/admin/fee-structures/${id}/deactivate`, { method: 'POST' }),
  invoices: (status?: InvoiceStatus) => api<InvoiceList>(`/admin/invoices${status ? `?status=${status}` : ''}`),
  invoice: (id: string) => api<InvoiceDetail>(`/admin/invoices/${id}`),
  remind: (id: number) => api<{ email_sent: boolean }>(`/admin/invoices/${id}/reminder`, { method: 'POST' }),
}

export const STATUS_LABEL: Record<InvoiceStatus, string> = { paid: 'Paid', unpaid: 'Unpaid', overdue: 'Overdue' }

export const CYCLE_LABEL: Record<BillingCycle, string> = { monthly: 'Monthly', quarterly: 'Quarterly' }

/** "4500.50" and "PKR" -> "PKR 4500.50". The string is shown as the server sent it, never turned into a float. */
export const money = (currency: string, amount: string) => `${currency} ${amount}`
