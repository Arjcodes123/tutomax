import { screen, waitFor, act } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import { api } from '../api/client'
import { formatWait } from '../lib/time'
import { ERR, NOT_LOGGED_IN, TUTOR, a11yViolations, mockApi, renderApp } from './helpers'

const loginOk = { body: { user: TUTOR, redirect_to: '/teacher/dashboard' } }
const SIGNED_IN = 'GET /api/auth/me'

describe('Login (screens 01, 02)', () => {
  it('asks for both fields and focuses the first invalid one', async () => {
    mockApi({ [SIGNED_IN]: NOT_LOGGED_IN })
    renderApp('/login')
    const user = userEvent.setup()
    await user.click(await screen.findByRole('button', { name: 'Sign In' }))
    expect(screen.getByText('Enter your email.')).toBeInTheDocument()
    expect(screen.getByText('Enter your password.')).toBeInTheDocument()
    expect(screen.getByLabelText('Email')).toHaveFocus()
    expect(screen.getByLabelText('Email')).toHaveAccessibleDescription('Enter your email.')
  })

  it('shows the exact wireframe text for wrong credentials in an alert and clears the password', async () => {
    mockApi({
      [SIGNED_IN]: NOT_LOGGED_IN,
      'POST /api/auth/login': ERR(401, 'invalid_credentials', 'Incorrect email or password. Please try again.'),
    })
    renderApp('/login')
    const user = userEvent.setup()
    await user.type(await screen.findByLabelText('Email'), 'sana.rahim@brightminds.test')
    await user.type(screen.getByLabelText('Password'), 'wrong-pass1{Enter}')
    expect(await screen.findByRole('alert')).toHaveTextContent('Incorrect email or password. Please try again.')
    expect(screen.getByLabelText('Password')).toHaveValue('')
  })

  it('signs a tutor in and lands on the teacher area', async () => {
    mockApi({ [SIGNED_IN]: NOT_LOGGED_IN, 'POST /api/auth/login': loginOk })
    renderApp('/login')
    const user = userEvent.setup()
    await user.type(await screen.findByLabelText('Email'), 'sana.rahim@brightminds.test')
    await user.type(screen.getByLabelText('Password'), 'Demo-pass1{Enter}')
    expect(await screen.findByText(/Sana Rahim \(Tutor\)/)).toBeInTheDocument()
  })

  it('sends a user with an unverified email to the OTP page', async () => {
    mockApi({
      [SIGNED_IN]: NOT_LOGGED_IN,
      'POST /api/auth/login': ERR(403, 'email_not_verified', 'Verify your email first.', { email: 'a@b.test' }),
    })
    renderApp('/login')
    const user = userEvent.setup()
    await user.type(await screen.findByLabelText('Email'), 'a@b.test')
    await user.type(screen.getByLabelText('Password'), 'Passw0rd1{Enter}')
    expect(await screen.findByRole('heading', { name: 'Verify your email' })).toBeInTheDocument()
  })

  it('links tutors to the sign-up page instead of saying there is no self sign-up (CR-01)', async () => {
    mockApi({ [SIGNED_IN]: NOT_LOGGED_IN })
    renderApp('/login')
    await screen.findByRole('heading', { name: 'Sign in to continue' })
    expect(screen.queryByText(/No self sign-up/)).toBeNull()
    await userEvent.setup().click(screen.getByRole('link', { name: 'Teacher? Sign up with your academy code' }))
    expect(await screen.findByRole('heading', { name: 'Sign up as a tutor' })).toBeInTheDocument()
  })
})

