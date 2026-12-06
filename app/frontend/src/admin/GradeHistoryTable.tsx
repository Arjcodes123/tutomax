import { niceDate } from './enrollmentApi'

/** One row of the grade history (contract 15.4). `score` is a number. */
export interface GradeHistoryRow {
  id: number
  term: { id: number; name: string }
  class_id: number
  class_name: string
  subject: string
  title: string
  score: number
  remark: string | null
  recorded_at: string
  recorded_by: string
}

/**
 * Screens 40 and 45: every row ever saved, newest term first, older values included (FR-3.4, FR-3.5).
 * An older value of the same grade is marked "Replaced" so nobody reads it as the current mark.
 * Shared by the tutor, admin and student pages; `showWho` adds the column of who saved the row (not for students).
 */
export function GradeHistoryTable({ rows, showWho = true, label }: { rows: GradeHistoryRow[]; showWho?: boolean; label: string }) {
  // Rows come newest first, so the first row of each (class, term, title) is the current grade.
  const seen = new Set<string>()
  const current = new Set<number>()
  for (const r of rows) {
    const key = `${r.class_id}|${r.term.id}|${r.title}`
    if (!seen.has(key)) {
      seen.add(key)
      current.add(r.id)
    }
  }
  if (rows.length === 0) {
    return <p className="rounded-card border border-dashed border-control bg-surface p-6 text-center text-sm text-muted">No grades have been recorded yet.</p>
  }
  return (
    <div role="region" aria-label={label ? `${label}, scrolls sideways on a small screen` : 'Grades, scrolls sideways on a small screen'} tabIndex={0} className="overflow-x-auto rounded-card border border-line bg-surface">
      <table aria-label={label} className="w-full min-w-[34rem] text-left text-sm">
        <thead className="bg-canvas text-xs text-muted">
          <tr>
            <th scope="col" className="px-3 py-2 font-medium">Term</th>
            <th scope="col" className="px-3 py-2 font-medium">Class</th>
            <th scope="col" className="px-3 py-2 font-medium">Assessment</th>
            <th scope="col" className="px-3 py-2 font-medium">Score</th>
            <th scope="col" className="px-3 py-2 font-medium">Remark</th>
            <th scope="col" className="px-3 py-2 font-medium">Recorded</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.id} className="border-t border-line align-top">
              <td className="px-3 py-2">{r.term.name}</td>
              <td className="px-3 py-2 break-words">{r.class_name}</td>
              <td className="px-3 py-2 break-words">{r.title}</td>
              <td className="px-3 py-2 whitespace-nowrap">
                {r.score}
                {!current.has(r.id) && <span className="ml-2 rounded-full bg-canvas px-2 py-0.5 text-xs text-muted">Replaced</span>}
              </td>
              <td className="px-3 py-2 break-words">{r.remark ?? ''}</td>
              <td className="px-3 py-2">
                {niceDate(r.recorded_at.slice(0, 10))}
                {showWho && <span className="block text-xs text-muted">by {r.recorded_by}</span>}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
