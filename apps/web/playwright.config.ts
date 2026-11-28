import { defineConfig, devices } from "@playwright/test";
import { BASE_URL, E2E_PROXY_SECRET } from "../../tests/e2e/env";

export default defineConfig({
  testDir: "../../tests/e2e",
  outputDir: "test-results",
  fullyParallel: true,
  workers: 4,
  retries: 0,
  reporter: [["list"]],
  timeout: 60_000,
  expect: { timeout: 10_000 },
  use: {
    baseURL: BASE_URL,
    colorScheme: "light",
    locale: "en-US",
    timezoneId: "Asia/Ho_Chi_Minh",
    trace: "off",
    screenshot: "off",
    video: "off",
  },
  projects: [
    { name: "phone", use: { ...devices["Desktop Chrome"], viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: false } },
    { name: "desktop", use: { ...devices["Desktop Chrome"], viewport: { width: 1280, height: 800 } } },
  ],
  webServer: {
    command: "../../scripts/dev/preview.sh",
    url: `${BASE_URL}/api/health`,
    reuseExistingServer: true,
    timeout: 240_000,
    env: { TRUST_PROXY_SECRET: E2E_PROXY_SECRET },
  },
});
