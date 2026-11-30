import { defineConfig, devices } from '@playwright/test'

export default defineConfig({
  testDir: './e2e',
  timeout: 40_000,
  use: { baseURL: process.env.AGRIN_E2E_URL || 'http://127.0.0.1:4173' },
  projects: [
    { name: 'Android Chromium emulation', use: { ...devices['Pixel 7'] } },
    ...(process.env.AGRIN_TEST_WEBKIT === '1' ? [
      { name: 'iOS WebKit emulation', use: { ...devices['iPhone 15'] } },
    ] : []),
  ],
})
