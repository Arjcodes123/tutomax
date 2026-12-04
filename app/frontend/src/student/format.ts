export const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']

/** 2026-12-02 (or an ISO date and time) -> "2 Dec 2026". Plain text from the string, so no time zone can move the day. */
export const niceDate = (iso: string) => {
  const [y, m, d] = iso.slice(0, 10).split('-')
  return `${Number(d)} ${MONTHS[Number(m) - 1] ?? m} ${y}`
}

/** "PKR" and "5243.08" -> "PKR 5243.08". The string is shown as the server sent it, never turned into a float. */
export const money = (currency: string, amount: string) => `${currency} ${amount}`
