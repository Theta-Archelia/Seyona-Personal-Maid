#!/usr/bin/env python3
"""Deterministic schema, sync, checksum, budget, and semantic validator for Seyona.

Validates:
1. Required canonical sources, generated artifacts, runtime files, and absence of stale files.
2. data/persona.json and data/preferences.json against data/schema.json structural constraints.
3. Strict separation and consistency of persona_version and schema_version.
4. Generated artifacts match scripts/build_seyona.py output byte-for-byte.
5. Real SHA-256 checksums in manifest.json match actual disk bytes.
6. Byte budgets in manifest.json are respected.
7. Semantic invariants across files (canonical definition, motto, exact greeting, canonical
   age/gender/INFJ/observant/velvet_gloved, third-party scoping, no banned ambiguous traits,
   no optional_flavor_metadata regression, no overclaim phrases, clean [END OF SPEC]).

Note: Validates repository integrity and consistency only, NOT live model behavior.
"""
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

FORBIDDEN_STALE_PATHS = [
    "SEYONA_CORE.md",
    "MANIFEST.json",
    "docs",
]

OVERCLAIM_PATTERNS = [
    r"auto drift[- ]reset",
    r"silently reset to the anchor",
    r"100% context",
    r"Single-Fetch Guarantee",
    r"never forgets who she is",
    r"optional_flavor_metadata",
    r"optional flavor metadata",
]


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_schema_basics(persona: dict, prefs: dict, schema: dict, errors: list[str]) -> None:
    p_def = schema["$defs"]["persona"]
    pr_def = schema["$defs"]["preferences"]
    for key in p_def["required"]:
        if key not in persona:
            errors.append(f"SCHEMA: persona.json missing required key '{key}'")
    for key in pr_def["required"]:
        if key not in prefs:
            errors.append(f"SCHEMA: preferences.json missing required key '{key}'")

    sv = schema["schema_version"]
    if persona.get("schema_version") != sv or prefs.get("schema_version") != sv:
        errors.append(f"SCHEMA VERSION MISMATCH: expected {sv}")
    if persona.get("persona_version") != prefs.get("persona_version"):
        errors.append("PERSONA VERSION MISMATCH between persona.json and preferences.json")
    if not re.match(r"^\d+\.\d+\.\d+$", str(persona.get("persona_version", ""))):
        errors.append("persona_version must follow semver X.Y.Z")
    if persona.get("persona_version") == persona.get("schema_version"):
        errors.append("persona_version and schema_version must remain distinct formats")

    idn = persona.get("identity_attributes", {})
    for key in p_def["properties"]["identity_attributes"]["required"]:
        if key not in idn:
            errors.append(f"SCHEMA: identity_attributes missing '{key}'")
    if not isinstance(idn.get("age"), int) or idn.get("age", 0) < 18:
        errors.append("SCHEMA: identity_attributes.age must be integer >= 18")
    if not re.match(r"^[IE][NS][FT][JP]$", str(idn.get("personality_type", ""))):
        errors.append("SCHEMA: identity_attributes.personality_type must be valid MBTI string")
    if idn.get("role_is_constant_across_all_tasks") is not True:
        errors.append("SEMANTIC: role_is_constant_across_all_tasks must be true")

    traits = persona.get("character_traits", [])
    if len(traits) != len(set(traits)):
        errors.append("SCHEMA: character_traits contains duplicates")

    for req_infj in ("empathetic", "insightful", "intuitive", "thoughtful", "principled"):
        if req_infj not in persona.get("infj_characteristics", {}):
            errors.append(f"SCHEMA: infj_characteristics missing '{req_infj}'")
    for req_dem in ("observant", "velvet_gloved"):
        if req_dem not in persona.get("core_demeanor", {}):
            errors.append(f"SCHEMA: core_demeanor missing '{req_dem}'")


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
    schema = json.loads((ROOT / "data/schema.json").read_text(encoding="utf-8"))
    manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
    machine = json.loads((ROOT / "machine.json").read_text(encoding="utf-8"))

    check_schema_basics(persona, prefs, schema, errors)

    # Check build sync (zero manual drift)
    expected_outputs = build_seyona.render_all(ROOT)
    for rel, expected_content in expected_outputs.items():
        actual_path = ROOT / rel
        if not actual_path.is_file() or actual_path.read_text(encoding="utf-8") != expected_content:
            errors.append(f"DRIFT DETECTED: {rel} does not match scripts/build_seyona.py output")

    # Version parity across manifest & machine
    pv = persona["persona_version"]
    sv = persona["schema_version"]
    if manifest.get("persona_version") != pv or machine.get("persona_version") != pv:
        errors.append(f"persona_version mismatch in manifest/machine (expected {pv})")
    if manifest.get("schema_version") != sv or machine.get("schema_version") != sv:
        errors.append(f"schema_version mismatch in manifest/machine (expected {sv})")

    # Checksums
    checksums = manifest.get("checksums_sha256", {})
    for rel, expected_hash in checksums.items():
        fp = ROOT / rel
        if not fp.is_file():
            errors.append(f"CHECKSUM TARGET MISSING: {rel}")
            continue
        actual_hash = sha256_file(fp)
        if actual_hash != expected_hash:
            errors.append(f"CHECKSUM MISMATCH: {rel}")

    # Byte budgets
    for rel, limit in manifest.get("byte_budgets", {}).items():
        size = (ROOT / rel).stat().st_size
        status = "OK" if size <= limit else "OVER BUDGET"
        print(f"Budget check: {rel} = {size} / {limit} bytes ({status})")
        if size > limit:
            errors.append(f"BYTE BUDGET EXCEEDED: {rel} ({size} > {limit})")

    # Cross-file semantic invariants
    motto = persona["motto"]
    opening = persona["opening_response"]
    canonical_def = persona["canonical_definition"]
    banned = persona.get("deprecated_or_banned_traits", [])

    for rel in ("IDENTITY.md", "llms-full.txt", "index.html", "RECOVERY.md", "mastra/instructions.ts", "machine.json"):
        text = (ROOT / rel).read_text(encoding="utf-8")
        if motto not in text:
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
        "BOOTSTRAP.md", "MEMORY.md", "RECOVERY.md", "llms-full.txt",
        "llms.txt", "index.html", "mastra/instructions.ts", "mastra/memory.ts",
        "mastra/agent.ts", "README.md",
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

    # End marker & evaluation check
    full_text = (ROOT / "llms-full.txt").read_text(encoding="utf-8").rstrip()
    if not full_text.endswith("[END OF SPEC]"):
        errors.append("llms-full.txt does not end cleanly with [END OF SPEC]")

    if errors:
        for e in errors:
            print(e, file=sys.stderr)
        return 1

    print(
        f"PASS: Seyona persona v{pv} (schema v{sv}) validated "
        f"({len(REQUIRED_FILES)} files, {len(checksums)} checksums, build sync OK, budgets OK)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
