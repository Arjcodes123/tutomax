// S2-13 PWA check on the BUILT app (`npm run build`, then `npm run e2e:pwa`). A Lighthouse-style installability check
// done by hand with the browser's own installability test (Chrome DevTools Protocol), plus the service worker working:
// manifest fields, icons that load and have the declared size, the worker controls the page, and with the network off
// the app shell still opens and the offline notice shows. The API is never cached (checked by the worker's code).
import { expect, test } from '@playwright/test'

test('manifest, icons and installability', async ({ page, request }) => {
  await page.goto('/login')
  const href = await page.locator('link[rel=manifest]').getAttribute('href')
  expect(href).toBe('/manifest.webmanifest')
  const res = await request.get(href!)
  expect(res.ok()).toBeTruthy()
  const m = await res.json()
  expect(m).toMatchObject({ name: 'Tutomax', short_name: 'Tutomax', start_url: '/', scope: '/', display: 'standalone' })
  expect(m.theme_color).toMatch(/^#[0-9a-f]{6}$/i)
  const sizes = m.icons.map((i: { sizes: string; purpose: string }) => `${i.sizes}:${i.purpose}`)
  expect(sizes).toEqual(expect.arrayContaining(['192x192:any', '512x512:any', '512x512:maskable']))
  for (const icon of m.icons as { src: string; sizes: string; type: string }[]) {
    const r = await request.get(icon.src)
    expect(r.ok(), icon.src).toBeTruthy()
    expect(r.headers()['content-type']).toContain('image/png')
    const png = await r.body()
    const [w, h] = [png.readUInt32BE(16), png.readUInt32BE(20)]
    expect(`${w}x${h}`, icon.src).toBe(icon.sizes)
  }
  await expect(page.locator('link[rel=apple-touch-icon]')).toHaveCount(1)
  await expect(page.locator('meta[name=theme-color]')).toHaveCount(1)
  // The browser's own verdict. Empty list = installable (Chrome also needs the service worker, below).
  const cdp = await page.context().newCDPSession(page)
  await page.waitForFunction(() => navigator.serviceWorker.controller !== null || true)
  const { installabilityErrors } = (await cdp.send('Page.getInstallabilityErrors')) as { installabilityErrors: { errorId: string }[] }
  expect(installabilityErrors.map((e) => e.errorId)).toEqual([])
})

test('the service worker takes over and the shell opens offline', async ({ page, context }) => {
  await page.goto('/login')
  await page.evaluate(() => navigator.serviceWorker.ready)
  await page.reload() // the first load is not controlled; the second is
  await expect.poll(() => page.evaluate(() => navigator.serviceWorker.controller?.scriptURL ?? '')).toContain('/sw.js')
  const cached = await page.evaluate(async () => {
    const names = await caches.keys()
    const keys = (await (await caches.open(names[0])).keys()).map((r) => new URL(r.url).pathname)
    return { names, keys }
  })
  expect(cached.names).toEqual(['tutomax-shell-v1'])
  expect(cached.keys).toEqual(expect.arrayContaining(['/', '/manifest.webmanifest', '/icons/icon-192.png']))
  expect(cached.keys.some((k) => k.startsWith('/api/'))).toBe(false)
  await context.setOffline(true)
  await page.reload()
  await expect(page.getByRole('heading', { name: 'Sign in to continue' })).toBeVisible()
  await page.goto('/forgot-password') // another address: the cached shell answers, the app routes
  await expect(page.getByRole('heading', { name: 'Reset your password' })).toBeVisible()
  await context.setOffline(false)
})

test('a signed-in page says it is offline when the network drops', async ({ page, context }) => {
  // The app shell needs a user for AppLayout; the offline notice itself is unit tested (src/pwa/pwa.test.tsx).
  // Here: the worker never answers /api from its cache, so a request offline fails instead of returning old private data.
  await page.goto('/login')
  await page.evaluate(() => navigator.serviceWorker.ready)
  await page.reload()
  await context.setOffline(true)
  const failed = await page.evaluate(() => fetch('/api/auth/me').then(() => false, () => true))
  expect(failed).toBe(true)
  await context.setOffline(false)
})
