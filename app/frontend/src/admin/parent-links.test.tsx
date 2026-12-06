import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import { ERR, TUTOR, a11yViolations, mockApi, renderApp } from '../test/helpers'

const ME = 'GET /api/auth/me'
const PARENTS = 'GET /api/admin/parents'
const STUDENTS = 'GET /api/admin/students'
const LINKS = 'GET /api/admin/parent-links'
const CREATE = 'POST /api/admin/parent-links'
const ADMIN = { ...TUTOR, id: 1, full_name: 'Nadia Admin', role: 'academy_admin' }
const FARAH = { id: 7, full_name: 'Farah Malik', email: 'farah.malik@brightminds.test', children: [] }
const OMAR = { id: 8, full_name: 'Omar Khan', email: 'omar.khan@brightminds.test', children: [] }
const ZAIN = { id: 9, full_name: 'Zain Malik', email: 'zain@brightminds.test' }
const LINK = {
  id: 3,
  parent: { id: 7, full_name: 'Farah Malik', email: 'farah.malik@brightminds.test' },
  child: { id: 9, full_name: 'Zain Malik', email: 'zain@brightminds.test' },
  created_at: '2026-12-01T09:00:00Z',
}

const open = async (extra: Parameters<typeof mockApi>[0] = {}) => {
  const api = mockApi({
    [ME]: { body: ADMIN },
    'GET /api/invitations': { body: { invitations: [] } },
    [PARENTS]: { body: { parents: [FARAH, OMAR] } },
    [STUDENTS]: { body: { students: [ZAIN, { id: 10, full_name: 'Hira Noor', email: 'hira@brightminds.test' }] } },
    [LINKS]: { body: { links: [LINK] } },
    ...extra,
  })
  renderApp('/admin/users')
  await screen.findByRole('heading', { name: 'Link a parent to a child (1 linked)' }, { timeout: 4000 })
  return { ...api, user: userEvent.setup() }
}

describe('Link a parent to a child (contract 20.1)', () => {
  it('lists the links and has no axe violations', async () => {
    await open()
    expect(screen.getByRole('listitem', { name: 'Farah Malik and Zain Malik' })).toHaveTextContent('Farah Malik (parent of) Zain Malik')
    expect(await a11yViolations()).toEqual([])
  })

  it('checks both choices first and sends nothing', async () => {
    const { calls, user } = await open()
    await user.click(screen.getByRole('button', { name: 'Link Parent' }))
    expect(screen.getByText('Choose a parent.')).toBeInTheDocument()
    expect(screen.getByText('Choose a student.')).toBeInTheDocument()
    expect(calls.filter((c) => c.key === CREATE)).toEqual([])
  })

  it('links, says so, clears the choices and reloads the list', async () => {
    let n = 0
    const second = { ...LINK, id: 4, parent: { id: 8, full_name: 'Omar Khan', email: 'omar.khan@brightminds.test' } }
    const { calls, user } = await open({
      [CREATE]: { status: 201, body: second },
      [LINKS]: () => ({ body: { links: ++n === 1 ? [LINK] : [LINK, second] } }),
    })
    await user.selectOptions(screen.getByLabelText('Parent'), '8')
    await user.selectOptions(screen.getByLabelText('Student (the child)'), '9')
    await user.click(screen.getByRole('button', { name: 'Link Parent' }))
    expect(await screen.findByText('Omar Khan is now linked to Zain Malik.')).toBeInTheDocument()
    expect(calls.find((c) => c.key === CREATE)?.body).toEqual({ parent_user_id: 8, child_user_id: 9 })
    expect(await screen.findByRole('listitem', { name: 'Omar Khan and Zain Malik' })).toBeInTheDocument()
    expect(screen.getByLabelText('Parent')).toHaveValue('')
  })

  it('shows the server wording for a link that already exists', async () => {
    const { user } = await open({ [CREATE]: ERR(409, 'already_linked', 'This parent is already linked to this student.') })
    await user.selectOptions(screen.getByLabelText('Parent'), '7')
    await user.selectOptions(screen.getByLabelText('Student (the child)'), '9')
    await user.click(screen.getByRole('button', { name: 'Link Parent' }))
    expect(await screen.findByText('This parent is already linked to this student.')).toBeInTheDocument()
  })

  it('asks before removing, Keep sends nothing, Yes removes and reloads', async () => {
    let gone = false
    const { calls, user } = await open({
      'DELETE /api/admin/parent-links/3': () => {
        gone = true
        return { status: 204 }
      },
      [LINKS]: () => ({ body: { links: gone ? [] : [LINK] } }),
    })
    const row = screen.getByRole('listitem', { name: 'Farah Malik and Zain Malik' })
    await user.click(within(row).getByRole('button', { name: /^Remove link/ }))
    expect(within(row).getByText(/Farah Malik will stop seeing Zain Malik/)).toBeInTheDocument()
    await user.click(within(row).getByRole('button', { name: 'Keep' }))
    expect(calls.filter((c) => c.key.startsWith('DELETE'))).toEqual([])
    await user.click(within(row).getByRole('button', { name: /^Remove link/ }))
    await user.click(within(row).getByRole('button', { name: /^Confirm remove/ }))
    expect(await screen.findByText('Farah Malik is no longer linked to Zain Malik.')).toBeInTheDocument()
    await waitFor(() => expect(screen.getByText('No parent is linked to a student yet.')).toBeInTheDocument())
  })

  it('says so when no parent has an account, and a failed load has Try again', async () => {
    mockApi({
      [ME]: { body: ADMIN },
      'GET /api/invitations': { body: { invitations: [] } },
      [PARENTS]: { body: { parents: [] } },
      [STUDENTS]: { body: { students: [] } },
      [LINKS]: { body: { links: [] } },
    })
    renderApp('/admin/users')
    expect(await screen.findByText(/No parent has an account yet/, {}, { timeout: 4000 })).toBeInTheDocument()
  })

  it('a failed load shows the message', async () => {
    mockApi({
      [ME]: { body: ADMIN },
      'GET /api/invitations': { body: { invitations: [] } },
      [PARENTS]: ERR(500, 'server_error', 'The server had a problem.'),
      [STUDENTS]: { body: { students: [] } },
      [LINKS]: { body: { links: [] } },
    })
    renderApp('/admin/users')
    expect(await screen.findByText('The server had a problem.', {}, { timeout: 4000 })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Try again' })).toBeInTheDocument()
  })
})
