// Password rule proposed in contract section 8 (open question 1): 8+ characters, at least one letter and one digit.
export function passwordError(pw: string): string | undefined {
  if (pw.length < 8) return 'Must be at least 8 characters.'
  if (!/[A-Za-z]/.test(pw) || !/\d/.test(pw)) return 'Use at least one letter and one number.'
  return undefined
}

export function validatePasswordPair(pw: string, confirm: string): Record<string, string> {
  const fe: Record<string, string> = {}
  const e = passwordError(pw)
  if (e) fe.password = e
  if (!confirm) fe.confirm_password = 'Confirm your password.'
  else if (confirm !== pw) fe.confirm_password = 'Passwords do not match.'
  return fe
}

// LinkedIn profile address (FR-1.12, contract 10.2). The same rule as the server, which stays the authority.
export const LINKEDIN_MESSAGE = 'Enter your LinkedIn profile address, for example linkedin.com/in/your-name.'
export const LINKEDIN_HINT = 'Your profile address, for example linkedin.com/in/your-name.'

// Optional https://, optional www. or two-letter country subdomain, /in/<handle of 3 to 100>, one optional slash.
const LINKEDIN_PROFILE = /^(?:https:\/\/)?(?:(?:www|[a-z]{2})\.)?linkedin\.com\/in\/[a-z0-9_%-]{3,100}\/?$/i

export function isLinkedInProfile(v: string): boolean {
  const s = v.trim()
  // Host and scheme in any case, but the /in/ path as written (the server's rule).
  return LINKEDIN_PROFILE.test(s) && s.includes('/in/')
}

export function isEmail(v: string): boolean {
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v)
}
