// Typed wrappers for attendance and revenue reports (contract 17). Money and percentages arrive as strings.
import { api } from '../api/client'
import { niceDate } from './enrollmentApi'

export type ReportKind = 'attendance' | 'revenue'
export type Scope = 'academy' | 'class' | 'student'
export type Period = 'monthly' | 'quarterly' | 'custom'

export interface AttendanceRow {
  label: string
  sessions: number
  present: number
  absent: number
  present_percent: string | null
  absent_percent: string | null
}

export interface RevenueRow {
  label: string
  invoices: number
  billed: string
  paid_invoices: number
  collected: string
  outstanding: string
  overdue: string
}

interface Report<Row> {
  scope: Scope
  period_start: string
  period_end: string
  row_label: 'Class' | 'Student'
  rows: Row[]
  total: Row
  empty: boolean
}

export type AttendanceReport = Report<AttendanceRow> & { type: 'attendance' }
export type RevenueReport = Report<RevenueRow> & { type: 'revenue'; currency: string }
export type AnyReport = AttendanceReport | RevenueReport

const QUERY_KEYS = ['scope', 'class_id', 'student_user_id', 'period', 'start_date', 'end_date']

/** Only the documented keys of contract 17, so a hand-typed address cannot switch the reply to something else. */
export function reportQuery(params: URLSearchParams): string {
  const out = new URLSearchParams()
  for (const k of QUERY_KEYS) {
    const v = params.get(k)
    if (v) out.set(k, v)
  }
  return out.toString()
}

export const reportsApi = {
  get: (kind: ReportKind, query: string) => api<AnyReport>(`/admin/reports/${kind}?${query}`),
  csvUrl: (kind: ReportKind, query: string) => `/api/admin/reports/${kind}?${query}&format=csv`,
}

/** "Nov 2026", "Q4 2026" or "25 Nov 2026 to 26 Nov 2026". */
export function periodName(period: string | null, start: string, end: string): string {
  if (period === 'quarterly') return `Q${Math.floor((Number(start.slice(5, 7)) - 1) / 3) + 1} ${start.slice(0, 4)}`
  if (period === 'custom') return `${niceDate(start)} to ${niceDate(end)}`
  return niceDate(start).replace(/^\d+ /, '')
}
