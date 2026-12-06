// node e2e/support/run.mjs seed|empty|pwa [playwright args]  (sets the mode on every OS, then runs Playwright)
import { spawnSync } from 'node:child_process'
const [mode = 'empty', ...rest] = process.argv.slice(2)
const r = spawnSync('npx', ['playwright', 'test', '-c', 'e2e/playwright.config.ts', ...rest], {
  stdio: 'inherit', shell: true, env: { ...process.env, E2E_MODE: mode },
})
process.exit(r.status ?? 1)
