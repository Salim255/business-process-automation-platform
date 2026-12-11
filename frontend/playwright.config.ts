import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: "./tests",
  workers: 1,
  fullyParallel: false,
  timeout: 60000,
  use: {
    baseURL: "http://127.0.0.1:4203",
    channel: "chrome",
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
  },
  reporter: [["list"], ["html", { open: "never" }]],
  webServer: [
    {
      command:
        "../backend/.venv/bin/uvicorn app.main:app --app-dir ../backend --host 127.0.0.1 --port 8003",
      url: "http://127.0.0.1:8003/api/v1/health",
      reuseExistingServer: !process.env["CI"],
      timeout: 30000,
    },
    {
      command: "npm start",
      url: "http://127.0.0.1:4203",
      reuseExistingServer: !process.env["CI"],
      timeout: 60000,
    },
  ],
});
