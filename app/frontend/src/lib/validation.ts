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

export function isEmail(v: string): boolean {
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v)
}
