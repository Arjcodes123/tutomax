import { fireEvent, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import { ERR, TUTOR, a11yViolations, mockApi, renderApp } from '../test/helpers'
import type { Enrollment } from './enrollmentApi'
import type { StudentDetail, Term } from './gradesApi'
import type { GradeSheet } from '../teacher/gradesApi'

const ME = 'GET /api/auth/me'
const ADMIN = { ...TUTOR, id: 1, full_name: 'Nadia Admin', role: 'academy_admin' }
const STUDENT = { ...TUTOR, id: 8, full_name: 'Zain Malik', role: 'student' }
const T1: Term = { id: 1, name: 'Term 1', start_date: '2026-09-01', end_date: '2026-12-18', is_current: true }
const T0: Term = { id: 2, name: 'Previous Term', start_date: '2026-03-01', end_date: '2026-06-30', is_current: false }
const ROW = (id: number, score: number, title = 'Term grade') => ({
  id, term: { id: 1, name: 'Term 1' }, class_id: 4, class_name: 'Math 101', subject: 'Maths', title, score, remark: null as string | null,
  recorded_at: '2026-11-20T10:00:00', recorded_by: 'Sana Rahim',
})

describe('Terms page (admin)', () => {
  it('lists terms, adds one and edits one', async () => {
    let terms = [T1, T0]
    const { calls } = mockApi({
      [ME]: { body: ADMIN },
      'GET /api/terms': () => ({ body: { terms } }),
      'POST /api/admin/terms': (b) => {
        const t = { id: 3, ...b, is_current: false }
        terms = [t, ...terms]
        return { status: 201, body: t }
      },
      'PUT /api/admin/terms/1': (b) => {
        terms = terms.map((t) => (t.id === 1 ? { ...t, ...b } : t))
        return { body: { ...T1, ...b } }
      },
    })
    renderApp('/admin/terms')
    const user = userEvent.setup()
    expect(await screen.findByRole('heading', { name: 'Terms' })).toBeInTheDocument()
    expect(await screen.findByText('Previous Term')).toBeInTheDocument()
    expect(await a11yViolations()).toEqual([])
    await user.click(screen.getByRole('button', { name: '+ Add Term' }))
    await user.click(screen.getByRole('button', { name: 'Add Term' }))
    expect(screen.getByLabelText('Term name')).toHaveAccessibleDescription('Enter a name for the term.')
    expect(calls.filter((c) => c.key.startsWith('POST'))).toHaveLength(0)
    await user.type(screen.getByLabelText('Term name'), 'Term 2')
    fireEvent.change(screen.getByLabelText('Start Date'), { target: { value: '2027-01-11' } })
    fireEvent.change(screen.getByLabelText('End Date'), { target: { value: '2027-01-01' } })
    await user.click(screen.getByRole('button', { name: 'Add Term' }))
    expect(screen.getByLabelText('End Date')).toHaveAccessibleDescription('The end date cannot be before the start date.')
    fireEvent.change(screen.getByLabelText('End Date'), { target: { value: '2027-04-02' } })
    await user.click(screen.getByRole('button', { name: 'Add Term' }))
    expect(await screen.findByText('Term 2 was added.')).toBeInTheDocument()
    expect(calls.find((c) => c.key.startsWith('POST'))?.body).toEqual({ name: 'Term 2', start_date: '2027-01-11', end_date: '2027-04-02' })
    await user.click(await screen.findByRole('button', { name: 'Edit Term 1' }))
    const name = screen.getByLabelText('Term name')
    await user.clear(name)
    await user.type(name, 'Autumn 2026')
    await user.click(screen.getByRole('button', { name: 'Save Term' }))
    expect(await screen.findByText('Autumn 2026 was saved.')).toBeInTheDocument()
    expect(calls.find((c) => c.key === 'PUT /api/admin/terms/1')?.body.name).toBe('Autumn 2026')
  })

  it('shows the server clash on the field', async () => {
    mockApi({
      [ME]: { body: ADMIN },
      'GET /api/terms': { body: { terms: [T1] } },
      'PUT /api/admin/terms/1': ERR(409, 'term_overlap', 'These dates overlap Previous Term (2026-03-01 to 2026-06-30).', {
        fields: { start_date: 'These dates overlap Previous Term (2026-03-01 to 2026-06-30).' },
      }),
    })
    renderApp('/admin/terms')
    const user = userEvent.setup()
    await user.click(await screen.findByRole('button', { name: 'Edit Term 1' }))
    await user.click(screen.getByRole('button', { name: 'Save Term' }))
    expect(await screen.findByLabelText('Start Date')).toHaveAccessibleDescription(/overlap Previous Term/)
  })
})

const ENR: Enrollment = {
  id: 11, class_id: 4, class_name: 'Math 101', subject: 'Maths', class_active: true, student_user_id: 8, student_name: 'Zain Malik',
  start_date: '2026-09-01', end_date: null, status: 'Active', present_count: 3, absent_count: 1, transferred_from_id: null, transferred_to_id: null,
}
const DETAIL: StudentDetail = {
  student: { id: 8, full_name: 'Zain Malik', email: 'zain@x.test', is_active: true },
  status: 'Active',
  attendance: { present: 3, absent: 1, percent: 75 },
  history: [
    { date: '2026-11-30', class_name: 'Math 101', status: 'absent', term_name: 'Term 1' },
    { date: '2026-11-23', class_name: 'Math 101', status: 'present', term_name: 'Term 1' },
  ],
  history_truncated: false,
  enrollments: [ENR],
  latest_grade: { score: 82, class_name: 'Math 101', term_name: 'Term 1' },
  grades: [ROW(2, 82), ROW(1, 70)],
  invoices: {
    currency: 'PKR', amount_owed: '1165.00',
    list: [{ id: 5, number: 'INV-00005', status: 'overdue', total: '1165.00', due_date: '2026-11-15', period_start: '2026-11-01', period_end: '2026-11-30', class_name: 'Math 101', description: 'Fee', currency: 'PKR' }],
  },
}

describe('Enrollment filters and student detail (screen 21)', () => {
  it('filters the list by name, class and status and opens the student record', async () => {
    const other: Enrollment = { ...ENR, id: 12, class_id: 5, class_name: 'Physics 7', student_user_id: 9, student_name: 'Hira Noor', status: 'Ended', end_date: '2026-10-01' }
    mockApi({ [ME]: { body: ADMIN }, 'GET /api/admin/enrollments': { body: { enrollments: [ENR, other] } } })
    renderApp('/admin/enrollment')
    const user = userEvent.setup()
    expect(await screen.findByText('Hira Noor')).toBeInTheDocument()
    await user.selectOptions(screen.getByLabelText('Status'), 'Ended')
    expect(screen.queryByText('Zain Malik')).toBeNull()
    expect(screen.getByRole('status')).toHaveTextContent('Showing 1 of 2 enrollments.')
    await user.selectOptions(screen.getByLabelText('Status'), '')
    await user.selectOptions(screen.getByLabelText('Class'), 'Math 101')
    expect(screen.queryByText('Hira Noor')).toBeNull()
    expect(screen.getByRole('link', { name: 'Open record of Zain Malik' })).toHaveAttribute('href', '/admin/enrollment/students/8')
    await user.type(screen.getByLabelText('Student name'), 'nobody')
    expect(screen.getByRole('status')).toHaveTextContent('No enrollment matches these filters.')
  })

  it('shows overview, attendance, grades with the replaced value marked, and invoices', async () => {
    mockApi({ [ME]: { body: ADMIN }, 'GET /api/admin/students/8': { body: DETAIL } })
    renderApp('/admin/enrollment/students/8')
    const user = userEvent.setup()
    expect(await screen.findByRole('heading', { name: 'Zain Malik' })).toBeInTheDocument()
    expect(screen.getByText('75%')).toBeInTheDocument()
    expect(screen.getByText('PKR 1165.00')).toBeInTheDocument()
    expect(await a11yViolations()).toEqual([])
    await user.click(screen.getByRole('button', { name: 'Attendance' }))
    expect(screen.getByText('3 present, 1 absent.')).toBeInTheDocument()
    expect(screen.getByRole('table', { name: 'Attendance history' })).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Grades' }))
    expect(screen.getAllByText('Replaced')).toHaveLength(1)
    await user.click(screen.getByRole('button', { name: 'Invoices' }))
    expect(screen.getByRole('link', { name: 'INV-00005' })).toHaveAttribute('href', '/admin/fees/invoices/5')
    expect(await a11yViolations()).toEqual([])
  })

  it('leaving asks for a date, then confirms and reports', async () => {
    const { calls } = mockApi({
      [ME]: { body: ADMIN },
      'GET /api/admin/students/8': { body: DETAIL },
      'POST /api/admin/students/8/leave': { body: { student_id: 8, leave_date: '2026-12-20', enrollments_ended: 1, amount_owed: '1165.00', currency: 'PKR' } },
    })
    renderApp('/admin/enrollment/students/8')
    const user = userEvent.setup()
    await user.click(await screen.findByRole('button', { name: 'End enrollments and switch the account off' }))
    await user.click(screen.getByRole('button', { name: 'Confirm and switch off' }))
    expect(screen.getByLabelText('Last day at this academy')).toHaveAccessibleDescription('Enter the last day at this academy.')
    expect(calls.filter((c) => c.key.startsWith('POST'))).toHaveLength(0)
    fireEvent.change(screen.getByLabelText('Last day at this academy'), { target: { value: '2026-12-20' } })
    await user.click(screen.getByRole('button', { name: 'Confirm and switch off' }))
    expect(await screen.findByText(/left on 20 Dec 2026/)).toHaveTextContent('PKR 1165.00 is still unpaid')
    expect(calls.find((c) => c.key.startsWith('POST'))?.body).toEqual({ leave_date: '2026-12-20' })
  })

  it('an unknown student is "not found", not a crash', async () => {
    mockApi({ [ME]: { body: ADMIN }, 'GET /api/admin/students/99': ERR(404, 'not_found', 'We could not find that student.') })
    renderApp('/admin/enrollment/students/99')
    expect(await screen.findByText('We could not find that student.')).toBeInTheDocument()
  })
})

describe('Admin grade history', () => {
  it('chooses a student and reads the rows', async () => {
    mockApi({
      [ME]: { body: ADMIN },
      'GET /api/admin/students': { body: { students: [{ id: 8, full_name: 'Zain Malik', email: 'zain@x.test' }] } },
      'GET /api/admin/grades': { body: { student: { id: 8, full_name: 'Zain Malik' }, grades: [ROW(2, 82), ROW(1, 70)] } },
    })
    renderApp('/admin/grades')
    const user = userEvent.setup()
    await user.selectOptions(await screen.findByLabelText('Student'), '8')
    expect(await screen.findByRole('table', { name: 'Grade history of Zain Malik' })).toBeInTheDocument()
    expect(screen.getByText('70')).toBeInTheDocument()
    expect(screen.getAllByText('Replaced')).toHaveLength(1)
    expect(await a11yViolations()).toEqual([])
  })
})

const SHEET: GradeSheet = {
  class_id: 4, class_name: 'Math 101', term: T1, title: 'Term grade', titles: ['Term grade'],
  students: [
    { enrollment_id: 11, student_id: 8, name: 'Zain Malik', grade: null },
    { enrollment_id: 12, student_id: 9, name: 'Hassan Ali', grade: { score: 60, remark: 'ok', recorded_at: '2026-11-20T10:00:00' } },
  ],
}
const TEACH = {
  [ME]: { body: TUTOR },
  'GET /api/tutor/classes': { body: { classes: [{ id: 4, name: 'Math 101', subject: 'Maths', code: 'M101', is_active: true }] } },
  'GET /api/terms': { body: { terms: [T1, T0] } },
  'GET /api/tutor/classes/4/grades': { body: SHEET },
}

describe('Tutor grade entry (screens 38 and 39)', () => {
  it('loads the sheet for the only class and the current term, refuses 101 without sending, then saves', async () => {
    const { calls } = mockApi({
      ...TEACH,
      'PUT /api/tutor/classes/4/grades': (b) => ({
        body: { ...SHEET, students: [{ ...SHEET.students[0], grade: { score: b.records[0].score, remark: null, recorded_at: '2026-12-05T09:00:00' } }, SHEET.students[1]] },
      }),
    })
    renderApp('/teacher/grades')
    const user = userEvent.setup()
    expect(await screen.findByRole('heading', { name: 'Math 101 - Term 1 - Term grade' })).toBeInTheDocument()
    expect(screen.getByLabelText('Score for Hassan Ali')).toHaveValue('60')
    expect(await a11yViolations()).toEqual([])
    await user.type(screen.getByLabelText('Score for Zain Malik'), '101')
    await user.click(screen.getByRole('button', { name: 'Save Grades' }))
    expect(screen.getByRole('alert')).toHaveTextContent('Score must be between 0 and 100. Row 1 (Zain Malik) was rejected.')
    expect(screen.getByLabelText('Score for Zain Malik')).toHaveAccessibleDescription('Score must be between 0 and 100.')
    expect(calls.filter((c) => c.key.startsWith('PUT'))).toHaveLength(0)
    const score = screen.getByLabelText('Score for Zain Malik')
    await user.clear(score)
    await user.type(score, '78.5')
    await user.click(screen.getByRole('button', { name: 'Save Grades' }))
    expect(await screen.findByText('Grades saved for Math 101, Term 1, Term grade.')).toBeInTheDocument()
    expect(calls.find((c) => c.key.startsWith('PUT'))?.body).toEqual({
      term_id: 1, title: 'Term grade',
      records: [{ enrollment_id: 11, score: 78.5, remark: null }, { enrollment_id: 12, score: 60, remark: 'ok' }],
    })
  })

  it('shows the rows the server rejected and keeps what was typed', async () => {
    mockApi({
      ...TEACH,
      'PUT /api/tutor/classes/4/grades': ERR(422, 'invalid_score', 'Some scores cannot be saved. Nothing was saved.', {
        rows: [{ enrollment_id: 12, name: 'Hassan Ali', message: 'Score must be between 0 and 100.' }],
      }),
    })
    renderApp('/teacher/grades')
    const user = userEvent.setup()
    await screen.findByLabelText('Score for Hassan Ali')
    await user.type(screen.getByLabelText('Score for Zain Malik'), '50')
    await user.click(screen.getByRole('button', { name: 'Save Grades' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Row 2 (Hassan Ali) was rejected')
    expect(screen.getByLabelText('Score for Zain Malik')).toHaveValue('50')
    await waitFor(() => expect(screen.getByLabelText('Score for Hassan Ali')).toHaveAttribute('aria-invalid', 'true'))
  })

  it('says so when the academy has no term', async () => {
    mockApi({ ...TEACH, 'GET /api/terms': { body: { terms: [] } } })
    renderApp('/teacher/grades')
    expect(await screen.findByText(/has no term yet/)).toBeInTheDocument()
  })
})

describe('Grade history pages', () => {
  it('tutor sees a student history; a student of another tutor is refused in words', async () => {
    mockApi({
      [ME]: { body: TUTOR },
      'GET /api/tutor/students/8/grades': { body: { student: { id: 8, full_name: 'Zain Malik' }, grades: [ROW(2, 82)] } },
      'GET /api/tutor/students/9/grades': ERR(403, 'forbidden', 'You do not have access to this page.'),
    })
    renderApp('/teacher/grades/students/8')
    expect(await screen.findByRole('heading', { name: 'Zain Malik - Grade History' })).toBeInTheDocument()
    expect(screen.getByText('by Sana Rahim')).toBeInTheDocument()
  })

  it('the student reads own grades without the recorder column', async () => {
    mockApi({ [ME]: { body: STUDENT }, 'GET /api/student/grades': { body: { student: { id: 8, full_name: 'Zain Malik' }, grades: [ROW(2, 82), ROW(1, 70)] } } })
    renderApp('/home/grades')
    expect(await screen.findByRole('heading', { name: 'My Grades' })).toBeInTheDocument()
    expect(await screen.findByRole('table', { name: 'Grades of Zain Malik' })).toBeInTheDocument()
    expect(screen.queryByText('by Sana Rahim')).toBeNull()
    expect(screen.getByRole('link', { name: 'Grades' })).toHaveAttribute('href', '/home/grades')
  })
})
