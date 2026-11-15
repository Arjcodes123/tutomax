// Demo date: /teacher/dashboard?today=YYYY-MM-DD makes the teacher area behave as if it were that day (dashboard tiles,
// "session has not happened yet" check on attendance). It is remembered for the browser tab so the links inside the
// app do not need to carry it. Without it the server date is used. Documented in contract section 6.
const KEY = 'tutomax.demoToday'
const ISO = /^\d{4}-\d{2}-\d{2}$/

export function readDemoToday(): string | undefined {
  try {
    const v = sessionStorage.getItem(KEY)
    return v && ISO.test(v) ? v : undefined
  } catch {
    return undefined // storage can be blocked: the demo date is then just not remembered
  }
}

export function storeDemoToday(v: string | undefined) {
  try {
    if (v && ISO.test(v)) sessionStorage.setItem(KEY, v)
    else sessionStorage.removeItem(KEY)
  } catch {
    /* ignore */
  }
}

export const isIsoDay = (v: string | null | undefined): v is string => !!v && ISO.test(v)
