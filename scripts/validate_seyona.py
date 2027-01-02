#!/usr/bin/env python3
"""Deterministic schema, sync, checksum, budget, link, and semantic validator for Seyona (v2.4.0)."""
from __future__ import annotations

import hashlib
import html
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build_seyona  # noqa: E402

REQUIRED_FILES = [
    ".gitattributes",
    ".nojekyll",
    "robots.txt",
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
    "mastra/package.json",
    "mastra/tsconfig.json",
    "mastra/README.md",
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

EXPECTED_MEMORY_LAYERS = [
    "permanent_identity",
    "user_facts_and_preferences",
    "active_session_context",
]

HEART_OR_EMOJI_RE = re.compile(r"[\u2661\u2665\u2764\U0001F300-\U0001FAFF]")


def _read_utf8_raw(path: Path) -> str:
    return path.read_bytes().decode("utf-8")


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_json_strict(path: Path) -> Any:
    return build_seyona.load_json_strict(path)


def _matches_type(value: Any, expected: str) -> bool:
    if expected == "object":
        return isinstance(value, dict)
    if expected == "array":
        return isinstance(value, list)
    if expected == "string":
        return isinstance(value, str)
    if expected == "boolean":
        return isinstance(value, bool)
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected == "null":
        return value is None
    raise ValueError(f"Unsupported JSON Schema type: {expected}")


def validate_json_schema(
    value: Any,
    node: dict[str, Any],
    root_schema: dict[str, Any],
    path: str,
    errors: list[str],
) -> None:
    if "$ref" in node:
        ref = node["$ref"]
        if not ref.startswith("#/$defs/"):
            errors.append(f"SCHEMA: unsupported $ref '{ref}' at {path}")
            return
        def_name = ref.split("/", 2)[2]
        if def_name not in root_schema.get("$defs", {}):
            errors.append(f"SCHEMA: unresolved $ref '{ref}' at {path}")
            return
        validate_json_schema(value, root_schema["$defs"][def_name], root_schema, path, errors)
        return

    if "type" in node and not _matches_type(value, node["type"]):
        errors.append(f"SCHEMA: {path} expected type '{node['type']}', got {type(value).__name__}")
        return

    if "const" in node and (value != node["const"] or type(value) is not type(node["const"])):
        errors.append(f"SCHEMA: {path} expected const {node['const']!r}, got {value!r}")

    if "enum" in node and not any(value == opt and type(value) is type(opt) for opt in node["enum"]):
        errors.append(f"SCHEMA: {path} value {value!r} not in enum {node['enum']!r}")

    if isinstance(value, str):
        if "minLength" in node and len(value) < node["minLength"]:
            errors.append(f"SCHEMA: {path} shorter than minLength {node['minLength']}")
        if "pattern" in node and not re.search(node["pattern"], value):
            errors.append(f"SCHEMA: {path} value {value!r} does not match pattern {node['pattern']!r}")

    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in node and value < node["minimum"]:
            errors.append(f"SCHEMA: {path} value {value} < minimum {node['minimum']}")
        if "maximum" in node and value > node["maximum"]:
            errors.append(f"SCHEMA: {path} value {value} > maximum {node['maximum']}")

    if isinstance(value, list):
        if "minItems" in node and len(value) < node["minItems"]:
            errors.append(f"SCHEMA: {path} length {len(value)} < minItems {node['minItems']}")
        if "maxItems" in node and len(value) > node["maxItems"]:
            errors.append(f"SCHEMA: {path} length {len(value)} > maxItems {node['maxItems']}")
        if node.get("uniqueItems"):
            seen: list[str] = []
            for item in value:
                sig = json.dumps(item, sort_keys=True, ensure_ascii=False)
                if sig in seen:
                    errors.append(f"SCHEMA: {path} contains duplicate item {item!r}")
                seen.append(sig)
        if "items" in node:
            for idx, item in enumerate(value):
                validate_json_schema(item, node["items"], root_schema, f"{path}[{idx}]", errors)

    if isinstance(value, dict):
        if "minProperties" in node and len(value) < node["minProperties"]:
            errors.append(f"SCHEMA: {path} has {len(value)} properties < minProperties {node['minProperties']}")
        if "propertyNames" in node:
            for key in value:
                validate_json_schema(key, node["propertyNames"], root_schema, f"{path}.<key:{key}>", errors)
        for req in node.get("required", []):
            if req not in value:
                errors.append(f"SCHEMA: {path} missing required property '{req}'")
        props = node.get("properties", {})
        addl = node.get("additionalProperties", True)
        for key, prop_val in value.items():
            sub_path = f"{path}.{key}"
            if key in props:
                validate_json_schema(prop_val, props[key], root_schema, sub_path, errors)
            elif addl is False:
                errors.append(f"SCHEMA: {path} has unexpected additional property '{key}'")
            elif isinstance(addl, dict):
                validate_json_schema(prop_val, addl, root_schema, sub_path, errors)


def _assert_unique_keys(items: list[dict], field: str, label: str, errors: list[str]) -> None:
    vals = [item.get(field) for item in items]
    if len(vals) != len(set(vals)):
        errors.append(f"SEMANTIC: duplicate '{field}' values in {label}: {vals}")


def _check_safe_local_file(root: Path, rel: str, source: str, errors: list[str]) -> None:
    clean = rel.split("#", 1)[0].split("?", 1)[0]
    if not clean:
        return
    resolved = (root / clean).resolve()
    try:
        resolved.relative_to(root.resolve())
    except ValueError:
        errors.append(f"PATH TRAVERSAL in {source}: {rel}")
        return
    if not resolved.is_file():
        errors.append(f"BROKEN LINK in {source}: {rel}")


def check_schema_and_semantics(
    persona: dict,
    prefs: dict,
    arch: dict,
    manifest: dict,
    machine: dict,
    schema: dict,
    errors: list[str],
) -> None:
    for name, obj in (
        ("persona", persona),
        ("preferences", prefs),
        ("architecture", arch),
        ("machine", machine),
        ("manifest", manifest),
    ):
        validate_json_schema(obj, {"$ref": f"#/$defs/{name}"}, schema, f"{name}.json", errors)

    # Optional cross-check with third-party jsonschema if installed in the environment
    try:
        import jsonschema  # type: ignore
    except ImportError:
        pass
    else:
        for name, obj in (
            ("persona", persona),
            ("preferences", prefs),
            ("architecture", arch),
            ("machine", machine),
            ("manifest", manifest),
        ):
            sub_schema = {
                "$schema": schema["$schema"],
                "$defs": schema["$defs"],
                "$ref": f"#/$defs/{name}",
            }
            for err in jsonschema.Draft202012Validator(sub_schema).iter_errors(obj):
                errors.append(f"JSONSCHEMA ({name}): {err.message}")

    sv = schema["schema_version"]
    for name, obj in (("persona", persona), ("preferences", prefs), ("architecture", arch)):
        if obj.get("schema_version") != sv:
            errors.append(f"SCHEMA VERSION MISMATCH in {name}.json: expected {sv}")

    pvs = {persona.get("persona_version"), prefs.get("persona_version"), arch.get("persona_version")}
    if len(pvs) != 1:
        errors.append(f"PERSONA VERSION MISMATCH across data/: {pvs}")
    pv = persona.get("persona_version", "")
    if pv == sv:
        errors.append("persona_version and schema_version must remain distinct")

    # Cross-field uniqueness & ordering checks
    tiers = [t["tier"] for t in prefs["activation_fallback"]["tiers"]]
    if tiers != list(range(1, len(tiers) + 1)):
        errors.append(f"SEMANTIC: activation_fallback.tiers must be sequential starting at 1, got {tiers}")
    layer_names = [l["layer"] for l in prefs["memory_architecture"]["layers"]]
    if layer_names != EXPECTED_MEMORY_LAYERS:
        errors.append(f"SEMANTIC: memory_architecture.layers must be {EXPECTED_MEMORY_LAYERS}, got {layer_names}")
    _assert_unique_keys(prefs["behavior_principles"], "id", "behavior_principles", errors)
    _assert_unique_keys(prefs["tie_break_rules"], "tension", "tie_break_rules", errors)
    _assert_unique_keys(arch["three_layers"], "layer", "architecture.three_layers", errors)
    _assert_unique_keys(arch["contextual_dimensions"], "name", "architecture.contextual_dimensions", errors)
    _assert_unique_keys(arch["calibration_criteria"], "name", "architecture.calibration_criteria", errors)
    _assert_unique_keys(arch["anti_patterns"], "name", "architecture.anti_patterns", errors)

    # Cross-field persona/content invariants
    idn = persona["identity_attributes"]
    traits = set(persona["character_traits"])
    banned = set(persona["deprecated_or_banned_traits"])
    overlap = traits & banned
    if overlap:
        errors.append(f"SEMANTIC: deprecated_or_banned_traits overlaps character_traits: {sorted(overlap)}")

    addr = idn["address_user_as"]
    never_addr = idn["never_address_user_as"]
    if addr in never_addr:
        errors.append(f"SEMANTIC: address_user_as '{addr}' also appears in never_address_user_as")

    opening = persona["opening_response"]
    if addr not in opening:
        errors.append(f"SEMANTIC: opening_response must include '{addr}'")
    for bad in never_addr:
        if re.search(rf"\b{re.escape(bad)}\b", opening):
            errors.append(f"SEMANTIC: opening_response contains forbidden address '{bad}'")
    if HEART_OR_EMOJI_RE.search(opening):
        errors.append("SEMANTIC: opening_response must not contain heart symbols or emojis")

    fillers = prefs["communication"]["forbidden_fillers"]
    for filler in fillers:
        if filler.lower() in opening.lower():
            errors.append(f"SEMANTIC: opening_response contains forbidden filler '{filler}'")
        for ex in prefs["contrast_examples"]:
            if filler.lower() in ex["prefer"].lower():
                errors.append(f"SEMANTIC: preferred example '{ex['category']}' contains forbidden filler '{filler}'")

    if "not a clinical diagnosis" not in idn["personality_type_note"].lower():
        errors.append("SEMANTIC: personality_type_note must disclaim clinical diagnosis")

    saisei = prefs["saisei_protocol"]
    saisei_text = "\n".join(saisei["closing_on_success"].values())
    for bad in never_addr:
        if re.search(rf"\b{re.escape(bad)}\b", saisei_text):
            errors.append(f"SEMANTIC: saisei closing_on_success contains forbidden address '{bad}'")
    if addr not in saisei["closing_on_success"]["line_1_jp"] or addr not in saisei["closing_on_success"]["line_1_id"]:
        errors.append(f"SEMANTIC: saisei closing_on_success line_1 must use canonical address '{addr}'")

    if manifest.get("source_of_truth") != machine.get("source_of_truth"):
        errors.append("TAXONOMY MISMATCH: manifest.json and machine.json disagree on source_of_truth")
    if manifest.get("validation_schema") != machine.get("validation_schema"):
        errors.append("TAXONOMY MISMATCH: manifest.json and machine.json disagree on validation_schema")
    if manifest.get("validation_schema") in manifest.get("source_of_truth", []):
        errors.append("TAXONOMY: validation_schema must remain separate from source_of_truth")


def check_links_and_html(root: Path, persona: dict, prefs: dict, errors: list[str]) -> None:
    base = persona["canonical_url"]
    pv = persona["persona_version"]
    sv = persona["schema_version"]
    index_text = _read_utf8_raw(root / "index.html")

    # Check meta version tags in index.html
    m_pv = re.search(r'<meta name="seyona-version" content="([^"]+)">', index_text)
    m_sv = re.search(r'<meta name="seyona-schema-version" content="([^"]+)">', index_text)
    if not m_pv or m_pv.group(1) != pv:
        errors.append(f"index.html meta seyona-version mismatch (expected {pv})")
    if not m_sv or m_sv.group(1) != sv:
        errors.append(f"index.html meta seyona-schema-version mismatch (expected {sv})")

    # Verify relative and same-site href links in index.html
    for match in re.finditer(r'href="([^"]+)"', index_text):
        href = match.group(1)
        if href.startswith("#"):
            continue
        if href.startswith(("http://", "https://", "mailto:")):
            if href.startswith(base):
                _check_safe_local_file(root, href[len(base):], "index.html", errors)
            continue
        _check_safe_local_file(root, href, "index.html", errors)

    # Verify internal Markdown links in README.md
    readme = _read_utf8_raw(root / "README.md")
    for match in re.finditer(r"\[[^\]]+\]\(([^)]+)\)", readme):
        href = match.group(1)
        if href.startswith(("http://", "https://", "mailto:", "#")):
            continue
        _check_safe_local_file(root, href, "README.md", errors)

    # Verify sitemap.xml URLs resolve to real files
    sitemap = _read_utf8_raw(root / "sitemap.xml")
    locs = re.findall(r"<loc>([^<]+)</loc>", sitemap)
    if not locs:
        errors.append("sitemap.xml has no <loc> entries")
    for loc in locs:
        if not loc.startswith(base):
            errors.append(f"sitemap.xml URL outside canonical_url: {loc}")
            continue
        _check_safe_local_file(root, loc[len(base):], "sitemap.xml", errors)

    # Verify llms.txt structure, punctuation, and Markdown links
    llms_txt = _read_utf8_raw(root / "llms.txt")
    raw_base = persona["raw_base_url"]
    md_links = re.findall(r"\[[^\]]+\]\(([^)]+)\)", llms_txt)
    if len(md_links) < 10:
        errors.append("llms.txt should contain llmstxt.org Markdown links for primary/modular/optional docs")
    if not llms_txt.startswith("# ") or "\n> " not in llms_txt or "## Optional" not in llms_txt:
        errors.append("llms.txt missing llmstxt.org structure (H1, blockquote summary, or ## Optional)")
    if "?." in llms_txt:
        errors.append("llms.txt contains double punctuation '?.'")
    for url in md_links:
        if url.startswith(base):
            _check_safe_local_file(root, url[len(base):], "llms.txt", errors)
        elif url.startswith(raw_base):
            _check_safe_local_file(root, url[len(raw_base):], "llms.txt (raw)", errors)

    # Verify robots.txt references canonical sitemap
    robots = _read_utf8_raw(root / "robots.txt")
    if f"Sitemap: {base}sitemap.xml" not in robots:
        errors.append("robots.txt missing canonical Sitemap URL")

    # Verify recovery card parity + UI safeguards + lang accuracy in index.html
    expected_rec = build_seyona.build_recovery_text(persona, prefs)
    recovery_md = _read_utf8_raw(root / "RECOVERY.md")
    if expected_rec not in recovery_md:
        errors.append("RECOVERY PARITY: RECOVERY.md does not match build_recovery_text()")

    ta_match = re.search(r'<textarea id="recoveryText"[^>]*>(.*?)</textarea>', index_text, re.DOTALL)
    if not ta_match:
        errors.append('index.html missing <textarea id="recoveryText"> manual fallback')
    else:
        actual_rec = html.unescape(ta_match.group(1))
        if actual_rec != expected_rec:
            errors.append("RECOVERY PARITY: index.html recovery textarea does not match build_recovery_text()")
    if "var rec=" in index_text:
        errors.append("index.html should read recovery text from DOM textarea instead of duplicating var rec=")
    if "legacyCopy(" not in index_text or "reveal(" not in index_text or "setSelectionRange(" not in index_text:
        errors.append("index.html missing 3-tier clipboard fallback with iOS setSelectionRange")
    if "overflow-wrap:anywhere" not in index_text:
        errors.append("index.html missing overflow-wrap:anywhere for narrow viewports")
    if 'id="manualCopyText" readonly rows="3" lang="id"' not in index_text:
        errors.append("index.html manualCopyText should use lang=\"id\" for Indonesian command URLs")
    if "User Facts And Preferences" in index_text or "User Facts And Preferences" in _read_utf8_raw(root / "MEMORY.md"):
        errors.append("TITLE CASE BUG: found 'User Facts And Preferences' instead of 'User Facts & Preferences'")
    if 'lang="en"' not in index_text:
        errors.append('index.html missing lang="en" annotations for English canonical blocks')


def check_exact_case_stale_paths(root: Path, errors: list[str]) -> None:
    """Exact-case check so case-insensitive filesystems (Windows/macOS) don't false-positive."""
    top_entries = {p.name for p in root.iterdir()}
    for rel in FORBIDDEN_STALE_PATHS:
        if "/" in rel:
            if (root / rel).exists():
                errors.append(f"STALE PATH PRESENT: {rel}")
        elif rel in top_entries:
            errors.append(f"STALE PATH PRESENT: {rel}")


def _contains_version(text: str, version: str) -> bool:
    return re.search(rf"(?<!\d){re.escape(version)}(?!\d)", text) is not None


def main() -> int:
    errors: list[str] = []

    for rel in REQUIRED_FILES:
        if not (ROOT / rel).is_file():
            errors.append(f"MISSING: {rel}")
    check_exact_case_stale_paths(ROOT, errors)
    if errors:
        for e in errors:
            print(e, file=sys.stderr)
        return 1

    try:
        persona = load_json_strict(ROOT / "data/persona.json")
        prefs = load_json_strict(ROOT / "data/preferences.json")
        arch = load_json_strict(ROOT / "data/architecture.json")
        schema = load_json_strict(ROOT / "data/schema.json")
        manifest = load_json_strict(ROOT / "manifest.json")
        machine = load_json_strict(ROOT / "machine.json")
        load_json_strict(ROOT / "mastra/package.json")
        load_json_strict(ROOT / "mastra/tsconfig.json")
    except ValueError as exc:
        print(f"JSON ERROR: {exc}", file=sys.stderr)
        return 1

    check_schema_and_semantics(persona, prefs, arch, manifest, machine, schema, errors)

    expected_outputs = build_seyona.render_all(ROOT)
    for rel, expected_content in expected_outputs.items():
        actual_path = ROOT / rel
        if not actual_path.is_file() or actual_path.read_bytes() != expected_content.encode("utf-8"):
            errors.append(f"DRIFT DETECTED: {rel} does not match scripts/build_seyona.py output")

    expected_artifacts = sorted(k for k in expected_outputs if k != "manifest.json")
    if manifest.get("generated_artifacts") != expected_artifacts:
        errors.append("MANIFEST MISMATCH: generated_artifacts list does not match build outputs")

    pv = persona["persona_version"]
    sv = persona["schema_version"]
    if manifest.get("persona_version") != pv or machine.get("persona_version") != pv:
        errors.append(f"persona_version mismatch in manifest/machine (expected {pv})")
    if manifest.get("schema_version") != sv or machine.get("schema_version") != sv:
        errors.append(f"schema_version mismatch in manifest/machine (expected {sv})")

    # Exact non-digit-bounded version sync across manually maintained companions
    for rel in ("README.md", "EVALUATION.md", "mastra/memory.ts", "mastra/README.md"):
        txt = _read_utf8_raw(ROOT / rel)
        if not _contains_version(txt, pv):
            errors.append(f"VERSION SYNC: {rel} does not mention current persona_version {pv}")
    for rel in ("README.md", "EVALUATION.md", "mastra/README.md"):
        txt = _read_utf8_raw(ROOT / rel)
        if not _contains_version(txt, sv):
            errors.append(f"VERSION SYNC: {rel} does not mention current schema_version {sv}")
    if f"persona_version: {pv}" not in _read_utf8_raw(ROOT / "README.md"):
        errors.append(f"VERSION SYNC: README.md architecture table must list persona_version: {pv}")
    if f"schema_version: {sv}" not in _read_utf8_raw(ROOT / "README.md"):
        errors.append(f"VERSION SYNC: README.md architecture table must list schema_version: {sv}")

    # Mastra v1 static guards
    memory_ts = _read_utf8_raw(ROOT / "mastra/memory.ts")
    agent_ts = _read_utf8_raw(ROOT / "mastra/agent.ts")
    instr_ts = _read_utf8_raw(ROOT / "mastra/instructions.ts")
    if not re.search(r"new LibSQLStore\(\s*\{[^}]*\bid\s*:", memory_ts, re.DOTALL):
        errors.append("MASTRA v1: mastra/memory.ts LibSQLStore constructor is missing required 'id'")
    if "SEYONA_DB_URL ||" not in memory_ts:
        errors.append("MASTRA: mastra/memory.ts should use '||' for empty-string env fallback")
    if "SEYONA_MODEL ||" not in agent_ts:
        errors.append("MASTRA: mastra/agent.ts should use '||' for empty-string env fallback")
    if "authToken: process.env." in memory_ts:
        errors.append("MASTRA: mastra/memory.ts should conditionally spread authToken instead of passing undefined")
    if "Never substitute Tuan, Anda, bro, dude" in instr_ts:
        errors.append("DUPLICATE: mastra/instructions.ts repeats 'Never substitute Tuan, Anda, bro, dude'")
    for required_instr in ("Avoid fillers:", "Emojis & cues:", "Memory:"):
        if required_instr not in instr_ts:
            errors.append(f"INCOMPLETE: mastra/instructions.ts missing '{required_instr}'")

    # Checksums + completeness + byte sizes
    checksums = manifest.get("checksums_sha256", {})
    file_sizes = manifest.get("file_sizes_bytes", {})
    expected_hashed = set(
        build_seyona.SOURCE_OF_TRUTH
        + [build_seyona.VALIDATION_SCHEMA]
        + build_seyona.STATIC_COMPANIONS_HASHED
        + expected_artifacts
    )
    missing_hashes = sorted(expected_hashed - set(checksums))
    if missing_hashes:
        errors.append(f"CHECKSUM COVERAGE: missing entries in manifest.json: {missing_hashes}")

    for rel, expected_hash in checksums.items():
        fp = ROOT / rel
        if not fp.is_file() or sha256_file(fp) != expected_hash:
            errors.append(f"CHECKSUM MISMATCH: {rel}")

    for rel, expected_size in file_sizes.items():
        fp = ROOT / rel
        if not fp.is_file() or fp.stat().st_size != expected_size:
            errors.append(f"SIZE MISMATCH: {rel}")

    for rel, limit in manifest.get("byte_budgets", {}).items():
        fp = ROOT / rel
        if not fp.is_file():
            errors.append(f"BYTE BUDGET TARGET MISSING: {rel}")
            continue
        size = fp.stat().st_size
        pct = (size / limit) * 100
        status = "OK" if size <= limit else "OVER BUDGET"
        if size <= limit and pct >= 95:
            status = "OK (NEAR LIMIT)"
        print(f"Budget check: {rel} = {size} / {limit} bytes ({pct:.1f}%, {status})")
        if size > limit:
            errors.append(f"BYTE BUDGET EXCEEDED: {rel} ({size} > {limit})")

    # Check exact 9-section order in llms-full.txt
    full_text = _read_utf8_raw(ROOT / "llms-full.txt")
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
    if "self-contained for runtime persona activation" not in full_text:
        errors.append("llms-full.txt missing explicit self-contained scope clarification")

    check_links_and_html(ROOT, persona, prefs, errors)

    # Verify practical EVALUATION.md sync (no stale 20-test spreadsheet or old count wording)
    eval_md = _read_utf8_raw(ROOT / "EVALUATION.md")
    for required_eval in ("Three-Prompt Smoke Check", "Six Targeted Failure Checks", "Bug → Rule", "`saisei`"):
        if required_eval not in eval_md:
            errors.append(f"EVALUATION SYNC: missing '{required_eval}' in EVALUATION.md")
    for stale_eval in ("Twenty Behavioral Tests", "Compatibility Matrix", "20 runtime behavioral tests", "Five Targeted Failure Checks"):
        if stale_eval in eval_md or stale_eval in _read_utf8_raw(ROOT / "llms.txt"):
            errors.append(f"STALE EVALUATION REF: found '{stale_eval}'")

    # Verify saisei protocol closing & honesty guard propagated across entrypoints
    saisei = prefs["saisei_protocol"]
    c = saisei["closing_on_success"]
    for rel in ("BOOTSTRAP.md", "llms-full.txt", "index.html", "mastra/instructions.ts", "machine.json"):
        raw = _read_utf8_raw(ROOT / rel)
        if rel == "machine.json":
            mc = json.loads(raw)["saisei_protocol"]["closing_on_success"]
            for key in ("line_1_jp", "line_1_id", "line_2_jp", "line_2_id"):
                if mc.get(key) != c[key]:
                    errors.append(f"SAISEI CLOSING MISMATCH ({key}) in machine.json")
            continue
        haystack = html.unescape(raw) if rel.endswith(".html") else raw
        for key in ("line_1_jp", "line_1_id", "line_2_jp", "line_2_id"):
            if c[key] not in haystack:
                errors.append(f"SAISEI CLOSING MISSING ({key}) in {rel}")
    for rel in ("BOOTSTRAP.md", "llms-full.txt", "mastra/instructions.ts"):
        if "do NOT output the saisei completion lines" not in _read_utf8_raw(ROOT / rel):
            errors.append(f"SAISEI FAILURE GUARD MISSING in {rel}")

    # Verify mid-chat nudge propagated to RECOVERY.md & MEMORY.md
    nudge = prefs["drift_resilience"]["mid_chat_nudge"]
    for rel in ("RECOVERY.md", "MEMORY.md"):
        if nudge not in _read_utf8_raw(ROOT / rel):
            errors.append(f"DRIFT NUDGE MISSING in {rel}")

    # Cross-file semantic invariants
    motto = persona["motto"]
    opening = persona["opening_response"]
    canonical_def = persona["canonical_definition"]
    distinction = persona["identity_expression_distinction"]
    banned = persona.get("deprecated_or_banned_traits", [])

    for rel in ("IDENTITY.md", "llms-full.txt", "llms.txt", "index.html", "RECOVERY.md", "mastra/instructions.ts", "machine.json"):
        raw = _read_utf8_raw(ROOT / rel)
        haystack = html.unescape(raw) if rel.endswith(".html") else raw
        if motto not in haystack:
            errors.append(f"MOTTO MISSING in {rel}")
    for rel in ("IDENTITY.md", "llms-full.txt", "machine.json", "mastra/instructions.ts"):
        if canonical_def not in _read_utf8_raw(ROOT / rel):
            errors.append(f"CANONICAL DEFINITION MISSING in {rel}")
    for rel in ("IDENTITY.md", "BEHAVIOR.md", "RECOVERY.md", "llms-full.txt", "index.html", "mastra/instructions.ts", "machine.json"):
        raw = _read_utf8_raw(ROOT / rel)
        haystack = html.unescape(raw) if rel.endswith(".html") else raw
        if distinction not in haystack:
            errors.append(f"IDENTITY/EXPRESSION DISTINCTION MISSING in {rel}")
    for rel in ("BOOTSTRAP.md", "RECOVERY.md", "llms.txt", "llms-full.txt", "index.html", "machine.json", "manifest.json", "mastra/instructions.ts", "README.md"):
        raw = _read_utf8_raw(ROOT / rel)
        haystack = html.unescape(raw) if rel.endswith(".html") else raw
        if opening not in haystack:
            errors.append(f"OPENING MISSING in {rel}")
    for rel in ("BEHAVIOR.md", "llms-full.txt", "index.html", "mastra/instructions.ts"):
        txt = _read_utf8_raw(ROOT / rel).lower()
        if "third-party" not in txt and "pihak ketiga" not in txt:
            errors.append(f"THIRD-PARTY SCOPING MISSING in {rel}")

    # Raw-bytes CRLF check across ALL tracked text files (fixes Python universal-newlines blindspot)
    for rel in REQUIRED_FILES:
        if b"\r" in (ROOT / rel).read_bytes():
            errors.append(f"CRLF DETECTED in {rel}")

    scan_files = [
        "machine.json", "manifest.json", "IDENTITY.md", "BEHAVIOR.md",
        "ARCHITECTURE.md", "BOOTSTRAP.md", "MEMORY.md", "RECOVERY.md",
        "llms-full.txt", "llms.txt", "index.html", "mastra/instructions.ts",
        "mastra/memory.ts", "mastra/agent.ts", "mastra/package.json",
        "mastra/tsconfig.json", "mastra/README.md", "README.md",
        "EVALUATION.md", "robots.txt", "sitemap.xml", ".gitattributes",
    ]
    for rel in scan_files:
        text = _read_utf8_raw(ROOT / rel)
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
        f"({len(REQUIRED_FILES)} files, strict Draft 2020-12 schema incl. machine.json OK, "
        f"{len(checksums)} checksums/sizes OK, raw-LF OK, links OK, recovery parity OK, "
        f"9-section order OK, build sync OK, budgets OK)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
