import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import { TUTOR, a11yViolations, mockApi, renderApp } from '../test/helpers'

const ADMIN = { ...TUTOR, id: 1, full_name: 'Nadia Admin', role: 'academy_admin' }
const ROW = {
  id: 7,
  event_type: 'attendance_absent',
  event_label: 'Absence alert',
  channel: 'email',
  status: 'failed',
  recipient: { id: 9, full_name: 'Zain Malik', email: 'zain@example.test' },
  reference: 'session:1:student:9',
  attempts: 1,
  last_error: 'email_error',
  created_at: '2026-12-01T09:00:00Z',
  sent_at: null,
  last_attempt_at: '2026-12-01T09:00:00Z',
  can_retry: true,
}
const SENT = { ...ROW, id: 6, status: 'sent', can_retry: false, last_error: null, sent_at: '2026-12-01T09:00:05Z', recipient: { id: 8, full_name: 'Mum Malik', email: 'mum@example.test' } }
const LIST = (rows: unknown[]) => ({
  body: {
    total: rows.length,
    counts: { sent: 1, failed: 1, pending: 0 },
    event_types: [{ value: 'attendance_absent', label: 'Absence alert' }],
    notifications: rows,
  },
})
const OUTBOX = {
  body: {
    backend: 'console',
    enabled: true,
    note: null,
    brevo: { key_set: false, sender_set: false },
    total: 1,
    kinds: ['invite'],
    messages: [
      {
        id: 'm1',
        created_at: '2026-12-01T09:00:00Z',
        kind: 'invite',
        kind_label: 'Invitation',
        to: 'new.tutor@example.test',
        subject: 'You are invited to join Bright Minds on Tutomax',
        body_text: 'Open this link: http://localhost:5173/invite/accept?token=abc',
        links: [{ url: 'http://localhost:5173/invite/accept?token=abc', path: '/invite/accept' }],
      },
    ],
  },
}

describe('Notifications (S2-19, screen 32, and the email preview)', () => {
  it('shows the delivery table with counts and sends a failed one again', async () => {
    let rows: unknown[] = [ROW, SENT]
    const { calls } = mockApi({
      'GET /api/auth/me': { body: ADMIN },
      'GET /api/admin/notifications': () => LIST(rows),
      'POST /api/admin/notifications/7/retry': () => {
        rows = [{ ...ROW, status: 'sent', attempts: 2, can_retry: false, last_error: null }, SENT]
        return { body: rows[0] }
      },
    })
    renderApp('/admin/notifications')
    const row = await screen.findByRole('listitem', { name: 'Absence alert to Zain Malik' })
    expect(row).toHaveTextContent('Failed')
    expect(row).toHaveTextContent('The mail service did not accept it.')
    expect(screen.getByTestId('counts')).toHaveTextContent('1 sent, 1 failed, 0 pending')
    expect(screen.getByRole('listitem', { name: 'Absence alert to Mum Malik' })).toHaveTextContent('Sent')
    expect(await a11yViolations()).toEqual([])
    await userEvent.setup().click(screen.getByRole('button', { name: 'Send again to zain@example.test' }))
    await screen.findByText('Sent to zain@example.test.')
    await waitFor(() => expect(screen.queryByRole('button', { name: /Send again/ })).not.toBeInTheDocument())
    expect(calls.filter((c) => c.key.startsWith('POST')).map((c) => c.key)).toEqual(['POST /api/admin/notifications/7/retry'])
  })

  it('asks the server for the chosen status', async () => {
    const urls: string[] = []
    mockApi({
      'GET /api/auth/me': { body: ADMIN },
      'GET /api/admin/notifications': (_b, url) => {
        urls.push(url)
        return LIST([ROW])
      },
    })
    renderApp('/admin/notifications')
    await screen.findByRole('listitem', { name: 'Absence alert to Zain Malik' })
    await userEvent.setup().selectOptions(screen.getByLabelText('Status'), 'failed')
    await waitFor(() => expect(urls.some((u) => u.includes('status=failed'))).toBe(true))
  })

  it('says so when a retry is refused, and when there is nothing yet', async () => {
    mockApi({
      'GET /api/auth/me': { body: ADMIN },
      'GET /api/admin/notifications': () => LIST([ROW]),
      'POST /api/admin/notifications/7/retry': { status: 409, body: { error: { code: 'cannot_build', message: 'This message can no longer be built.' } } },
    })
    renderApp('/admin/notifications')
    await userEvent.setup().click(await screen.findByRole('button', { name: /Send again/ }))
    expect(await screen.findByText('This message can no longer be built.')).toBeInTheDocument()
  })

  it('shows an empty state', async () => {
    mockApi({ 'GET /api/auth/me': { body: ADMIN }, 'GET /api/admin/notifications': () => LIST([]) })
    renderApp('/admin/notifications')
    expect(await screen.findByText(/No notifications yet/)).toBeInTheDocument()
  })

  it('email preview lists the message, its text and its link', async () => {
    mockApi({ 'GET /api/auth/me': { body: ADMIN }, 'GET /api/email/outbox': OUTBOX })
    renderApp('/admin/notifications?tab=email')
    const item = await screen.findByRole('listitem', { name: 'You are invited to join Bright Minds on Tutomax' })
    expect(item).toHaveTextContent('Invitation')
    expect(item).toHaveTextContent('To new.tutor@example.test')
    expect(screen.getByRole('link', { name: '/invite/accept' })).toHaveAttribute('href', 'http://localhost:5173/invite/accept?token=abc')
    expect(screen.getByText(/Open this link: http/)).toBeInTheDocument()
    expect(await a11yViolations()).toEqual([])
  })

  it('email preview explains when real email is on', async () => {
    mockApi({
      'GET /api/auth/me': { body: ADMIN },
      'GET /api/email/outbox': { body: { ...OUTBOX.body, enabled: false, backend: 'brevo', messages: [], kinds: [], note: 'Email goes out through the real mail service.' } },
    })
    renderApp('/admin/notifications?tab=email')
    expect(await screen.findByText('Email goes out through the real mail service.')).toBeInTheDocument()
  })
})
