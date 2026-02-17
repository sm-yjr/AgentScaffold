#!/usr/bin/env node

import fs from "node:fs";
import path from "node:path";
import process from "node:process";

function usage() {
  console.log("Usage: node scripts/ui_run_playwright.mjs [--out-dir <dir>] [--task <name>]");
}

function parseArgs(argv) {
  const args = { outDir: "", task: "smoke", help: false };
  for (let i = 2; i < argv.length; i += 1) {
    const token = argv[i];
    if (token === "--help" || token === "-h") {
      args.help = true;
      return args;
    }
    if (token === "--out-dir") {
      args.outDir = argv[++i];
      continue;
    }
    if (token === "--task") {
      args.task = argv[++i];
      continue;
    }
  }
  return args;
}

const args = parseArgs(process.argv);
if (args.help) {
  usage();
  process.exit(0);
}

const root = path.resolve(path.dirname(new URL(import.meta.url).pathname), "..");
const outDir = args.outDir ? path.resolve(root, args.outDir) : path.resolve(root, ".codex", "artifacts", "ui", args.task);
fs.mkdirSync(outDir, { recursive: true });

const payload = {
  tool: "ui_run_playwright",
  status: "not_implemented",
  message: "ui_run_playwright is a compatibility stub in fastapi enhanced.",
  remediation: "Use the Next.js enhanced profile for full browser artifacts or wire an app-specific scenario runner.",
};

fs.writeFileSync(path.join(outDir, "report.json"), JSON.stringify(payload, null, 2) + "\n", "utf-8");
console.log(JSON.stringify(payload, null, 2));
