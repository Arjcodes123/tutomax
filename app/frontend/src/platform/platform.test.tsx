import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import { ERR, TUTOR, a11yViolations, mockApi, renderApp } from '../test/helpers'

const ME = 'GET /api/auth/me'
const BOSS = { ...TUTOR, id: 9, full_name: 'Platform Admin', role: 'platform_admin', academy_id: null, academy_name: null }
const ROW = {
  id: 3,
  name: 'Crescent Tutors',
  currency: 'PKR',
  tax_rate: 16.5,
  join_code: 'K7M2QX9D',
  is_active: true,
  created_at: '2026-11-27T09:00:00Z',
  user_count: 0,
  admin: { full_name: 'Hina Shah', email: 'head@crescent.test', state: 'invite_expired' },
}
const DETAIL = { ...ROW, class_count: 18, student_count: 214, tutor_count: 9 }
const ONE = 'GET /api/platform/academies/3'

describe('Platform Admin academies (S2-04, screens 55-58)', () => {
  it('lists academies with admin state and status', async () => {
    mockApi({
      [ME]: { body: BOSS },
      'GET /api/platform/academies': { body: { academies: [ROW, { ...ROW, id: 4, name: 'Old', is_active: false, admin: null }] } },
    })
    renderApp('/platform')
    expect(await screen.findByRole('link', { name: 'Crescent Tutors' })).toHaveAttribute('href', '/platform/academies/3')
    expect(screen.getByText('Hina Shah: Invitation expired')).toBeInTheDocument()
    const old = screen.getByRole('row', { name: /Old/ })
    expect(within(old).getByText('Suspended')).toBeInTheDocument()
    expect(within(old).getByText('No admin')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Academies' })).toHaveAttribute('aria-current', 'page')
    expect(screen.getByRole('link', { name: '+ Onboard Academy' })).toBeInTheDocument()
    expect(await a11yViolations()).toEqual([])
  })

  it('shows an empty list, and a load error with retry', async () => {
    let calls = 0
    mockApi({
      [ME]: { body: BOSS },
      'GET /api/platform/academies': () => (calls++ ? { body: { academies: [] } } : ERR(500, 'server_error', 'Server trouble')),
    })
    renderApp('/platform')
    expect(await screen.findByRole('alert')).toHaveTextContent('Server trouble')
    await userEvent.setup().click(screen.getByRole('button', { name: 'Try again' }))
    expect(await screen.findByText(/No academies yet/)).toBeInTheDocument()
  })

  it('checks the onboarding form before sending, then shows the new academy code', async () => {
    const { calls } = mockApi({
      [ME]: { body: BOSS },
      'POST /api/platform/academies': {
        status: 201,
        body: { academy: ROW, admin_invitation: { id: 1, email: 'head@crescent.test' }, invitation_email_sent: true },
      },
    })
    renderApp('/platform/academies/new')
    const user = userEvent.setup()
    const tax = await screen.findByLabelText('Tax Rate')
    await user.clear(tax)
    await user.type(tax, '101')
    await user.click(screen.getByRole('button', { name: 'Create Academy' }))
    expect(screen.getByText('Enter the academy name.')).toBeInTheDocument()
    expect(screen.getByText(/percentage from 0 to 100/)).toBeInTheDocument()
    expect(screen.getByLabelText('Academy Name')).toHaveFocus()
    expect(calls).toHaveLength(1)
    expect(await a11yViolations()).toEqual([])

    await user.type(screen.getByLabelText('Academy Name'), 'Crescent Tutors')
    await user.clear(tax)
    await user.type(tax, '16.50')
    await user.type(screen.getByLabelText('First Academy Admin - Name'), 'Hina Shah')
    await user.type(screen.getByLabelText('First Academy Admin - Email'), 'head@crescent.test')
    await user.click(screen.getByRole('button', { name: 'Create Academy' }))
    expect(await screen.findByRole('heading', { name: /Academy created/ })).toBeInTheDocument()
    expect(screen.getByText('K7M2QX9D')).toBeInTheDocument()
    expect(calls[1].body).toEqual({
      name: 'Crescent Tutors', currency: 'PKR', tax_rate: '16.50', admin_full_name: 'Hina Shah', admin_email: 'head@crescent.test',
    })
    expect(await a11yViolations()).toEqual([])
  })

  it.each([
    ['academy_exists', 'An academy with this name already exists.', 'Academy Name'],
    ['email_exists', 'This email already has an account. Use another address.', 'First Academy Admin - Email'],
  ])('puts a 409 %s under its field', async (code, message, label) => {
    mockApi({ [ME]: { body: BOSS }, 'POST /api/platform/academies': ERR(409, code, message) })
    renderApp('/platform/academies/new')
    const user = userEvent.setup()
    await user.type(await screen.findByLabelText('Academy Name'), 'X')
    await user.type(screen.getByLabelText('First Academy Admin - Name'), 'Y')
    await user.type(screen.getByLabelText('First Academy Admin - Email'), 'y@x.test')
    await user.click(screen.getByRole('button', { name: 'Create Academy' }))
    expect(await screen.findByText(message)).toBeInTheDocument()
    expect(screen.getByLabelText(label)).toHaveAttribute('aria-invalid', 'true')
  })

  it('says so when the invitation email failed', async () => {
    mockApi({
      [ME]: { body: BOSS },
      'POST /api/platform/academies': {
        status: 201,
        body: { academy: ROW, admin_invitation: { id: 1, email: 'head@crescent.test' }, invitation_email_sent: false },
      },
    })
    renderApp('/platform/academies/new')
    const user = userEvent.setup()
    await user.type(await screen.findByLabelText('Academy Name'), 'X')
    await user.type(screen.getByLabelText('First Academy Admin - Name'), 'Y')
    await user.type(screen.getByLabelText('First Academy Admin - Email'), 'y@x.test')
    await user.click(screen.getByRole('button', { name: 'Create Academy' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('could not be sent')
  })

  it('suspends only after the confirmation, and reactivates', async () => {
    const { calls } = mockApi({
      [ME]: { body: BOSS },
      [ONE]: { body: DETAIL },
      'POST /api/platform/academies/3/suspend': { body: { ...ROW, is_active: false } },
      'POST /api/platform/academies/3/reactivate': { body: { ...ROW, is_active: true } },
    })
    renderApp('/platform/academies/3')
    const user = userEvent.setup()
    expect(await screen.findByRole('heading', { name: 'Crescent Tutors' })).toBeInTheDocument()
    expect(screen.getByText('Students').nextElementSibling).toHaveTextContent('214')
    expect(await a11yViolations()).toEqual([])

    await user.click(screen.getByRole('button', { name: 'Suspend Academy...' }))
    expect(screen.getByRole('heading', { name: 'Suspend Crescent Tutors?' })).toBeInTheDocument()
    expect(screen.getByText(/lose access immediately/)).toBeInTheDocument()
    expect(await a11yViolations()).toEqual([])
    await user.click(screen.getByRole('button', { name: 'Cancel' }))
    expect(calls.some((c) => c.key.endsWith('/suspend'))).toBe(false)

    await user.click(screen.getByRole('button', { name: 'Suspend Academy...' }))
    await user.click(screen.getByRole('button', { name: 'Suspend Academy' }))
    expect(await screen.findByText('Crescent Tutors is suspended.')).toBeInTheDocument()
    expect(screen.getByText('Suspended')).toBeInTheDocument()
    expect(screen.queryByRole('heading', { name: 'Send the admin invitation again' })).toBeNull()
    expect(screen.getByText('Students').nextElementSibling).toHaveTextContent('214') // counts stay
    await user.click(screen.getByRole('button', { name: 'Reactivate Academy' }))
    expect(await screen.findByText('Crescent Tutors is active again.')).toBeInTheDocument()
  })

  it('sends the admin invitation again, prefilled, and shows a refusal', async () => {
    let n = 0
    const { calls } = mockApi({
      [ME]: { body: BOSS },
      [ONE]: { body: DETAIL },
      'POST /api/platform/academies/3/admin-invitation': () =>
        n++
          ? ERR(409, 'admin_exists', "This academy's admin account already exists.")
          : { status: 201, body: { admin_invitation: { id: 2, email: 'head@crescent.test' }, invitation_email_sent: true } },
    })
    renderApp('/platform/academies/3')
    const user = userEvent.setup()
    expect(await screen.findByLabelText('Admin email')).toHaveValue('head@crescent.test')
    await user.click(screen.getByRole('button', { name: 'Send invitation' }))
    expect(await screen.findByText(/Invitation sent to head@crescent\.test/)).toBeInTheDocument()
    expect(calls.find((c) => c.key.startsWith('POST'))?.body).toEqual({ email: 'head@crescent.test', full_name: 'Hina Shah' })
    await user.click(screen.getByRole('button', { name: 'Send invitation' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('already exists')
  })

  it('has no resend form once the admin joined', async () => {
    mockApi({ [ME]: { body: BOSS }, [ONE]: { body: { ...DETAIL, admin: { ...ROW.admin, state: 'joined' } } } })
    renderApp('/platform/academies/3')
    await screen.findByRole('heading', { name: 'Crescent Tutors' })
    expect(screen.queryByRole('button', { name: 'Send invitation' })).toBeNull()
  })

  it.each(['/platform/academies/999', '/platform/academies/abc'])('%s says the academy was not found', async (path) => {
    mockApi({ [ME]: { body: BOSS }, 'GET /api/platform/academies/999': ERR(404, 'not_found', 'We could not find that academy.') })
    renderApp(path)
    expect(await screen.findByRole('heading', { name: 'Academy not found' })).toBeInTheDocument()
  })

  it.each(['academy_admin', 'tutor', 'parent', 'student'])('role %s gets Access denied and no platform call', async (role) => {
    const { calls } = mockApi({ [ME]: { body: { ...TUTOR, role } } })
    renderApp('/platform')
    expect(await screen.findByRole('heading', { name: 'Access denied' })).toBeInTheDocument()
    expect(calls.map((c) => c.key)).toEqual([ME])
  })
})
