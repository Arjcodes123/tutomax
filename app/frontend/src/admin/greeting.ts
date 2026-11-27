/** Greeting of screen 09, by local hour 0-23. */
export function greeting(hour: number) {
  return hour < 12 ? 'Good morning' : hour < 17 ? 'Good afternoon' : 'Good evening'
}
