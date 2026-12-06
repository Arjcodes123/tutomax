import { useCallback, useEffect, useState, type FormEvent } from 'react'
import { ApiError } from '../api/client'
import { Alert, Button, Field, Spinner } from '../components/ui'
import { useFocusOnErrors, usePageTitle } from '../lib/a11y'
import { auditApi, type AcademySettings, type AuditEntry, type AuditFilter, type AuditPage } from './auditApi'

const messageOf = (e: unknown) => (e instanceof ApiError ? e.message : 'Something went wrong. Please try again.')
const NONE: AuditFilter = { q: '', entity_type: '', start_date: '', end_date: '' }
const ZONES = ['Asia/Karachi', 'Asia/Dubai', 'Asia/Riyadh', 'Asia/Kolkata', 'Asia/Dhaka', 'Europe/London', 'America/New_York', 'UTC']
const ACTION_WORD: Record<AuditEntry['action'], string> = {
  created: 'Created',
  updated: 'Changed',
  deactivated: 'Deactivated',
  suspended: 'Suspended',
  reactivated: 'Reactivated',
}
const KIND_WORD: Record<AuditEntry['entity_type'], string> = { fee_structure: 'Fee structure', academy_setting: 'Academy setting' }
const ROLE_WORD: Record<string, string> = { academy_admin: 'Academy Admin', platform_admin: 'Platform support', tutor: 'Tutor' }

/** When the change happened, in the academy's own time zone, so "who and when" reads the same for everyone there. */
function when(iso: string, zone: string): string {
  try {
    return new Intl.DateTimeFormat('en-GB', { dateStyle: 'medium', timeStyle: 'short', timeZone: zone }).format(new Date(iso))
  } catch {
    return iso
  }
}

