#!/usr/bin/env python3
"""Update docs indexes by appending missing links."""

from __future__ import annotations

import argparse
from pathlib import Path


INDEX_PATHS = {
    "design": "docs/design-docs/index.md",
    "product": "docs/product-specs/index.md",
}


def normalize_link(path: str) -> str:
    return path.replace("\\", "/").lstrip("./")


def main() -> int:
    parser = argparse.ArgumentParser(description="Update docs index")
    parser.add_argument("--doc-type", required=True, choices=sorted(INDEX_PATHS))
    parser.add_argument("--file", required=True, help="Path to document relative to repo root")
    parser.add_argument("--title", default="")
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]
    index_path = root / INDEX_PATHS[args.doc_type]
    if not index_path.exists():
        print(f"[ERROR] missing index file: {index_path.relative_to(root)}")
        return 1

    rel = normalize_link(args.file)
    target = root / rel
    if not target.exists():
        print(f"[ERROR] target document not found: {rel}")
        return 1

    title = args.title.strip()
    if not title:
        first_heading = next((line[2:].strip() for line in target.read_text(encoding="utf-8").splitlines() if line.startswith("# ")), "Document")
        title = first_heading

    index_text = index_path.read_text(encoding="utf-8")
    link_token = f"[{title}]({rel})"
    if link_token in index_text:
        print("[OK] index already contains link")
        return 0

    with index_path.open("a", encoding="utf-8") as handle:
        handle.write(f"\n- {link_token}\n")

    print(f"[OK] appended link to {index_path.relative_to(root)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
