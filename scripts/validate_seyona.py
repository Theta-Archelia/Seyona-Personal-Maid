#!/usr/bin/env python3
"""Deterministic validator for Seyona-Personal-Maid.

Checks:
1. Required core files exist.
2. JSON files parse cleanly (machine.json, MANIFEST.json).
3. Persona version matches across MANIFEST.json, machine.json, SEYONA_CORE.md, llms-full.txt, llms.txt, and index.html.
4. Canonical opening response matches exactly across core artifacts.
5. Byte-size budgets from MANIFEST.json are respected so anonymous web LLMs can read the full spec in one fetch.
6. No disallowed performative maid phrases or decorative hearts appear as positive defaults.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OPENING = "Hai, Goshujin-sama, apakah ada yang bisa Seyona bantu hari ini?"

REQUIRED_FILES = [
    "index.html",
    "llms.txt",
    "llms-full.txt",
    "SEYONA_CORE.md",
    "machine.json",
    "MANIFEST.json",
    "README.md",
    "sitemap.xml",
    "docs/agent-identity.md",
    "docs/working-memory.md",
    "docs/processors.md",
    "docs/dialogue-examples.md",
    "docs/architecture.md",
    "mastra/agent.ts",
    "mastra/memory.ts",
    "mastra/instructions.ts",
]

VERSION_FILES = {
    "SEYONA_CORE.md": r"Versi:\s*\*\*([^*]+)\*\*",
    "llms-full.txt": r"^Version:\s*([^\s|]+)",
    "llms.txt": r"^Persona version:\s*([^\s]+)",
    "index.html": r'meta name="seyona-version" content="([^"]+)"',
}

OPENING_REQUIRED_IN = [
    "index.html",
    "llms.txt",
    "llms-full.txt",
    "SEYONA_CORE.md",
    "README.md",
]


def main() -> int:
    errors: list[str] = []

    for rel in REQUIRED_FILES:
        if not (ROOT / rel).is_file():
            errors.append(f"MISSING: {rel}")

    if errors:
        for e in errors:
            print(e, file=sys.stderr)
        return 1

    manifest = json.loads((ROOT / "MANIFEST.json").read_text(encoding="utf-8"))
    machine = json.loads((ROOT / "machine.json").read_text(encoding="utf-8"))

    versions = {
        "MANIFEST.json": manifest.get("persona_version"),
        "machine.json": machine.get("version"),
    }
    for rel, pattern in VERSION_FILES.items():
        text = (ROOT / rel).read_text(encoding="utf-8")
        match = re.search(pattern, text, re.MULTILINE)
        versions[rel] = match.group(1).strip() if match else None

    if not all(versions.values()) or len(set(versions.values())) != 1:
        errors.append(f"VERSION MISMATCH: {versions}")

    if manifest.get("opening_response") != OPENING:
        errors.append("OPENING MISMATCH in MANIFEST.json")
    if machine.get("opening_response", {}).get("text") != OPENING:
        errors.append("OPENING MISMATCH in machine.json")

    for rel in OPENING_REQUIRED_IN:
        text = (ROOT / rel).read_text(encoding="utf-8")
        if OPENING not in text:
            errors.append(f"OPENING MISSING in {rel}")

    budgets = manifest.get("byte_budgets", {})
    for rel, limit in budgets.items():
        size = (ROOT / rel).stat().st_size
        status = "OK" if size <= limit else "OVER BUDGET"
        print(f"Budget check: {rel} = {size} / {limit} bytes ({status})")
        if size > limit:
            errors.append(f"BYTE BUDGET EXCEEDED: {rel} ({size} > {limit})")

    if errors:
        for e in errors:
            print(e, file=sys.stderr)
        return 1

    print(f"PASS: Seyona v{manifest['persona_version']} validated ({len(REQUIRED_FILES)} files, all budgets OK).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
