// Typed wrappers for the academy settings and the audit trail (contract 24, S2-21).
import { api } from '../api/client'

export interface AcademySettings {
  name: string
  currency: string
  tax_rate: number
  timezone: string
  idle_timeout_minutes: number
  academy_code: string
}

export type SettingsBody = Partial<{
  name: string
  currency: string
  tax_rate: string // text, so 16.50 is not changed by floating point
  timezone: string
  idle_timeout_minutes: number
}>

export interface AuditEntry {
  id: number
  created_at: string
  actor: { id: number | null; name: string; role: string }
  entity_type: 'fee_structure' | 'academy_setting'
  entity_id: number | null
  entity_label: string
  action: 'created' | 'updated' | 'deactivated' | 'suspended' | 'reactivated'
  summary: string
  changes: { field: string; old: string | null; new: string | null }[]
}

export interface AuditPage {
  total: number
  limit: number
  offset: number
  timezone: string
  entries: AuditEntry[]
}

export interface AuditFilter {
  q: string
  entity_type: '' | 'fee_structure' | 'academy_setting'
  start_date: string
  end_date: string
}

export const PAGE = 25

export function auditQuery(f: AuditFilter, offset: number): string {
  const p = new URLSearchParams({ limit: String(PAGE), offset: String(offset) })
  if (f.q.trim()) p.set('q', f.q.trim())
  if (f.entity_type) p.set('entity_type', f.entity_type)
  if (f.start_date) p.set('start_date', f.start_date)
  if (f.end_date) p.set('end_date', f.end_date)
  return p.toString()
}

export const auditApi = {
  settings: () => api<AcademySettings>('/admin/academy/settings'),
  saveSettings: (body: SettingsBody) => api<AcademySettings>('/admin/academy/settings', { method: 'PUT', body }),
  search: (f: AuditFilter, offset = 0) => api<AuditPage>(`/admin/audit?${auditQuery(f, offset)}`),
}
