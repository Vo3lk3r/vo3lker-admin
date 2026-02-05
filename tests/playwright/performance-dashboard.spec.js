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

function writeSampleHistory(filePath) {
  const payload = {
    runs: [
      {
        timestamp: "2026-02-01T12:00:00",
        metrics: {
          verify_total_seconds: 12.3,
          hashing_ratio_percent: 3.2,
          cache_hit_rate: 85.0,
          files_per_second: 120.0,
          eval_seconds: 4.2,
          evaluator_durations: { governance: 1.1 },
        },
      },
      {
        timestamp: "2026-02-02T12:00:00",
        metrics: {
          verify_total_seconds: 13.1,
          hashing_ratio_percent: 4.0,
          cache_hit_rate: 78.0,
          files_per_second: 115.0,
          eval_seconds: 5.1,
          evaluator_durations: { governance: 1.3 },
        },
        governance_violations: ["cache_hit_rate_low"],
        eval_pass_rate: 0.95,
      },
    ],
  };

  fs.writeFileSync(filePath, JSON.stringify(payload, null, 2), "utf8");
}

test("performance dashboard renders core charts", async ({ page }) => {
  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), "vo3lkr-playwright-"));
  const historyPath = path.join(tmpDir, "performance_history.json");
  const outputPath = path.join(tmpDir, "performance_dashboard.html");

  writeSampleHistory(historyPath);

  const python = resolvePython();
  const scriptPath = path.join(repoRoot(), "tools", "performance_dashboard.py");
  const result = spawnSync(
    python,
    [scriptPath, "--history", historyPath, "--output", outputPath],
    { stdio: "inherit" }
  );

  expect(result.status).toBe(0);
  expect(fs.existsSync(outputPath)).toBeTruthy();

  await page.goto(pathToFileURL(outputPath).toString());
  await expect(page.locator("h1")).toHaveText(/Performance Trends Dashboard/);
  await expect(page.locator("#verify-chart")).toBeVisible();
  await expect(page.locator("#hashing-chart")).toBeVisible();
  await expect(page.locator("#cache-chart")).toBeVisible();
  await expect(page.locator("#zscore-chart")).toBeVisible();
});
