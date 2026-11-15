import { Outlet } from 'react-router-dom'

/** Centered card used by every pre-login screen (wireframes 01-08). */
export function AuthLayout() {
  return (
    <main className="flex min-h-screen items-center justify-center px-4 py-10">
      <div className="w-full max-w-md rounded-card border border-line bg-surface p-6 shadow-sm sm:p-8">
        <p className="mb-6 text-center text-sm font-bold tracking-[0.3em] text-brand-600">TUTOMAX</p>
        <Outlet />
      </div>
    </main>
  )
}
