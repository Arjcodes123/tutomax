import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import { ERR, TUTOR, a11yViolations, mockApi, renderApp } from '../test/helpers'
import type { AcademySettings, AuditEntry, AuditPage } from './auditApi'

const ME = 'GET /api/auth/me'
const ADMIN = { ...TUTOR, id: 1, full_name: 'Nadia Admin', role: 'academy_admin' }
const SETTINGS_GET = 'GET /api/admin/academy/settings'
const SETTINGS_PUT = 'PUT /api/admin/academy/settings'
const AUDIT = 'GET /api/admin/audit'
const SET: AcademySettings = { name: 'Crescent Tutors', currency: 'PKR', tax_rate: 16.5, timezone: 'Asia/Karachi', idle_timeout_minutes: 30, academy_code: 'K7M2QX9D' }
const E1: AuditEntry = {
  id: 2, created_at: '2026-12-04T21:30:00Z', actor: { id: 1, name: 'Nadia Admin', role: 'academy_admin' },
  entity_type: 'fee_structure', entity_id: 7, entity_label: 'Maths fee', action: 'updated',
  summary: 'Maths fee: amount 5000.00 to 5500.00', changes: [{ field: 'amount', old: '5000.00', new: '5500.00' }],
}
const E2: AuditEntry = { ...E1, id: 1, action: 'created', entity_label: 'Maths fee', summary: 'Fee "Maths fee" created: name Maths fee, amount 5000.00', created_at: '2026-12-03T08:00:00Z' }
const PAGE = (entries: AuditEntry[], total = entries.length): { body: AuditPage } => ({ body: { total, limit: 25, offset: 0, timezone: 'Asia/Karachi', entries } })

