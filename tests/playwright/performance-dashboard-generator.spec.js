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
          verify_total_seconds: 14.8,
          hashing_seconds: 3.1,
          cache_hit_rate: 82.0,
          eval_step_accuracy_seconds: 0.4,
          eval_data_integrity_seconds: 0.2,
          eval_completion_rate_seconds: 0.3,
          eval_semantic_quality_seconds: 0.5,
          eval_performance_governance_seconds: 0.6,
        },
      },
      {
        timestamp: "2026-02-02T12:00:00",
        metrics: {
          verify_total_seconds: 15.2,
          hashing_seconds: 4.0,
          cache_hit_rate: 38.0,
          eval_step_accuracy_seconds: 0.6,
          eval_data_integrity_seconds: 0.3,
          eval_completion_rate_seconds: 0.4,
          eval_semantic_quality_seconds: 0.7,
          eval_performance_governance_seconds: 0.9,
        },
      },
    ],
  };

  fs.writeFileSync(filePath, JSON.stringify(payload, null, 2), "utf8");
}

test("dashboard generator renders chart canvases", async ({ page }) => {
  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), "vo3lkr-playwright-"));
  const historyPath = path.join(tmpDir, "performance_history.json");
  const outputDir = path.join(tmpDir, "output");
  fs.mkdirSync(outputDir, { recursive: true });

  writeSampleHistory(historyPath);

  const python = resolvePython();
  const scriptPath = path.join(repoRoot(), "tools", "generate_performance_dashboard.py");
  const result = spawnSync(python, [scriptPath, "--history", historyPath, "--output", outputDir], {
    stdio: "inherit",
  });

  expect(result.status).toBe(0);

  const outputPath = path.join(outputDir, "performance_dashboard.html");
  expect(fs.existsSync(outputPath)).toBeTruthy();

  await page.goto(pathToFileURL(outputPath).toString());
  await expect(page.locator("h1")).toHaveText(/Performance Dashboard/);
  await expect(page.locator("#verifyChart")).toBeVisible();
  await expect(page.locator("#govChart")).toBeVisible();
  await expect(page.locator("#evalChart")).toBeVisible();
});
