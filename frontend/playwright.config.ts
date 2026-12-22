import { defineConfig, devices } from '@playwright/test'

const API_PORT = 8001
const WEB_PORT = 5174
const defaultPython =
  process.platform === 'win32' ? '.venv\\Scripts\\python.exe' : '.venv/bin/python'
const python = process.env.E2E_PYTHON ?? defaultPython

/**
 * Starts an isolated backend (in-memory persistence + deterministic demo prices)
 * and a Vite dev server pointing at it, so E2E never depends on external APIs.
 */
export default defineConfig({
  testDir: './tests/e2e',
  fullyParallel: false,
  workers: 1,
  retries: process.env.CI ? 1 : 0,
  reporter: [['list'], ['html', { open: 'never' }]],
  use: {
    baseURL: `http://127.0.0.1:${WEB_PORT}`,
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
  },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'] } }],
  webServer: [
    {
      command: `${python} -m uvicorn app.api.main:app --host 127.0.0.1 --port ${API_PORT}`,
      cwd: '../backend',
      url: `http://127.0.0.1:${API_PORT}/health`,
      env: {
        PERSISTENCE_BACKEND: 'memory',
        CORS_ORIGINS: `http://127.0.0.1:${WEB_PORT}`,
      },
      reuseExistingServer: false,
      timeout: 60_000,
    },
    {
      command: `npx vite --host 127.0.0.1 --port ${WEB_PORT}`,
      url: `http://127.0.0.1:${WEB_PORT}`,
      env: { VITE_API_BASE_URL: `http://127.0.0.1:${API_PORT}` },
      reuseExistingServer: false,
      timeout: 60_000,
    },
  ],
})
