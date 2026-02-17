#!/usr/bin/env node

import fs from "node:fs";
import path from "node:path";
import process from "node:process";

function usage() {
  console.log(
    "Usage: node scripts/ui_run_playwright.mjs [--scenario <file>] [--task <name>] [--out-dir <dir>] [--base-url <url>]",
  );
}

function parseArgs(argv) {
  const args = {
    scenario: "ui_scenarios/smoke.json",
    task: "smoke",
    outDir: "",
    baseUrl: "",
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
    if (token === "--base-url") {
      args.baseUrl = argv[++i];
      continue;
    }
  }
  return args;
}

function writeJson(filePath, payload) {
  fs.writeFileSync(filePath, JSON.stringify(payload, null, 2) + "\n", "utf-8");
}

function isAbsoluteHttpUrl(value) {
  return typeof value === "string" && (value.startsWith("http://") || value.startsWith("https://"));
}

function resolveScenarioUrl(scenarioUrl, baseUrl) {
  if (!baseUrl) {
    return scenarioUrl;
  }

  if (!scenarioUrl || scenarioUrl.startsWith("data:")) {
    return scenarioUrl;
  }

  try {
    if (isAbsoluteHttpUrl(scenarioUrl)) {
      const parsed = new URL(scenarioUrl);
      return new URL(`${parsed.pathname}${parsed.search}${parsed.hash}`, baseUrl).toString();
    }
    return new URL(scenarioUrl, baseUrl).toString();
  } catch {
    return scenarioUrl;
  }
}

async function performAction(page, action) {
  const timeout = Number(action.timeout || 5000);
  if (action.type === "click") {
    await page.click(action.selector);
    return;
  }
  if (action.type === "type") {
    await page.fill(action.selector, action.value || "");
    return;
  }
  if (action.type === "fill") {
    await page.fill(action.selector, action.value || "");
    return;
  }
  if (action.type === "press") {
    if (action.selector) {
      await page.click(action.selector);
    }
    await page.keyboard.press(action.key || "Enter");
    return;
  }
  if (action.type === "select") {
    const values = Array.isArray(action.values) ? action.values : [action.value];
    await page.selectOption(action.selector, values.map((value) => String(value)));
    return;
  }
  if (action.type === "wait") {
    await page.waitForTimeout(Number(action.ms || 500));
    return;
  }
  if (action.type === "waitForText") {
    await page.getByText(action.text).first().waitFor({ timeout });
    return;
  }
  if (action.type === "waitForURL") {
    await page.waitForURL(action.url, { timeout });
    return;
  }
  if (action.type === "waitForResponse") {
    const expectedStatus = action.status ? Number(action.status) : null;
    const contains = String(action.urlContains || "");
    await page.waitForResponse(
      (response) => {
        if (contains && !response.url().includes(contains)) {
          return false;
        }
        if (expectedStatus !== null && response.status() !== expectedStatus) {
          return false;
        }
        return true;
      },
      { timeout },
    );
    return;
  }
  throw new Error(`Unsupported action type: ${action.type}`);
}

