import { defineConfig } from '@playwright/test';

const python = process.env.TEST_PYTHON || (process.platform === 'win32' ? '.venv/Scripts/python.exe' : '.venv/bin/python');

export default defineConfig({
  testDir: './tests',
  fullyParallel: false,
  workers: 1,
  timeout: 30000,
  use: { baseURL: 'http://127.0.0.1:4174', channel: 'chrome', viewport: { width: 1440, height: 1000 }, trace: 'retain-on-failure' },
  webServer: [
    { command: `"${python}" -m uvicorn app.main:app --app-dir ../backend --host 127.0.0.1 --port 8011`, url: 'http://127.0.0.1:8011/health', env: { JUDGE_MODE: 'stub', STRIPE_MODE: 'stub', OBP_MODE: 'stub' }, reuseExistingServer: false, timeout: 30000 },
    { command: 'npm run dev -- --port 4174 --strictPort', url: 'http://127.0.0.1:4174', env: { API_TARGET: 'http://127.0.0.1:8011' }, reuseExistingServer: false, timeout: 30000 },
  ],
});
