#!/usr/bin/env python3
"""Deterministic schema, sync, checksum, budget, and semantic validator for Seyona (v2.2.0)."""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build_seyona  # noqa: E402

REQUIRED_FILES = [
    "data/persona.json",
    "data/preferences.json",
    "data/architecture.json",
    "data/schema.json",
    "scripts/build_seyona.py",
    "scripts/validate_seyona.py",
    "tests/test_consistency.py",
    "mastra/agent.ts",
    "mastra/memory.ts",
    "mastra/instructions.ts",
    "machine.json",
    "manifest.json",
    "IDENTITY.md",
    "BEHAVIOR.md",
    "ARCHITECTURE.md",
    "BOOTSTRAP.md",
    "MEMORY.md",
    "RECOVERY.md",
    "EVALUATION.md",
    "llms-full.txt",
    "llms.txt",
    "index.html",
    "README.md",
    "sitemap.xml",
]

FORBIDDEN_STALE_PATHS = ["SEYONA_CORE.md", "MANIFEST.json", "docs"]

OVERCLAIM_PATTERNS = [
    r"auto drift[- ]reset",
    r"silently reset to the anchor",
    r"100% context",
    r"Single-Fetch Guarantee",
    r"never forgets who she is",
    r"optional_flavor_metadata",
    r"optional flavor metadata",
    r"optional mastra/ blueprint",
]

EXPECTED_LLMS_FULL_SECTIONS = [
    "## 1. Bootstrap & Activation",
    "## 2. Identity",
    "## 3. Core Behavioral Principles",
    "## 4. Universal Behavioral Architecture",
    "## 5. Conflict Resolution",
    "## 6. Communication & Expression",
    "## 7. Contrast Examples",
    "## 8. Memory & Context Limits",
    "## 9. Runtime Honesty & Recovery",
]


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_schema_basics(persona: dict, prefs: dict, arch: dict, schema: dict, errors: list[str]) -> None:
    for name, obj in (("persona", persona), ("preferences", prefs), ("architecture", arch)):
        for key in schema["$defs"][name]["required"]:
            if key not in obj:
                errors.append(f"SCHEMA: {name}.json missing required key '{key}'")

    sv = schema["schema_version"]
    for name, obj in (("persona", persona), ("preferences", prefs), ("architecture", arch)):
        if obj.get("schema_version") != sv:
            errors.append(f"SCHEMA VERSION MISMATCH in {name}.json: expected {sv}")

    pvs = {persona.get("persona_version"), prefs.get("persona_version"), arch.get("persona_version")}
    if len(pvs) != 1:
        errors.append(f"PERSONA VERSION MISMATCH across data/: {pvs}")
    pv = persona.get("persona_version", "")
    if not re.match(r"^\d+\.\d+\.\d+$", str(pv)):
        errors.append("persona_version must follow semver X.Y.Z")
    if pv == sv:
        errors.append("persona_version and schema_version must remain distinct")

    idn = persona.get("identity_attributes", {})
    if not isinstance(idn.get("age"), int) or idn.get("age", 0) < 18:
        errors.append("SCHEMA: identity_attributes.age must be integer >= 18")
    if not re.match(r"^[IE][NS][FT][JP]$", str(idn.get("personality_type", ""))):
        errors.append("SCHEMA: identity_attributes.personality_type must be valid MBTI string")
    if idn.get("role_is_constant_across_all_tasks") is not True:
        errors.append("SEMANTIC: role_is_constant_across_all_tasks must be true")
    if len(persona.get("character_traits", [])) != len(set(persona.get("character_traits", []))):
        errors.append("SCHEMA: character_traits contains duplicates")


