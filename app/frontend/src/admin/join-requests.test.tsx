import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import { ERR, TUTOR, a11yViolations, mockApi, renderApp } from '../test/helpers'

const ME = 'GET /api/auth/me'
const LIST = 'GET /api/join-requests'
const CODE = 'GET /api/join-requests/code'
const REGEN = 'POST /api/join-requests/code/regenerate'
const ADMIN = { ...TUTOR, id: 1, full_name: 'Nadia Admin', role: 'academy_admin' }
const ALI = {
  id: 21,
  full_name: 'Ali Raza',
  email: 'ali.raza@example.test',
  linkedin_url: 'https://www.linkedin.com/in/example-ali-raza',
  requested_at: '2026-11-26T09:30:00Z',
}
const HINA = { id: 22, full_name: 'Hina Shah', email: 'hina.shah@example.test', linkedin_url: null, requested_at: '2026-11-27T10:00:00Z' }
const code = { body: { join_code: 'K7M2QX9D' } }

/** A list that loses the given ids once they are decided, like the server's. */
function server(extra: Parameters<typeof mockApi>[0] = {}) {
  let waiting = [ALI, HINA]
  const gone = (id: number) => () => {
    waiting = waiting.filter((r) => r.id !== id)
  }
  const api = mockApi({
    [ME]: { body: ADMIN },
    [CODE]: code,
    [LIST]: () => ({ body: { requests: waiting } }),
    'POST /api/join-requests/21/approve': () => {
      gone(21)()
      return { body: { id: 21, status: 'active', email_sent: true } }
    },
    'POST /api/join-requests/22/reject': () => {
      gone(22)()
      return { status: 204 }
    },
    ...extra,
  })
  return { ...api, decideElsewhere: (id: number) => gone(id)() }
}

const open = async () => {
  renderApp('/admin/join-requests')
  // Longer wait: the first render of a run can take more than the default second on a busy laptop.
  await screen.findByRole('listitem', { name: 'Ali Raza' }, { timeout: 4000 })
  await screen.findByTestId('join-code')
  return userEvent.setup()
}
const posts = (calls: { key: string }[]) => calls.filter((c) => c.key.startsWith('POST')).map((c) => c.key)

