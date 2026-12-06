import { fireEvent, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import { ERR, TUTOR, a11yViolations, mockApi, renderApp } from '../test/helpers'
import type { AdminClass } from './classesApi'
import type { Enrollment } from './enrollmentApi'

const ME = 'GET /api/auth/me'
const ADMIN = { ...TUTOR, id: 1, full_name: 'Nadia Admin', role: 'academy_admin' }
const MATH: AdminClass = {
  id: 4, name: 'Math 101', subject: 'Mathematics', code: 'MATH-101', room: null, start_date: '2026-09-01', end_date: '2027-03-26',
  is_active: true, tutor: { id: 2, full_name: 'Sana Rahim' }, schedule: [{ weekday: 0, start: '16:00', end: '17:00' }], enrolled_count: 1,
}
const PHYS: AdminClass = { ...MATH, id: 5, name: 'Physics 7', code: 'PHYS-7', schedule: [] }
const OLD: AdminClass = { ...MATH, id: 6, name: 'Chem 2', code: 'CHEM-2', is_active: false }
const ENR: Enrollment = {
  id: 11, class_id: 4, class_name: 'Math 101', subject: 'Mathematics', class_active: true, student_user_id: 8, student_name: 'Zain Malik',
  start_date: '2026-09-01', end_date: null, status: 'Active', present_count: 3, absent_count: 1, transferred_from_id: null, transferred_to_id: null,
}
const ENDED: Enrollment = { ...ENR, id: 12, student_name: 'Hira Noor', status: 'Ended', end_date: '2026-11-20' }

describe('Weekly schedule (screen 15)', () => {
  it('shows the saved sessions, adds one and reports what changed', async () => {
    const { calls } = mockApi({
      [ME]: { body: ADMIN },
      'GET /api/admin/classes/4': { body: MATH },
      'PUT /api/admin/classes/4/schedule': (b) => ({
        body: { ...MATH, schedule: b.slots, sessions_changed: { created: 20, updated: 0, removed: 0, kept: 2 } },
      }),
    })
    renderApp('/admin/classes/4/schedule')
    const user = userEvent.setup()
    expect(await screen.findByRole('heading', { name: 'Weekly Schedule - Math 101' })).toBeInTheDocument()
    expect(screen.getByLabelText('Start (session 1)')).toHaveValue('16:00')
    await user.click(screen.getByRole('button', { name: '+ Add Session' }))
    await user.selectOptions(screen.getByLabelText('Day (session 2)'), 'Wednesday')
    fireEvent.change(screen.getByLabelText('Start (session 2)'), { target: { value: '09:00' } })
    fireEvent.change(screen.getByLabelText('End (session 2)'), { target: { value: '10:30' } })
    expect(await a11yViolations()).toEqual([])
    await user.click(screen.getByRole('button', { name: 'Save Schedule' }))
    expect(await screen.findByText(/Schedule saved. Future sessions: 20 added, 0 changed, 0 removed, 2 kept/)).toBeInTheDocument()
    expect(calls.find((c) => c.key.startsWith('PUT'))?.body).toEqual({
      slots: [{ weekday: 0, start: '16:00', end: '17:00' }, { weekday: 2, start: '09:00', end: '10:30' }],
    })
  })

  it('refuses an end before the start and an overlap on the same day, sending nothing', async () => {
    const { calls } = mockApi({ [ME]: { body: ADMIN }, 'GET /api/admin/classes/4': { body: MATH } })
    renderApp('/admin/classes/4/schedule')
    const user = userEvent.setup()
    await screen.findByLabelText('Start (session 1)')
    await user.click(screen.getByRole('button', { name: '+ Add Session' }))
    fireEvent.change(screen.getByLabelText('Start (session 2)'), { target: { value: '16:30' } })
    fireEvent.change(screen.getByLabelText('End (session 2)'), { target: { value: '16:10' } })
    await user.click(screen.getByRole('button', { name: 'Save Schedule' }))
    expect(screen.getByLabelText('End (session 2)')).toHaveAccessibleDescription('The end time must be after the start time.')
    fireEvent.change(screen.getByLabelText('End (session 2)'), { target: { value: '17:30' } })
    await user.click(screen.getByRole('button', { name: 'Save Schedule' }))
    expect(screen.getByLabelText('Start (session 2)')).toHaveAccessibleDescription('This overlaps session 1 on the same day.')
    expect(calls.filter((c) => c.key.startsWith('PUT'))).toHaveLength(0)
  })

  it('shows the API field error under the session and removes a session', async () => {
    const msg = 'End must be after start.'
    mockApi({
      [ME]: { body: ADMIN },
      'GET /api/admin/classes/4': { body: MATH },
      'PUT /api/admin/classes/4/schedule': ERR(422, 'validation_error', 'Please check the highlighted fields.', { fields: { 'slots.0.end': msg } }),
    })
    renderApp('/admin/classes/4/schedule')
    const user = userEvent.setup()
    await screen.findByLabelText('Start (session 1)')
    await user.click(screen.getByRole('button', { name: 'Save Schedule' }))
    await waitFor(() => expect(screen.getByLabelText('End (session 1)')).toHaveAccessibleDescription(msg))
    await user.click(screen.getByRole('button', { name: 'Remove session 1' }))
    expect(screen.getByText(/No weekly sessions yet/)).toBeInTheDocument()
  })

  it('a deactivated class cannot be scheduled; an unknown class is not found', async () => {
    mockApi({ [ME]: { body: ADMIN }, 'GET /api/admin/classes/6': { body: OLD }, 'GET /api/admin/classes/9': ERR(404, 'not_found', 'x') })
    renderApp('/admin/classes/6/schedule')
    expect(await screen.findByText(/Chem 2 is deactivated/)).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Save Schedule' })).toBeNull()
  })

  it('an unknown class says Class not found', async () => {
    mockApi({ [ME]: { body: ADMIN }, 'GET /api/admin/classes/9': ERR(404, 'not_found', 'x') })
    renderApp('/admin/classes/9/schedule')
    expect(await screen.findByRole('heading', { name: 'Class not found' })).toBeInTheDocument()
  })
})

describe('Tutors and subjects', () => {
  const SANA = { id: 2, full_name: 'Sana Rahim', email: 's@x.test', subjects: ['Mathematics'], linkedin_url: null }
  it('saves a trimmed list of subjects', async () => {
    const { calls } = mockApi({
      [ME]: { body: ADMIN },
      'GET /api/admin/tutors': { body: { tutors: [SANA] } },
      'PUT /api/admin/tutors/2/subjects': (b) => ({ body: { ...SANA, subjects: b.subjects } }),
    })
    renderApp('/admin/classes/tutors')
    const user = userEvent.setup()
    const box = await screen.findByLabelText('Subjects of Sana Rahim')
    expect(box).toHaveValue('Mathematics')
    await user.clear(box)
    await user.type(box, ' Physics ,Chemistry,, ')
    await user.click(screen.getByRole('button', { name: 'Save subjects of Sana Rahim' }))
    expect(await screen.findByText('Subjects saved.')).toBeInTheDocument()
    expect(calls.find((c) => c.key.startsWith('PUT'))?.body).toEqual({ subjects: ['Physics', 'Chemistry'] })
    expect(await a11yViolations()).toEqual([])
  })

  it('says so when there is no tutor', async () => {
    mockApi({ [ME]: { body: ADMIN }, 'GET /api/admin/tutors': { body: { tutors: [] } } })
    renderApp('/admin/classes/tutors')
    expect(await screen.findByText(/No active tutor yet/)).toBeInTheDocument()
  })
})

describe('Enrollment list (screen 17)', () => {
  it('lists enrollments; only open ones offer Transfer', async () => {
    mockApi({ [ME]: { body: ADMIN }, 'GET /api/admin/enrollments': { body: { enrollments: [ENR, ENDED] } } })
    renderApp('/admin/enrollment')
    const cards = within(await screen.findByRole('list', { name: 'All enrollments' })).getAllByRole('listitem')
    expect(cards[0]).toHaveTextContent('Zain Malik')
    expect(cards[0]).toHaveTextContent('1 Sep 2026')
    expect(cards[0]).toHaveTextContent('3 present, 1 absent')
    expect(within(cards[0]).getByRole('link', { name: 'Transfer Zain Malik from Math 101' })).toHaveAttribute('href', '/admin/enrollment/11/transfer')
    expect(cards[1]).toHaveTextContent('Ended')
    expect(within(cards[1]).queryByRole('link', { name: /Transfer/ })).toBeNull()
    expect(screen.getByRole('link', { name: '+ Enroll Student' })).toHaveAttribute('href', '/admin/enrollment/new')
    expect(await a11yViolations()).toEqual([])
  })

  it('empty list and failed load', async () => {
    let n = 0
    mockApi({
      [ME]: { body: ADMIN },
      'GET /api/admin/enrollments': () => (++n === 1 ? ERR(500, 'error', 'Enrollments could not be loaded.') : { body: { enrollments: [] } }),
    })
    renderApp('/admin/enrollment')
    expect(await screen.findByRole('alert')).toHaveTextContent('Enrollments could not be loaded.')
    await userEvent.setup().click(screen.getByRole('button', { name: 'Try again' }))
    expect(await screen.findByText('No enrollments yet. Enroll the first student.')).toBeInTheDocument()
  })
})

describe('Enroll a student (screens 18 and 20)', () => {
  const routes = {
    [ME]: { body: ADMIN },
    'GET /api/admin/classes': { body: { classes: [MATH, OLD] } },
    'GET /api/admin/students': { body: { students: [{ id: 8, full_name: 'Zain Malik', email: 'z@x.test' }] } },
    'GET /api/admin/enrollments': { body: { enrollments: [] } },
  }

  it('checks the fields first, offers only active classes', async () => {
    const { calls } = mockApi(routes)
    renderApp('/admin/enrollment/new')
    await userEvent.setup().click(await screen.findByRole('button', { name: 'Save Enrollment' }))
    expect(screen.getByLabelText('Student')).toHaveAccessibleDescription('Choose a student from the list.')
    expect(screen.getByLabelText('Student')).toHaveFocus()
    expect(screen.getByLabelText('Class')).toHaveAccessibleDescription('Choose a class from the list.')
    expect(screen.getByLabelText('Start Date')).toHaveAccessibleDescription('Enter the start date.')
    expect(screen.queryByRole('option', { name: /Chem 2/ })).toBeNull()
    expect(calls.filter((c) => c.key.startsWith('POST'))).toHaveLength(0)
    expect(await a11yViolations()).toEqual([])
  })

  it('a mid-term start shows the attendance note, then enrolls', async () => {
    const { calls } = mockApi({ ...routes, 'POST /api/admin/enrollments': { status: 201, body: ENR } })
    renderApp('/admin/enrollment/new')
    const user = userEvent.setup()
    await user.selectOptions(await screen.findByLabelText('Student'), 'Zain Malik (z@x.test)')
    await user.selectOptions(screen.getByLabelText('Class'), 'Math 101 (MATH-101)')
    expect(screen.queryByText(/Joining partway through/)).toBeNull()
    fireEvent.change(screen.getByLabelText('Start Date'), { target: { value: '2026-10-15' } })
    expect(screen.getByText(/Joining partway through \(15 Oct 2026, the class started 1 Sep 2026\)/)).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Save Enrollment' }))
    expect(await screen.findByText('Zain Malik is enrolled in Math 101.')).toBeInTheDocument()
    expect(calls.find((c) => c.key.startsWith('POST'))?.body).toEqual({ class_id: 4, student_user_id: 8, start_date: '2026-10-15' })
  })

  it('shows an overlap under the start date and keeps the form', async () => {
    const msg = 'This student is already enrolled in this class for those dates.'
    mockApi({ ...routes, 'POST /api/admin/enrollments': ERR(409, 'enrollment_overlap', msg, { fields: { start_date: msg } }) })
    renderApp('/admin/enrollment/new')
    const user = userEvent.setup()
    await user.selectOptions(await screen.findByLabelText('Student'), 'Zain Malik (z@x.test)')
    await user.selectOptions(screen.getByLabelText('Class'), 'Math 101 (MATH-101)')
    fireEvent.change(screen.getByLabelText('Start Date'), { target: { value: '2026-09-01' } })
    await user.click(screen.getByRole('button', { name: 'Save Enrollment' }))
    await waitFor(() => expect(screen.getByLabelText('Start Date')).toHaveAccessibleDescription(msg))
    expect(screen.getByLabelText('Student')).toHaveValue('8')
  })

  it('without an active class it points to Add Class', async () => {
    mockApi({ ...routes, 'GET /api/admin/classes': { body: { classes: [OLD] } } })
    renderApp('/admin/enrollment/new')
    expect(await screen.findByText(/no active class yet/)).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Save Enrollment' })).toBeNull()
  })
})

describe('Transfer a student (screen 19)', () => {
  const routes = {
    [ME]: { body: ADMIN },
    'GET /api/admin/enrollments': { body: { enrollments: [ENR, ENDED] } },
    'GET /api/admin/classes': { body: { classes: [MATH, PHYS, OLD] } },
  }

  it('moves the student, offering other active classes only', async () => {
    const { calls } = mockApi({
      ...routes,
      'POST /api/admin/enrollments/11/transfer': {
        body: { ended: { ...ENR, end_date: '2026-12-01', status: 'Ended' }, created: { ...ENR, id: 13, class_id: 5, class_name: 'Physics 7', start_date: '2026-12-02' } },
      },
    })
    renderApp('/admin/enrollment/11/transfer')
    const user = userEvent.setup()
    expect(await screen.findByText(/Zain Malik: Math 101 - since 1 Sep 2026/)).toBeInTheDocument()
    expect(screen.queryByRole('option', { name: /Math 101/ })).toBeNull()
    expect(screen.queryByRole('option', { name: /Chem 2/ })).toBeNull()
    expect(screen.getByText(/Attendance and grade history stay attached to the original/)).toBeInTheDocument()
    await user.selectOptions(screen.getByLabelText('New Class'), 'Physics 7 (PHYS-7)')
    fireEvent.change(screen.getByLabelText('Transfer Date'), { target: { value: '2026-12-01' } })
    await user.click(screen.getByRole('button', { name: 'Confirm Transfer' }))
    expect(await screen.findByText(/Zain Malik moved from Math 101 to Physics 7. The new enrollment starts on 2 Dec 2026/)).toBeInTheDocument()
    expect(calls.find((c) => c.key.includes('transfer'))?.body).toEqual({ new_class_id: 5, transfer_date: '2026-12-01' })
  })

  it('checks the fields, and shows the API refusal under the date', async () => {
    const msg = 'Attendance was already marked after that date.'
    const { calls } = mockApi({ ...routes, 'POST /api/admin/enrollments/11/transfer': ERR(409, 'attendance_after_date', msg, { fields: { transfer_date: msg } }) })
    renderApp('/admin/enrollment/11/transfer')
    const user = userEvent.setup()
    await user.click(await screen.findByRole('button', { name: 'Confirm Transfer' }))
    expect(screen.getByLabelText('New Class')).toHaveAccessibleDescription('Choose the new class from the list.')
    expect(screen.getByLabelText('Transfer Date')).toHaveAccessibleDescription('Enter the transfer date.')
    expect(calls.filter((c) => c.key.startsWith('POST'))).toHaveLength(0)
    await user.selectOptions(screen.getByLabelText('New Class'), 'Physics 7 (PHYS-7)')
    fireEvent.change(screen.getByLabelText('Transfer Date'), { target: { value: '2026-08-01' } })
    await user.click(screen.getByRole('button', { name: 'Confirm Transfer' }))
    expect(screen.getByLabelText('Transfer Date')).toHaveAccessibleDescription('The transfer date cannot be before the enrollment started.')
    fireEvent.change(screen.getByLabelText('Transfer Date'), { target: { value: '2026-10-01' } })
    await user.click(screen.getByRole('button', { name: 'Confirm Transfer' }))
    await waitFor(() => expect(screen.getByLabelText('Transfer Date')).toHaveAccessibleDescription(msg))
  })

  it('an ended enrollment and an unknown one cannot be transferred', async () => {
    mockApi(routes)
    renderApp('/admin/enrollment/12/transfer')
    expect(await screen.findByText(/cannot be transferred/)).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Confirm Transfer' })).toBeNull()
  })

  it('unknown id', async () => {
    mockApi(routes)
    renderApp('/admin/enrollment/99/transfer')
    expect(await screen.findByText('We could not find that enrollment.')).toBeInTheDocument()
  })
})
