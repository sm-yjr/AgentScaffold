#!/usr/bin/env node

import fs from "node:fs";
import path from "node:path";
import process from "node:process";

function usage() {
  console.log(`Usage: node scripts/ui_run_playwright.mjs [--scenario <file>] [--task <name>] [--out-dir <dir>]`);
}

function parseArgs(argv) {
  const args = {
    scenario: "ui_scenarios/smoke.json",
    task: "smoke",
    outDir: "",
  };

  for (let i = 2; i < argv.length; i += 1) {
    const token = argv[i];
    if (token === "--help" || token === "-h") {
      args.help = true;
      return args;
    }
    if (token === "--scenario") {
      args.scenario = argv[++i];
      continue;
    }
    if (token === "--task") {
      args.task = argv[++i];
      continue;
    }
    if (token === "--out-dir") {
      args.outDir = argv[++i];
      continue;
    }
  }
  return args;
}

async function main() {
  const args = parseArgs(process.argv);
  if (args.help) {
    usage();
    return;
  }

  const root = path.resolve(path.dirname(new URL(import.meta.url).pathname), "..");
  const scenarioPath = path.resolve(root, args.scenario);
  const outDir = args.outDir
    ? path.resolve(root, args.outDir)
    : path.resolve(root, ".codex", "artifacts", "ui", args.task);

  if (!fs.existsSync(scenarioPath)) {
    console.error(`[ERROR] scenario not found: ${scenarioPath}`);
    process.exit(1);
  }

  const scenario = JSON.parse(fs.readFileSync(scenarioPath, "utf-8"));
  fs.mkdirSync(outDir, { recursive: true });

  let playwright;
  try {
    playwright = await import("playwright");
  } catch {
    const skipped = {
      skipped: true,
      reason: "playwright dependency missing",
      scenario: scenarioPath,
      outDir,
    };
    fs.writeFileSync(path.join(outDir, "report.json"), JSON.stringify(skipped, null, 2) + "\n");
    console.log(JSON.stringify(skipped, null, 2));
    return;
  }

  const browser = await playwright.chromium.launch({ headless: true });
  const context = await browser.newContext({
    recordVideo: { dir: outDir },
  });
  const page = await context.newPage();

  const consoleLogs = [];
  const networkLogs = [];

  page.on("console", (msg) => {
    consoleLogs.push({ type: msg.type(), text: msg.text() });
  });
  page.on("request", (req) => {
    networkLogs.push({ method: req.method(), url: req.url() });
  });

  await page.goto(scenario.url, { waitUntil: "domcontentloaded" });
  fs.writeFileSync(path.join(outDir, "dom-before.html"), await page.content(), "utf-8");
  await page.screenshot({ path: path.join(outDir, "before.png"), fullPage: true });

  for (const action of scenario.actions || []) {
    if (action.type === "click") {
      await page.click(action.selector);
      continue;
    }
    if (action.type === "type") {
      await page.fill(action.selector, action.value || "");
      continue;
    }
    if (action.type === "wait") {
      await page.waitForTimeout(Number(action.ms || 500));
      continue;
    }
    if (action.type === "waitForText") {
      await page.getByText(action.text).waitFor({ timeout: Number(action.timeout || 5000) });
      continue;
    }
  }

  if (scenario.expectText) {
    await page.getByText(scenario.expectText).first().waitFor({ timeout: 5000 });
  }

  fs.writeFileSync(path.join(outDir, "dom-after.html"), await page.content(), "utf-8");
  await page.screenshot({ path: path.join(outDir, "after.png"), fullPage: true });

  fs.writeFileSync(path.join(outDir, "console.json"), JSON.stringify(consoleLogs, null, 2) + "\n");
  fs.writeFileSync(path.join(outDir, "network.json"), JSON.stringify(networkLogs, null, 2) + "\n");

  await context.close();
  await browser.close();

  const report = {
    skipped: false,
    scenario: scenarioPath,
    outDir,
    consoleCount: consoleLogs.length,
    networkCount: networkLogs.length,
  };
  fs.writeFileSync(path.join(outDir, "report.json"), JSON.stringify(report, null, 2) + "\n");
  console.log(JSON.stringify(report, null, 2));
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
