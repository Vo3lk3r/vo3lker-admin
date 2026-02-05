const { test, expect } = require("@playwright/test");
const fs = require("fs");
const os = require("os");
const path = require("path");
const { spawnSync } = require("child_process");
const { pathToFileURL } = require("url");

function repoRoot() {
  return path.resolve(__dirname, "..", "..");
}

function resolvePython() {
  const root = repoRoot();
  const windowsPython = path.join(root, ".venv", "Scripts", "python.exe");
  const posixPython = path.join(root, ".venv", "bin", "python");
  if (fs.existsSync(windowsPython)) {
    return windowsPython;
  }
  if (fs.existsSync(posixPython)) {
    return posixPython;
  }
  return "python";
}

test("autopilot dashboard template renders core elements", async ({ page }) => {
  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), "vo3lkr-playwright-"));
  const outputPath = path.join(tmpDir, "autopilot_dashboard.html");

  const python = resolvePython();
  const scriptPath = path.join(repoRoot(), "tools", "autopilot_dashboard.py");
  const code = [
    "import sys",
    "from pathlib import Path",
    "import tools.autopilot_dashboard as dash",
    `Path(r'${outputPath.replace(/\\/g, "\\\\")}').write_text(dash.AutopilotDashboardHandler.get_dashboard_html(), encoding='utf-8')`,
  ].join("; ");
  const result = spawnSync(python, ["-c", code], { stdio: "inherit" });

  expect(result.status).toBe(0);
  expect(fs.existsSync(outputPath)).toBeTruthy();

  await page.goto(pathToFileURL(outputPath).toString());
  await expect(page.locator("h1")).toHaveText(/Autopilot Dashboard/);
  await expect(page.locator("#status-grid")).toBeAttached();
  await expect(page.locator("#runs-list")).toBeVisible();
  await expect(page.locator("button.refresh-btn")).toBeVisible();
});
