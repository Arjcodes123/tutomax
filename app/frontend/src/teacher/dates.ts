// Small date helpers. Dates from the API are plain YYYY-MM-DD (academy wall-clock), so we parse them
// as local dates and never go through UTC (which would shift the day in some time zones).
export function parseDay(s: string): Date {
  const [y, m, d] = s.split('-').map(Number)
  return new Date(y, m - 1, d)
}

export function toIso(d: Date): string {
  const p = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`
}

export function addDays(iso: string, n: number): string {
  const d = parseDay(iso)
  d.setDate(d.getDate() + n)
  return toIso(d)
}

export const dayName = (iso: string, style: 'short' | 'long' = 'short') =>
  parseDay(iso).toLocaleDateString('en-GB', { weekday: style })

export const dayMonth = (iso: string) => parseDay(iso).toLocaleDateString('en-GB', { day: 'numeric', month: 'short' })

export const longDate = (iso: string) =>
  parseDay(iso).toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric', year: 'numeric' })

/** "09:00" -> "9:00 AM" (wireframe 34 uses 12-hour times). */
export function clock(t: string): string {
  const [h, m] = t.split(':').map(Number)
  const suffix = h >= 12 ? 'PM' : 'AM'
  return `${h % 12 === 0 ? 12 : h % 12}:${String(m).padStart(2, '0')} ${suffix}`
}
