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
    result = subprocess.run(command, cwd=str(root), capture_output=True, text=True, check=False)
    if result.returncode != 0:
        message = result.stderr.strip() or result.stdout.strip() or "gh pr view failed"
        return None, message
    try:
        return json.loads(result.stdout), ""
    except json.JSONDecodeError:
        return None, "failed to parse gh pr view JSON output"


def render_review_markdown(snapshot: dict[str, object] | None, error: str) -> str:
    lines = ["# PR Review Follow-ups", ""]

    if snapshot is None:
        lines.extend(
            [
                "## Review Snapshot",
                "- Unable to fetch PR review data automatically.",
                f"- Reason: `{error}`",
                "- Remediation: run `gh pr view --json number,title,url,reviews,comments,statusCheckRollup` manually.",
                "",
            ]
        )
        return "\n".join(lines)

    reviews = snapshot.get("reviews", []) or []
    comments = snapshot.get("comments", []) or []
    checks = snapshot.get("statusCheckRollup", []) or []

    requested_changes: list[str] = []
    non_blocking: list[str] = []
    for review in reviews:
        author = ((review.get("author") or {}).get("login") or "unknown").strip()
        state = str(review.get("state") or "UNKNOWN")
        body = str(review.get("body") or "").strip().replace("\n", " ")
        note = f"- [{state}] {author}: {body[:200] or '(no body)'}"
        if state.upper() == "CHANGES_REQUESTED":
            requested_changes.append(note)
        else:
            non_blocking.append(note)

    failing_checks: list[str] = []
    for check in checks:
        name = str(check.get("name") or check.get("context") or "unknown-check")
        state = str(check.get("state") or check.get("conclusion") or "UNKNOWN")
        if state.upper() not in {"SUCCESS", "NEUTRAL", "SKIPPED"}:
            failing_checks.append(f"- [{state}] {name}")

    question_like_comments: list[str] = []
    for comment in comments:
        body = str(comment.get("body") or "").strip().replace("\n", " ")
        if "?" not in body:
            continue
        author = ((comment.get("author") or {}).get("login") or "unknown").strip()
        question_like_comments.append(f"- {author}: {body[:200]}")

    lines.extend(
        [
            "## Review Snapshot",
            f"- PR: [{snapshot.get('title')}]({snapshot.get('url')})",
            f"- Number: `{snapshot.get('number')}`",
            "",
            "## Blocking Items",
        ]
    )
    lines.extend(requested_changes or ["- None"])
    lines.extend(["", "## Failing Checks"])
    lines.extend(failing_checks or ["- None"])
    lines.extend(["", "## Suggestions"])
    lines.extend(non_blocking or ["- None"])
    lines.extend(["", "## Open Questions"])
    lines.extend(question_like_comments or ["- None"])
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Sync follow-up markdown for PR")
    parser.add_argument("--followup", default=".codex/followups/noncritical-checks.md")
    parser.add_argument("--review-output", default=".codex/followups/review.md")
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
    review_markdown = render_review_markdown(snapshot, error)

    review_output = root / args.review_output
    review_output.parent.mkdir(parents=True, exist_ok=True)
    review_output.write_text(review_markdown, encoding="utf-8")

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
