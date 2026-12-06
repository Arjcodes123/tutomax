import { defineConfig } from '@playwright/test'
import { existsSync } from 'node:fs'

// Own config for the end-to-end suite (S2-24). Run from app/frontend: `npm run e2e` (demo path on an empty database,
// three viewports) or `npm run e2e:conformance` (wireframe conformance on the seeded database).
// Browser: Playwright's own download if present; otherwise the headless Chromium already on this machine
// (E2E_CHROME overrides). The versions differ, but the protocol is the same.
const WEB = process.env.E2E_WEB_PORT ?? '5892'
const mode = process.env.E2E_MODE ?? 'empty'

function chromePath(): string | undefined {
  if (process.env.E2E_CHROME) return process.env.E2E_CHROME
  const root = `${process.env.LOCALAPPDATA ?? ''}/ms-playwright`
  for (const v of ['1255', '1228', '1223']) {
    const p = `${root}/chromium_headless_shell-${v}/chrome-headless-shell-win64/chrome-headless-shell.exe`
    if (existsSync(p)) return v === '1255' ? undefined : p
  }
  return undefined
}

export const VIEWPORTS = {
  laptop: { width: 1280, height: 800 },
  tablet: { width: 768, height: 1024 },
  mobile: { width: 360, height: 740 },
} as const

export default defineConfig({
  testDir: '.',
  testMatch: process.env.E2E_SPEC ? process.env.E2E_SPEC : mode === 'seed' ? 'conformance.spec.ts' : mode === 'pwa' ? 'pwa.spec.ts' : 'demo-path.spec.ts',
  outputDir: `${process.env.E2E_RUN_DIR ?? './.run'}/results`,
  timeout: 180_000,
  expect: { timeout: 15_000 },
  workers: 1,
  fullyParallel: false,
  reporter: [['list']],
  use: {
    baseURL: mode === 'pwa' ? 'http://localhost:5893' : `http://localhost:${WEB}`,
    launchOptions: { executablePath: chromePath(), args: ['--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE localhost, EXCLUDE 127.0.0.1'] },
    serviceWorkers: 'allow',
  },
  projects: (Object.keys(VIEWPORTS) as (keyof typeof VIEWPORTS)[]).filter((n) => mode !== 'pwa' || n === 'laptop').map((name) => ({
    name,
    use: { viewport: VIEWPORTS[name], isMobile: name === 'mobile', hasTouch: name === 'mobile' },
  })),
  webServer: mode === 'pwa' ? {
    // S2-13: the BUILT app (run `npm run build` first); a service worker is only registered in a production build
    command: 'node node_modules/vite/bin/vite.js preview --strictPort --port 5893',
    cwd: '..',
    url: 'http://localhost:5893/login',
    reuseExistingServer: false,
    timeout: 60_000,
  } : {
    command: 'node support/stack.mjs',
    url: `http://localhost:${WEB}/login`,
    reuseExistingServer: false,
    timeout: 180_000,
    env: { E2E_MODE: mode },
  },
})
