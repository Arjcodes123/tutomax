import { act, fireEvent, render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import { PwaBar } from './PwaBar'
import { registerServiceWorker } from './register'

describe('registerServiceWorker', () => {
  it('registers /sw.js with scope / in a production build', async () => {
    const register = vi.fn().mockResolvedValue({ scope: '/' })
    const r = await registerServiceWorker({ serviceWorker: { register } } as unknown as Navigator, true)
    expect(register).toHaveBeenCalledWith('/sw.js', { scope: '/' })
    expect(r).toEqual({ scope: '/' })
  })
  it('does nothing in development, or when the browser has no service workers', async () => {
    const register = vi.fn()
    expect(await registerServiceWorker({ serviceWorker: { register } } as unknown as Navigator, false)).toBeNull()
    expect(await registerServiceWorker({} as Navigator, true)).toBeNull()
    expect(register).not.toHaveBeenCalled()
  })
  it('does not break the app when registration fails', async () => {
    const register = vi.fn().mockRejectedValue(new Error('blocked'))
    expect(await registerServiceWorker({ serviceWorker: { register } } as unknown as Navigator, true)).toBeNull()
  })
})

describe('PwaBar', () => {
  it('shows nothing while online and not installable', () => {
    const { container } = render(<PwaBar />)
    expect(container).toBeEmptyDOMElement()
  })
  it('says so when the browser goes offline, and clears when it is back', () => {
    render(<PwaBar />)
    act(() => { window.dispatchEvent(new Event('offline')) })
    expect(screen.getByRole('status')).toHaveTextContent('You are offline')
    act(() => { window.dispatchEvent(new Event('online')) })
    expect(screen.queryByRole('status')).toBeNull()
  })
  it('offers Install app after beforeinstallprompt and calls the browser prompt once', async () => {
    render(<PwaBar />)
    const prompt = vi.fn().mockResolvedValue(undefined)
    const ev = Object.assign(new Event('beforeinstallprompt', { cancelable: true }), { prompt, userChoice: Promise.resolve({ outcome: 'accepted' }) })
    act(() => { window.dispatchEvent(ev) })
    expect(ev.defaultPrevented).toBe(true)
    await act(async () => { fireEvent.click(screen.getByRole('button', { name: 'Install app' })) })
    expect(prompt).toHaveBeenCalledTimes(1)
    expect(screen.queryByRole('button', { name: 'Install app' })).toBeNull()
  })
  it('hides the button once the app is installed', () => {
    render(<PwaBar />)
    const ev = Object.assign(new Event('beforeinstallprompt', { cancelable: true }), { prompt: vi.fn(), userChoice: new Promise(() => undefined) })
    act(() => { window.dispatchEvent(ev) })
    expect(screen.getByRole('button', { name: 'Install app' })).toBeInTheDocument()
    act(() => { window.dispatchEvent(new Event('appinstalled')) })
    expect(screen.queryByRole('button', { name: 'Install app' })).toBeNull()
  })
})
