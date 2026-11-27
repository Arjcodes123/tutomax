// S2-06 (CR-01 sections 5 and 6): sign-up page, OTP reuse, waiting page, LinkedIn field on Accept invitation.
// The API is mocked to the shapes of docs/api-contract.md v0.7 (2.7, 3.3, 10).
import { act, screen, waitFor } from '@testing-library/react'
import userEvent, { type UserEvent } from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import { api } from '../api/client'
import { isLinkedInProfile } from '../lib/validation'
import { ERR, NOT_LOGGED_IN, TUTOR, a11yViolations, mockApi, renderApp } from './helpers'

const ME = 'GET /api/auth/me'
const SIGNUP = 'POST /api/signup/tutor'
const APPLICATION = "Your application will be accepted or rejected based on the academy's approval."
const BAD_CODE = 'That academy code is not valid. Please check the code with your academy.'
const LINKEDIN_MESSAGE = 'Enter your LinkedIn profile address, for example linkedin.com/in/your-name.'
const PROFILE = 'linkedin.com/in/example-ali-raza'

const PENDING = {
  ...TUTOR,
  full_name: 'Ali Raza',
  email: 'ali.raza@example.test',
  status: 'pending',
  academy_id: null,
  academy_name: null,
}
const accepted = {
  status: 202,
  body: { email: 'ali.raza@example.test', otp_required: true, message: APPLICATION },
}

async function fillSignup(user: UserEvent, over: Record<string, string> = {}) {
  const values: Record<string, string> = {
    'Full name': 'Ali Raza',
    Email: 'ali.raza@example.test',
    Password: 'Passw0rd!x1',
    'Confirm password': 'Passw0rd!x1',
    'LinkedIn profile': PROFILE,
    'Academy code': 'k7m2qx9d',
    ...over,
  }
  await screen.findByRole('heading', { name: 'Sign up as a tutor' })
  for (const [label, value] of Object.entries(values)) await user.type(screen.getByLabelText(label), value)
}
const submit = (user: UserEvent) => user.click(screen.getByRole('button', { name: 'Sign Up' }))

describe('LinkedIn profile address rule (contract 10.2)', () => {
  it.each([
    'linkedin.com/in/example-ali',
    'https://linkedin.com/in/example-ali',
    'www.linkedin.com/in/example-ali',
    'https://www.linkedin.com/in/example-ali/',
    'https://pk.linkedin.com/in/example-ali',
    '  LinkedIn.com/in/example_ali%20x  ',
    'linkedin.com/in/abc',
    `linkedin.com/in/${'a'.repeat(100)}`,
  ])('accepts %s', (v) => expect(isLinkedInProfile(v)).toBe(true))

  it.each([
    '',
    'example-ali',
    'http://linkedin.com/in/example-ali',
    'ftp://linkedin.com/in/example-ali',
    'linkedin.com/company/example-co',
    'linkedin.com/IN/example-ali',
    'linkedin.com/school/example-school',
    'linkedin.com.example.test/in/example-ali',
    'notlinkedin.com/in/example-ali',
    'example.test/linkedin.com/in/example-ali',
    'abc.linkedin.com/in/example-ali',
    'linkedin.com/in/ab',
    `linkedin.com/in/${'a'.repeat(101)}`,
    'linkedin.com/in/example-ali/details',
    'linkedin.com/in/example-ali?x=1',
    'linkedin.com/in/example-ali#top',
    'linkedin.com/in/example ali',
  ])('refuses "%s"', (v) => expect(isLinkedInProfile(v)).toBe(false))
})