describe('Settings and audit trail (S2-21)', () => {
  it('lists who changed what and when, in the academy time zone, and is accessible', async () => {
    mockApi({ [ME]: { body: ADMIN }, [SETTINGS_GET]: { body: SET }, [AUDIT]: PAGE([E1, E2]) })
    renderApp('/admin/audit')
    const list = await screen.findByRole('list', { name: 'Change history' })
    const items = within(list).getAllByRole('listitem')
    expect(items).toHaveLength(2)
    expect(within(items[0]).getByText('Changed: Maths fee')).toBeInTheDocument()
    expect(within(items[0]).getByText('Maths fee: amount 5000.00 to 5500.00')).toBeInTheDocument()
    expect(within(items[0]).getByText('Nadia Admin')).toBeInTheDocument()
    // 21:30 UTC on 4 Dec is 02:30 on 5 Dec in Karachi
    expect(within(items[0]).getByText(/5 Dec 2026/)).toBeInTheDocument()
    expect(screen.getByText(/Showing 2 of 2/)).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Settings & Audit Trail' })).toHaveAttribute('aria-current', 'page')
    expect(screen.queryByRole('button', { name: /delete|edit/i })).toBeNull()
    expect(await a11yViolations()).toEqual([])
  })

  it('searches with the typed text, the kind and the dates', async () => {
    const { calls } = mockApi({
      [ME]: { body: ADMIN }, [SETTINGS_GET]: { body: SET },
      [AUDIT]: (_b, url) => (url.includes('q=physics') ? PAGE([E2]) : PAGE([E1, E2])),
    })
    renderApp('/admin/audit')
    await screen.findByRole('list', { name: 'Change history' })
    const user = userEvent.setup()
    await user.type(screen.getByLabelText('Search'), 'physics')
    await user.selectOptions(screen.getByLabelText('Kind of change'), 'fee_structure')
    await user.type(screen.getByLabelText('From'), '2026-12-01')
    await user.click(screen.getByRole('button', { name: 'Search' }))
    await waitFor(() => expect(within(screen.getByRole('list', { name: 'Change history' })).getAllByRole('listitem')).toHaveLength(1))
    const last = calls.filter((c) => c.key === AUDIT).length
    expect(last).toBeGreaterThanOrEqual(2)
    expect(String((globalThis.fetch as unknown as { mock: { calls: unknown[][] } }).mock.calls.at(-1)?.[0])).toBe(
      '/api/admin/audit?limit=25&offset=0&q=physics&entity_type=fee_structure&start_date=2026-12-01',
    )
  })

  it('says so when nothing matches, and when nothing was ever recorded', async () => {
    mockApi({ [ME]: { body: ADMIN }, [SETTINGS_GET]: { body: SET }, [AUDIT]: (_b, url) => (url.includes('q=zzz') ? PAGE([]) : PAGE([])) })
    renderApp('/admin/audit')
    expect(await screen.findByText(/No changes recorded yet/)).toBeInTheDocument()
    const user = userEvent.setup()
    await user.type(screen.getByLabelText('Search'), 'zzz')
    await user.click(screen.getByRole('button', { name: 'Search' }))
    expect(await screen.findByText('Nothing matches this search.')).toBeInTheDocument()
  })

  it('loads more entries after the first page', async () => {
    const first = Array.from({ length: 2 }, (_, i) => ({ ...E1, id: 10 - i }))
    mockApi({
      [ME]: { body: ADMIN }, [SETTINGS_GET]: { body: SET },
      [AUDIT]: (_b, url) => (url.includes('offset=2') ? PAGE([{ ...E2, id: 3 }], 3) : PAGE(first, 3)),
    })
    renderApp('/admin/audit')
    await screen.findByText(/Showing 2 of 3/)
    await userEvent.setup().click(screen.getByRole('button', { name: 'Show more' }))
    await screen.findByText(/Showing 3 of 3/)
    expect(screen.queryByRole('button', { name: 'Show more' })).toBeNull()
  })

  it('shows a load error with Try again', async () => {
    let n = 0
    mockApi({ [ME]: { body: ADMIN }, [SETTINGS_GET]: { body: SET }, [AUDIT]: () => (n++ ? PAGE([E1]) : ERR(500, 'server_error', 'History is down')) })
    renderApp('/admin/audit')
    expect(await screen.findByText('History is down')).toBeInTheDocument()
    await userEvent.setup().click(screen.getByRole('button', { name: 'Try again' }))
    expect(await screen.findByText('Changed: Maths fee')).toBeInTheDocument()
  })

  it('checks the settings before sending, saves them and reloads the history', async () => {
    let saved = SET
    const { calls } = mockApi({
      [ME]: { body: ADMIN }, [SETTINGS_GET]: () => ({ body: saved }),
      [SETTINGS_PUT]: (b) => { saved = { ...saved, tax_rate: Number(b.tax_rate), timezone: b.timezone }; return { body: saved } },
      [AUDIT]: PAGE([E1]),
    })
    renderApp('/admin/audit')
    const user = userEvent.setup()
    const tax = await screen.findByLabelText('Tax rate (%)')
    await user.clear(tax)
    await user.type(tax, '120')
    await user.click(screen.getByRole('button', { name: 'Save settings' }))
    expect(await screen.findByText('Enter a tax rate from 0 to 100.')).toBeInTheDocument()
    expect(calls.some((c) => c.key === SETTINGS_PUT)).toBe(false)
    await user.clear(tax)
    await user.type(tax, '17')
    const zone = screen.getByLabelText('Time zone')
    await user.clear(zone)
    await user.type(zone, 'Asia/Dubai')
    await user.click(screen.getByRole('button', { name: 'Save settings' }))
    expect(await screen.findByText('Settings saved.')).toBeInTheDocument()
    expect(calls.find((c) => c.key === SETTINGS_PUT)?.body).toMatchObject({ tax_rate: '17', timezone: 'Asia/Dubai', currency: 'PKR', idle_timeout_minutes: 30 })
    await waitFor(() => expect(calls.filter((c) => c.key === AUDIT).length).toBeGreaterThanOrEqual(2))
  })

  it('shows the server refusal under the field it names', async () => {
    mockApi({
      [ME]: { body: ADMIN }, [SETTINGS_GET]: { body: SET }, [AUDIT]: PAGE([]),
      [SETTINGS_PUT]: ERR(409, 'academy_exists', 'An academy with this name already exists.', { fields: { name: 'An academy with this name already exists.' } }),
    })
    renderApp('/admin/audit')
    await userEvent.setup().click(await screen.findByRole('button', { name: 'Save settings' }))
    expect((await screen.findAllByText('An academy with this name already exists.')).length).toBeGreaterThan(0)
  })
})