describe('Session expiry and access denied (screens 07, 08)', () => {
  it('shows the session expired screen when /me says session_expired', async () => {
    mockApi({ [SIGNED_IN]: ERR(401, 'session_expired', 'Your session has expired.') })
    renderApp('/teacher/dashboard')
    expect(await screen.findByRole('heading', { name: 'Your session has expired' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Sign In Again' })).toBeInTheDocument()
  })

  it('does not send a signed-in user to the login page when the server cannot be reached on reload, and recovers on Try again', async () => {
    let up = false
    const route = mockApi({ [SIGNED_IN]: () => (up ? { body: TUTOR } : { status: 503, body: { error: { code: 'down', message: 'Service unavailable.' } } }) })
    renderApp('/teacher/dashboard')
    expect(await screen.findByRole('alert')).toHaveTextContent('Service unavailable.')
    expect(screen.queryByRole('heading', { name: 'Sign in to continue' })).toBeNull()
    up = true
    await userEvent.setup().click(screen.getByRole('button', { name: 'Try again' }))
    expect(await screen.findByText(/Sana Rahim \(Tutor\)/)).toBeInTheDocument()
    expect(route.calls.filter((c) => c.key === SIGNED_IN)).toHaveLength(2)
  })

  it('redirects to screen 07 when a later API call returns session_expired', async () => {
    mockApi({
      [SIGNED_IN]: { body: TUTOR },
      'GET /api/tutor/dashboard': ERR(401, 'session_expired', 'Your session has expired.'),
    })
    renderApp('/teacher/dashboard')
    expect(await screen.findByText(/Sana Rahim \(Tutor\)/)).toBeInTheDocument()
    await act(async () => {
      await api('/tutor/dashboard').catch(() => undefined)
    })
    expect(await screen.findByRole('heading', { name: 'Your session has expired' })).toBeInTheDocument()
  })

  it('returns to the page the user was on after a mid-session 401 and signing in again (Abdul Rehman Javaid finding 2)', async () => {
    const ADMIN = { ...TUTOR, role: 'academy_admin' }
    mockApi({
      [SIGNED_IN]: { body: ADMIN },
      'GET /api/admin/thing': ERR(401, 'session_expired', 'Your session has expired.'),
      // the server would send an admin to the dashboard; the old page must win
      'POST /api/auth/login': { body: { user: ADMIN, redirect_to: '/admin/dashboard' } },
    })
    renderApp('/admin/reports?x=1')
    await screen.findByRole('heading', { name: 'Reports' })
    await act(async () => {
      await api('/admin/thing').catch(() => undefined)
    })
    await screen.findByRole('heading', { name: 'Your session has expired' })
    const user = userEvent.setup()
    await user.type(screen.getByLabelText('Email'), 'sana.rahim@brightminds.test')
    await user.type(screen.getByLabelText('Password'), 'Demo-pass1')
    await user.click(screen.getByRole('button', { name: 'Sign In Again' }))
    expect(await screen.findByRole('heading', { name: 'Reports' })).toBeInTheDocument()
    expect(screen.queryByRole('heading', { name: 'Your session has expired' })).toBeNull()
  })

  it('session_revoked sends the user to /login with an explanation (Abdul Rehman Javaid finding 4)', async () => {
    mockApi({
      [SIGNED_IN]: { body: TUTOR },
      'GET /api/tutor/dashboard': ERR(401, 'session_revoked', 'Session no longer valid.'),
    })
    renderApp('/teacher/dashboard')
    await screen.findByText(/Sana Rahim \(Tutor\)/)
    await act(async () => {
      await api('/tutor/dashboard').catch(() => undefined)
    })
    expect(await screen.findByRole('heading', { name: 'Sign in to continue' })).toBeInTheDocument()
    expect(screen.getByText('Your password was changed. Please sign in again.')).toBeInTheDocument()
  })

  it('session_revoked found on first load shows the same explanation', async () => {
    mockApi({ [SIGNED_IN]: ERR(401, 'session_revoked', 'Session no longer valid.') })
    renderApp('/teacher/dashboard')
    expect(await screen.findByText('Your password was changed. Please sign in again.')).toBeInTheDocument()
  })

  it('a 403 forbidden from the API opens the Access denied screen', async () => {
    mockApi({
      [SIGNED_IN]: { body: TUTOR },
      'GET /api/tutor/sessions/25': ERR(403, 'forbidden', 'You do not have access to this page.'),
    })
    renderApp('/teacher/dashboard')
    await screen.findByText(/Sana Rahim \(Tutor\)/)
    await act(async () => {
      await api('/tutor/sessions/25').catch(() => undefined)
    })
    expect(await screen.findByRole('heading', { name: 'Access denied' })).toBeInTheDocument()
  })

  it('skipForbidden: a 403 stays on the page, a 401 still goes to the session handler', async () => {
    mockApi({
      [SIGNED_IN]: { body: TUTOR },
      'GET /api/tutor/sessions/25': ERR(403, 'forbidden', 'You do not have access to this page.'),
      'GET /api/tutor/sessions/26': ERR(401, 'session_expired', 'Session expired.'),
    })
    renderApp('/teacher/dashboard')
    await screen.findByText(/Sana Rahim \(Tutor\)/)
    await act(async () => {
      await api('/tutor/sessions/25', { skipForbidden: true }).catch(() => undefined)
    })
    expect(screen.queryByRole('heading', { name: 'Access denied' })).not.toBeInTheDocument()
    await act(async () => {
      await api('/tutor/sessions/26', { skipForbidden: true }).catch(() => undefined)
    })
    expect(await screen.findByRole('heading', { name: /session/i })).toBeInTheDocument()
  })

  it('a student cannot open the teacher area (role guard)', async () => {
    mockApi({ [SIGNED_IN]: { body: { ...TUTOR, role: 'student' } } })
    renderApp('/teacher/dashboard')
    expect(await screen.findByRole('heading', { name: 'Access denied' })).toBeInTheDocument()
  })
})

describe('Accept invitation (screens 05, 06)', () => {
  const invite = {
    body: { full_name: 'Day Four', email: 'd@b.test', role: 'tutor', academy_name: 'Bright Minds Academy', invited_by_name: 'Nadia Farooq' },
  }

  it('greets the invitee, validates the passwords and moves on to the OTP step', async () => {
    const { calls } = mockApi({
      [SIGNED_IN]: NOT_LOGGED_IN,
      'GET /api/invitations/tok123': invite,
      'POST /api/invitations/tok123/accept': { status: 201, body: { email: 'd@b.test', otp_required: true } },
    })
    renderApp('/invite/accept?token=tok123')
    expect(await screen.findByText(/Nadia Farooq has/)).toBeInTheDocument()
    const user = userEvent.setup()
    await user.type(screen.getByLabelText('Create Password'), 'short')
    await user.type(screen.getByLabelText('Confirm Password'), 'different1')
    await user.click(screen.getByRole('button', { name: 'Activate Account' }))
    expect(screen.getByText('Must be at least 8 characters.')).toBeInTheDocument()
    expect(screen.getByText('Passwords do not match.')).toBeInTheDocument()
    expect(screen.getByLabelText('Create Password')).toHaveFocus()
    expect(calls.some((c) => c.key.startsWith('POST'))).toBe(false)
    await user.clear(screen.getByLabelText('Create Password'))
    await user.clear(screen.getByLabelText('Confirm Password'))
    await user.type(screen.getByLabelText('Create Password'), 'Passw0rd!x1')
    await user.type(screen.getByLabelText('Confirm Password'), 'Passw0rd!x1')
    await user.type(screen.getByLabelText('LinkedIn profile'), 'linkedin.com/in/example-day-four')
    await user.click(screen.getByRole('button', { name: 'Activate Account' }))
    expect(await screen.findByRole('heading', { name: 'Verify your email' })).toBeInTheDocument()
    expect(screen.getByText('Account activated. We emailed you a 6-digit code.')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Resend code in 60s' })).toBeDisabled()
  })

  it('email_sent false: the code page says the code was not sent and offers Resend at once (S2-20)', async () => {
    const { calls } = mockApi({
      [SIGNED_IN]: NOT_LOGGED_IN,
      'GET /api/invitations/tok123': { body: { ...invite.body, role: 'student' } },
      'POST /api/invitations/tok123/accept': { status: 201, body: { email: 'd@b.test', otp_required: true, email_sent: false } },
      'POST /api/otp/resend': { status: 202, body: { resend_available_in_seconds: 60 } },
    })
    renderApp('/invite/accept?token=tok123')
    const user = userEvent.setup()
    await user.type(await screen.findByLabelText('Create Password'), 'Passw0rd!x1')
    await user.type(screen.getByLabelText('Confirm Password'), 'Passw0rd!x1')
    await user.click(screen.getByRole('button', { name: 'Activate Account' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Account activated, but we could not email your 6-digit code.')
    expect(screen.queryByText(/We emailed you|code we sent/)).toBeNull()
    const resend = screen.getByRole('button', { name: 'Resend code' })
    expect(resend).toBeEnabled()
    await user.click(resend)
    expect(await screen.findByText(/a new code is on its way/)).toBeInTheDocument()
    expect(screen.queryByRole('alert')).toBeNull()
    expect(calls.at(-1)).toEqual({ key: 'POST /api/otp/resend', body: { email: 'd@b.test' } })
  })

  it('shows screen 06 for an expired or used link and moves focus to it', async () => {
    mockApi({ [SIGNED_IN]: NOT_LOGGED_IN, 'GET /api/invitations/old': ERR(410, 'invalid_link', 'x') })
    renderApp('/invite/accept?token=old')
    const h = await screen.findByRole('heading', { name: "This invitation isn't valid" })
    expect(screen.getByRole('alert')).toHaveTextContent('This link has expired or was already used.')
    await waitFor(() => expect(h.parentElement).toHaveFocus())
  })

  it('a suspended academy: shows the message with Try again and a way back to sign in', async () => {
    mockApi({
      [SIGNED_IN]: NOT_LOGGED_IN,
      'GET /api/invitations/sus': ERR(403, 'academy_suspended', 'This academy is suspended.'),
    })
    renderApp('/invite/accept?token=sus')
    expect(await screen.findByRole('alert')).toHaveTextContent('This academy is suspended.')
    expect(screen.getByRole('button', { name: 'Try again' })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Back to Login' })).toHaveAttribute('href', '/login')
  })

  it('treats a missing token as invalid', async () => {
    mockApi({ [SIGNED_IN]: NOT_LOGGED_IN })
    renderApp('/invite/accept')
    expect(await screen.findByRole('heading', { name: "This invitation isn't valid" })).toBeInTheDocument()
  })
})

describe('OTP (screen 05, step 2)', () => {
  const state = { email: 'd@b.test', fromInvite: true }

  it('shows attempts left on a wrong code and says it may also have expired (S1-16 contract)', async () => {
    mockApi({
      [SIGNED_IN]: NOT_LOGGED_IN,
      'POST /api/otp/verify': ERR(422, 'otp_invalid', 'That code is not correct.', { attempts_left: 4 }),
    })
    renderApp('/verify-otp', state)
    const user = userEvent.setup()
    await user.type(await screen.findByLabelText('Verification code'), '000000{Enter}')
    expect(await screen.findByRole('alert')).toHaveTextContent('not correct or has expired. 4 attempts left')
    expect(screen.getByLabelText('Verification code')).toHaveValue('')
  })

  it('only accepts digits and refuses a short code before calling the API', async () => {
    const { calls } = mockApi({ [SIGNED_IN]: NOT_LOGGED_IN })
    renderApp('/verify-otp', state)
    const user = userEvent.setup()
    await user.type(await screen.findByLabelText('Verification code'), '12ab3{Enter}')
    expect(screen.getByLabelText('Verification code')).toHaveValue('123')
    expect(screen.getByRole('alert')).toHaveTextContent('Enter the 6-digit code from your email.')
    expect(calls.some((c) => c.key.includes('otp'))).toBe(false)
  })

  it('verifies and lands on the role home', async () => {
    mockApi({
      [SIGNED_IN]: NOT_LOGGED_IN,
      'POST /api/otp/verify': { body: { verified: true, user: TUTOR, redirect_to: '/teacher/dashboard' } },
    })
    renderApp('/verify-otp', state)
    const user = userEvent.setup()
    await user.type(await screen.findByLabelText('Verification code'), '123456{Enter}')
    expect(await screen.findByText(/Sana Rahim \(Tutor\)/)).toBeInTheDocument()
  })

  it('locked code: shows the API text and no countdown (waiting does not unlock it)', async () => {
    mockApi({
      [SIGNED_IN]: NOT_LOGGED_IN,
      'POST /api/otp/verify': ERR(429, 'rate_limited', 'Too many wrong attempts. Request a new code.', { retry_after_seconds: 60 }),
    })
    renderApp('/verify-otp', state)
    const user = userEvent.setup()
    await user.type(await screen.findByLabelText('Verification code'), '123456{Enter}')
    const alert = await screen.findByRole('alert')
    expect(alert).toHaveTextContent('Too many wrong attempts. Request a new code.')
    expect(alert).not.toHaveTextContent(/Try again in/)
  })

  it('per-device hourly limit on verify: API text plus the wait in minutes', async () => {
    mockApi({
      [SIGNED_IN]: NOT_LOGGED_IN,
      'POST /api/otp/verify': ERR(429, 'rate_limited', 'Too many requests from this device. Please try again later.', { retry_after_seconds: 3600 }),
    })
    renderApp('/verify-otp', state)
    const user = userEvent.setup()
    await user.type(await screen.findByLabelText('Verification code'), '123456{Enter}')
    const alert = await screen.findByRole('alert')
    expect(alert).toHaveTextContent('Too many requests from this device.')
    expect(alert).toHaveTextContent('Try again in about 60 minutes.')
    expect(alert).not.toHaveTextContent('3600')
  })

  it('forgot password: the hourly limit shows minutes, not 3600 seconds', async () => {
    mockApi({
      [SIGNED_IN]: NOT_LOGGED_IN,
      'POST /api/auth/forgot-password': ERR(429, 'rate_limited', 'Too many requests from this device. Please try again later.', { retry_after_seconds: 3600 }),
    })
    renderApp('/forgot-password')
    const user = userEvent.setup()
    await user.type(await screen.findByLabelText('Account Email'), 'a@b.test{Enter}')
    expect(await screen.findByRole('alert')).toHaveTextContent('Try again in 60 minutes.')
  })

  it('formatWait: seconds below 120, whole minutes above', () => {
    expect(formatWait(1)).toBe('1 second')
    expect(formatWait(42)).toBe('42 seconds')
    expect(formatWait(119)).toBe('119 seconds')
    expect(formatWait(120)).toBe('2 minutes')
    expect(formatWait(121)).toBe('3 minutes')
    expect(formatWait(3600)).toBe('60 minutes')
  })

  it('resend: 60 s countdown, then enabled; the success text never claims a send (the API answers 202 either way)', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true })
    const { calls } = mockApi({
      [SIGNED_IN]: NOT_LOGGED_IN,
      'POST /api/otp/resend': { status: 202, body: { resend_available_in_seconds: 60 } },
    })
    renderApp('/verify-otp', state)
    const user = userEvent.setup({ advanceTimers: vi.advanceTimersByTime })
    expect(await screen.findByRole('button', { name: /Resend code in 60s/ })).toBeDisabled()
    for (let i = 0; i < 60; i++) {
      await act(async () => {
        await vi.advanceTimersByTimeAsync(1000) // the countdown re-arms a 1 s timer after every render
      })
    }
    const ready = screen.getByRole('button', { name: 'Resend code' })
    expect(ready).toBeEnabled()
    await user.click(ready)
    expect(await screen.findByRole('status')).toHaveTextContent('If this email is waiting for verification')
    expect(screen.queryByText('A new code was sent.')).toBeNull()
    expect(screen.getByRole('button', { name: /Resend code in 60s/ })).toBeDisabled()
    expect(calls.filter((c) => c.key === 'POST /api/otp/resend')).toHaveLength(1)
  })

  it('resend against an older backend that still answers 429 shows the wait', async () => {
    mockApi({
      [SIGNED_IN]: NOT_LOGGED_IN,
      'POST /api/otp/resend': ERR(429, 'rate_limited', 'Please wait before requesting another code.', { retry_after_seconds: 30 }),
    })
    renderApp('/verify-otp', { email: 'd@b.test' })
    const user = userEvent.setup()
    await user.click(await screen.findByRole('button', { name: 'Resend code' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Try again in 30 seconds')
    expect(screen.getByRole('button', { name: /Resend code in 30s/ })).toBeDisabled()
  })

  it('a network failure gives a friendly message, not a raw error', async () => {
    mockApi({ [SIGNED_IN]: NOT_LOGGED_IN })
    renderApp('/verify-otp', { email: 'd@b.test' })
    const input = await screen.findByLabelText('Verification code')
    vi.stubGlobal('fetch', vi.fn(async () => { throw new TypeError('Failed to fetch') }))
    const user = userEvent.setup()
    await user.type(input, '123456{Enter}')
    expect(await screen.findByRole('alert')).toHaveTextContent("Can't reach the server")
  })

  it('asks for the email when arriving without one and focuses it', async () => {
    mockApi({ [SIGNED_IN]: NOT_LOGGED_IN })
    renderApp('/verify-otp')
    expect(await screen.findByLabelText('Email')).toHaveFocus()
  })
})

describe('Forgot and reset password (screens 03, 04)', () => {
  it('validates the email, then always shows "Reset link emailed"', async () => {
    mockApi({
      [SIGNED_IN]: NOT_LOGGED_IN,
      'POST /api/auth/forgot-password': { status: 202, body: { message: 'Reset link emailed' } },
    })
    renderApp('/forgot-password')
    const user = userEvent.setup()
    await user.type(await screen.findByLabelText('Account Email'), 'nope')
    await user.click(screen.getByRole('button', { name: 'Send Reset Link' }))
    expect(screen.getByText('Enter a valid email address.')).toBeInTheDocument()
    expect(screen.getByLabelText('Account Email')).toHaveFocus()
    await user.clear(screen.getByLabelText('Account Email'))
    await user.type(screen.getByLabelText('Account Email'), 'ghost@nowhere.test{Enter}')
    expect(await screen.findByText(/Reset link emailed/)).toBeInTheDocument()
    await waitFor(() => expect(screen.getByRole('status').parentElement).toHaveFocus())
  })

  it('reset: a weak password is refused client side, a valid one shows Password updated', async () => {
    mockApi({
      [SIGNED_IN]: NOT_LOGGED_IN,
      'GET /api/auth/reset-password/rt1': { body: { valid: true } },
      'POST /api/auth/reset-password': { body: { message: 'Password updated' } },
    })
    renderApp('/reset-password?token=rt1')
    const user = userEvent.setup()
    await user.type(await screen.findByLabelText('New Password'), 'short1')
    await user.type(screen.getByLabelText('Confirm New Password'), 'short1')
    await user.click(screen.getByRole('button', { name: 'Update Password' }))
    expect(screen.getByText('Must be at least 8 characters.')).toBeInTheDocument()
    await user.clear(screen.getByLabelText('New Password'))
    await user.clear(screen.getByLabelText('Confirm New Password'))
    await user.type(screen.getByLabelText('New Password'), 'Newpass12')
    await user.type(screen.getByLabelText('Confirm New Password'), 'Newpass12')
    await user.click(screen.getByRole('button', { name: 'Update Password' }))
    expect(await screen.findByText(/Password updated/)).toBeInTheDocument()
  })

  it('reset: a used link shows the invalid state with a way to request a new one', async () => {
    mockApi({ [SIGNED_IN]: NOT_LOGGED_IN, 'GET /api/auth/reset-password/used': ERR(410, 'invalid_link', 'x') })
    renderApp('/reset-password?token=used')
    expect(await screen.findByRole('heading', { name: "This reset link isn't valid" })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Request a new link' })).toBeInTheDocument()
  })
})

describe('Accessibility', () => {
  const inviteBody = { body: { full_name: 'A B', email: 'a@b.test', role: 'tutor', academy_name: 'X', invited_by_name: 'Y' } }
  const pages: [string, string, Record<string, any>, unknown?][] = [
    ['login', '/login', { [SIGNED_IN]: NOT_LOGGED_IN }],
    ['session expired', '/session-expired', { [SIGNED_IN]: NOT_LOGGED_IN }],
    ['forgot', '/forgot-password', { [SIGNED_IN]: NOT_LOGGED_IN }],
    ['otp', '/verify-otp', { [SIGNED_IN]: NOT_LOGGED_IN }, { email: 'd@b.test', fromInvite: true }],
    ['otp without email', '/verify-otp', { [SIGNED_IN]: NOT_LOGGED_IN }],
    ['reset', '/reset-password?token=t', { [SIGNED_IN]: NOT_LOGGED_IN, 'GET /api/auth/reset-password/t': { body: { valid: true } } }],
    ['reset invalid', '/reset-password', { [SIGNED_IN]: NOT_LOGGED_IN }],
    ['invite', '/invite/accept?token=t', { [SIGNED_IN]: NOT_LOGGED_IN, 'GET /api/invitations/t': inviteBody }],
    ['invite invalid', '/invite/accept', { [SIGNED_IN]: NOT_LOGGED_IN }],
    ['access denied', '/403', { [SIGNED_IN]: { body: TUTOR } }],
  ]
  it.each(pages)('%s page has no axe violations', async (_n, path, routes, state) => {
    mockApi(routes)
    renderApp(path, state)
    await waitFor(() => expect(screen.queryByText(/Loading|Opening|Checking/)).toBeNull())
    expect(await a11yViolations()).toEqual([])
  })

  it('field error is linked to its input and the page stays axe-clean', async () => {
    mockApi({ [SIGNED_IN]: NOT_LOGGED_IN })
    renderApp('/login')
    const user = userEvent.setup()
    await user.click(await screen.findByRole('button', { name: 'Sign In' }))
    expect(screen.getByLabelText('Email')).toBeInvalid()
    expect(await a11yViolations()).toEqual([])
  })

  it('the login form is reachable by keyboard in a sensible order', async () => {
    mockApi({ [SIGNED_IN]: NOT_LOGGED_IN })
    renderApp('/login')
    const user = userEvent.setup()
    await screen.findByRole('heading', { name: 'Sign in to continue' })
    expect(screen.getByLabelText('Email')).toHaveFocus()
    await user.tab()
    expect(screen.getByLabelText('Password')).toHaveFocus()
    await user.tab()
    expect(screen.getByRole('button', { name: 'Sign In' })).toHaveFocus()
    await user.tab()
    expect(screen.getByRole('link', { name: 'Forgot password?' })).toHaveFocus()
  })

  it('sets a page title per screen', async () => {
    mockApi({ [SIGNED_IN]: NOT_LOGGED_IN })
    renderApp('/forgot-password')
    await screen.findByRole('heading', { name: 'Reset your password' })
    expect(document.title).toBe('Reset your password | Tutomax')
  })
})

describe('Role landing pages (parent: child selector, S2-17)', () => {
  const cases: [string, string, string, string][] = [
    // academy_admin has its own portal since S2-10: see src/admin/admin.test.tsx
    ['parent','/home', 'Hi, Sana', 'Alerts'],
    // student has its own dashboard since S2-11: see src/student/student-home.test.tsx
    // platform_admin has its own portal since S2-04: see src/platform/platform.test.tsx
  ]
  it.each(cases)('%s lands on %s with the shell, a menu and a logout', async (role, path, heading, menuItem) => {
    const { calls } = mockApi({
      [SIGNED_IN]: { body: { ...TUTOR, role } },
      'GET /api/parent/children': { body: { children: [] } },
      'POST /api/auth/logout': { status: 204 },
    })
    renderApp(path)
    expect(await screen.findByRole('heading', { name: heading })).toBeInTheDocument()
    expect(await screen.findByText('No child is linked to your account yet. Ask your academy.')).toBeInTheDocument()
    expect(screen.getByText(menuItem)).toBeInTheDocument()
    expect(screen.queryByText("We can't find that page.")).not.toBeInTheDocument()
    expect(await a11yViolations()).toEqual([])
    const user = userEvent.setup()
    await user.click(screen.getByRole('button', { name: 'Sign out' }))
    expect(screen.getByRole('dialog', { name: 'Log out of Tutomax?' })).toBeInTheDocument() // screen 64
    await user.click(screen.getByRole('button', { name: 'Log Out' }))
    await waitFor(() => expect(calls.some((c) => c.key === 'POST /api/auth/logout')).toBe(true))
  })

  it('a failed logout keeps the user signed in and says so (Abdul Rehman Javaid finding 3)', async () => {
    mockApi({
      [SIGNED_IN]: { body: { ...TUTOR, role: 'academy_admin' } },
      'POST /api/auth/logout': ERR(500, 'server_error', 'Something went wrong'),
    })
    renderApp('/admin/dashboard')
    const user = userEvent.setup()
    await user.click(await screen.findByRole('button', { name: 'Sign out' }))
    await user.click(screen.getByRole('button', { name: 'Log Out' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Could not sign out. Check your connection and try again.')
    expect(screen.getByRole('button', { name: 'Sign out' })).toBeEnabled()
    expect(screen.getByText("Sana Rahim (Academy Admin)", { exact: false })).toBeInTheDocument()
  })

  it('Cancel (and Escape) on the logout confirmation keeps the user signed in and sends nothing', async () => {
    const { calls } = mockApi({ [SIGNED_IN]: { body: { ...TUTOR, role: 'academy_admin' } }, 'POST /api/auth/logout': { status: 204 } })
    renderApp('/admin/dashboard')
    const user = userEvent.setup()
    await user.click(await screen.findByRole('button', { name: 'Sign out' }))
    expect(screen.getByRole('button', { name: 'Cancel' })).toHaveFocus()
    await user.click(screen.getByRole('button', { name: 'Cancel' }))
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Sign out' })).toHaveFocus()
    await user.click(screen.getByRole('button', { name: 'Sign out' }))
    await user.keyboard('{Escape}')
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
    expect(calls.some((c) => c.key === 'POST /api/auth/logout')).toBe(false)
  })

  it('logout answering 401 (session already over) still signs the user out', async () => {
    mockApi({
      [SIGNED_IN]: { body: { ...TUTOR, role: 'academy_admin' } },
      'POST /api/auth/logout': ERR(401, 'session_expired', 'Your session has expired.'),
    })
    renderApp('/admin/dashboard')
    const user = userEvent.setup()
    await user.click(await screen.findByRole('button', { name: 'Sign out' }))
    await user.click(screen.getByRole('button', { name: 'Log Out' }))
    expect(await screen.findByRole('heading', { name: 'Sign in to continue' })).toBeInTheDocument()
  })

  it('a parent cannot open the admin placeholder, and "/" sends everyone to their own home', async () => {
    mockApi({ [SIGNED_IN]: { body: { ...TUTOR, role: 'parent' } } })
    renderApp('/admin/dashboard')
    expect(await screen.findByRole('heading', { name: 'Access denied' })).toBeInTheDocument()
  })

  it('"/" redirects an admin to /admin/dashboard', async () => {
    mockApi({ [SIGNED_IN]: { body: { ...TUTOR, role: 'academy_admin' } } })
    renderApp('/')
    expect(await screen.findByText('Academy dashboard')).toBeInTheDocument()
  })
})