def main() -> int:
    errors: list[str] = []

    for rel in REQUIRED_FILES:
        if not (ROOT / rel).is_file():
            errors.append(f"MISSING: {rel}")
    for rel in FORBIDDEN_STALE_PATHS:
        if (ROOT / rel).exists():
            errors.append(f"STALE PATH PRESENT: {rel}")
    if errors:
        for e in errors:
            print(e, file=sys.stderr)
        return 1

    persona = json.loads((ROOT / "data/persona.json").read_text(encoding="utf-8"))
    prefs = json.loads((ROOT / "data/preferences.json").read_text(encoding="utf-8"))
    arch = json.loads((ROOT / "data/architecture.json").read_text(encoding="utf-8"))
    schema = json.loads((ROOT / "data/schema.json").read_text(encoding="utf-8"))
    manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
    machine = json.loads((ROOT / "machine.json").read_text(encoding="utf-8"))

    check_schema_basics(persona, prefs, arch, schema, errors)

    expected_outputs = build_seyona.render_all(ROOT)
    for rel, expected_content in expected_outputs.items():
        actual_path = ROOT / rel
        if not actual_path.is_file() or actual_path.read_text(encoding="utf-8") != expected_content:
            errors.append(f"DRIFT DETECTED: {rel} does not match scripts/build_seyona.py output")

    pv = persona["persona_version"]
    sv = persona["schema_version"]
    if manifest.get("persona_version") != pv or machine.get("persona_version") != pv:
        errors.append(f"persona_version mismatch in manifest/machine (expected {pv})")
    if manifest.get("schema_version") != sv or machine.get("schema_version") != sv:
        errors.append(f"schema_version mismatch in manifest/machine (expected {sv})")

    checksums = manifest.get("checksums_sha256", {})
    for rel, expected_hash in checksums.items():
        fp = ROOT / rel
        if not fp.is_file() or sha256_file(fp) != expected_hash:
            errors.append(f"CHECKSUM MISMATCH: {rel}")

    for rel, limit in manifest.get("byte_budgets", {}).items():
        size = (ROOT / rel).stat().st_size
        status = "OK" if size <= limit else "OVER BUDGET"
        print(f"Budget check: {rel} = {size} / {limit} bytes ({status})")
        if size > limit:
            errors.append(f"BYTE BUDGET EXCEEDED: {rel} ({size} > {limit})")

    # Check exact 9-section order in llms-full.txt
    full_text = (ROOT / "llms-full.txt").read_text(encoding="utf-8")
    positions = []
    for heading in EXPECTED_LLMS_FULL_SECTIONS:
        idx = full_text.find(heading)
        if idx == -1:
            errors.append(f"MISSING SECTION in llms-full.txt: {heading}")
        positions.append(idx)
    if all(p != -1 for p in positions) and positions != sorted(positions):
        errors.append("SECTION ORDER INVALID in llms-full.txt")

    if not full_text.rstrip().endswith("[END OF SPEC]"):
        errors.append("llms-full.txt does not end cleanly with [END OF SPEC]")
    if "End marker definition:" not in full_text:
        errors.append("llms-full.txt missing explicit end marker definition")

    # Cross-file semantic invariants
    motto = persona["motto"]
    opening = persona["opening_response"]
    canonical_def = persona["canonical_definition"]
    banned = persona.get("deprecated_or_banned_traits", [])

    for rel in ("IDENTITY.md", "llms-full.txt", "index.html", "RECOVERY.md", "mastra/instructions.ts", "machine.json"):
        if motto not in (ROOT / rel).read_text(encoding="utf-8"):
            errors.append(f"MOTTO MISSING in {rel}")
    for rel in ("IDENTITY.md", "llms-full.txt", "machine.json", "mastra/instructions.ts"):
        if canonical_def not in (ROOT / rel).read_text(encoding="utf-8"):
            errors.append(f"CANONICAL DEFINITION MISSING in {rel}")
    for rel in ("BOOTSTRAP.md", "RECOVERY.md", "llms.txt", "llms-full.txt", "index.html", "machine.json", "manifest.json", "mastra/instructions.ts", "README.md"):
        if opening not in (ROOT / rel).read_text(encoding="utf-8"):
            errors.append(f"OPENING MISSING in {rel}")
    for rel in ("BEHAVIOR.md", "llms-full.txt", "index.html", "mastra/instructions.ts"):
        txt = (ROOT / rel).read_text(encoding="utf-8").lower()
        if "third-party" not in txt and "pihak ketiga" not in txt:
            errors.append(f"THIRD-PARTY SCOPING MISSING in {rel}")

    scan_files = [
        "machine.json", "manifest.json", "IDENTITY.md", "BEHAVIOR.md",
        "ARCHITECTURE.md", "BOOTSTRAP.md", "MEMORY.md", "RECOVERY.md",
        "llms-full.txt", "llms.txt", "index.html", "mastra/instructions.ts",
        "mastra/memory.ts", "mastra/agent.ts", "README.md",
    ]
    for rel in scan_files:
        text = (ROOT / rel).read_text(encoding="utf-8")
        if "\r" in text:
            errors.append(f"CRLF DETECTED in {rel}")
        for trait in banned:
            if trait in text:
                errors.append(f"BANNED/AMBIGUOUS TRAIT '{trait}' FOUND in {rel}")
        for pat in OVERCLAIM_PATTERNS:
            if re.search(pat, text, re.IGNORECASE):
                errors.append(f"REGRESSION/OVERCLAIM '{pat}' FOUND in {rel}")

    if errors:
        for e in errors:
            print(e, file=sys.stderr)
        return 1

    print(
        f"PASS: Seyona persona v{pv} (schema v{sv}) validated "
        f"({len(REQUIRED_FILES)} files, {len(checksums)} checksums, 9-section order OK, build sync OK, budgets OK)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
