import { defineConfig, devices } from "@playwright/test";

/**
 * Recording profile for the submission demo. It uses the same isolated
 * synthetic backend as the E2E suite, so no credentials or production flags
 * are needed. The UI labels the data as synthetic throughout.
 */
export default defineConfig({
  testDir: "./e2e",
  testMatch: /demo\.spec\.ts/,
  fullyParallel: false,
  workers: 1,
  timeout: 180_000,
  expect: { timeout: 30_000 },
  reporter: [["list"]],
  outputDir: "../docs/demo/raw",
  use: {
    baseURL: "http://127.0.0.1:5173",
    channel: "chrome",
    viewport: { width: 1440, height: 900 },
    video: { mode: "on", size: { width: 1440, height: 900 } },
    trace: "off",
    screenshot: "off"
  },
  projects: [
    {
      name: "chrome",
      use: { ...devices["Desktop Chrome"], viewport: { width: 1440, height: 900 } }
    }
  ],
  webServer: [
    {
      command: "node scripts/e2e-backend.mjs",
      cwd: ".",
      url: "http://127.0.0.1:8000/api/health",
      reuseExistingServer: false,
      timeout: 120_000
    },
    {
      command: "npm run dev -- --host 127.0.0.1",
      url: "http://127.0.0.1:5173",
      reuseExistingServer: false,
      timeout: 120_000
    }
  ]
});
