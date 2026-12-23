#!/usr/bin/env python3
"""Deterministic repository validator for Seyona-Personal-Maid (v2.0.0).

Checks:
1. Required files exist and stale v1.0.0 files are absent.
2. manifest.json and machine.json parse cleanly.
3. Persona version matches across manifest, machine, core markdown files, llms.txt, llms-full.txt, and index.html.
4. Canonical opening greeting matches exactly across required artifacts.
5. SHA-256 checksums recorded in manifest.json match actual file bytes.
6. Byte budgets in manifest.json are respected.
7. Overclaiming memory/drift phrases do not reappear in core runtime specs.
8. llms-full.txt ends cleanly with [END OF SPEC].

Note: This validates repository integrity only. It does not prove live model behavior.
"""
from __future__ import annotations

import hashlib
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
    "manifest.json",
    "machine.json",
    "README.md",
    "sitemap.xml",
    "BOOTSTRAP.md",
    "IDENTITY.md",
    "BEHAVIOR.md",
    "MEMORY.md",
    "RECOVERY.md",
    "EVALUATION.md",
    "mastra/agent.ts",
    "mastra/memory.ts",
    "mastra/instructions.ts",
]

FORBIDDEN_STALE_FILES = [
    "SEYONA_CORE.md",
    "MANIFEST.json",
    "docs",
]

VERSION_PATTERNS = {
    "llms-full.txt": r"^Version:\s*([^\s|]+)",
    "llms.txt": r"^Version:\s*([^\s|]+)",
    "BOOTSTRAP.md": r"^Version:\s*`([^`]+)`",
    "IDENTITY.md": r"^Version:\s*`([^`]+)`",
    "BEHAVIOR.md": r"^Version:\s*`([^`]+)`",
    "MEMORY.md": r"^Version:\s*`([^`]+)`",
    "RECOVERY.md": r"^Version:\s*`([^`]+)`",
    "EVALUATION.md": r"^Version:\s*`([^`]+)`",
    "index.html": r'meta name="seyona-version" content="([^"]+)"',
}

OPENING_REQUIRED_IN = [
    "index.html",
    "llms.txt",
    "llms-full.txt",
    "BOOTSTRAP.md",
    "RECOVERY.md",
    "README.md",
]

OVERCLAIM_PATTERNS = [
    r"auto drift[- ]reset",
    r"silently reset to the anchor",
    r"100% context",
    r"Single-Fetch Guarantee",
    r"never forgets who she is",
]


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    errors: list[str] = []

    for rel in REQUIRED_FILES:
        if not (ROOT / rel).is_file():
            errors.append(f"MISSING: {rel}")

    for rel in FORBIDDEN_STALE_FILES:
        if (ROOT / rel).exists():
            errors.append(f"STALE FILE PRESENT: {rel}")

    if errors:
        for e in errors:
            print(e, file=sys.stderr)
        return 1

    manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
    machine = json.loads((ROOT / "machine.json").read_text(encoding="utf-8"))

    versions: dict[str, str | None] = {
        "manifest.json": manifest.get("persona_version"),
        "machine.json": machine.get("version"),
    }
    for rel, pattern in VERSION_PATTERNS.items():
        text = (ROOT / rel).read_text(encoding="utf-8")
        m = re.search(pattern, text, re.MULTILINE)
        versions[rel] = m.group(1).strip() if m else None

    if not all(versions.values()) or len(set(versions.values())) != 1:
        errors.append(f"VERSION MISMATCH: {versions}")

    if manifest.get("opening_response") != OPENING:
        errors.append("OPENING MISMATCH in manifest.json")
    if machine.get("opening_response", {}).get("text") != OPENING:
        errors.append("OPENING MISMATCH in machine.json")

    for rel in OPENING_REQUIRED_IN:
        if OPENING not in (ROOT / rel).read_text(encoding="utf-8"):
            errors.append(f"OPENING MISSING in {rel}")

    # Verify real SHA-256 checksums
    checksums = manifest.get("checksums_sha256", {})
    if not checksums:
        errors.append("manifest.json missing checksums_sha256")
    for rel, expected_hash in checksums.items():
        fp = ROOT / rel
        if not fp.is_file():
            errors.append(f"CHECKSUM TARGET MISSING: {rel}")
            continue
        actual_hash = sha256_file(fp)
        if actual_hash != expected_hash:
            errors.append(f"CHECKSUM MISMATCH: {rel} (expected {expected_hash}, got {actual_hash})")

    # Verify byte budgets
    budgets = manifest.get("byte_budgets", {})
    for rel, limit in budgets.items():
        size = (ROOT / rel).stat().st_size
        status = "OK" if size <= limit else "OVER BUDGET"
        print(f"Budget check: {rel} = {size} / {limit} bytes ({status})")
        if size > limit:
            errors.append(f"BYTE BUDGET EXCEEDED: {rel} ({size} > {limit})")

    # Check for forbidden overclaim phrases in active specs
    for rel in ("llms-full.txt", "llms.txt", "BOOTSTRAP.md", "MEMORY.md", "index.html"):
        text = (ROOT / rel).read_text(encoding="utf-8")
        for pat in OVERCLAIM_PATTERNS:
            if re.search(pat, text, re.IGNORECASE):
                errors.append(f"OVERCLAIM FOUND in {rel}: matches /{pat}/")

    full_text = (ROOT / "llms-full.txt").read_text(encoding="utf-8").rstrip()
    if not full_text.endswith("[END OF SPEC]"):
        errors.append("llms-full.txt does not end with [END OF SPEC]")

    if errors:
        for e in errors:
            print(e, file=sys.stderr)
        return 1

    print(
        f"PASS: Seyona v{manifest['persona_version']} validated "
        f"({len(REQUIRED_FILES)} files, {len(checksums)} checksums verified, all budgets OK)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
