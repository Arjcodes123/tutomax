import { fireEvent, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import { ERR, TUTOR, a11yViolations, mockApi, renderApp } from '../test/helpers'
import type { AdminClass } from './classesApi'

const ME = 'GET /api/auth/me'
const LIST = 'GET /api/admin/classes'
const ONE = 'GET /api/admin/classes/4'
const TUTORS = 'GET /api/admin/tutors'
const ADMIN = { ...TUTOR, id: 1, full_name: 'Nadia Admin', role: 'academy_admin' }

const MATH: AdminClass = {
  id: 4,
  name: 'Math 101',
  subject: 'Mathematics',
  code: 'MATH-101',
  room: 'Room 2',
  start_date: '2026-09-01',
  end_date: '2027-03-26',
  is_active: true,
  tutor: { id: 2, full_name: 'Sana Rahim' },
  schedule: [{ weekday: 0, start: '16:00', end: '17:00' }],
  enrolled_count: 5,
}
const OLD: AdminClass = { ...MATH, id: 9, name: 'Chem 2', code: 'CHEM-2', room: null, is_active: false, schedule: [] }
const SANA = { id: 2, full_name: 'Sana Rahim', email: 's@x.test', subjects: ['Mathematics', 'Physics'], linkedin_url: null }
const tutors = { body: { tutors: [SANA] } }

async function fill(user: ReturnType<typeof userEvent.setup>) {
  await user.type(await screen.findByLabelText('Class Name'), 'Physics 201')
  await user.type(screen.getByLabelText('Subject'), 'Physics')
  await user.type(screen.getByLabelText('Class Code'), 'PHY-201')
  fireEvent.change(screen.getByLabelText('Start Date'), { target: { value: '2026-11-30' } })
  await user.selectOptions(screen.getByLabelText('Assign Tutor'), 'Sana Rahim (Mathematics, Physics)')
}

describe('Classes list (screens 12 and 16)', () => {
  it('lists classes with tutor, schedule and status; only active ones can be changed', async () => {
    mockApi({ [ME]: { body: ADMIN }, [LIST]: { body: { classes: [OLD, MATH] } } })
    renderApp('/admin/classes')
    const cards = within(await screen.findByRole('list', { name: 'All classes' })).getAllByRole('listitem')
    expect(cards[1]).toHaveTextContent('Sana Rahim')
    expect(cards[1]).toHaveTextContent('Mon 16:00 to 17:00')
    expect(cards[1]).toHaveTextContent('Active')
    expect(within(cards[1]).getByRole('link', { name: 'Edit Math 101' })).toHaveAttribute('href', '/admin/classes/4/edit')
    expect(cards[0]).toHaveTextContent('Inactive')
    expect(cards[0]).toHaveTextContent('No weekly schedule yet')
    expect(within(cards[0]).queryByRole('link')).toBeNull()
    expect(screen.getByRole('link', { name: '+ Add Class' })).toHaveAttribute('href', '/admin/classes/new')
    expect(await a11yViolations()).toEqual([])
  })

  it('asks before deactivating; Cancel sends nothing', async () => {
    const { calls } = mockApi({
      [ME]: { body: ADMIN },
      [LIST]: { body: { classes: [MATH] } },
      'POST /api/admin/classes/4/deactivate': { body: { ...MATH, is_active: false } },
    })
    renderApp('/admin/classes')
    const user = userEvent.setup()
    await user.click(await screen.findByRole('button', { name: 'Deactivate Math 101' }))
    expect(screen.getByRole('heading', { name: 'Deactivate Math 101?' })).toBeInTheDocument()
    expect(screen.getByText(/history is kept, but no new sessions/)).toBeInTheDocument()
    expect(await a11yViolations()).toEqual([])
    await user.click(screen.getByRole('button', { name: 'Cancel' }))
    expect(calls).toHaveLength(2)
    await user.click(screen.getByRole('button', { name: 'Deactivate Math 101' }))
    await user.click(screen.getByRole('button', { name: 'Deactivate Class' }))
    expect(await screen.findByText('Math 101 is deactivated.')).toBeInTheDocument()
    expect(screen.getByText('Inactive')).toBeInTheDocument()
  })

  it('shows an empty list and a failed load honestly', async () => {
    let tries = 0
    mockApi({
      [ME]: { body: ADMIN },
      [LIST]: () => (++tries === 1 ? ERR(500, 'error', 'Classes could not be loaded.') : { body: { classes: [] } }),
    })
    renderApp('/admin/classes')
    expect(await screen.findByRole('alert')).toHaveTextContent('Classes could not be loaded.')
    await userEvent.setup().click(screen.getByRole('button', { name: 'Try again' }))
    expect(await screen.findByText('No classes yet. Add the first one.')).toBeInTheDocument()
  })
})

describe('Add and edit a class (screen 13)', () => {
  it('checks the fields before sending', async () => {
    const { calls } = mockApi({ [ME]: { body: ADMIN }, [TUTORS]: tutors })
    renderApp('/admin/classes/new')
    await userEvent.setup().click(await screen.findByRole('button', { name: 'Save Class' }))
    expect(screen.getByLabelText('Class Name')).toHaveAccessibleDescription('Enter a class name.')
    expect(screen.getByLabelText('Class Name')).toHaveFocus()
    expect(screen.getByLabelText('Assign Tutor')).toHaveAccessibleDescription('Choose a tutor from the list.')
    expect(calls).toHaveLength(2)
    expect(await a11yViolations()).toEqual([])
  })

  it('creates a class and returns to the list', async () => {
    const { calls } = mockApi({
      [ME]: { body: ADMIN },
      [TUTORS]: tutors,
      [LIST]: { body: { classes: [MATH] } },
      'POST /api/admin/classes': { status: 201, body: { ...MATH, name: 'Physics 201' } },
    })
    renderApp('/admin/classes/new')
    const user = userEvent.setup()
    await fill(user)
    await user.click(screen.getByRole('button', { name: 'Save Class' }))
    expect(await screen.findByText('Physics 201 was saved.')).toBeInTheDocument()
    expect(calls.find((c) => c.key === 'POST /api/admin/classes')?.body).toEqual({
      name: 'Physics 201', subject: 'Physics', code: 'PHY-201', room: null,
      start_date: '2026-11-30', end_date: null, tutor_user_id: 2,
    })
  })

  it('shows a taken code under its field and keeps what was typed', async () => {
    const taken = 'Another class in your academy already uses this code.'
    mockApi({
      [ME]: { body: ADMIN },
      [TUTORS]: tutors,
      'POST /api/admin/classes': ERR(409, 'class_code_exists', taken, { fields: { code: taken } }),
    })
    renderApp('/admin/classes/new')
    const user = userEvent.setup()
    await fill(user)
    await user.click(screen.getByRole('button', { name: 'Save Class' }))
    await waitFor(() => expect(screen.getByLabelText('Class Code')).toHaveAccessibleDescription(taken))
    expect(screen.getByLabelText('Class Name')).toHaveValue('Physics 201')
  })

  it('edits with the saved values, and keeps a tutor who is no longer assignable', async () => {
    const gone = { ...MATH, tutor: { id: 7, full_name: 'Left Tutor' } }
    const { calls } = mockApi({
      [ME]: { body: ADMIN },
      [TUTORS]: tutors,
      [ONE]: { body: gone },
      [LIST]: { body: { classes: [gone] } },
      'PUT /api/admin/classes/4': { body: { ...gone, room: 'Room 9' } },
    })
    renderApp('/admin/classes/4/edit')
    const user = userEvent.setup()
    const room = await screen.findByLabelText('Room (optional)')
    expect(screen.getByLabelText('Assign Tutor')).toHaveValue('7')
    expect(screen.getByRole('option', { name: /^Left Tutor \(current/ })).toBeInTheDocument()
    await user.clear(room)
    await user.type(room, 'Room 9')
    await user.click(screen.getByRole('button', { name: 'Save Class' }))
    expect(await screen.findByText('Math 101 was saved.')).toBeInTheDocument()
    expect(calls.find((c) => c.key === 'PUT /api/admin/classes/4')?.body).toMatchObject({
      room: 'Room 9', tutor_user_id: 7, end_date: '2027-03-26',
    })
  })

  it('without any tutor it explains what to do instead of showing a form', async () => {
    mockApi({ [ME]: { body: ADMIN }, [TUTORS]: { body: { tutors: [] } } })
    renderApp('/admin/classes/new')
    expect(await screen.findByText(/no active tutor yet/)).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Save Class' })).toBeNull()
  })

  it('a deactivated class cannot be edited', async () => {
    mockApi({ [ME]: { body: ADMIN }, [TUTORS]: tutors, 'GET /api/admin/classes/9': { body: OLD } })
    renderApp('/admin/classes/9/edit')
    expect(await screen.findByText(/Chem 2 is deactivated/)).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Save Class' })).toBeNull()
  })

  it.each(['/admin/classes/abc/edit', '/admin/classes/4/edit'])('%s says Class not found', async (path) => {
    mockApi({ [ME]: { body: ADMIN }, [TUTORS]: tutors, [ONE]: ERR(404, 'not_found', 'We could not find that class.') })
    renderApp(path)
    expect(await screen.findByRole('heading', { name: 'Class not found' })).toBeInTheDocument()
  })
})