describe('Join requests (S2-07, screen N4)', () => {
  it('lists the waiting tutors with their profile link, date, and the academy code', async () => {
    server()
    await open()
    expect(screen.getByRole('heading', { name: 'Waiting requests (2)' })).toBeInTheDocument()
    const ali = screen.getByRole('listitem', { name: 'Ali Raza' })
    expect(ali).toHaveTextContent('ali.raza@example.test')
    expect(ali).toHaveTextContent('Requested 26 Nov 2026')
    const link = within(ali).getByRole('link', { name: /example-ali-raza.*opens in a new tab/ })
    expect(link).toHaveAttribute('href', ALI.linkedin_url)
    expect(link).toHaveAttribute('target', '_blank')
    expect(link).toHaveAttribute('rel', 'noopener noreferrer')
    const hina = screen.getByRole('listitem', { name: 'Hina Shah' })
    expect(within(hina).queryByRole('link')).toBeNull()
    expect(hina).toHaveTextContent('No LinkedIn profile address')
    expect(screen.getByTestId('join-code')).toHaveTextContent('K7M2QX9D')
    await waitFor(() => expect(document.title).toBe('Join Requests | Tutomax'))
    expect(await a11yViolations()).toEqual([])
  })

  it('does not turn an address that is not https into a link', async () => {
    server({ [LIST]: { body: { requests: [{ ...ALI, linkedin_url: 'javascript:alert(1)' }] } } })
    await open()
    expect(within(screen.getByRole('listitem', { name: 'Ali Raza' })).queryByRole('link')).toBeNull()
  })

  it('says so when nobody is waiting', async () => {
    mockApi({ [ME]: { body: ADMIN }, [CODE]: code, [LIST]: { body: { requests: [] } } })
    renderApp('/admin/join-requests')
    expect(await screen.findByText('No tutor is waiting for approval.')).toBeInTheDocument()
    expect(await screen.findByTestId('join-code')).toBeInTheDocument()
  })

  it('approves at once, removes the row and moves focus to the result', async () => {
    const { calls } = server()
    const user = await open()
    await user.click(screen.getByRole('button', { name: 'Approve Ali Raza' }))
    const done = await screen.findByText('Ali Raza is approved. We emailed them that they can sign in.')
    expect(done.parentElement).toHaveFocus()
    await waitFor(() => expect(screen.queryByRole('listitem', { name: 'Ali Raza' })).toBeNull())
    expect(screen.getByRole('heading', { name: 'Waiting requests (1)' })).toBeInTheDocument()
    expect(posts(calls)).toEqual(['POST /api/join-requests/21/approve'])
  })

  it('email_sent false: says the tutor is approved but was not emailed', async () => {
    server({ 'POST /api/join-requests/21/approve': { body: { id: 21, status: 'active', email_sent: false } } })
    const user = await open()
    await user.click(screen.getByRole('button', { name: 'Approve Ali Raza' }))
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Ali Raza is approved, but the email could not be sent. Tell them they can sign in now (ali.raza@example.test).',
    )
  })

  it('asks before rejecting; Cancel sends nothing and gives focus back', async () => {
    const { calls } = server()
    const user = await open()
    await user.click(screen.getByRole('button', { name: 'Reject Hina Shah...' }))
    expect(screen.getByRole('heading', { name: 'Reject Hina Shah?' })).toBeInTheDocument()
    expect(await a11yViolations()).toEqual([])
    await user.click(screen.getByRole('button', { name: 'Cancel' }))
    expect(screen.getByRole('button', { name: 'Reject Hina Shah...' })).toHaveFocus()
    expect(posts(calls)).toEqual([])
    await user.click(screen.getByRole('button', { name: 'Reject Hina Shah...' }))
    await user.click(screen.getByRole('button', { name: 'Reject request' }))
    expect(await screen.findByText('The request from Hina Shah is rejected and the account is deleted.')).toBeInTheDocument()
    await waitFor(() => expect(screen.queryByRole('listitem', { name: 'Hina Shah' })).toBeNull())
    expect(posts(calls)).toEqual(['POST /api/join-requests/22/reject'])
  })

  it('a request decided somewhere else (404) is explained and drops out of the list', async () => {
    const api = server({
      'POST /api/join-requests/21/approve': () => {
        api.decideElsewhere(21)
        return ERR(404, 'not_found', 'Join request not found')
      },
    })
    const user = await open()
    await user.click(screen.getByRole('button', { name: 'Approve Ali Raza' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('The request from Ali Raza is no longer waiting.')
    await waitFor(() => expect(screen.queryByRole('listitem', { name: 'Ali Raza' })).toBeNull())
  })

  it('another failure shows the message and keeps the request', async () => {
    server({ 'POST /api/join-requests/21/approve': ERR(500, 'error', 'Something broke.') })
    const user = await open()
    await user.click(screen.getByRole('button', { name: 'Approve Ali Raza' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Something broke.')
    expect(screen.getByRole('button', { name: 'Approve Ali Raza' })).toBeEnabled()
  })

  it('a failed list load offers Try again and still shows the code', async () => {
    let tries = 0
    mockApi({
      [ME]: { body: ADMIN },
      [CODE]: code,
      [LIST]: () => (++tries === 1 ? ERR(500, 'error', 'The list could not be loaded.') : { body: { requests: [ALI] } }),
    })
    renderApp('/admin/join-requests')
    expect(await screen.findByRole('alert')).toHaveTextContent('The list could not be loaded.')
    expect(await screen.findByTestId('join-code')).toHaveTextContent('K7M2QX9D')
    expect(screen.queryByText('No tutor is waiting for approval.')).toBeNull()
    await userEvent.setup().click(screen.getByRole('button', { name: 'Try again' }))
    expect(await screen.findByRole('listitem', { name: 'Ali Raza' })).toBeInTheDocument()
  })

  it('regenerates the code only after the confirmation', async () => {
    const { calls } = server({ [REGEN]: { body: { join_code: 'NEWC2345' } } })
    const user = await open()
    await user.click(screen.getByRole('button', { name: 'Regenerate...' }))
    expect(screen.getByText(/stops working at once/)).toBeInTheDocument()
    expect(await a11yViolations()).toEqual([])
    await user.click(screen.getByRole('button', { name: 'Keep this code' }))
    expect(screen.getByRole('button', { name: 'Regenerate...' })).toHaveFocus()
    expect(posts(calls)).toEqual([])
    await user.click(screen.getByRole('button', { name: 'Regenerate...' }))
    await user.click(screen.getByRole('button', { name: 'Replace code' }))
    expect(await screen.findByText('New code created. The old code no longer works.')).toBeInTheDocument()
    expect(screen.getByTestId('join-code')).toHaveTextContent('NEWC2345')
    expect(screen.getByRole('button', { name: 'Regenerate...' })).toHaveFocus()
    expect(posts(calls)).toEqual([REGEN])
  })

  it('a failed regenerate asks the server which code is valid now', async () => {
    let asked = 0
    server({
      [CODE]: () => ({ body: { join_code: ++asked === 1 ? 'K7M2QX9D' : 'CHANGED9' } }),
      [REGEN]: ERR(500, 'error', 'Something broke.'),
    })
    const user = await open()
    await user.click(screen.getByRole('button', { name: 'Regenerate...' }))
    await user.click(screen.getByRole('button', { name: 'Replace code' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Something broke. Check the code shown here before you share it.')
    await waitFor(() => expect(screen.getByTestId('join-code')).toHaveTextContent('CHANGED9'))
  })

  it('shows no code when it cannot be loaded', async () => {
    server({ [CODE]: ERR(500, 'error', 'The code could not be loaded.') })
    renderApp('/admin/join-requests')
    expect(await screen.findByRole('alert')).toHaveTextContent('The code could not be loaded.')
    expect(screen.queryByTestId('join-code')).toBeNull()
    expect(screen.queryByRole('button', { name: 'Regenerate...' })).toBeNull()
  })
})