describe('Tutor sign-up page (CR-01 screen N1)', () => {
  it('has the six fields in keyboard order, no role choice, a title and no axe violations', async () => {
    mockApi({ [ME]: NOT_LOGGED_IN })
    renderApp('/signup')
    const user = userEvent.setup()
    await screen.findByRole('heading', { name: 'Sign up as a tutor' })
    expect(screen.getByLabelText('Full name')).toHaveFocus()
    for (const label of ['Email', 'Password', 'Confirm password', 'LinkedIn profile', 'Academy code']) {
      await user.tab()
      expect(screen.getByLabelText(label)).toHaveFocus()
    }
    await user.tab()
    expect(screen.getByRole('button', { name: 'Sign Up' })).toHaveFocus()
    expect(screen.queryByRole('combobox')).toBeNull()
    expect(screen.queryByRole('radio')).toBeNull()
    expect(screen.queryByLabelText(/role/i)).toBeNull()
    expect(screen.getByRole('link', { name: 'Back to Login' })).toBeInTheDocument()
    expect(document.title).toBe('Sign up as a tutor | Tutomax')
    expect(await a11yViolations()).toEqual([])
  })

  it('checks every field before calling the API, links the errors and focuses the first one', async () => {
    const { calls } = mockApi({ [ME]: NOT_LOGGED_IN })
    renderApp('/signup')
    const user = userEvent.setup()
    await screen.findByRole('heading', { name: 'Sign up as a tutor' })
    await submit(user)
    expect(screen.getByLabelText('Full name')).toHaveAccessibleDescription('Name is required.')
    expect(screen.getByLabelText('Email')).toHaveAccessibleDescription('Enter a valid email address.')
    expect(screen.getByLabelText('Password')).toHaveAccessibleDescription('Must be at least 8 characters.')
    expect(screen.getByLabelText('Confirm password')).toHaveAccessibleDescription('Confirm your password.')
    expect(screen.getByLabelText('LinkedIn profile')).toHaveAccessibleDescription(LINKEDIN_MESSAGE)
    expect(screen.getByLabelText('Academy code')).toHaveAccessibleDescription('Enter your academy code.')
    expect(screen.getByLabelText('Full name')).toHaveFocus()
    expect(calls.some((c) => c.key === SIGNUP)).toBe(false)
    expect(await a11yViolations()).toEqual([])
  })

  it('refuses a company page and passwords that differ', async () => {
    const { calls } = mockApi({ [ME]: NOT_LOGGED_IN })
    renderApp('/signup')
    const user = userEvent.setup()
    await fillSignup(user, { 'Confirm password': 'Passw0rd!x2', 'LinkedIn profile': 'linkedin.com/company/example-co' })
    await submit(user)
    expect(screen.getByText('Passwords do not match.')).toBeInTheDocument()
    expect(screen.getByLabelText('LinkedIn profile')).toBeInvalid()
    expect(calls.some((c) => c.key === SIGNUP)).toBe(false)
  })

  it('sends exactly the six contract fields (no role), then shows the approval message on the OTP page', async () => {
    const { calls } = mockApi({ [ME]: NOT_LOGGED_IN, [SIGNUP]: accepted })
    renderApp('/signup')
    const user = userEvent.setup()
    await fillSignup(user, { 'Full name': '  Ali Raza ', 'Academy code': ' k7m2qx9d ' })
    await submit(user)
    expect(await screen.findByRole('heading', { name: 'Verify your email' })).toBeInTheDocument()
    expect(calls.find((c) => c.key === SIGNUP)?.body).toEqual({
      full_name: 'Ali Raza',
      email: 'ali.raza@example.test',
      password: 'Passw0rd!x1',
      confirm_password: 'Passw0rd!x1',
      linkedin_url: PROFILE,
      academy_code: 'k7m2qx9d',
    })
    expect(screen.getByText(APPLICATION)).toBeInTheDocument()
    expect(screen.getByText('Enter the 6-digit code we sent to ali.raza@example.test.')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Resend code in 60s' })).toBeDisabled()
    expect(screen.getByLabelText('Verification code')).toHaveFocus()
    // "Account activated" belongs to invitations only; a signed-up tutor is not active.
    expect(screen.queryByText(/Account activated/)).toBeNull()
    expect(await a11yViolations()).toEqual([])
  })

  it('keeps the message through a wrong code, then lands on the waiting page even if redirect_to names the portal', async () => {
    let attempts = 0
    mockApi({
      [ME]: NOT_LOGGED_IN,
      [SIGNUP]: accepted,
      'POST /api/otp/verify': () =>
        ++attempts === 1
          ? ERR(422, 'otp_invalid', 'No.', { attempts_left: 4 })
          : // today's backend still answers with the role route (contract 2.7, "To build")
            { body: { verified: true, user: PENDING, redirect_to: '/teacher/dashboard' } },
    })
    renderApp('/signup')
    const user = userEvent.setup()
    await fillSignup(user)
    await submit(user)
    await user.type(await screen.findByLabelText('Verification code'), '000000{Enter}')
    expect(await screen.findByRole('alert')).toHaveTextContent('4 attempts left')
    expect(screen.getByText(APPLICATION)).toBeInTheDocument()
    await user.type(screen.getByLabelText('Verification code'), '123456{Enter}')
    expect(await screen.findByRole('heading', { name: 'Waiting for approval' })).toBeInTheDocument()
  })

  it('shows the wrong-code message, marks and focuses the code field and keeps what was typed', async () => {
    mockApi({
      [ME]: NOT_LOGGED_IN,
      [SIGNUP]: ERR(422, 'invalid_academy_code', BAD_CODE, { fields: { academy_code: BAD_CODE } }),
    })
    renderApp('/signup')
    const user = userEvent.setup()
    await fillSignup(user, { 'Academy code': 'WRONG234' })
    await submit(user)
    expect(await screen.findByRole('alert')).toHaveTextContent(BAD_CODE)
    const code = screen.getByLabelText('Academy code')
    expect(code).toHaveAccessibleDescription(BAD_CODE)
    await waitFor(() => expect(code).toHaveFocus())
    expect(code).toHaveValue('WRONG234')
    expect(screen.getByLabelText('Full name')).toHaveValue('Ali Raza')
    expect(screen.queryByText(APPLICATION)).toBeNull()
    expect(await a11yViolations()).toEqual([])
  })

  it('marks the code field even if the server sends no fields object', async () => {
    mockApi({ [ME]: NOT_LOGGED_IN, [SIGNUP]: ERR(422, 'invalid_academy_code', BAD_CODE) })
    renderApp('/signup')
    const user = userEvent.setup()
    await fillSignup(user)
    await submit(user)
    await waitFor(() => expect(screen.getByLabelText('Academy code')).toBeInvalid())
  })

  it('puts server field errors under their inputs', async () => {
    mockApi({
      [ME]: NOT_LOGGED_IN,
      [SIGNUP]: ERR(422, 'validation_error', 'Check the highlighted fields.', {
        fields: { password: 'Must be at most 128 characters.' },
      }),
    })
    renderApp('/signup')
    const user = userEvent.setup()
    await fillSignup(user)
    await submit(user)
    await waitFor(() =>
      expect(screen.getByLabelText('Password')).toHaveAccessibleDescription('Must be at most 128 characters.'),
    )
  })

  it('shows the wait when sign-up is rate limited', async () => {
    mockApi({ [ME]: NOT_LOGGED_IN, [SIGNUP]: ERR(429, 'rate_limited', 'Too many.', { retry_after_seconds: 1800 }) })
    renderApp('/signup')
    const user = userEvent.setup()
    await fillSignup(user)
    await submit(user)
    expect(await screen.findByRole('alert')).toHaveTextContent('Too many sign-up attempts. Try again in 30 minutes.')
  })

  it('sends a signed-in user to their own page', async () => {
    mockApi({ [ME]: { body: { ...TUTOR, role: 'academy_admin' } } })
    renderApp('/signup')
    await waitFor(() => expect(screen.queryByRole('heading', { name: 'Sign up as a tutor' })).toBeNull())
    expect(await screen.findByRole('button', { name: 'Sign out' })).toBeInTheDocument()
  })
})

describe('Waiting for approval (CR-01 screen N3)', () => {
  it('says what happens next, names no academy and is axe-clean', async () => {
    // Even if a response leaked the academy, the page must not show it (rule 6).
    mockApi({ [ME]: { body: { ...PENDING, academy_name: 'Bright Minds Academy' } } })
    renderApp('/pending')
    const h = await screen.findByRole('heading', { name: 'Waiting for approval' })
    expect(screen.getByText(APPLICATION)).toBeInTheDocument()
    expect(screen.getByText(/We will email the decision to ali\.raza@example\.test/)).toBeInTheDocument()
    expect(document.body.textContent).not.toContain('Bright Minds')
    expect(h.parentElement).toHaveFocus()
    expect(document.title).toBe('Waiting for approval | Tutomax')
    expect(await a11yViolations()).toEqual([])
  })

  it.each(['/', '/teacher/dashboard', '/admin/dashboard', '/home', '/platform', '/login', '/signup'])(
    'sends a pending user from %s to the waiting page without calling any portal API',
    async (path) => {
      const { calls } = mockApi({ [ME]: { body: PENDING } })
      renderApp(path)
      expect(await screen.findByRole('heading', { name: 'Waiting for approval' })).toBeInTheDocument()
      expect(calls.map((c) => c.key)).toEqual([ME])
    },
  )

  it('a pending sign-in goes to the waiting page, not back to the page asked for', async () => {
    mockApi({
      [ME]: NOT_LOGGED_IN,
      'POST /api/auth/login': { body: { user: PENDING, redirect_to: '/pending' } },
    })
    renderApp('/login', { from: '/teacher/dashboard' })
    const user = userEvent.setup()
    await user.type(await screen.findByLabelText('Email'), 'ali.raza@example.test')
    await user.type(screen.getByLabelText('Password'), 'Passw0rd!x1{Enter}')
    expect(await screen.findByRole('heading', { name: 'Waiting for approval' })).toBeInTheDocument()
  })

  it('a 403 account_pending from any call opens the waiting page and stays there', async () => {
    mockApi({
      [ME]: { body: { ...TUTOR, role: 'academy_admin' } },
      'GET /api/admin/thing': ERR(403, 'account_pending', 'Your account is waiting for approval.'),
    })
    renderApp('/admin/dashboard')
    await screen.findByRole('button', { name: 'Sign out' })
    await act(async () => {
      await api('/admin/thing', { skipForbidden: true }).catch(() => undefined)
    })
    expect(await screen.findByRole('heading', { name: 'Waiting for approval' })).toBeInTheDocument()
    expect(document.body.textContent).not.toContain('Bright Minds')
  })

  it('Check again: still pending says so', async () => {
    const { calls } = mockApi({ [ME]: { body: PENDING } })
    renderApp('/pending')
    await userEvent.setup().click(await screen.findByRole('button', { name: 'Check again' }))
    expect(await screen.findByText('Still waiting. No decision has been made yet.')).toBeInTheDocument()
    expect(calls.filter((c) => c.key === ME)).toHaveLength(2)
    expect(await a11yViolations()).toEqual([])
  })

  it('Check again: an approved tutor moves on to the tutor portal', async () => {
    let n = 0
    mockApi({ [ME]: () => ({ body: ++n === 1 ? PENDING : { ...TUTOR, status: 'active' } }) })
    renderApp('/pending')
    await userEvent.setup().click(await screen.findByRole('button', { name: 'Check again' }))
    expect(await screen.findByText(/Sana Rahim \(Tutor\)/)).toBeInTheDocument()
    expect(screen.queryByRole('heading', { name: 'Waiting for approval' })).toBeNull()
  })

  it('Check again: after a rejection (401) the user is back at sign in', async () => {
    let n = 0
    mockApi({ [ME]: () => (++n === 1 ? { body: PENDING } : NOT_LOGGED_IN) })
    renderApp('/pending')
    await userEvent.setup().click(await screen.findByRole('button', { name: 'Check again' }))
    expect(await screen.findByRole('heading', { name: 'Sign in to continue' })).toBeInTheDocument()
  })

  it('Check again: a server error keeps the user on the page and says so', async () => {
    let n = 0
    mockApi({ [ME]: () => (++n === 1 ? { body: PENDING } : ERR(500, 'server_error', 'Something went wrong')) })
    renderApp('/pending')
    await userEvent.setup().click(await screen.findByRole('button', { name: 'Check again' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Something went wrong')
    expect(screen.getByRole('heading', { name: 'Waiting for approval' })).toBeInTheDocument()
  })

  it('signs out', async () => {
    const { calls } = mockApi({ [ME]: { body: PENDING }, 'POST /api/auth/logout': { status: 204 } })
    renderApp('/pending')
    await userEvent.setup().click(await screen.findByRole('button', { name: 'Sign out' }))
    expect(await screen.findByRole('heading', { name: 'Sign in to continue' })).toBeInTheDocument()
    expect(calls.some((c) => c.key === 'POST /api/auth/logout')).toBe(true)
  })

  it('an active user is sent on to their portal', async () => {
    mockApi({ [ME]: { body: { ...TUTOR, status: 'active' } } })
    renderApp('/pending')
    expect(await screen.findByText(/Sana Rahim \(Tutor\)/)).toBeInTheDocument()
    expect(screen.queryByRole('heading', { name: 'Waiting for approval' })).toBeNull()
  })

  it('a visitor who is not signed in gets the login page', async () => {
    mockApi({ [ME]: NOT_LOGGED_IN })
    renderApp('/pending')
    expect(await screen.findByRole('heading', { name: 'Sign in to continue' })).toBeInTheDocument()
  })
})

describe('Accept invitation: LinkedIn profile (FR-1.12, contract 3.3)', () => {
  const invite = (role: string) => ({
    body: { full_name: 'Example Person', email: 'p@example.test', role, academy_name: 'Bright Minds Academy' },
  })
  const ACCEPT = 'POST /api/invitations/t/accept'
  const ok = { status: 201, body: { email: 'p@example.test', otp_required: true } }

  async function fillPasswords(user: UserEvent) {
    await user.type(await screen.findByLabelText('Create Password'), 'Passw0rd!x1')
    await user.type(screen.getByLabelText('Confirm Password'), 'Passw0rd!x1')
  }
  const activate = (user: UserEvent) => user.click(screen.getByRole('button', { name: 'Activate Account' }))

  it('a tutor must give a profile address; it is sent trimmed', async () => {
    const { calls } = mockApi({ [ME]: NOT_LOGGED_IN, 'GET /api/invitations/t': invite('tutor'), [ACCEPT]: ok })
    renderApp('/invite/accept?token=t')
    const user = userEvent.setup()
    await fillPasswords(user)
    await activate(user)
    const field = screen.getByLabelText('LinkedIn profile')
    expect(field).toHaveAccessibleDescription(LINKEDIN_MESSAGE)
    expect(field).toHaveFocus()
    expect(calls.some((c) => c.key === ACCEPT)).toBe(false)
    expect(await a11yViolations()).toEqual([])
    await user.type(field, `  ${PROFILE} `)
    await activate(user)
    expect(await screen.findByRole('heading', { name: 'Verify your email' })).toBeInTheDocument()
    expect(calls.find((c) => c.key === ACCEPT)?.body).toEqual({
      password: 'Passw0rd!x1',
      confirm_password: 'Passw0rd!x1',
      linkedin_url: PROFILE,
    })
  })

  it('shows the server message under the field', async () => {
    mockApi({
      [ME]: NOT_LOGGED_IN,
      'GET /api/invitations/t': invite('tutor'),
      [ACCEPT]: ERR(422, 'validation_error', 'Check the highlighted fields.', {
        fields: { linkedin_url: LINKEDIN_MESSAGE },
      }),
    })
    renderApp('/invite/accept?token=t')
    const user = userEvent.setup()
    await fillPasswords(user)
    await user.type(screen.getByLabelText('LinkedIn profile'), PROFILE)
    await activate(user)
    await waitFor(() => expect(screen.getByLabelText('LinkedIn profile')).toBeInvalid())
    expect(screen.getByLabelText('LinkedIn profile')).toHaveAccessibleDescription(LINKEDIN_MESSAGE)
  })

  it.each(['parent', 'student', 'academy_admin'])('a %s invitation has no LinkedIn field and sends none', async (role) => {
    const { calls } = mockApi({ [ME]: NOT_LOGGED_IN, 'GET /api/invitations/t': invite(role), [ACCEPT]: ok })
    renderApp('/invite/accept?token=t')
    const user = userEvent.setup()
    await fillPasswords(user)
    expect(screen.queryByLabelText('LinkedIn profile')).toBeNull()
    await activate(user)
    expect(await screen.findByRole('heading', { name: 'Verify your email' })).toBeInTheDocument()
    expect(calls.find((c) => c.key === ACCEPT)?.body).toEqual({
      password: 'Passw0rd!x1',
      confirm_password: 'Passw0rd!x1',
    })
  })
})
