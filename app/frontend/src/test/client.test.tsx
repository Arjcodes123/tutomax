// S2-02: the four parked client.ts findings (Javeria's Sprint 1 Day 6 review) and 403 academy_suspended (contract 9.5).
import { act, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import { ApiError, REQUEST_TIMEOUT_MS, api } from '../api/client'
import { ERR, NOT_LOGGED_IN, TUTOR, a11yViolations, mockApi, renderApp } from './helpers'

const ME = 'GET /api/auth/me'
const DISABLED = 'This account has been deactivated.'
const SUSPENDED = "Your academy's access to Tutomax is suspended. Contact your academy."
const UNAVAILABLE = 'This page or record is not available. Check the address and try again.'
const SLOW = 'The server took too long to answer. Check your connection, then try again.'

/** The ApiError of a call that is expected to fail. */
const failure = (p: Promise<unknown>) =>
  p.then(
    () => {
      throw new Error('the call should have failed')
    },
    (e: unknown) => e as ApiError,
  )

describe('403 account_disabled and academy_suspended', () => {
  it.each([
    ['account_disabled', DISABLED],
    ['academy_suspended', SUSPENDED],
  ])('%s in the middle of a session signs the user out to /login with the message', async (code, message) => {
    mockApi({ [ME]: { body: TUTOR }, 'GET /api/tutor/thing': ERR(403, code, message) })
    renderApp('/teacher/dashboard')
    await screen.findByText(/Sana Rahim \(Tutor\)/)
    await act(async () => {
      await api('/tutor/thing').catch(() => undefined)
    })
    expect(await screen.findByRole('heading', { name: 'Sign in to continue' })).toBeInTheDocument()
    expect(screen.getByRole('alert')).toHaveTextContent(message)
    expect(screen.queryByText(/Sana Rahim \(Tutor\)/)).toBeNull()
    expect(await a11yViolations()).toEqual([])
  })

  it('skipForbidden does not keep a deactivated user on the page', async () => {
    mockApi({ [ME]: { body: TUTOR }, 'GET /api/tutor/sessions/1/attendance': ERR(403, 'account_disabled', DISABLED) })
    renderApp('/teacher/dashboard')
    await screen.findByText(/Sana Rahim \(Tutor\)/)
    await act(async () => {
      await api('/tutor/sessions/1/attendance', { skipForbidden: true }).catch(() => undefined)
    })
    expect(await screen.findByRole('alert')).toHaveTextContent(DISABLED)
    expect(screen.getByRole('heading', { name: 'Sign in to continue' })).toBeInTheDocument()
  })

  it('several refused calls at once end on one login page with one message', async () => {
    mockApi({ [ME]: { body: TUTOR }, 'GET /api/tutor/thing': ERR(403, 'academy_suspended', SUSPENDED) })
    renderApp('/teacher/dashboard')
    await screen.findByText(/Sana Rahim \(Tutor\)/)
    await act(async () => {
      await Promise.allSettled([api('/tutor/thing'), api('/tutor/thing'), api('/tutor/thing')])
    })
    expect(await screen.findByRole('alert')).toHaveTextContent(SUSPENDED)
    expect(screen.getAllByText(SUSPENDED)).toHaveLength(1)
  })

  it.each([
    ['account_disabled', DISABLED],
    ['academy_suspended', SUSPENDED],
  ])('%s found by /me on first load shows the message on the login page', async (code, message) => {
    mockApi({ [ME]: ERR(403, code, message) })
    renderApp('/teacher/dashboard')
    expect(await screen.findByRole('alert')).toHaveTextContent(message)
    expect(screen.getByRole('heading', { name: 'Sign in to continue' })).toBeInTheDocument()
  })

  it('signing in again replaces the message with the answer to that attempt', async () => {
    let allow = false
    mockApi({
      [ME]: ERR(403, 'academy_suspended', SUSPENDED),
      'POST /api/auth/login': () =>
        allow ? { body: { user: TUTOR, redirect_to: '/teacher/dashboard' } } : ERR(403, 'academy_suspended', SUSPENDED),
    })
    renderApp('/login')
    const user = userEvent.setup()
    await screen.findByRole('alert')
    await user.type(screen.getByLabelText('Email'), 'sana.rahim@brightminds.test')
    await user.type(screen.getByLabelText('Password'), 'Demo-pass1{Enter}')
    expect(await screen.findAllByText(SUSPENDED)).toHaveLength(1)
    allow = true // reactivated
    await user.type(screen.getByLabelText('Password'), 'Demo-pass1{Enter}')
    expect(await screen.findByText(/Sana Rahim \(Tutor\)/)).toBeInTheDocument()
    expect(screen.queryByText(SUSPENDED)).toBeNull()
  })
})

describe('422 text', () => {
  it('a request without a body does not talk about highlighted fields', async () => {
    mockApi({ 'GET /api/x/abc': ERR(422, 'validation_error', 'Please check the highlighted fields.', { fields: { id: 'bad' } }) })
    const e = await failure(api('/x/abc'))
    expect(e.message).toBe(UNAVAILABLE)
    expect(e.code).toBe('validation_error')
    expect(e.fields).toEqual({ id: 'bad' })
  })

  it('a form submit keeps the API text and the fields', async () => {
    mockApi({ 'POST /api/x': ERR(422, 'validation_error', 'Please check the highlighted fields.', { fields: { name: 'Required.' } }) })
    const e = await failure(api('/x', { body: {} }))
    expect(e.message).toBe('Please check the highlighted fields.')
    expect(e.fields).toEqual({ name: 'Required.' })
  })

  it('a 422 with its own code keeps its message', async () => {
    mockApi({ 'GET /api/x': ERR(422, 'invalid_date', 'Use a date in this year.') })
    expect((await failure(api('/x'))).message).toBe('Use a date in this year.')
  })

  it('forgot password highlights the email field when the server refuses the address', async () => {
    mockApi({
      [ME]: NOT_LOGGED_IN,
      'POST /api/auth/forgot-password': ERR(422, 'validation_error', 'Please check the highlighted fields.', {
        fields: { email: 'Enter a valid email address, please.' },
      }),
    })
    renderApp('/forgot-password')
    const user = userEvent.setup()
    await user.type(await screen.findByLabelText('Account Email'), 'a@b.test{Enter}')
    expect(await screen.findByText('Enter a valid email address, please.')).toBeInTheDocument()
    expect(screen.getByLabelText('Account Email')).toBeInvalid()
    expect(screen.getByLabelText('Account Email')).toHaveFocus()
    expect(screen.queryByText(/highlighted fields/)).toBeNull()
  })

  it('the code page names the problem, because it highlights no field', async () => {
    mockApi({
      [ME]: NOT_LOGGED_IN,
      'POST /api/otp/verify': ERR(422, 'validation_error', 'Please check the highlighted fields.', {
        fields: { email: 'Enter a valid email address.' },
      }),
    })
    renderApp('/verify-otp', { email: 'd@b.test' })
    await userEvent.setup().type(await screen.findByLabelText('Verification code'), '123456{Enter}')
    expect(await screen.findByRole('alert')).toHaveTextContent('Enter a valid email address.')
  })
})

describe('fetch timeout', () => {
  const abortError = () => new DOMException('Aborted', 'AbortError')
  /** A server that never answers: the promise only settles when the request is aborted, as in a browser. */
  const hung = () =>
    vi.fn(
      (_url: RequestInfo | URL, init?: RequestInit) =>
        new Promise<Response>((_resolve, reject) => init?.signal?.addEventListener('abort', () => reject(abortError()))),
    )

  it('gives up after the limit, not before', async () => {
    vi.useFakeTimers()
    vi.stubGlobal('fetch', hung())
    let result: ApiError | undefined
    void failure(api('/x')).then((e) => (result = e))
    await vi.advanceTimersByTimeAsync(REQUEST_TIMEOUT_MS - 1)
    expect(result).toBeUndefined()
    await vi.advanceTimersByTimeAsync(1)
    expect(result).toMatchObject({ status: 0, code: 'timeout', message: SLOW })
  })

  it('also covers an answer whose body never finishes', async () => {
    vi.useFakeTimers()
    vi.stubGlobal(
      'fetch',
      vi.fn(async (_url: RequestInfo | URL, init?: RequestInit) => ({
        ok: true,
        status: 200,
        headers: new Headers(),
        json: () => new Promise((_resolve, reject) => init?.signal?.addEventListener('abort', () => reject(abortError()))),
      })),
    )
    const p = failure(api('/x'))
    await vi.advanceTimersByTimeAsync(REQUEST_TIMEOUT_MS)
    expect((await p).code).toBe('timeout')
  })

  it('leaves no timer behind after an answer or a network failure', async () => {
    vi.useFakeTimers()
    mockApi({ 'GET /api/x': { body: { ok: true } } })
    await expect(api('/x')).resolves.toEqual({ ok: true })
    expect(vi.getTimerCount()).toBe(0)
    vi.stubGlobal('fetch', vi.fn(async () => Promise.reject(new TypeError('Failed to fetch'))))
    expect((await failure(api('/x'))).code).toBe('network_error')
    expect(vi.getTimerCount()).toBe(0)
  })

  it('a hung sign-in ends with a message and a usable button', async () => {
    mockApi({ [ME]: NOT_LOGGED_IN })
    renderApp('/login')
    await screen.findByRole('heading', { name: 'Sign in to continue' })
    vi.useFakeTimers({ shouldAdvanceTime: true })
    vi.stubGlobal('fetch', hung())
    const user = userEvent.setup({ advanceTimers: vi.advanceTimersByTime })
    await user.type(screen.getByLabelText('Email'), 'a@b.test')
    await user.type(screen.getByLabelText('Password'), 'Passw0rd1{Enter}')
    expect(screen.getByRole('button', { name: 'Please wait...' })).toBeDisabled()
    await act(async () => {
      await vi.advanceTimersByTimeAsync(REQUEST_TIMEOUT_MS)
    })
    expect(await screen.findByRole('alert')).toHaveTextContent(SLOW)
    expect(screen.getByRole('button', { name: 'Sign In' })).toBeEnabled()
  })
})

describe('Retry-After fallback', () => {
  const reply = (status: number, body: string, headers: Record<string, string>) =>
    vi.stubGlobal('fetch', vi.fn(async () => new Response(body, { status, headers })))
  const limited = (extra: object = {}) =>
    JSON.stringify({ error: { code: 'rate_limited', message: 'Too many requests.', ...extra } })

  it('uses the header when the body gives no wait', async () => {
    reply(429, limited(), { 'Retry-After': '90' })
    expect((await failure(api('/x'))).retryAfter).toBe(90)
  })

  it('the body wins over the header', async () => {
    reply(429, limited({ retry_after_seconds: 30 }), { 'Retry-After': '90' })
    expect((await failure(api('/x'))).retryAfter).toBe(30)
  })

  it('a 429 without our JSON is still a rate limit with a readable text', async () => {
    reply(429, '<html>Too Many Requests</html>', { 'Retry-After': '120' })
    expect(await failure(api('/x'))).toMatchObject({
      code: 'rate_limited',
      message: 'Too many requests. Please try again later.',
      retryAfter: 120,
    })
  })

  it('reads the HTTP date form and ignores nonsense', async () => {
    vi.useFakeTimers()
    vi.setSystemTime(new Date('2026-11-27T10:00:00Z'))
    reply(429, '', { 'Retry-After': 'Fri, 27 Nov 2026 10:05:00 GMT' })
    expect((await failure(api('/x'))).retryAfter).toBe(300)
    reply(429, '', { 'Retry-After': 'soon' })
    expect((await failure(api('/x'))).retryAfter).toBeUndefined()
    reply(429, '', {})
    expect((await failure(api('/x'))).retryAfter).toBeUndefined()
  })

  it('the login page shows the wait of a header-only 429', async () => {
    mockApi({ [ME]: NOT_LOGGED_IN })
    renderApp('/login')
    await screen.findByRole('heading', { name: 'Sign in to continue' })
    reply(429, '', { 'Retry-After': '900' })
    const user = userEvent.setup()
    await user.type(screen.getByLabelText('Email'), 'a@b.test')
    await user.type(screen.getByLabelText('Password'), 'Passw0rd1{Enter}')
    expect(await screen.findByRole('alert')).toHaveTextContent('Too many attempts. Try again in 15 minutes.')
  })
})
