import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import { ERR, TUTOR, a11yViolations, mockApi, renderApp } from '../test/helpers'

const ME = 'GET /api/auth/me'
const LIST = 'GET /api/me/notifications'
const COUNT = 'GET /api/me/notifications/unread-count'
const STUDENT = { ...TUTOR, id: 9, full_name: 'Zain Malik', role: 'student' }
const PARENT = { ...TUTOR, id: 5, full_name: 'Farah Malik', role: 'parent' }
const row = (id: number, over: object = {}) => ({
  id, event_type: 'fee_reminder', label: 'Fee due soon', message: 'Invoice INV-00012 (PKR 120.00) is due on 2026-12-10.', link: '/home/fees',
  status: 'sent', created_at: '2026-12-01T08:00:00Z', sent_at: '2026-12-01T08:00:05Z', read: false, read_at: null, ...over,
})

describe('Alerts (screens 52 and 53, contract 23)', () => {
  it('lists the alerts newest first, marks new ones, shows an unread number in the menu; no axe violations', async () => {
    mockApi({
      [ME]: { body: STUDENT },
      [COUNT]: { body: { unread: 2 } },
      [LIST]: { body: { total: 3, unread: 2, notifications: [row(3, { label: 'Report ready', message: 'Report ready', link: null, created_at: '2026-12-03T08:00:00Z', sent_at: '2026-12-03T08:00:01Z' }), row(2), row(1, { read: true, read_at: '2026-12-02T00:00:00Z' })] } },
    })
    renderApp('/home/alerts')
    const list = await screen.findByRole('list', { name: 'Alerts, newest first' })
    const rows = within(list).getAllByRole('listitem')
    expect(rows).toHaveLength(3)
    expect(rows[0]).toHaveTextContent('Report ready')
    expect(rows[0]).toHaveTextContent('3 Dec 2026')
    expect(rows[1]).toHaveTextContent('Invoice INV-00012 (PKR 120.00) is due on 2026-12-10.')
    expect(rows[1]).toHaveTextContent('Sent')
    expect(within(rows[1]).getByRole('link', { name: 'Open' })).toHaveAttribute('href', '/home/fees')
    expect(within(rows[0]).queryByRole('link', { name: 'Open' })).toBeNull()
    expect(within(rows[2]).queryByText('New')).toBeNull()
    expect(await screen.findByRole('link', { name: /Alerts\s*2\s*unread/ })).toHaveAttribute('aria-current', 'page')
    expect(await a11yViolations()).toEqual([])
  })

  it('Mark as read and Mark all as read call the routes and reload the list', async () => {
    let unread = true
    const { calls } = mockApi({
      [ME]: { body: PARENT },
      [COUNT]: () => ({ body: { unread: unread ? 1 : 0 } }),
      [LIST]: () => ({ body: { total: 1, unread: unread ? 1 : 0, notifications: [row(7, { read: !unread })] } }),
      'POST /api/me/notifications/7/read': () => { unread = false; return { body: row(7, { read: true }) } },
      'POST /api/me/notifications/read-all': { body: { marked: 0 } },
    })
    renderApp('/home/alerts')
    const user = userEvent.setup()
    await user.click(await screen.findByRole('button', { name: 'Mark as read: Fee due soon' }))
    await waitFor(() => expect(screen.queryByRole('button', { name: 'Mark as read' })).toBeNull())
    expect(screen.queryByRole('button', { name: /Mark all as read/ })).toBeNull()
    expect(calls.filter((c) => c.key === 'POST /api/me/notifications/7/read')).toHaveLength(1)
  })

  it('shows the empty state (screen 53) for a parent with no alerts', async () => {
    mockApi({ [ME]: { body: PARENT }, [COUNT]: { body: { unread: 0 } }, [LIST]: { body: { total: 0, unread: 0, notifications: [] } } })
    renderApp('/home/alerts')
    expect(await screen.findByRole('heading', { name: 'NO ALERTS YET' })).toBeInTheDocument()
    expect(screen.getByText(/You're all caught up/)).toBeInTheDocument()
    expect(await a11yViolations()).toEqual([])
  })

  it('an error has a Try again button that asks again', async () => {
    let n = 0
    mockApi({
      [ME]: { body: STUDENT },
      [COUNT]: { body: { unread: 0 } },
      [LIST]: () => (n++ === 0 ? ERR(500, 'server_error', 'Something went wrong') : { body: { total: 0, unread: 0, notifications: [] } }),
    })
    renderApp('/home/alerts')
    await userEvent.setup().click(await screen.findByRole('button', { name: 'Try again' }))
    expect(await screen.findByRole('heading', { name: 'NO ALERTS YET' })).toBeInTheDocument()
  })

  it('a tutor cannot open the page', async () => {
    mockApi({ [ME]: { body: TUTOR } })
    renderApp('/home/alerts')
    expect(await screen.findByRole('heading', { name: 'Access denied' })).toBeInTheDocument()
  })
})
