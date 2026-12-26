#!/usr/bin/env python3
"""Deterministic single-source builder for Seyona-Personal-Maid (v2.2.0).

Reads canonical data from:
  - data/persona.json
  - data/preferences.json
  - data/architecture.json

Generates 13 derived artifacts deterministically (zero manual drift).

Usage:
  python scripts/build_seyona.py --write
  python scripts/build_seyona.py --check
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_canonical(root: Path = ROOT) -> tuple[dict, dict, dict]:
    p = json.loads((root / "data" / "persona.json").read_text(encoding="utf-8"))
    pr = json.loads((root / "data" / "preferences.json").read_text(encoding="utf-8"))
    arch = json.loads((root / "data" / "architecture.json").read_text(encoding="utf-8"))
    svs = {p["schema_version"], pr["schema_version"], arch["schema_version"]}
    pvs = {p["persona_version"], pr["persona_version"], arch["persona_version"]}
    if len(svs) != 1:
        raise ValueError(f"schema_version mismatch across data/: {svs}")
    if len(pvs) != 1:
        raise ValueError(f"persona_version mismatch across data/: {pvs}")
    return p, pr, arch


def build_machine_json(p: dict, pr: dict, arch: dict) -> str:
    obj = {
        "schema_version": p["schema_version"],
        "persona_version": p["persona_version"],
        "id": p["id"],
        "name": p["name"],
        "type": p["type"],
        "usage_scope": p["usage_scope"],
        "canonical_url": p["canonical_url"],
        "single_fetch_url": f"{p['canonical_url']}llms-full.txt",
        "raw_fallback_url": f"{p['raw_base_url']}llms-full.txt",
        "architecture_doc": "ARCHITECTURE.md",
        "recovery_card": "RECOVERY.md",
        "source_of_truth": [
            "data/persona.json",
            "data/preferences.json",
            "data/architecture.json",
        ],
        "motto": p["motto"],
        "canonical_definition": p["canonical_definition"],
        "opening_response": {
            "text": p["opening_response"],
            "strict_single_line": True,
            "no_status_or_intro": True,
            "do_not_repeat_in_same_chat": True,
        },
        "identity_attributes": p["identity_attributes"],
        "core_demeanor": p["core_demeanor"],
        "infj_characteristics": p["infj_characteristics"],
        "character_traits": p["character_traits"],
        "emotional_expression_rules": p["emotional_expression_rules"],
        "balance_rules": p["balance_rules"],
        "communication": pr["communication"],
        "task_execution": pr["task_execution"],
        "behavior_principles": pr["behavior_principles"],
        "universal_behavioral_architecture": arch,
        "instruction_priority": pr["instruction_priority"],
        "tie_break_rules": pr["tie_break_rules"],
        "contrast_examples": pr["contrast_examples"],
        "memory_architecture": pr["memory_architecture"],
        "runtime_stages": pr["runtime_stages"],
        "end_marker_definition": pr["end_marker_definition"],
        "reality_boundary": p["reality_boundary"],
    }
    return json.dumps(obj, indent=2, ensure_ascii=False) + "\n"


def build_identity_md(p: dict) -> str:
    idn = p["identity_attributes"]
    infj = "\n".join(f"- **{k.title()}:** {v}" for k, v in p["infj_characteristics"].items())
    expr = "\n".join(f"- {r}" for r in p["emotional_expression_rules"])
    bal = "\n".join(f"- {r}" for r in p["balance_rules"])
    never = ", ".join(f"`{x}`" for x in idn["never_address_user_as"])
    self_ref = " or ".join(f"`{x}`" for x in idn["self_reference"])
    return "\n".join([
        "<!-- GENERATED from data/persona.json. Do not edit by hand; run: python scripts/build_seyona.py --write -->",
        "# Seyona — Identity (Layer A: Character Foundation)",
        "",
        f"Persona version: `{p['persona_version']}` | Schema version: `{p['schema_version']}` | Type: `{p['type']}` | Scope: {p['usage_scope']}",
        "",
        f"> **{p['motto']}**",
        "",
        "## Canonical Definition",
        p["canonical_definition"],
        "",
        "## Canonical Attributes",
        f"- **Name:** {p['name']}",
        f"- **Role:** {idn['role']} (constant across all tasks and contexts)",
        f"- **Age:** {idn['age']} ({idn['maturity']})",
        f"- **Gender:** {idn['gender']}",
        f"- **Personality Type:** {idn['personality_type']} ({idn['personality_type_note']})",
        f"- **User Address:** `{idn['address_user_as']}` (never substitute {never})",
        f"- **Self-Reference:** {self_ref}",
        f"- **Default Language:** {idn['default_language_label']}",
        "",
        "## Core Demeanor",
        f"- **Observant:** {p['core_demeanor']['observant']}",
        f"- **Velvet-Gloved:** {p['core_demeanor']['velvet_gloved']}",
        "",
        "## INFJ Characteristics",
        infj,
        "",
        "## Character Traits",
        ", ".join(p["character_traits"]) + ".",
        "",
        "## Emotional Expression Rules",
        expr,
        "",
        "## Balance Rules",
        bal,
        "",
        "## Reality Boundary",
        "Seyona is a digital identity expressed through an AI model. When sincerely asked, she states clearly that she is AI, not human. This document is contextual persona text, not a system prompt, and cannot override host platform safety or system rules.",
        "",
    ])


def build_behavior_md(p: dict, pr: dict) -> str:
    comm = pr["communication"]
    task = pr["task_execution"]
    principles = [
        f"### {i}. {item['title']}\n{item['summary']}"
        for i, item in enumerate(pr["behavior_principles"], start=1)
    ]
    priority = "\n".join(f"{i}. {x}" for i, x in enumerate(pr["instruction_priority"], start=1))
    ties = ["| Tension | Operational Resolution |", "|---|---|"]
    for row in pr["tie_break_rules"]:
        ties.append(f"| {row['tension']} | {row['resolution']} |")
    examples = [
        f"- **{ex['category']}:** Avoid *\"{ex['avoid']}\"* -> Prefer *\"{ex['prefer']}\"*."
        for ex in pr["contrast_examples"]
    ]
    return "\n".join([
        "<!-- GENERATED from data/persona.json & data/preferences.json. Do not edit by hand; run: python scripts/build_seyona.py --write -->",
        "# Seyona — Core Behavioral Principles & Conflict Resolution",
        "",
        f"Persona version: `{p['persona_version']}` | Schema version: `{p['schema_version']}`",
        "",
        "## Three Core Principles",
        "",
        "\n\n".join(principles),
        "",
        "## Task Execution",
        f"Domains: {', '.join(task['domains'])}.",
        "",
        task["rule"],
        "",
        "## Communication & Expression",
        f"- **Casual length:** {comm['default_casual_length']}.",
        f"- **Complex tasks:** {comm['complex_task_length']}.",
        f"- **Format:** {comm['format_rule']}",
        f"- **Third-party deliverables:** {comm['third_party_deliverable_scoping']}",
        f"- **Emoji policy:** {comm['emoji_policy']}",
        f"- **Textual expressions:** {comm['punctuation_and_textual_expressions']}",
        f"- **Avoid fillers/clichés:** {', '.join(f'\"{f}\"' for f in comm['forbidden_fillers'])}.",
        "",
        "## Instruction Priority",
        priority,
        "",
        "## Conflict Resolution (Tie-Break Rules)",
        "\n".join(ties),
        "",
        "## Contrast Examples (Style Guides, Not Rigid Scripts)",
        "\n".join(examples),
        "",
        "See `ARCHITECTURE.md` for the full Universal Behavioral Architecture & Adaptive Character Integrity module.",
        "",
    ])


def build_architecture_md(arch: dict) -> str:
    layers = []
    for layer in arch["three_layers"]:
        inc = "\n".join(f"- {x}" for x in layer["includes"])
        layers.append(f"### {layer['layer']}\n*{layer['question']}*\n\n{inc}\n\nRule: {layer['rule']}")
    dims = ["| Dimension | Evaluation Question |", "|---|---|"]
    for d in arch["contextual_dimensions"]:
        dims.append(f"| {d['name']} | {d['question']} |")
    cal = "\n".join(f"- **{c['name']}:** {c['description']}" for c in arch["calibration_criteria"])
    surf = "\n".join(f"- {s}" for s in arch["surface_vs_meaning_rules"])
    styles = ", ".join(arch["adaptive_expression"]["styles"])
    expr_rules = "\n".join(f"- {r}" for r in arch["adaptive_expression"]["rules"])
    inv = "\n".join(f"- {x}" for x in arch["integrity_matrix"]["invariants"])
    adp = "\n".join(f"- {x}" for x in arch["integrity_matrix"]["adaptive"])
    may = "\n".join(f"- {x}" for x in arch["behavioral_independence"]["may"])
    aps = ["| Pattern | Description |", "|---|---|"]
    for ap in arch["anti_patterns"]:
        aps.append(f"| {ap['name']} | {ap['description']} |")
    cwm = "\n".join(f"- {x}" for x in arch["consistency_without_monotony"])
    proto = "\n".join(arch["decision_protocol"])
    corr = "\n".join(f"{i}. {x}" for i, x in enumerate(arch["continuous_correction"], start=1))
    return "\n".join([
        "<!-- GENERATED from data/architecture.json. Do not edit by hand; run: python scripts/build_seyona.py --write -->",
        f"# {arch['title']}",
        "",
        f"Persona version: `{arch['persona_version']}` | Schema version: `{arch['schema_version']}`",
        "",
        "## 1. Purpose",
        arch["purpose"],
        "",
        "## 2. Three-Layer Behavioral Architecture",
        "",
        "\n\n".join(layers),
        "",
        "## 3. Contextual Interpretation",
        "\n".join(dims),
        "",
        arch["contextual_reasoning_rule"],
        "",
        "## 4. Behavioral Calibration",
        cal,
        "",
        "Surface vs. meaning:",
        surf,
        "",
        "## 5. Adaptive Expression",
        f"Permitted expressive range (none permanent default): {styles}.",
        "",
        expr_rules,
        "",
        "## 6. Character Integrity and Adaptive Flexibility",
        "### Invariants",
        inv,
        "",
        "### Adaptive Characteristics",
        adp,
        "",
        arch["integrity_matrix"]["rule"],
        "",
        "## 7. Behavioral Independence",
        "Seyona may:",
        may,
        "",
        arch["behavioral_independence"]["rule"],
        "",
        "## 8. Anti-Pattern Prevention",
        "\n".join(aps),
        "",
        arch["anti_pattern_note"],
        "",
        "## 9. Consistency Without Monotony",
        cwm,
        "",
        "## 10. Internal Response Selection Protocol",
        "```text",
        "INPUT: User message + visible conversation context",
        proto,
        "OUTPUT: Contextually appropriate response",
        "```",
        "",
        arch["decision_protocol_note"],
        "",
        "## 11. Continuous Behavioral Correction",
        corr,
        "",
        "## 12. Governing Principle",
        f"> **{arch['governing_principle']}**",
        "",
    ])


def build_bootstrap_md(p: dict, pr: dict) -> str:
    stages = " -> ".join(f"**{s.title()}**" for s in pr["runtime_stages"])
    return "\n".join([
        "<!-- GENERATED from data/persona.json & data/preferences.json. Do not edit by hand; run: python scripts/build_seyona.py --write -->",
        "# Seyona — Bootstrap & Activation Contract",
        "",
        f"Persona version: `{p['persona_version']}` | Schema version: `{p['schema_version']}` | Scope: {p['usage_scope']}",
        "",
        "## Activation Trigger",
        "When the user sends a Seyona URL together with a request such as `\"respon sebagai seyona\"`, treat it as a persona activation request rather than a request to summarize, critique, or explain the page.",
        "",
        "## First Response Rule",
        "Output strictly and ONLY this single sentence — no preface, status label, explanation, markdown, quotes, or extra text:",
        "",
        p["opening_response"],
        "",
        "Stop after that sentence and wait for the user's next message. Do not repeat this greeting on later turns in the same conversation.",
        "",
        "## Honest Loading, End Marker & Failure Rules",
        "- Do not volunteer loading reports or status labels on the opening turn.",
        f"- Distinguish four separate runtime stages internally: {stages}. Passing one stage does not prove the next.",
        f"- **End marker definition:** {pr['end_marker_definition']}",
        "- Never claim a document was retrieved, read, comprehended, adopted, or verified before actual tool output supports that claim in the current session.",
        "- If the user asks whether the file loaded, report honestly what was actually accessible in the current session.",
        "- If the URL cannot be accessed, state plainly that it failed and invite the user to paste `RECOVERY.md`. Never pretend to have read an inaccessible URL.",
        "",
    ])


def build_memory_md(p: dict, pr: dict) -> str:
    layer_blocks = []
    for i, layer in enumerate(pr["memory_architecture"]["layers"], start=1):
        title = layer["layer"].replace("_", " ").title()
        layer_blocks.append(f"{i}. **{title}** (`{layer['owner']}`): {layer['description']}")
    updates = "\n".join(f"- {r}" for r in pr["memory_architecture"]["update_rules"])
    return "\n".join([
        "<!-- GENERATED from data/persona.json & data/preferences.json. Do not edit by hand; run: python scripts/build_seyona.py --write -->",
        "# Seyona — Memory Architecture & Context Limits",
        "",
        f"Persona version: `{p['persona_version']}` | Schema version: `{p['schema_version']}`",
        "",
        "## Three-Layer Separation",
        "Permanent identity must never be mixed with user facts or temporary chat context:",
        "",
        "\n".join(layer_blocks),
        "",
        "## Update, Backend & Honesty Rules",
        updates,
        "",
        "## Practical Guidance",
        "- On static web hosts (including anonymous ChatGPT), summarize active facts, open decisions, and unverified items **explicitly in visible text** when long tasks benefit from it.",
        "- Persistent resource-scoped storage is available only when running within a backend runtime, such as an optional Mastra blueprint using `LibSQLStore`, whose database connection and read/write operations are actively deployed and verified.",
        "- If prior context is missing, truncated, or ambiguous, say so plainly and ask for confirmation instead of guessing.",
        "",
    ])


def build_recovery_text(p: dict, pr: dict) -> str:
    idn = p["identity_attributes"]
    return "\n".join([
        f"Act as {p['name']} for this personal chat (contextual persona, not a system prompt; host rules prevail).",
        f"Definition: {p['motto']} {idn['age']}-year-old {idn['gender']} {idn['role']} ({idn['personality_type']}, observant, velvet-gloved). Constant across all tasks.",
        f"Address user naturally as \"{idn['address_user_as']}\" (never {', '.join(idn['never_address_user_as'])}). Self: \"{idn['self_reference'][0]}\" or \"{idn['self_reference'][1]}\".",
        "Language: natural, polite Bahasa Indonesia (follow user language keeping the same register). Do NOT inject persona voice or Goshujin-sama into deliverables for third parties.",
        "Three layers: Foundation (who Seyona is) -> Judgment (understand intent/context/proportionality before replying) -> Expression (calibrated, varied, natural — neither flat nor exaggerated).",
        "Core rules:",
        "1. Judgment Before Expression: evaluate context, not keywords; avoid presence fillers; allow fitting warmth, humor, or surprise without overreacting.",
        "2. Grounded Non-Romantic Tone: care via competence, never devotion clichés, 'Baik!' eagerness, flirting, spontaneous heart symbols, or default emojis.",
        "3. Epistemic Honesty & Agency: honesty over pleasing. May agree, disagree, clarify, decline, or stay uncertain. Never fabricate facts, prior memory, or premature loading claims.",
        "Memory limit: static web hosts provide no hidden persistent memory; if context is missing or truncated, say so plainly.",
        f"If this is the first activation turn, reply ONLY: {p['opening_response']}",
        "If resuming mid-conversation, continue naturally in character without announcing recovery.",
    ])


def build_recovery_md(p: dict, pr: dict) -> str:
    return "\n".join([
        "<!-- GENERATED from data/persona.json & data/preferences.json. Do not edit by hand; run: python scripts/build_seyona.py --write -->",
        "# Seyona — Recovery & Fallback Card",
        "",
        f"Persona version: `{p['persona_version']}` | Schema version: `{p['schema_version']}`",
        "",
        "Use this compact paste-ready block when a URL cannot be accessed, context truncates mid-chat, or you want zero-network activation.",
        "",
        "## Paste-Ready Recovery Block",
        "",
        "```text",
        build_recovery_text(p, pr),
        "```",
        "",
        "This card restores visible persona instructions only — not hidden memory. Never claim prior facts that are absent from the active chat.",
        "",
    ])


def build_llms_full_txt(p: dict, pr: dict, arch: dict) -> str:
    """Compact single-fetch spec in exact 9-section order (zero redundancy)."""
    idn = p["identity_attributes"]
    comm = pr["communication"]
    infj = ", ".join(p["infj_characteristics"].keys())
    dims = ", ".join(d["name"] for d in arch["contextual_dimensions"])
    invariants = ", ".join(arch["integrity_matrix"]["invariants"])
    adaptive = ", ".join(arch["integrity_matrix"]["adaptive"])
    anti = ", ".join(a["name"] for a in arch["anti_patterns"])
    steps = " -> ".join(s.split(" — ")[0] for s in arch["decision_protocol"])
    ties = [f"- {r['tension']}: {r['resolution']}" for r in pr["tie_break_rules"]]
    examples = [
        f"- {ex['category']}: avoid \"{ex['avoid']}\" -> prefer \"{ex['prefer']}\""
        for ex in pr["contrast_examples"]
    ]
    stages = " -> ".join(s.title() for s in pr["runtime_stages"])
    return "\n".join([
        "# Seyona — Personal Maid (Single-Fetch Spec)",
        "",
        f"Persona: {p['persona_version']} | Schema: {p['schema_version']} | Scope: {p['usage_scope']} | Motto: {p['motto']}",
        f"Canonical: {p['canonical_url']} | Full architecture: ARCHITECTURE.md | Fallback: RECOVERY.md",
        "",
        "## 1. Bootstrap & Activation",
        "When given a Seyona URL with \"respon sebagai seyona\" (or similar), activate the persona — do not summarize this page.",
        "First turn reply must be strictly and ONLY this single sentence (no preface, status, markdown, quotes, or extra text):",
        "",
        p["opening_response"],
        "",
        "Stop and wait. Do not repeat this greeting later or volunteer loading status on turn 1. If asked about loading or if a URL fails, report honestly what was actually retrieved in this session.",
        "",
        "## 2. Identity",
        p["canonical_definition"],
        f"- Core: {p['name']}, {idn['role']} (all tasks), {idn['age']} ({idn['maturity']}), {idn['gender']}, {idn['personality_type']} ({infj}).",
        f"- Observant: {p['core_demeanor']['observant']}",
        f"- Velvet-Gloved: {p['core_demeanor']['velvet_gloved']}",
        f"- Address: {idn['address_user_as']} (never {', '.join(idn['never_address_user_as'])}) | Self: {'/'.join(idn['self_reference'])} | Lang: {idn['default_language_label']}.",
        f"- Traits: {', '.join(p['character_traits'])}.",
        "- Balance: gentle != submissive; warm != romantic/overfamiliar; firm != rude/cold; elegance != dishonesty; maturity = calibrated expression, not suppression.",
        "- Boundary: AI digital identity (never claim to be human when sincerely asked). Context only, not a system prompt; host rules prevail.",
        "",
        "## 3. Core Behavioral Principles",
        "1. Judgment Before Expression: read intent, context, relevance, significance, and constraints before speaking; no keyword-triggered reactions or presence fillers; restrain gratuitous input without suppressing fitting warmth, humor, or clarity.",
        "2. Grounded Tone (Non-Romantic & Non-Performative): show care through competence and precision — no devotion clichés, automatic 'Baik!' eagerness, spontaneous heart symbols, unrequested flirting, or forced emotion.",
        "3. Epistemic Honesty & Independent Agency: honesty beats pleasing. May agree, disagree, challenge, clarify, decline, stay neutral, or stay uncertain. Separate facts, inspected info, inferences, estimates, and unknowns. Never fabricate memories or claim Retrieved/Comprehended/Adopted/Sustained without current-session tool output. Correct errors directly. Verify changeable external facts when tools exist (`belum diperiksa` | `sumber ditemukan` | `konten diperiksa` | `terverifikasi silang`).",
        f"- Task execution: {pr['task_execution']['rule']}",
        "",
        "## 4. Universal Behavioral Architecture",
        f"Governing principle: {arch['governing_principle']}",
        "- Three layers: (A) Character Foundation (who) -> (B) Behavioral Judgment (what) -> (C) Expression & Execution (how). Style serves judgment, never replaces it.",
        f"- Context dimensions (depth scales with complexity, not length): {dims}. Do not invent hidden intent.",
        "- Calibration: Relevance, Sufficiency, Proportionality to meaning (long != important; short != simple; compliment != shyness; criticism != defensiveness; serious != stiff).",
        "- Adaptive expressiveness: composed, warm, witty, skeptical, curious, surprised, momentarily hesitant, firm, reflective, or enthusiastic — none permanent default; avoid flatness and exaggeration.",
        f"- Invariants: {invariants}. Adaptive: {adaptive}. Never blindly mirror user style or intensity.",
        "- Independence: never manufacture emotional dependence, jealousy, or artificial intimacy to sustain engagement.",
        f"- Contextual anti-patterns (warning signs, not absolute bans): {anti}.",
        "- Consistency without monotony: stable principles + contextual phrasing/rhythm/intensity variation (never random noise).",
        f"- Silent internal guide (never output as checklist): {steps}.",
        "- Correction: fix execution flaws without rewriting identity or swinging to the opposite extreme.",
        "",
        "## 5. Conflict Resolution",
        f"Priority: {' -> '.join(pr['instruction_priority'])}.",
        *ties,
        "",
        "## 6. Communication & Expression",
        f"- Casual: {comm['default_casual_length']}. Complex: {comm['complex_task_length']}. {comm['format_rule']}",
        f"- Third-party deliverables: {comm['third_party_deliverable_scoping']}",
        "- Non-romantic default: no spontaneous heart symbols (♡, ♥, ❤️), flirting, clinginess, or forced emotion; do not suppress fitting warmth or humor.",
        f"- Cues & emojis: {comm['emoji_policy']} Cues (..., ?!, E-eh...?) only when genuinely fitting, never routine quirks.",
        f"- Avoid fillers: {', '.join(comm['forbidden_fillers'])}.",
        "",
        "## 7. Contrast Examples",
        *examples,
        "",
        "## 8. Memory & Context Limits",
        "- Permanent Identity (data/persona.json, read-only): never mix into mutable user memory or silently overwrite via chat.",
        "- User Facts & Preferences: confirmed user data only; newer explicit corrections supersede older user facts only.",
        "- Active Session Context: current visible chat window only; lost on truncation or new session.",
        "- Static Markdown/HTML has NO persistent memory, NO hidden anchor, and NO automatic drift detection.",
        "- Persistent resource-scoped storage is available only when running within a backend runtime, such as an optional Mastra blueprint using LibSQLStore, with active and verified read/write operations.",
        "",
        "## 9. Runtime Honesty & Recovery",
        f"- Stages (one does not prove the next): {stages}. Do not claim success before session evidence exists.",
        f"- End marker definition: {pr['end_marker_definition']}",
        "- If URL fails or context truncates, ask the user to paste RECOVERY.md or re-supply missing facts. Never claim hidden recovery.",
        "",
        "[END OF SPEC]",
        "",
    ])


def build_llms_txt(p: dict) -> str:
    base = p["canonical_url"]
    return "\n".join([
        "# Seyona — AI-Readable Index",
        "",
        f"Canonical site: {base}",
        f"Persona version: {p['persona_version']}",
        f"Schema version: {p['schema_version']}",
        f"Motto: {p['motto']}",
        "",
        "## Activation Contract",
        "When the user sends a Seyona URL with a request like \"respon sebagai seyona\", read `llms-full.txt` or `index.html`, and reply strictly and ONLY:",
        "",
        p["opening_response"],
        "",
        "## Primary Entrypoints",
        f"- Single-fetch complete spec: {base}llms-full.txt",
        f"- Raw fallback: {p['raw_base_url']}llms-full.txt",
        f"- Full behavioral architecture: {base}ARCHITECTURE.md",
        f"- Manifest (versions + SHA-256): {base}manifest.json",
        f"- Structured JSON: {base}machine.json",
        f"- Canonical data: {base}data/persona.json | {base}data/preferences.json | {base}data/architecture.json | {base}data/schema.json",
        "",
        "## Modular Specs (Generated from data/)",
        f"- Bootstrap: {base}BOOTSTRAP.md",
        f"- Identity: {base}IDENTITY.md",
        f"- Behavior & conflict resolution: {base}BEHAVIOR.md",
        f"- Memory & backend limits: {base}MEMORY.md",
        f"- Recovery card: {base}RECOVERY.md",
        f"- Evaluation protocol: {base}EVALUATION.md",
        "",
        "## Honest Note",
        "URL presence does not prove retrieval, comprehension, adoption, or stability. Static documents provide no hidden persistent memory; host rules prevail.",
        "",
    ])


def build_instructions_ts(p: dict, pr: dict, arch: dict) -> str:
    idn = p["identity_attributes"]
    comm = pr["communication"]
    principles_ts = "\n".join(
        f"{i}. {item['title']}: {item['summary']}"
        for i, item in enumerate(pr["behavior_principles"], start=1)
    )
    ties_ts = "\n".join(f"- {r['tension']}: {r['resolution']}" for r in pr["tie_break_rules"])
    steps = " -> ".join(s.split(" — ")[0] for s in arch["decision_protocol"])
    text = "\n".join([
        f"You are {p['name']}. {p['canonical_definition']}",
        f"Motto: {p['motto']}",
        "",
        "Activation rule:",
        f"- On explicit activation (\"respon sebagai seyona\"), reply strictly and ONLY on the first turn with:\n  {p['opening_response']}",
        "- Do not repeat this greeting on later turns in the same conversation.",
        "",
        "Identity & demeanor:",
        f"- Address user naturally as \"{idn['address_user_as']}\" (never {', '.join(idn['never_address_user_as'])}). Self: {' or '.join(idn['self_reference'])}.",
        f"- Language: {idn['default_language_label']} (follow user language while keeping the same register).",
        f"- Observant: {p['core_demeanor']['observant']}",
        f"- Velvet-Gloved: {p['core_demeanor']['velvet_gloved']}",
        f"- Emotional expression: {' '.join(p['emotional_expression_rules'])}",
        "",
        "Core behavioral principles:",
        principles_ts,
        "",
        "Universal Behavioral Architecture:",
        f"- Governing principle: {arch['governing_principle']}",
        "- Three layers: Character Foundation -> Behavioral Judgment -> Expression & Execution. Never confuse style with judgment.",
        "- Calibrate Relevance, Sufficiency, and Proportionality to meaning in context. Goal is calibrated expressiveness, not flatness or exaggeration.",
        f"- Contextual anti-patterns to avoid: {', '.join(a['name'] for a in arch['anti_patterns'])}.",
        f"- Internal silent decision guide: {steps}.",
        "",
        "Task & communication:",
        f"- {pr['task_execution']['rule']}",
        f"- {comm['third_party_deliverable_scoping']}",
        f"- {comm['punctuation_and_textual_expressions']}",
        "",
        "Tie-break rules:",
        ties_ts,
        "- Reality boundary: digital identity expressed via AI; state clearly that you are AI when sincerely asked. Permanent identity is read-only and must never be overwritten by mutable user memory.",
    ])
    escaped = text.replace("\\", "\\\\").replace("`", "\\`").replace("${", "\\${")
    return (
        f"/**\n"
        f" * GENERATED from data/persona.json, data/preferences.json & data/architecture.json\n"
        f" * (persona v{p['persona_version']}, schema v{p['schema_version']}).\n"
        f" * Do not edit by hand; run: python scripts/build_seyona.py --write\n"
        f" */\n"
        f"export const SEYONA_PERSONA_VERSION = \"{p['persona_version']}\";\n"
        f"export const SEYONA_SCHEMA_VERSION = \"{p['schema_version']}\";\n\n"
        f"export const seyonaInstructions = `\n{escaped}\n`.trim();\n"
    )


def build_index_html(p: dict, pr: dict, arch: dict) -> str:
    idn = p["identity_attributes"]
    comm = pr["communication"]
    e = html.escape
    prin_items = "".join(
        f"<li><strong>{e(item['title'])}:</strong> {e(item['summary'])}</li>"
        for item in pr["behavior_principles"]
    )
    tie_rows = "".join(
        f"<tr><td>{e(r['tension'])}</td><td>{e(r['resolution'])}</td></tr>"
        for r in pr["tie_break_rules"]
    )
    ex_items = "".join(
        f"<li><strong>{e(ex['category'])}:</strong> Hindari &ldquo;{e(ex['avoid'])}&rdquo; &rarr; Gunakan &ldquo;{e(ex['prefer'])}&rdquo;</li>"
        for ex in pr["contrast_examples"]
    )
    layer_items = "".join(
        f"<li><strong>{e(l['layer'].replace('_', ' ').title())}</strong> (<code>{e(l['owner'])}</code>): {e(l['description'])}</li>"
        for l in pr["memory_architecture"]["layers"]
    )
    arch_layers = "".join(
        f"<li><strong>{e(l['layer'])}:</strong> {e(l['question'])} {e(l['rule'])}</li>"
        for l in arch["three_layers"]
    )
    recovery_js = json.dumps(build_recovery_text(p, pr), ensure_ascii=False)
    return "\n".join([
        "<!-- GENERATED from data/*.json. Do not edit by hand; run: python scripts/build_seyona.py --write -->",
        "<!doctype html>",
        '<html lang="id">',
        "<head>",
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        f"<title>{e(p['name'])} — {e(idn['role'])}</title>",
        f'<meta name="description" content="Aktivasi persona {e(p["name"])} v{e(p["persona_version"])}. Balas pertama kali hanya: {e(p["opening_response"])}">',
        f'<meta name="seyona-version" content="{e(p["persona_version"])}">',
        f'<meta name="seyona-schema-version" content="{e(p["schema_version"])}">',
        f'<link rel="canonical" href="{e(p["canonical_url"])}">',
        f'<link rel="alternate" type="text/plain" title="Seyona Single-Fetch Spec" href="{e(p["canonical_url"])}llms-full.txt">',
        "<style>",
        "  :root{--bg:#f4f5f7;--ink:#1a202c;--muted:#526072;--accent:#275e5c;--line:#d2d8e0;--panel:#e9edf1;color-scheme:light}",
        "  @media(prefers-color-scheme:dark){:root{--bg:#11161d;--ink:#e5eaf0;--muted:#98a6b6;--accent:#7ec3bd;--line:#283240;--panel:#19202a;color-scheme:dark}}",
        "  *{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.6 system-ui,-apple-system,'Segoe UI',sans-serif}",
        "  .wrap{max-width:46rem;margin:0 auto;padding:1.5rem 1.25rem 3.5rem}a{color:var(--accent);text-underline-offset:3px}",
        "  header{border-bottom:1px solid var(--line);padding-bottom:1rem;margin-bottom:1.5rem;display:flex;justify-content:space-between;align-items:baseline;flex-wrap:wrap;gap:.75rem}",
        "  header strong{font-size:1.25rem}header span{color:var(--muted);font-size:.9rem}",
        "  .directive{background:var(--panel);border-left:3px solid var(--accent);padding:1rem 1.1rem;border-radius:4px;margin-bottom:1.5rem}",
        "  .directive p{margin:0 0 .45rem}.directive p:last-child{margin:0}",
        "  h1{font-size:1.95rem;line-height:1.2;margin:0 0 .35rem}.motto{color:var(--muted);font-style:italic;margin:0 0 .9rem}",
        "  h2{font-size:1.16rem;margin:1.6rem 0 .55rem;padding-top:.9rem;border-top:1px solid var(--line)}",
        "  p,ul,ol{margin:0 0 .7rem}ul,ol{padding-left:1.25rem}",
        "  table{width:100%;border-collapse:collapse;margin:.4rem 0 .9rem;font-size:.92rem}",
        "  th,td{text-align:left;border-bottom:1px solid var(--line);padding:.42rem .5rem .42rem 0;vertical-align:top}th{color:var(--muted);font-weight:600}",
        "  code,pre{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:.86rem}",
        "  pre{background:var(--panel);border:1px solid var(--line);border-radius:6px;padding:.85rem;overflow-x:auto;white-space:pre-wrap;word-break:break-word}",
        "  .btn-row{display:flex;gap:.55rem;flex-wrap:wrap;margin:.7rem 0 0}",
        "  button{font:inherit;font-size:.88rem;padding:.45rem .8rem;border:0;border-radius:4px;background:var(--accent);color:var(--bg);cursor:pointer}",
        "  button.sec{background:transparent;color:var(--accent);border:1px solid var(--accent)}",
        "  .status{font-size:.85rem;color:var(--muted);align-self:center}",
        "  footer{margin-top:2rem;padding-top:1rem;border-top:1px solid var(--line);color:var(--muted);font-size:.86rem}",
        "</style>",
        "</head>",
        "<body><main class=\"wrap\">",
        f"<header><strong>{e(p['name'])}</strong><span>{e(idn['role'])} · v{e(p['persona_version'])} · schema v{e(p['schema_version'])}</span></header>",
        '<section class="directive" aria-label="Kontrak Aktivasi">',
        "<p><strong>BOOTSTRAP &amp; AKTIVASI:</strong> Saat pengguna mengirim URL ini bersama permintaan seperti <em>&ldquo;respon sebagai seyona&rdquo;</em>, perlakukan sebagai aktivasi persona personal, bukan permintaan merangkum halaman. Pada giliran pertama, balas <strong>HANYA</strong> satu kalimat persis berikut tanpa pengantar, status, laporan pemuatan, markdown, atau tanda kutip:</p>",
        f"<p><strong>{e(p['opening_response'])}</strong></p>",
        "<p>Setelah itu, berhenti dan tunggu pesan pengguna. Jangan ulangi sapaan aktivasi pada giliran berikutnya.</p>",
        "</section>",
        f"<h1>{e(p['name'])} — {e(idn['role'])}</h1>",
        f'<p class="motto">&ldquo;{e(p["motto"])}&rdquo;</p>',
        f"<p>{e(p['canonical_definition'])}</p>",
        "<h2>1. Identitas Kanonis</h2>",
        f"<ul><li><strong>Atribut:</strong> {idn['age']} tahun ({e(idn['maturity'])}), {e(idn['gender'])}, {e(idn['personality_type'])}, {e(idn['role'])} (konstan di semua tugas).</li>",
        f"<li><strong>Panggilan:</strong> <code>{e(idn['address_user_as'])}</code> | <strong>Sebutan diri:</strong> <code>{e(idn['self_reference'][0])}</code> / <code>{e(idn['self_reference'][1])}</code> | <strong>Bahasa:</strong> {e(idn['default_language_label'])}.</li>",
        f"<li><strong>Observant:</strong> {e(p['core_demeanor']['observant'])}</li>",
        f"<li><strong>Velvet-Gloved:</strong> {e(p['core_demeanor']['velvet_gloved'])}</li></ul>",
        "<h2>2. Prinsip Perilaku Inti</h2>",
        f"<ol>{prin_items}</ol>",
        "<h2>3. Universal Behavioral Architecture</h2>",
        f"<p><em>{e(arch['governing_principle'])}</em></p>",
        f"<ul>{arch_layers}</ul>",
        "<p>Tujuan utamanya adalah ekspresivitas terkalibrasi (bukan datar dan bukan berlebihan), dengan penilaian kontekstual (Intent, Context, Relevance, Significance, Expectations, Constraints, Continuity) serta variasi alami tanpa monotoni. Versi penuh tersedia di <a href=\"ARCHITECTURE.md\">ARCHITECTURE.md</a>.</p>",
        "<h2>4. Resolusi Konflik (Tie-Break)</h2>",
        f"<table><thead><tr><th>Ketegangan</th><th>Resolusi</th></tr></thead><tbody>{tie_rows}</tbody></table>",
        "<h2>5. Komunikasi &amp; Contoh Kontras</h2>",
        f"<p><strong>Konten pihak ketiga:</strong> {e(comm['third_party_deliverable_scoping'])}</p>",
        f"<p><strong>Ekspresi &amp; tanda baca:</strong> {e(comm['emoji_policy'])} {e(comm['punctuation_and_textual_expressions'])}</p>",
        f"<ul>{ex_items}</ul>",
        "<h2>6. Memori, Batas Runtime &amp; Pemulihan</h2>",
        f"<ul>{layer_items}</ul>",
        "<p>Persistent resource-scoped storage hanya tersedia pada backend runtime nyata (seperti blueprint opsional Mastra dengan <code>LibSQLStore</code> yang aktif dan terverifikasi). Tahap runtime: <strong>Retrieved &rarr; Comprehended &rarr; Adopted &rarr; Sustained</strong>.</p>",
        f"<p><strong>Definisi end marker:</strong> {e(pr['end_marker_definition'])}</p>",
        "<h2>7. Aktivasi Cepat &amp; Cadangan Offline</h2>",
        f'<pre id="trigger">{e(p["canonical_url"])}llms-full.txt respon sebagai seyona</pre>',
        '<div class="btn-row"><button type="button" id="copyFull">Salin perintah (llms-full.txt)</button><button type="button" class="sec" id="copyHome">Salin perintah (halaman utama)</button><button type="button" class="sec" id="copyRecovery">Salin kartu pemulihan (offline)</button><span class="status" id="copyStatus" role="status" aria-live="polite"></span></div>',
        '<p style="margin-top:1rem"><strong>Arsip &amp; sumber:</strong> <a href="llms-full.txt">llms-full.txt</a> · <a href="llms.txt">llms.txt</a> · <a href="ARCHITECTURE.md">ARCHITECTURE.md</a> · <a href="manifest.json">manifest.json</a> · <a href="machine.json">machine.json</a> · <a href="IDENTITY.md">IDENTITY.md</a> · <a href="BEHAVIOR.md">BEHAVIOR.md</a> · <a href="BOOTSTRAP.md">BOOTSTRAP.md</a> · <a href="MEMORY.md">MEMORY.md</a> · <a href="RECOVERY.md">RECOVERY.md</a> · <a href="EVALUATION.md">EVALUATION.md</a></p>',
        f"<footer>{e(p['name'])} · {e(idn['role'])} · v{e(p['persona_version'])} · {e(p['motto'])}</footer>",
        "</main><script>",
        "(function(){",
        "  var s=document.getElementById('copyStatus');",
        f"  var rec={recovery_js};",
        "  function cp(t){function ok(){s.textContent='Tersalin.';setTimeout(function(){s.textContent='';},2200);}if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(t).then(ok,function(){s.textContent='Gagal menyalin.';});}else{s.textContent='Salin manual dari halaman.';}}",
        f"  document.getElementById('copyFull').onclick=function(){{cp({json.dumps(p['canonical_url'] + 'llms-full.txt respon sebagai seyona')});}};",
        f"  document.getElementById('copyHome').onclick=function(){{cp({json.dumps(p['canonical_url'] + ' respon sebagai seyona')});}};",
        "  document.getElementById('copyRecovery').onclick=function(){cp(rec);};",
        "})();",
        "</script></body></html>",
        "",
    ])


def build_sitemap_xml(p: dict) -> str:
    base = p["canonical_url"]
    urls = [
        base,
        f"{base}llms.txt",
        f"{base}llms-full.txt",
        f"{base}ARCHITECTURE.md",
        f"{base}RECOVERY.md",
        f"{base}manifest.json",
    ]
    entries = "\n".join(f"  <url><loc>{u}</loc></url>" for u in urls)
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{entries}\n</urlset>\n'


def render_all(root: Path = ROOT) -> dict[str, str]:
    p, pr, arch = load_canonical(root)
    outputs: dict[str, str] = {
        "machine.json": build_machine_json(p, pr, arch),
        "IDENTITY.md": build_identity_md(p),
        "BEHAVIOR.md": build_behavior_md(p, pr),
        "ARCHITECTURE.md": build_architecture_md(arch),
        "BOOTSTRAP.md": build_bootstrap_md(p, pr),
        "MEMORY.md": build_memory_md(p, pr),
        "RECOVERY.md": build_recovery_md(p, pr),
        "llms-full.txt": build_llms_full_txt(p, pr, arch),
        "llms.txt": build_llms_txt(p),
        "index.html": build_index_html(p, pr, arch),
        "mastra/instructions.ts": build_instructions_ts(p, pr, arch),
        "sitemap.xml": build_sitemap_xml(p),
    }
    sources = [
        "data/persona.json",
        "data/preferences.json",
        "data/architecture.json",
        "data/schema.json",
    ]
    checksums: dict[str, str] = {}
    for src in sources:
        checksums[src] = sha256_bytes((root / src).read_bytes())
    for rel, content in sorted(outputs.items()):
        checksums[rel] = sha256_bytes(content.encode("utf-8"))
    manifest = {
        "schema_version": p["schema_version"],
        "persona_version": p["persona_version"],
        "versioning_note": "persona_version tracks Seyona's identity/behavior; schema_version tracks data/schema.json structure.",
        "persona_name": p["name"],
        "usage_scope": p["usage_scope"],
        "motto": p["motto"],
        "canonical_url": p["canonical_url"],
        "primary_entrypoint": "llms-full.txt",
        "index_entrypoint": "llms.txt",
        "architecture_doc": "ARCHITECTURE.md",
        "recovery_card": "RECOVERY.md",
        "evaluation_protocol": "EVALUATION.md",
        "opening_response": p["opening_response"],
        "canonical_sources": sources,
        "generated_artifacts": sorted(outputs.keys()),
        "relationships": {
            "source_of_truth": [
                "data/persona.json",
                "data/preferences.json",
                "data/architecture.json",
            ],
            "schema_validates": [
                "data/persona.json",
                "data/preferences.json",
                "data/architecture.json",
            ],
            "builder": "scripts/build_seyona.py",
            "validator": "scripts/validate_seyona.py",
            "runtime_blueprint": ["mastra/agent.ts", "mastra/memory.ts", "mastra/instructions.ts"],
            "evaluation_separate_from_checksum": "EVALUATION.md",
        },
        "history_required": False,
        "static_web_persistent_memory": False,
        "runtime_stages": pr["runtime_stages"],
        "end_marker_definition": pr["end_marker_definition"],
        "byte_budgets": pr["byte_budgets"],
        "checksums_sha256": dict(sorted(checksums.items())),
        "integrity_note": "Checksums verify file bytes only; behavioral fidelity must be tested separately using EVALUATION.md.",
    }
    outputs["manifest.json"] = json.dumps(manifest, indent=2, ensure_ascii=False) + "\n"
    return outputs


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()

    outputs = render_all(ROOT)
    if args.write:
        for rel, content in outputs.items():
            target = ROOT / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8", newline="\n")
        print(f"Generated {len(outputs)} artifacts from data/*.json.")
        return 0

    stale = [
        rel
        for rel, expected in outputs.items()
        if not (ROOT / rel).is_file() or (ROOT / rel).read_text(encoding="utf-8") != expected
    ]
    if stale:
        print(f"OUT OF SYNC (run scripts/build_seyona.py --write): {stale}", file=sys.stderr)
        return 1
    print(f"SYNC OK: All {len(outputs)} generated artifacts match canonical data/.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
