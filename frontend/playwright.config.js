import { defineConfig } from 'playwright/test';

// The walkthrough: sign in, run, read, download, and check the two claims a unit
// test cannot make — 320 px and keyboard reachability (NFR13.45, NFR13.46).
export default defineConfig({
  testDir: './e2e',
  timeout: 60000,
  use: {
    baseURL: process.env.E2E_BASE_URL || 'http://localhost:5173',
    trace: 'retain-on-failure',
  },
  webServer: process.env.E2E_BASE_URL
    ? undefined
    : {
        command: 'npm run preview -- --port 4173',
        url: 'http://localhost:4173',
        reuseExistingServer: true,
      },
});
