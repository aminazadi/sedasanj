#!/usr/bin/env python3
"""Verify pbx-wiki integrity: frontmatter, empty files, broken relative links."""
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = ["title", "source", "system", "component", "version", "kind", "tags", "last_verified"]
errors = []

for md in ROOT.rglob("*.md"):
    if ".meta" in md.parts:
        continue
    if md.name == "README.md":
        continue
    text = md.read_text(encoding="utf-8")
    if not text.startswith("---"):
        errors.append(f"{md}: missing frontmatter")
        continue
    try:
        fm_text = text.split("---", 2)[1]
        fm = yaml.safe_load(fm_text)
    except Exception as e:
        errors.append(f"{md}: bad frontmatter: {e}")
        continue
    for k in REQUIRED:
        if k not in (fm or {}):
            errors.append(f"{md}: missing field {k}")
    if len(text.strip()) < 80:
        errors.append(f"{md}: nearly empty")
    # broken relative links
    for m in re.finditer(r"\]\(([^)]+)\)", text):
        link = m.group(1)
        if link.startswith("http") or link.startswith("#") or link.startswith("mailto:") or link.startswith("/") or "," in link:
            continue
        if link.lower().endswith((".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".ico", ".bmp")):
            continue
        target = (md.parent / link).resolve()
        if not target.exists():
            errors.append(f"{md}: broken link -> {link}")

if errors:
    print("\n".join(errors[:100]))
    print(f"\nTotal errors: {len(errors)}")
    sys.exit(1)
else:
    print("OK: no issues found")