function SettingsCard() {
  const [saved, setSaved] = useState<AcademySettings | null>(null)
  const [form, setForm] = useState({ name: '', currency: '', tax_rate: '', timezone: '', idle: '' })
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [loadError, setLoadError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const [done, setDone] = useState(false)
  useFocusOnErrors(errors)

  const fill = (s: AcademySettings) => {
    setSaved(s)
    setForm({ name: s.name, currency: s.currency, tax_rate: String(s.tax_rate), timezone: s.timezone, idle: String(s.idle_timeout_minutes) })
  }
  useEffect(() => {
    auditApi.settings().then(fill, (e) => setLoadError(messageOf(e)))
  }, [])

  async function submit(e: FormEvent) {
    e.preventDefault()
    setDone(false)
    const problems: Record<string, string> = {}
    const tax = Number(form.tax_rate)
    if (!form.name.trim()) problems.name = 'Enter the academy name.'
    if (!/^[A-Za-z]{3}$/.test(form.currency.trim())) problems.currency = 'Use a 3-letter currency code, for example PKR.'
    if (form.tax_rate.trim() === '' || Number.isNaN(tax) || tax < 0 || tax > 100) problems.tax_rate = 'Enter a tax rate from 0 to 100.'
    if (!form.timezone.trim()) problems.timezone = 'Choose a time zone, for example Asia/Karachi.'
    const idle = Number(form.idle)
    if (!Number.isInteger(idle) || idle < 5 || idle > 480) problems.idle = 'Enter 5 to 480 minutes.'
    setErrors(problems)
    if (Object.keys(problems).length) return
    setBusy(true)
    try {
      fill(
        await auditApi.saveSettings({
          name: form.name.trim(),
          currency: form.currency.trim().toUpperCase(),
          tax_rate: form.tax_rate.trim(),
          timezone: form.timezone.trim(),
          idle_timeout_minutes: idle,
        }),
      )
      setDone(true)
      window.dispatchEvent(new Event('tutomax:audit-changed'))
    } catch (err) {
      const fields = err instanceof ApiError ? err.fields : undefined
      setErrors({ form: messageOf(err), ...(fields?.timezone ? { timezone: fields.timezone } : {}), ...(fields?.name ? { name: fields.name } : {}) })
    } finally {
      setBusy(false)
    }
  }

  if (loadError) return <Alert>{loadError}</Alert>
  if (!saved) return <Spinner label="Loading settings..." />
  const set = (k: keyof typeof form) => (e: { target: { value: string } }) => setForm({ ...form, [k]: e.target.value })
  return (
    <form onSubmit={submit} noValidate aria-labelledby="settings-title" className="space-y-3 rounded-card border border-line bg-surface p-4">
      <h2 id="settings-title" className="text-base font-semibold">Academy settings</h2>
      <p className="text-sm text-muted">Every change is written to the history below, with your name and the time.</p>
      {errors.form && <Alert>{errors.form}</Alert>}
      {done && <Alert tone="success">Settings saved.</Alert>}
      <div className="grid gap-3 sm:grid-cols-2">
        <Field label="Academy name" value={form.name} onChange={set('name')} error={errors.name} maxLength={200} />
        <Field label="Currency" value={form.currency} onChange={set('currency')} error={errors.currency} maxLength={3} hint="Applies to invoices issued from now on." />
        <Field label="Tax rate (%)" inputMode="decimal" value={form.tax_rate} onChange={set('tax_rate')} error={errors.tax_rate} />
        <Field label="Time zone" list="zones" value={form.timezone} onChange={set('timezone')} error={errors.timezone} hint="Today, due dates and report days follow this clock." />
        <Field label="Sign out after inactivity (minutes)" inputMode="numeric" value={form.idle} onChange={set('idle')} error={errors.idle} />
      </div>
      <datalist id="zones">{ZONES.map((z) => <option key={z} value={z} />)}</datalist>
      <div className="sm:max-w-xs">
        <Button type="submit" loading={busy}>Save settings</Button>
      </div>
    </form>
  )
}

function EntryRow({ e, zone }: { e: AuditEntry; zone: string }) {
  return (
    <li className="space-y-1 rounded-card border border-line bg-surface p-3">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <p className="text-sm font-semibold break-words">
          {ACTION_WORD[e.action]}: {e.entity_label}
        </p>
        <p className="text-xs text-muted">{KIND_WORD[e.entity_type]}</p>
      </div>
      <p className="text-sm break-words">{e.summary}</p>
      <p className="text-xs text-muted">
        <span className="font-medium text-ink">{e.actor.name}</span> ({ROLE_WORD[e.actor.role] ?? e.actor.role}) on{' '}
        <time dateTime={e.created_at}>{when(e.created_at, zone)}</time>
      </p>
    </li>
  )
}

/** Settings and the audit trail (S2-21, FR-8.3, FR-8.4): who changed a fee or an academy setting, and when. Read only. */
export function AuditTrail() {
  usePageTitle('Settings and audit trail')
  const [filter, setFilter] = useState<AuditFilter>(NONE)
  const [applied, setApplied] = useState<AuditFilter>(NONE)
  const [page, setPage] = useState<AuditPage | null>(null)
  const [entries, setEntries] = useState<AuditEntry[]>([])
  const [error, setError] = useState<string | null>(null)
  const [more, setMore] = useState(false)

  const load = useCallback((f: AuditFilter, offset: number) => {
    setError(null)
    setMore(offset > 0)
    auditApi.search(f, offset).then(
      (p) => {
        setPage(p)
        setEntries((old) => (offset > 0 ? [...old, ...p.entries] : p.entries))
        setMore(false)
      },
      (e) => {
        setError(messageOf(e))
        setMore(false)
      },
    )
  }, [])
  useEffect(() => load(applied, 0), [applied, load])
  useEffect(() => {
    const again = () => load(applied, 0)
    window.addEventListener('tutomax:audit-changed', again)
    return () => window.removeEventListener('tutomax:audit-changed', again)
  }, [applied, load])

  const search = (e: FormEvent) => {
    e.preventDefault()
    setApplied(filter)
  }
  const set = (k: keyof AuditFilter) => (e: { target: { value: string } }) => setFilter({ ...filter, [k]: e.target.value } as AuditFilter)
  const zone = page?.timezone ?? 'Asia/Karachi'

  return (
    <div className="space-y-5">
      <h1 className="text-xl font-semibold">Settings and audit trail</h1>
      <SettingsCard />
      <section aria-labelledby="history-title" className="space-y-3">
        <h2 id="history-title" className="text-base font-semibold">Change history</h2>
        <p className="text-sm text-muted">Fee structure and academy setting changes. Entries cannot be edited or deleted.</p>
        <form onSubmit={search} role="search" aria-label="Search the change history" className="grid gap-3 rounded-card border border-line bg-surface p-3 sm:grid-cols-2 lg:grid-cols-4">
          <Field label="Search" type="search" value={filter.q} onChange={set('q')} placeholder="Fee name, person, setting" />
          <div className="space-y-1">
            <label htmlFor="audit-kind" className="block text-sm font-medium text-ink">Kind of change</label>
            <select id="audit-kind" value={filter.entity_type} onChange={set('entity_type')} className="block w-full rounded-lg border border-control bg-surface px-3 py-2.5 text-sm">
              <option value="">All</option>
              <option value="fee_structure">Fee structures</option>
              <option value="academy_setting">Academy settings</option>
            </select>
          </div>
          <Field label="From" type="date" value={filter.start_date} onChange={set('start_date')} />
          <Field label="To" type="date" value={filter.end_date} onChange={set('end_date')} />
          <div className="flex gap-2 sm:col-span-2 lg:col-span-4">
            <Button type="submit" className="sm:max-w-40">Search</Button>
            <Button type="button" variant="secondary" onClick={() => { setFilter(NONE); setApplied(NONE) }}>Clear</Button>
          </div>
        </form>
        {error && (
          <div className="space-y-2">
            <Alert>{error}</Alert>
            <Button variant="secondary" onClick={() => load(applied, 0)}>Try again</Button>
          </div>
        )}
        {!error && !page && <Spinner label="Loading history..." />}
        {page && !error && entries.length === 0 && (
          <p className="rounded-card border border-dashed border-control bg-surface p-6 text-center text-sm text-muted">
            {!applied.q && !applied.entity_type && !applied.start_date && !applied.end_date ? 'No changes recorded yet. Changing a fee or a setting above adds the first entry.' : 'Nothing matches this search.'}
          </p>
        )}
        {entries.length > 0 && (
          <>
            <p className="text-sm text-muted" role="status">Showing {entries.length} of {page?.total ?? entries.length}. Times are in {zone}.</p>
            <ul aria-label="Change history" className="space-y-2">
              {entries.map((e) => <EntryRow key={e.id} e={e} zone={zone} />)}
            </ul>
            {page && entries.length < page.total && (
              <Button variant="secondary" loading={more} onClick={() => load(applied, entries.length)}>Show more</Button>
            )}
          </>
        )}
      </section>
    </div>
  )
}
