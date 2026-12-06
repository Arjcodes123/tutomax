import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import { ERR, TUTOR, a11yViolations, mockApi as baseMockApi, renderApp } from '../test/helpers'

// The page also holds the parent link block (parent-links.test.tsx); here its three lists are empty.
const mockApi = (routes: Parameters<typeof baseMockApi>[0]) =>
  baseMockApi({
    'GET /api/admin/parents': { body: { parents: [] } },
    'GET /api/admin/students': { body: { students: [] } },
    'GET /api/admin/parent-links': { body: { links: [] } },
    ...routes,
  })

const ME = 'GET /api/auth/me'
const LIST = 'GET /api/invitations'
const CREATE = 'POST /api/invitations'
const ADMIN = { ...TUTOR, id: 1, full_name: 'Nadia Admin', role: 'academy_admin' }
const ZAIN = {
  id: 31,
  email: 'zain.parent@example.test',
  full_name: 'Zain Parent',
  role: 'parent',
  created_at: '2026-11-28T09:00:00Z',
  expires_at: '2026-12-05T09:00:00Z',
  state: 'open',
}
const OLD = { ...ZAIN, id: 32, full_name: 'Old Invite', email: 'old@example.test', role: 'student', expires_at: '2026-11-20T09:00:00Z', state: 'expired' }
const sent = (over = {}) => ({
  status: 201,
  body: { id: 40, email: 'new@example.test', role: 'tutor', expires_at: '2026-12-09T09:00:00Z', email_sent: true, ...over },
})

const open = async (extra: Parameters<typeof mockApi>[0] = {}) => {
  const api = mockApi({ [ME]: { body: ADMIN }, [LIST]: { body: { invitations: [ZAIN, OLD] } }, ...extra })
  renderApp('/admin/users')
  // Longer wait: the first render of a run can take more than the default second on a busy laptop.
  await screen.findByRole('listitem', { name: 'Zain Parent' }, { timeout: 4000 })
  return { ...api, user: userEvent.setup() }
}

