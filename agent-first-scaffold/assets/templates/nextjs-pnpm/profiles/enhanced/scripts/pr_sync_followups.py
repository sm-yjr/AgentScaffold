#!/usr/bin/env python3
"""Sync follow-up artifacts and summarize PR review feedback."""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path


def read_optional(path: Path) -> str:
    if not path.exists():
        return ""
    return path.read_text(encoding="utf-8").strip()


def fetch_pr_review_snapshot(root: Path, pr: str) -> tuple[dict[str, object] | None, str]:
    command = ["gh", "pr", "view"]
    if pr:
        command.append(pr)
    command.extend(["--json", "number,title,url,reviews,comments,statusCheckRollup"])
    try:
        result = subprocess.run(command, cwd=str(root), capture_output=True, text=True, check=False)
    except FileNotFoundError:
        return None, "gh CLI not found"
    if result.returncode != 0:
        message = result.stderr.strip() or result.stdout.strip() or "gh pr view failed"
        return None, message
    try:
        return json.loads(result.stdout), ""
    except json.JSONDecodeError:
        return None, "failed to parse gh pr view JSON output"


def build_review_actions(snapshot: dict[str, object] | None, error: str) -> dict[str, object]:
    if snapshot is None:
        return {
            "status": "unavailable",
            "error": error,
            "pr": None,
            "blocking_items": [],
            "failing_checks": [],
            "suggestions": [],
            "open_questions": [],
            "action_items": [
                "Run `gh pr view --json number,title,url,reviews,comments,statusCheckRollup` manually.",
            ],
        }

    reviews = snapshot.get("reviews", []) or []
    comments = snapshot.get("comments", []) or []
    checks = snapshot.get("statusCheckRollup", []) or []

    blocking_items: list[dict[str, str]] = []
    suggestions: list[dict[str, str]] = []
    for review in reviews:
        author = ((review.get("author") or {}).get("login") or "unknown").strip()
        state = str(review.get("state") or "UNKNOWN").upper()
        body = str(review.get("body") or "").strip().replace("\n", " ")
        item = {
            "author": author,
            "state": state,
            "summary": body[:200] or "(no body)",
        }
        if state == "CHANGES_REQUESTED":
            blocking_items.append(item)
        else:
            suggestions.append(item)

    failing_checks: list[dict[str, str]] = []
    for check in checks:
        name = str(check.get("name") or check.get("context") or "unknown-check")
        state = str(check.get("state") or check.get("conclusion") or "UNKNOWN").upper()
        if state in {"SUCCESS", "NEUTRAL", "SKIPPED"}:
            continue
        failing_checks.append({"name": name, "state": state})

    open_questions: list[dict[str, str]] = []
    for comment in comments:
        body = str(comment.get("body") or "").strip().replace("\n", " ")
        if "?" not in body:
            continue
        author = ((comment.get("author") or {}).get("login") or "unknown").strip()
        open_questions.append({"author": author, "summary": body[:200]})

    action_items: list[str] = []
    if blocking_items:
        action_items.append("Address all CHANGES_REQUESTED review items.")
    if failing_checks:
        action_items.append("Triage failing checks with `python3 scripts/ci_triage.py`.")
    if open_questions:
        action_items.append("Reply to open reviewer questions in PR comments.")
    if not action_items:
        action_items.append("No blocking feedback detected; run `python3 scripts/pr_merge.py --report .codex/reports/pr-merge.json`.")

    return {
        "status": "ok",
        "error": "",
        "pr": {
            "number": snapshot.get("number"),
            "title": snapshot.get("title"),
            "url": snapshot.get("url"),
        },
        "blocking_items": blocking_items,
        "failing_checks": failing_checks,
        "suggestions": suggestions,
        "open_questions": open_questions,
        "action_items": action_items,
    }


def render_review_markdown(actions: dict[str, object]) -> str:
    lines = ["# PR Review Follow-ups", ""]

    if actions.get("status") != "ok":
        lines.extend(
            [
                "## Review Snapshot",
                "- Unable to fetch PR review data automatically.",
                f"- Reason: `{actions.get('error', 'unknown error')}`",
                "- Remediation: run `gh pr view --json number,title,url,reviews,comments,statusCheckRollup` manually.",
                "",
                "## Next Actions",
            ]
        )
        lines.extend([f"- {item}" for item in (actions.get("action_items") or [])])
        lines.append("")
        return "\n".join(lines)

    pr = actions.get("pr") or {}
    blocking_items = actions.get("blocking_items") or []
    failing_checks = actions.get("failing_checks") or []
    suggestions = actions.get("suggestions") or []
    open_questions = actions.get("open_questions") or []

    lines.extend(
        [
            "## Review Snapshot",
            f"- PR: [{pr.get('title')}]({pr.get('url')})",
            f"- Number: `{pr.get('number')}`",
            "",
            "## Blocking Items",
        ]
    )
    lines.extend(
        [f"- [{item['state']}] {item['author']}: {item['summary']}" for item in blocking_items]
        or ["- None"]
    )
    lines.extend(["", "## Failing Checks"])
    lines.extend([f"- [{item['state']}] {item['name']}" for item in failing_checks] or ["- None"])
    lines.extend(["", "## Suggestions"])
    lines.extend([f"- [{item['state']}] {item['author']}: {item['summary']}" for item in suggestions] or ["- None"])
    lines.extend(["", "## Open Questions"])
    lines.extend([f"- {item['author']}: {item['summary']}" for item in open_questions] or ["- None"])
    lines.extend(["", "## Next Actions"])
    lines.extend([f"- {item}" for item in (actions.get("action_items") or [])])
    lines.append("")
    return "\n".join(lines)


def write_json(path: Path, payload: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Sync follow-up markdown for PR")
    parser.add_argument("--followup", default=".codex/followups/noncritical-checks.md")
    parser.add_argument("--review-output", default=".codex/followups/review.md")
    parser.add_argument("--review-actions-output", default=".codex/followups/review_actions.json")
    parser.add_argument("--pr", default="", help="PR number or URL; defaults to current branch PR")
    parser.add_argument("--output", default="")
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]
    followup_path = root / args.followup
    followup_content = read_optional(followup_path)
    followup_markdown = ""
    if followup_content:
        followup_markdown = "\n".join(["## Synced Non-Critical Follow-ups", "", followup_content, ""])

    snapshot, error = fetch_pr_review_snapshot(root, args.pr)
    actions = build_review_actions(snapshot, error)
    review_markdown = render_review_markdown(actions)

    review_output = root / args.review_output
    review_output.parent.mkdir(parents=True, exist_ok=True)
    review_output.write_text(review_markdown, encoding="utf-8")

    actions_output = root / args.review_actions_output
    write_json(actions_output, actions)

    merged_sections = [section for section in [followup_markdown, review_markdown.strip()] if section]
    merged = "\n\n".join(merged_sections).strip() + "\n"

    if args.output:
        out = Path(args.output).expanduser().resolve()
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(merged, encoding="utf-8")
        print(f"[OK] wrote {out}")
    else:
        print(merged)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
