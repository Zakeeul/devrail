import { defineConfig } from '@playwright/test';

const common = {
  headless: process.env.E2E_BROWSER !== 'headed',
  screenshot: 'only-on-failure' as const,
  trace: 'retain-on-failure' as const,
};

export default defineConfig({
  timeout: 60_000,
  expect: { timeout: 10_000 },
  retries: 0,
  workers: 1,
  outputDir: 'reports/results',
  reporter: [
    ['list'],
    ['junit', { outputFile: 'reports/junit.xml' }],
    ['html', { outputFolder: 'reports/html', open: 'never' }],
  ],
  projects: [
    // devrail:projects  /devrail:qa-init writes one entry per repo and layer here, for example:
    // { name: 'api-ui', testDir: './api/ui', use: { ...common, baseURL: process.env.E2E_API_URL } },
  ],
});