async function main() {
  const args = parseArgs(process.argv);
  if (args.help) {
    usage();
    return;
  }

  const root = path.resolve(path.dirname(new URL(import.meta.url).pathname), "..");
  const scenarioPath = path.resolve(root, args.scenario);
  const outDir = args.outDir ? path.resolve(root, args.outDir) : path.resolve(root, ".codex", "artifacts", "ui", args.task);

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
    writeJson(path.join(outDir, "report.json"), skipped);
    console.log(JSON.stringify(skipped, null, 2));
    return;
  }

  const targetUrl = resolveScenarioUrl(scenario.url, args.baseUrl);
  const browser = await playwright.chromium.launch({ headless: true });
  const context = await browser.newContext({
    recordVideo: { dir: outDir },
  });
  const page = await context.newPage();

  const consoleLogs = [];
  const networkLogs = [];
  const navigationLogs = [];
  const stepLogs = [];

  page.on("console", (msg) => {
    consoleLogs.push({ type: msg.type(), text: msg.text(), at: new Date().toISOString() });
  });
  page.on("request", (req) => {
    networkLogs.push({ phase: "request", method: req.method(), url: req.url(), at: new Date().toISOString() });
  });
  page.on("response", (res) => {
    networkLogs.push({ phase: "response", status: res.status(), url: res.url(), at: new Date().toISOString() });
  });
  page.on("framenavigated", (frame) => {
    if (frame === page.mainFrame()) {
      navigationLogs.push({ url: frame.url(), at: new Date().toISOString() });
    }
  });

  const flushArtifacts = async (report) => {
    writeJson(path.join(outDir, "console.json"), consoleLogs);
    writeJson(path.join(outDir, "network.json"), networkLogs);
    writeJson(path.join(outDir, "navigation.json"), navigationLogs);
    writeJson(path.join(outDir, "steps.json"), stepLogs);
    writeJson(path.join(outDir, "report.json"), report);
  };

  const failAndExit = async (payload) => {
    const failureContext = {
      ...payload,
      currentUrl: page.url(),
      scenario: scenarioPath,
      outDir,
      baseUrlOverride: args.baseUrl || null,
      targetUrl,
    };
    await page.screenshot({ path: path.join(outDir, "failure.png"), fullPage: true });
    fs.writeFileSync(path.join(outDir, "failure-dom.html"), await page.content(), "utf-8");
    writeJson(path.join(outDir, "failure-context.json"), failureContext);
    await flushArtifacts({
      skipped: false,
      ok: false,
      reason: payload.reason,
      scenario: scenarioPath,
      outDir,
      targetUrl,
      stepCount: stepLogs.length,
      consoleCount: consoleLogs.length,
      networkCount: networkLogs.length,
      navigationCount: navigationLogs.length,
      failureContextPath: path.join(outDir, "failure-context.json"),
    });
    await context.close();
    await browser.close();
    process.exit(1);
  };

  try {
    await page.goto(targetUrl, { waitUntil: "domcontentloaded" });
    fs.writeFileSync(path.join(outDir, "dom-before.html"), await page.content(), "utf-8");
    await page.screenshot({ path: path.join(outDir, "before.png"), fullPage: true });

    for (let index = 0; index < (scenario.actions || []).length; index += 1) {
      const action = scenario.actions[index];
      const startedAt = Date.now();
      const urlBefore = page.url();
      const baseLog = {
        index,
        type: action.type,
        action,
        urlBefore,
        startedAt: new Date(startedAt).toISOString(),
      };

      try {
        await performAction(page, action);
        const stepDom = `step-${String(index).padStart(2, "0")}-after.html`;
        const stepPng = `step-${String(index).padStart(2, "0")}-after.png`;
        fs.writeFileSync(path.join(outDir, stepDom), await page.content(), "utf-8");
        await page.screenshot({ path: path.join(outDir, stepPng), fullPage: true });

        stepLogs.push({
          ...baseLog,
          status: "ok",
          urlAfter: page.url(),
          durationMs: Date.now() - startedAt,
          artifacts: { dom: stepDom, screenshot: stepPng },
        });
      } catch (error) {
        stepLogs.push({
          ...baseLog,
          status: "error",
          urlAfter: page.url(),
          durationMs: Date.now() - startedAt,
          error: String(error),
        });
        await failAndExit({
          reason: "action_failed",
          actionIndex: index,
          actionType: action.type,
          error: String(error),
        });
      }
    }

    if (scenario.expectText) {
      try {
        await page.getByText(scenario.expectText).first().waitFor({ timeout: Number(scenario.expectTimeout || 5000) });
      } catch (error) {
        await failAndExit({
          reason: "expect_text_failed",
          expectText: scenario.expectText,
          error: String(error),
        });
      }
    }
    if (scenario.expectUrl) {
      try {
        await page.waitForURL(scenario.expectUrl, { timeout: Number(scenario.expectTimeout || 5000) });
      } catch (error) {
        await failAndExit({
          reason: "expect_url_failed",
          expectUrl: scenario.expectUrl,
          error: String(error),
        });
      }
    }

    fs.writeFileSync(path.join(outDir, "dom-after.html"), await page.content(), "utf-8");
    await page.screenshot({ path: path.join(outDir, "after.png"), fullPage: true });

    await flushArtifacts({
      skipped: false,
      ok: true,
      scenario: scenarioPath,
      outDir,
      baseUrlOverride: args.baseUrl || null,
      targetUrl,
      stepCount: stepLogs.length,
      consoleCount: consoleLogs.length,
      networkCount: networkLogs.length,
      navigationCount: navigationLogs.length,
    });

    await context.close();
    await browser.close();

    const report = JSON.parse(fs.readFileSync(path.join(outDir, "report.json"), "utf-8"));
    console.log(JSON.stringify(report, null, 2));
  } catch (error) {
    await failAndExit({
      reason: "unexpected_error",
      error: String(error),
    });
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