describe('Users and Invitations (S2-08)', () => {
  it('lists open and expired invitations with the state in words, and has no axe violations', async () => {
    await open()
    expect(screen.getByRole('heading', { name: 'Waiting for an answer (2)' })).toBeInTheDocument()
    expect(screen.getByRole('listitem', { name: 'Zain Parent' })).toHaveTextContent('Valid until 5 Dec 2026')
    expect(screen.getByRole('listitem', { name: 'Zain Parent' })).toHaveTextContent('(Parent)')
    expect(screen.getByRole('listitem', { name: 'Old Invite' })).toHaveTextContent('Expired on 20 Nov 2026')
    await waitFor(() => expect(document.title).toBe('Users & Invitations | Tutomax'))
    expect(await a11yViolations()).toEqual([])
  })

  it('says so when nobody is waiting', async () => {
    mockApi({ [ME]: { body: ADMIN }, [LIST]: { body: { invitations: [] } } })
    renderApp('/admin/users')
    expect(await screen.findByText(/No invitation is waiting/)).toBeInTheDocument()
  })

  it('checks the form first: both errors, focus on the first, nothing sent', async () => {
    const { calls, user } = await open()
    await user.click(screen.getByRole('button', { name: 'Send Invitation' }))
    expect(screen.getByText('Enter the name.')).toBeInTheDocument()
    expect(screen.getByText('Enter the email address.')).toBeInTheDocument()
    expect(screen.getByLabelText('Full Name')).toHaveFocus()
    await user.type(screen.getByLabelText('Full Name'), 'New Tutor')
    await user.type(screen.getByLabelText('Email'), 'not-an-address')
    await user.click(screen.getByRole('button', { name: 'Send Invitation' }))
    expect(screen.getByText('Enter a valid email address.')).toBeInTheDocument()
    expect(calls.filter((c) => c.key === CREATE)).toEqual([])
  })

  it('sends the invitation with the chosen role, says it was sent, clears the form and reloads the list', async () => {
    let n = 0
    const added = { ...ZAIN, id: 40, full_name: 'New Tutor', email: 'new@example.test', role: 'tutor' }
    const { calls, user } = await open({
      [CREATE]: sent(),
      [LIST]: () => ({ body: { invitations: ++n === 1 ? [ZAIN, OLD] : [ZAIN, OLD, added] } }),
    })
    await user.type(screen.getByLabelText('Full Name'), '  New Tutor ')
    await user.type(screen.getByLabelText('Email'), 'new@example.test')
    await user.selectOptions(screen.getByLabelText('Role'), 'tutor')
    await user.click(screen.getByRole('button', { name: 'Send Invitation' }))
    const note = await screen.findByText('Invitation sent to New Tutor (new@example.test). The link works for 7 days.')
    expect(note.parentElement).toHaveFocus()
    expect(calls.find((c) => c.key === CREATE)?.body).toEqual({ email: 'new@example.test', full_name: 'New Tutor', role: 'tutor' })
    expect(screen.getByLabelText('Full Name')).toHaveValue('')
    expect(await screen.findByRole('listitem', { name: 'New Tutor' })).toBeInTheDocument()
  })

  it('email_sent false: says the invitation exists but no email went out, and points to Resend', async () => {
    const { user } = await open({ [CREATE]: sent({ email_sent: false }) })
    await user.type(screen.getByLabelText('Full Name'), 'New Tutor')
    await user.type(screen.getByLabelText('Email'), 'new@example.test')
    await user.click(screen.getByRole('button', { name: 'Send Invitation' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('was created, but the email could not be sent')
    expect(screen.queryByText(/Invitation sent to/)).toBeNull()
  })

  it('shows a taken address as the server words it and keeps what was typed', async () => {
    const { user } = await open({
      [CREATE]: ERR(409, 'email_exists', 'This email cannot be invited. Check the address or contact support.'),
    })
    await user.type(screen.getByLabelText('Full Name'), 'Taken Person')
    await user.type(screen.getByLabelText('Email'), 'taken@example.test')
    await user.click(screen.getByRole('button', { name: 'Send Invitation' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('This email cannot be invited. Check the address or contact support.')
    expect(screen.getByLabelText('Full Name')).toHaveValue('Taken Person')
  })

  it('Resend tells the truth about the email and reloads; a 404 is explained', async () => {
    const { calls, user } = await open({
      'POST /api/invitations/31/resend': sent({ email: ZAIN.email, role: 'parent', email_sent: false }),
      'POST /api/invitations/32/resend': ERR(404, 'not_found', 'Not found.'),
    })
    await user.click(screen.getByRole('button', { name: 'Resend to Zain Parent' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('The invitation for Zain Parent was created, but the email could not be sent.')
    await user.click(await screen.findByRole('button', { name: 'Resend to Old Invite' }))
    await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent('The invitation for Old Invite is no longer open.'))
    expect(calls.filter((c) => c.key === LIST).length).toBe(3)
  })

  it('a failed list load shows the message and Try again', async () => {
    let n = 0
    mockApi({
      [ME]: { body: ADMIN },
      [LIST]: () => (++n === 1 ? ERR(500, 'error', 'The list could not be loaded.') : { body: { invitations: [ZAIN] } }),
    })
    renderApp('/admin/users')
    expect(await screen.findByRole('alert')).toHaveTextContent('The list could not be loaded.')
    await userEvent.setup().click(screen.getByRole('button', { name: 'Try again' }))
    expect(await screen.findByRole('listitem', { name: 'Zain Parent' })).toBeInTheDocument()
  })

  describe('student class link (contract 12.2)', () => {
    const CLASSES = 'GET /api/admin/classes'
    const cls = (id: number, name: string, over = {}) => ({
      id, name, subject: 'Maths', code: `C-${id}`, room: null, start_date: '2026-11-02', end_date: '2027-02-28', is_active: true,
      tutor: { id: 2, full_name: 'Sana Rahim' }, schedule: [], enrolled_count: 0, ...over,
    })
    const ALL = { classes: [cls(7, 'Math 101'), cls(8, 'Old Class', { is_active: false }), cls(9, 'Ended Class', { end_date: '2026-11-30' })] }

    it('offers only active classes that have not ended, and only for a student; other roles never fetch classes', async () => {
      const { calls, user } = await open({ [CLASSES]: { body: ALL } })
      expect(screen.queryByLabelText('Add to a class (optional)')).not.toBeInTheDocument()
      expect(calls.some((c) => c.key === CLASSES)).toBe(false)
      await user.selectOptions(screen.getByLabelText('Role'), 'student')
      const select = await screen.findByLabelText('Add to a class (optional)')
      expect([...(select as HTMLSelectElement).options].map((o) => o.text)).toEqual(['No class yet', 'Math 101 (C-7)'])
      await user.selectOptions(screen.getByLabelText('Role'), 'parent')
      expect(screen.queryByLabelText('Add to a class (optional)')).not.toBeInTheDocument()
    })

    it('sends class_id, says the student joins on acceptance, and sends none when "No class yet"', async () => {
      const { calls, user } = await open({ [CLASSES]: { body: ALL }, [CREATE]: sent({ role: 'student' }) })
      await user.type(screen.getByLabelText('Full Name'), 'Sara Student')
      await user.type(screen.getByLabelText('Email'), 'sara@example.test')
      await user.selectOptions(screen.getByLabelText('Role'), 'student')
      await user.selectOptions(await screen.findByLabelText('Add to a class (optional)'), 'Math 101 (C-7)')
      await user.click(screen.getByRole('button', { name: 'Send Invitation' }))
      expect(await screen.findByText(/Sara Student joins Math 101 when the invitation is accepted\./)).toBeInTheDocument()
      expect(calls.filter((c) => c.key === CREATE)[0].body).toEqual({ email: 'sara@example.test', full_name: 'Sara Student', role: 'student', class_id: 7 })
      await user.type(screen.getByLabelText('Full Name'), 'Sam Student')
      await user.type(screen.getByLabelText('Email'), 'sam@example.test')
      await user.click(screen.getByRole('button', { name: 'Send Invitation' }))
      await waitFor(() => expect(calls.filter((c) => c.key === CREATE).length).toBe(2))
      expect(calls.filter((c) => c.key === CREATE)[1].body).toEqual({ email: 'sam@example.test', full_name: 'Sam Student', role: 'student' })
    })

    it('shows the server refusal for the class under the field, and a 409 as the page message', async () => {
      let n = 0
      const { user } = await open({
        [CLASSES]: { body: ALL },
        [CREATE]: () => (++n === 1 ? ERR(422, 'validation_error', 'Please check the highlighted fields.', { fields: { class_id: 'Math 101 ended on 2026-11-30.' } }) : ERR(409, 'class_inactive', 'This class is deactivated. Choose an active class.')),
      })
      await user.type(screen.getByLabelText('Full Name'), 'Sara Student')
      await user.type(screen.getByLabelText('Email'), 'sara@example.test')
      await user.selectOptions(screen.getByLabelText('Role'), 'student')
      await user.selectOptions(await screen.findByLabelText('Add to a class (optional)'), 'Math 101 (C-7)')
      await user.click(screen.getByRole('button', { name: 'Send Invitation' }))
      expect(await screen.findByText('Math 101 ended on 2026-11-30.')).toBeInTheDocument()
      await user.click(screen.getByRole('button', { name: 'Send Invitation' }))
      expect(await screen.findByText('This class is deactivated. Choose an active class.')).toBeInTheDocument()
    })

    it('after "This class is deactivated" the list is fetched again and no longer offers that class (F4)', async () => {
      let loads = 0
      const { user } = await open({
        [CLASSES]: () => ({ body: { classes: ++loads === 1 ? [cls(7, 'Math 101'), cls(10, 'Chem 2')] : [cls(7, 'Math 101', { is_active: false }), cls(10, 'Chem 2')] } }),
        [CREATE]: ERR(409, 'class_inactive', 'This class is deactivated. Choose an active class.'),
      })
      await user.type(screen.getByLabelText('Full Name'), 'Sara Student')
      await user.type(screen.getByLabelText('Email'), 'sara@example.test')
      await user.selectOptions(screen.getByLabelText('Role'), 'student')
      await user.selectOptions(await screen.findByLabelText('Add to a class (optional)'), 'Math 101 (C-7)')
      await user.click(screen.getByRole('button', { name: 'Send Invitation' }))
      expect(await screen.findByText('This class is deactivated. Choose an active class.')).toBeInTheDocument()
      const select = screen.getByLabelText('Add to a class (optional)') as HTMLSelectElement
      await waitFor(() => expect([...select.options].map((o) => o.text)).toEqual(['No class yet', 'Chem 2 (C-10)']))
      expect(select.value).toBe('')
      expect(screen.getByLabelText('Full Name')).toHaveValue('Sara Student')
    })

    it('a failed class load does not block inviting; the list shows the class a row will join; Resend keeps the wording', async () => {
      const withClass = { ...ZAIN, id: 33, full_name: 'Sara Student', role: 'student', class_id: 7, class_name: 'Math 101' }
      const { user } = await open({
        [CLASSES]: ERR(500, 'error', 'Broken'),
        [LIST]: { body: { invitations: [ZAIN, withClass] } },
        'POST /api/invitations/33/resend': sent({ role: 'student' }),
      })
      await user.selectOptions(screen.getByLabelText('Role'), 'student')
      expect(await screen.findByText(/The classes could not be loaded/)).toBeInTheDocument()
      expect(screen.getByRole('listitem', { name: 'Sara Student' })).toHaveTextContent('Will join Math 101 when the invitation is accepted.')
      expect(screen.getByRole('listitem', { name: 'Zain Parent' })).not.toHaveTextContent('Will join')
      await user.click(screen.getByRole('button', { name: 'Resend to Sara Student' }))
      expect(await screen.findByText(/Sara Student joins Math 101 when the invitation is accepted\./)).toBeInTheDocument()
    })
  })
})
