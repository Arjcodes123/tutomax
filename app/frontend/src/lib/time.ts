/** "45 seconds", "1 second", "2 minutes", "60 minutes". Waits of 120 s or more are shown in whole minutes (rounded up). */
export function formatWait(seconds: number): string {
  const s = Math.max(1, Math.ceil(seconds))
  if (s < 120) return `${s} second${s === 1 ? '' : 's'}`
  return `${Math.ceil(s / 60)} minutes`
}
