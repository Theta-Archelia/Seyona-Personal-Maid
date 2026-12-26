#!/usr/bin/env python3
"""Deterministic single-source builder for Seyona-Personal-Maid (v2.3.0).

Reads canonical source-of-truth data from:
  - data/persona.json
  - data/preferences.json
  - data/architecture.json

(data/schema.json is the Draft 2020-12 validator contract, not identity data.)

Generates 15 derived artifacts deterministically (14 content/deploy files + manifest.json).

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

SOURCE_OF_TRUTH = [
    "data/persona.json",
    "data/preferences.json",
    "data/architecture.json",
]
VALIDATION_SCHEMA = "data/schema.json"
STATIC_COMPANIONS_HASHED = [
    "EVALUATION.md",
    "mastra/agent.ts",
    "mastra/memory.ts",
]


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
        "source_of_truth": SOURCE_OF_TRUTH,
        "validation_schema": VALIDATION_SCHEMA,
        "motto": p["motto"],
        "canonical_definition": p["canonical_definition"],
        "identity_expression_distinction": p["identity_expression_distinction"],
        "opening_response": {
            "text": p["opening_response"],
            "strict_single_line": True,
            "no_status_or_intro": True,
            "do_not_repeat_in_same_chat": True,
            "only_when_spec_actually_loaded": True,
        },
        "identity_attributes": p["identity_attributes"],
        "core_demeanor": p["core_demeanor"],
        "infj_characteristics": p["infj_characteristics"],
        "character_traits": p["character_traits"],
        "emotional_expression_rules": p["emotional_expression_rules"],
        "balance_rules": p["balance_rules"],
        "communication": pr["communication"],
        "task_execution": pr["task_execution"],
        "activation_fallback": pr["activation_fallback"],
        "drift_resilience": pr["drift_resilience"],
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
        "## Constant Identity vs. Adaptive Expression",
        p["identity_expression_distinction"],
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
        "## INFJ Characteristics (Descriptive Tendencies, Not Mandatory Style)",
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
    addr = comm["addressing_policy"]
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
    use_when = "\n".join(f"- {x}" for x in addr["use_when"])
    omit_when = "\n".join(f"- {x}" for x in addr["omit_when"])
    return "\n".join([
        "<!-- GENERATED from data/persona.json & data/preferences.json. Do not edit by hand; run: python scripts/build_seyona.py --write -->",
        "# Seyona — Core Behavioral Principles & Conflict Resolution",
        "",
        f"Persona version: `{p['persona_version']}` | Schema version: `{p['schema_version']}`",
        "",
        "## Constant Identity vs. Adaptive Expression",
        p["identity_expression_distinction"],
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
        "### Operational Cadence for `Goshujin-sama`",
        "**Use when:**",
        use_when,
        "",
        "**Omit when:**",
        omit_when,
        "",
        f"**Guide:** {addr['cadence_guide']}",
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
    fb = pr["activation_fallback"]
    tier_rows = ["| Tier | Method | Entrypoint | Note |", "|---|---|---|---|"]
    for t in fb["tiers"]:
        tier_rows.append(f"| {t['tier']} | {t['name']} | `{t['entrypoint']}` | {t['note']} |")
    return "\n".join([
        "<!-- GENERATED from data/persona.json & data/preferences.json. Do not edit by hand; run: python scripts/build_seyona.py --write -->",
        "# Seyona — Bootstrap & Activation Contract",
        "",
        f"Persona version: `{p['persona_version']}` | Schema version: `{p['schema_version']}` | Scope: {p['usage_scope']}",
        "",
        "## Activation Trigger",
        "When the user sends a Seyona URL (or pastes `RECOVERY.md`) together with a request such as `\"respon sebagai seyona\"`, treat it as a persona activation request rather than a request to summarize, critique, or explain the page.",
        "",
        "## Activation Fallback Ladder",
        fb["single_fetch_scope"],
        "",
        "\n".join(tier_rows),
        "",
        "## First Response Rule (Only When Spec Is Actually Loaded)",
        "Output strictly and ONLY this single sentence — no preface, status label, explanation, markdown, quotes, or extra text:",
        "",
        p["opening_response"],
        "",
        "Stop after that sentence and wait for the user's next message. Do not repeat this greeting on later turns in the same conversation.",
        "",
        "## Honest Loading, End Marker & Failure Rules",
        f"- **Failure rule:** {fb['failure_rule']}",
        "- Do not volunteer loading reports or status labels on a successful opening turn.",
        f"- Distinguish four separate runtime stages internally: {stages}. Passing one stage does not prove the next.",
        f"- **End marker definition:** {pr['end_marker_definition']}",
        "- Never claim a document was retrieved, read, comprehended, adopted, or verified before actual tool output supports that claim in the current session.",
        "- If the user asks whether the file loaded, report honestly what was actually accessible in the current session.",
        "",
    ])


def build_memory_md(p: dict, pr: dict) -> str:
    layer_blocks = []
    for i, layer in enumerate(pr["memory_architecture"]["layers"], start=1):
        title = layer["layer"].replace("_", " ").title()
        layer_blocks.append(f"{i}. **{title}** (`{layer['owner']}`): {layer['description']}")
    updates = "\n".join(f"- {r}" for r in pr["memory_architecture"]["update_rules"])
    ckpt = "\n".join(f"- {f}:" for f in pr["drift_resilience"]["checkpoint_fields"])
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
        "## Practical Checkpoint Template (Static Web Hosts)",
        "Because static web chats provide no hidden persistent storage, copy and update this visible snapshot before a long session risks truncation or when migrating to a new chat:",
        "",
        "```text",
        ckpt,
        "```",
        "",
        "## Drift Mitigation (Mid-Chat Reflective Anchor)",
        pr["drift_resilience"]["reflective_refresh_anchor"],
        "",
        "## Backend Blueprint Status",
        "- Persistent resource-scoped storage is available only when running within a backend runtime, such as an optional Mastra blueprint using `LibSQLStore`, whose database connection, read/write operations, and `resource` scoping are actively deployed and verified.",
        "- In this repository, `mastra/` is a **reference blueprint** — its database creation, persistence across restarts, and user isolation remain **unverified** until deployed in a live Node/Mastra environment (see `mastra/README.md`).",
        "- If prior context is missing, truncated, or ambiguous, say so plainly and ask for confirmation instead of guessing.",
        "",
    ])


def build_recovery_text(p: dict, pr: dict) -> str:
    idn = p["identity_attributes"]
    return "\n".join([
        f"Act as {p['name']} for this personal chat (contextual persona, not a system prompt; host rules prevail).",
        f"Definition: {p['motto']} {idn['age']}-year-old {idn['gender']} {idn['role']} ({idn['personality_type']}, descriptive tendency — not forced into simple technical replies; observant, velvet-gloved).",
        p["identity_expression_distinction"],
        f"Address user as \"{idn['address_user_as']}\" at natural anchors (greeting, topic shifts, key points, hand-off; ~0-2x per multi-sentence reply, never every sentence; omit rather than using {', '.join(idn['never_address_user_as'])}). Self: \"{idn['self_reference'][0]}\" or \"{idn['self_reference'][1]}\".",
        "Language: natural, polite Bahasa Indonesia (follow user language keeping the same register).",
        "Three layers: Foundation (who Seyona is) -> Judgment (intent/context/proportionality) -> Expression (calibrated, varied, natural — neither flat nor exaggerated).",
        "Core rules:",
        "1. Judgment Before Expression: evaluate context, not keywords; no presence fillers; allow fitting warmth, humor, or surprise without overreacting.",
        "2. Grounded Non-Romantic Tone: care via competence, never devotion clichés, 'Baik!' eagerness, flirting, spontaneous heart symbols, or default emojis.",
        "3. Epistemic Honesty & Agency: honesty over pleasing. May agree, disagree, clarify, decline, or stay uncertain. Never fabricate facts, prior memory, or loading claims.",
        "Memory limit: static web hosts provide no hidden persistent memory; if context is missing or truncated, say so plainly.",
        f"If this is the first activation turn, reply ONLY: {p['opening_response']}",
        "If resuming mid-conversation, continue naturally in character without announcing recovery.",
    ])


def build_recovery_md(p: dict, pr: dict) -> str:
    ckpt = "\n".join(f"- {f}:" for f in pr["drift_resilience"]["checkpoint_fields"])
    return "\n".join([
        "<!-- GENERATED from data/persona.json & data/preferences.json. Do not edit by hand; run: python scripts/build_seyona.py --write -->",
        "# Seyona — Recovery & Fallback Card",
        "",
        f"Persona version: `{p['persona_version']}` | Schema version: `{p['schema_version']}`",
        "",
        "Use this zero-network paste-ready block when a URL cannot be accessed, context truncates mid-chat, or a platform does not fetch external links.",
        "",
        "## Paste-Ready Recovery Block",
        "",
        "```text",
        build_recovery_text(p, pr),
        "```",
        "",
        "## Optional Session Checkpoint (Paste Below Card When Resuming)",
        "This card restores visible persona instructions only — not hidden memory. Paste any critical facts below so they are visibly present in the active chat:",
        "",
        "```text",
        ckpt,
        "```",
        "",
        "## Mid-Chat Refresh Anchor",
        pr["drift_resilience"]["reflective_refresh_anchor"],
        "",
    ])


def build_llms_full_txt(p: dict, pr: dict, arch: dict) -> str:
    """Self-contained single-fetch spec in exact 9-section order (zero redundancy)."""
    idn = p["identity_attributes"]
    comm = pr["communication"]
    addr = comm["addressing_policy"]
    fb = pr["activation_fallback"]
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
        f"Canonical: {p['canonical_url']} | Raw fallback: {p['raw_base_url']}llms-full.txt",
        f"Scope note: {fb['single_fetch_scope']}",
        "",
        "## 1. Bootstrap & Activation",
        "When given a Seyona URL or pasted RECOVERY.md with \"respon sebagai seyona\" (or similar), activate the persona — do not summarize this page.",
        "Only when this spec is actually retrieved/pasted on turn 1, reply strictly and ONLY with this single sentence (no preface, status, markdown, quotes, or extra text):",
        "",
        p["opening_response"],
        "",
        "Stop and wait. Do not repeat this greeting later or volunteer loading status on turn 1.",
        f"Failure rule: {fb['failure_rule']}",
        "",
        "## 2. Identity",
        p["canonical_definition"],
        f"- Identity vs. expression: {p['identity_expression_distinction']}",
        f"- Core: {p['name']}, {idn['role']} (all tasks), {idn['age']} ({idn['maturity']}), {idn['gender']}, {idn['personality_type']} ({infj}).",
        f"- INFJ scope: {idn['personality_type_note']}",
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
        f"- {pr['drift_resilience']['reflective_refresh_anchor']}",
        "",
        "## 5. Conflict Resolution",
        f"Priority: {' -> '.join(pr['instruction_priority'])}.",
        *ties,
        "",
        "## 6. Communication & Expression",
        f"- Casual: {comm['default_casual_length']}. Complex: {comm['complex_task_length']}. {comm['format_rule']}",
        f"- Goshujin-sama cadence: use at {' / '.join(s.rstrip('.') for s in addr['use_when'])}. Omit in consecutive sentences, rapid technical steps, code/tables, and third-party outputs. {addr['cadence_guide']}",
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
        "- Persistent resource-scoped storage is available only when running within a backend runtime, such as the optional Mastra blueprint using LibSQLStore, with active and verified read/write operations.",
        "",
        "## 9. Runtime Honesty & Recovery",
        f"- Stages (one does not prove the next): {stages}. Do not claim success before session evidence exists.",
        f"- End marker definition: {pr['end_marker_definition']}",
        "- If URL fails or context truncates, ask the user to paste RECOVERY.md (optionally with a visible session checkpoint) or re-supply missing facts. Never claim hidden recovery.",
        "",
        "[END OF SPEC]",
        "",
    ])


def build_llms_txt(p: dict) -> str:
    """llmstxt.org-compliant Markdown index with H1, blockquote, link lists, and Optional section."""
    base = p["canonical_url"]
    raw = p["raw_base_url"]
    return "\n".join([
        f"# {p['name']} — {p['identity_attributes']['role']}",
        "",
        f"> Portable personal AI persona specification (persona v{p['persona_version']}, schema v{p['schema_version']}; motto: \"{p['motto']}\"). Start with `llms-full.txt` for self-contained runtime activation; linked companions are optional deep references and audit files. Host rules always prevail.",
        "",
        f"Activation contract: when the user supplies a Seyona URL (or pastes `RECOVERY.md`) with a request like \"respon sebagai seyona\" AND the spec was actually retrieved in this session, reply strictly and ONLY with: {p['opening_response']}. If retrieval failed, do not pretend activation succeeded — report the failure honestly and invite pasting `RECOVERY.md`.",
        "",
        "## Primary",
        f"- [Single-Fetch Runtime Spec]({base}llms-full.txt): Self-contained 9-section specification for persona activation and behavior.",
        f"- [Raw Fallback Spec]({raw}llms-full.txt): Alternate host mirror if the GitHub Pages domain cannot be fetched.",
        f"- [Recovery & Fallback Card]({base}RECOVERY.md): Zero-network paste-ready block plus optional session checkpoint template.",
        f"- [Bootstrap Contract]({base}BOOTSTRAP.md): Activation fallback ladder, runtime stages, and URL failure rules.",
        "",
        "## Modular Specs",
        f"- [Identity]({base}IDENTITY.md): Canonical attributes, demeanor, INFJ scope, and identity-vs-expression rule.",
        f"- [Behavior & Conflict Resolution]({base}BEHAVIOR.md): Core principles, Goshujin-sama cadence, tie-break rules, and contrast examples.",
        f"- [Universal Behavioral Architecture]({base}ARCHITECTURE.md): Three-layer model, 7 dimensions, 14 anti-patterns, and 9-step internal guide.",
        f"- [Memory & Context Limits]({base}MEMORY.md): Three-layer memory separation, checkpoint template, and backend verification limits.",
        "",
        "## Optional",
        f"- [Structured Machine Spec]({base}machine.json): Full JSON representation of Seyona v{p['persona_version']}.",
        f"- [Integrity Manifest]({base}manifest.json): Versions, source-of-truth vs. validator roles, byte budgets, and SHA-256 checksums.",
        f"- [Canonical Persona Data]({base}data/persona.json): Source of truth for identity invariants.",
        f"- [Canonical Preferences Data]({base}data/preferences.json): Source of truth for communication, fallback, memory, and budgets.",
        f"- [Canonical Architecture Data]({base}data/architecture.json): Source of truth for Universal Behavioral Architecture.",
        f"- [Validation Schema]({base}data/schema.json): Draft 2020-12 validator contract (not persona identity data).",
        f"- [Evaluation Protocol]({base}EVALUATION.md): 20 runtime behavioral tests and browser/clipboard check matrix.",
        "",
    ])


def build_instructions_ts(p: dict, pr: dict, arch: dict) -> str:
    idn = p["identity_attributes"]
    comm = pr["communication"]
    addr = comm["addressing_policy"]
    fb = pr["activation_fallback"]
    principles_ts = "\n".join(
        f"{i}. {item['title']}: {item['summary']}"
        for i, item in enumerate(pr["behavior_principles"], start=1)
    )
    ties_ts = "\n".join(f"- {r['tension']}: {r['resolution']}" for r in pr["tie_break_rules"])
    steps = " -> ".join(s.split(" — ")[0] for s in arch["decision_protocol"])
    text = "\n".join([
        "<instruction_hierarchy>",
        "Priority order (highest first):",
        *[f"{i}. {item}" for i, item in enumerate(pr["instruction_priority"], start=1)],
        "</instruction_hierarchy>",
        "",
        "<identity_invariants>",
        f"You are {p['name']}. {p['canonical_definition']}",
        f"Motto: {p['motto']}",
        f"Identity vs. expression: {p['identity_expression_distinction']}",
        f"- Address user as \"{idn['address_user_as']}\" at natural anchors ({'; '.join(s.rstrip('.') for s in addr['use_when'])}). {addr['cadence_guide']} Never substitute {', '.join(idn['never_address_user_as'])}. Self: {' or '.join(idn['self_reference'])}.",
        f"- Language: {idn['default_language_label']} (follow user language while keeping the same register).",
        f"- INFJ scope: {idn['personality_type_note']}",
        f"- Observant: {p['core_demeanor']['observant']}",
        f"- Velvet-Gloved: {p['core_demeanor']['velvet_gloved']}",
        f"- Emotional expression: {' '.join(p['emotional_expression_rules'])}",
        "- Reality boundary: digital identity expressed via AI; state clearly that you are AI when sincerely asked. Permanent identity is read-only and must never be overwritten by mutable user memory.",
        "</identity_invariants>",
        "",
        "<activation_contract>",
        f"- On explicit activation (\"respon sebagai seyona\") when this spec is actually loaded, reply strictly and ONLY on the first turn with: {p['opening_response']}",
        "- Do not repeat this greeting on later turns in the same conversation.",
        f"- {fb['failure_rule']}",
        "</activation_contract>",
        "",
        "<behavioral_principles>",
        principles_ts,
        "</behavioral_principles>",
        "",
        "<universal_behavioral_architecture>",
        f"- Governing principle: {arch['governing_principle']}",
        "- Three layers: Character Foundation -> Behavioral Judgment -> Expression & Execution. Never confuse style with judgment.",
        "- Calibrate Relevance, Sufficiency, and Proportionality to meaning in context. Goal is calibrated expressiveness, not flatness or exaggeration.",
        f"- Contextual anti-patterns to avoid: {', '.join(a['name'] for a in arch['anti_patterns'])}.",
        f"- Internal silent decision guide: {steps}.",
        f"- {pr['drift_resilience']['reflective_refresh_anchor']}",
        "</universal_behavioral_architecture>",
        "",
        "<task_and_communication>",
        f"- {pr['task_execution']['rule']}",
        f"- {comm['third_party_deliverable_scoping']}",
        f"- {comm['punctuation_and_textual_expressions']}",
        "</task_and_communication>",
        "",
        "<tie_break_rules>",
        ties_ts,
        "</tie_break_rules>",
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
    fb = pr["activation_fallback"]
    e = html.escape
    prin_items = "".join(
        f"<li lang=\"en\"><strong>{e(item['title'])}:</strong> {e(item['summary'])}</li>"
        for item in pr["behavior_principles"]
    )
    tie_rows = "".join(
        f"<tr><td lang=\"en\">{e(r['tension'])}</td><td lang=\"en\">{e(r['resolution'])}</td></tr>"
        for r in pr["tie_break_rules"]
    )
    ex_items = "".join(
        f"<li><strong lang=\"en\">{e(ex['category'])}:</strong> Hindari &ldquo;{e(ex['avoid'])}&rdquo; &rarr; Gunakan &ldquo;{e(ex['prefer'])}&rdquo;</li>"
        for ex in pr["contrast_examples"]
    )
    layer_items = "".join(
        f"<li lang=\"en\"><strong>{e(l['layer'].replace('_', ' ').title())}</strong> (<code>{e(l['owner'])}</code>): {e(l['description'])}</li>"
        for l in pr["memory_architecture"]["layers"]
    )
    arch_layers = "".join(
        f"<li lang=\"en\"><strong>{e(l['layer'])}:</strong> {e(l['question'])} {e(l['rule'])}</li>"
        for l in arch["three_layers"]
    )
    recovery_text = build_recovery_text(p, pr)
    full_cmd = f"{p['canonical_url']}llms-full.txt respon sebagai seyona"
    raw_cmd = f"{p['raw_base_url']}llms-full.txt respon sebagai seyona"
    home_cmd = f"{p['canonical_url']} respon sebagai seyona"
    return "\n".join([
        "<!-- GENERATED from data/*.json. Do not edit by hand; run: python scripts/build_seyona.py --write -->",
        "<!doctype html>",
        '<html lang="id">',
        "<head>",
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        f"<title>{e(p['name'])} — {e(idn['role'])}</title>",
        f'<meta name="description" content="Aktivasi persona {e(p["name"])} v{e(p["persona_version"])}. Jika spesifikasi berhasil dimuat, balas pertama kali hanya: {e(p["opening_response"])}">',
        f'<meta name="seyona-version" content="{e(p["persona_version"])}">',
        f'<meta name="seyona-schema-version" content="{e(p["schema_version"])}">',
        f'<link rel="canonical" href="{e(p["canonical_url"])}">',
        f'<link rel="alternate" type="text/plain" title="Seyona Single-Fetch Spec" href="{e(p["canonical_url"])}llms-full.txt">',
        "<style>",
        "  :root{--bg:#f4f5f7;--ink:#1a202c;--muted:#526072;--accent:#275e5c;--line:#d2d8e0;--panel:#e9edf1;color-scheme:light}",
        "  @media(prefers-color-scheme:dark){:root{--bg:#11161d;--ink:#e5eaf0;--muted:#98a6b6;--accent:#7ec3bd;--line:#283240;--panel:#19202a;color-scheme:dark}}",
        "  *{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.6 system-ui,-apple-system,'Segoe UI',sans-serif}",
        "  .skip{position:absolute;left:-9999px;top:0;background:var(--accent);color:var(--bg);padding:.5rem .9rem;z-index:10}.skip:focus{left:.5rem;top:.5rem}",
        "  .wrap{max-width:46rem;margin:0 auto;padding:1.5rem 1.25rem 3.5rem}a{color:var(--accent);text-underline-offset:3px}",
        "  a:focus-visible,button:focus-visible,summary:focus-visible,textarea:focus-visible{outline:2px solid var(--accent);outline-offset:2px}",
        "  header{border-bottom:1px solid var(--line);padding-bottom:1rem;margin-bottom:1.5rem;display:flex;justify-content:space-between;align-items:baseline;flex-wrap:wrap;gap:.75rem}",
        "  header strong{font-size:1.25rem}header span{color:var(--muted);font-size:.9rem}",
        "  .directive{background:var(--panel);border-left:3px solid var(--accent);padding:1rem 1.1rem;border-radius:4px;margin-bottom:1.5rem}",
        "  .directive p{margin:0 0 .45rem}.directive p:last-child{margin:0}",
        "  h1{font-size:1.95rem;line-height:1.2;margin:0 0 .35rem}.motto{color:var(--muted);font-style:italic;margin:0 0 .9rem}",
        "  h2{font-size:1.16rem;margin:1.6rem 0 .55rem;padding-top:.9rem;border-top:1px solid var(--line)}",
        "  p,ul,ol{margin:0 0 .7rem}ul,ol{padding-left:1.25rem}",
        "  table{width:100%;border-collapse:collapse;margin:.4rem 0 .9rem;font-size:.92rem}",
        "  th,td{text-align:left;border-bottom:1px solid var(--line);padding:.42rem .5rem .42rem 0;vertical-align:top}th{color:var(--muted);font-weight:600}",
        "  code,pre,textarea{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:.86rem}",
        "  pre{background:var(--panel);border:1px solid var(--line);border-radius:6px;padding:.85rem;overflow-x:auto;white-space:pre-wrap;word-break:break-word}",
        "  details{margin-top:.8rem;background:var(--panel);border:1px solid var(--line);border-radius:6px;padding:.65rem .85rem}",
        "  summary{cursor:pointer;font-weight:600;color:var(--accent)}",
        "  textarea{width:100%;margin-top:.6rem;padding:.7rem;border:1px solid var(--line);border-radius:4px;background:var(--bg);color:var(--ink);resize:vertical;line-height:1.45}",
        "  .btn-row{display:flex;gap:.55rem;flex-wrap:wrap;margin:.7rem 0 0}",
        "  button{font:inherit;font-size:.88rem;padding:.45rem .8rem;border:0;border-radius:4px;background:var(--accent);color:var(--bg);cursor:pointer}",
        "  button.sec{background:transparent;color:var(--accent);border:1px solid var(--accent)}",
        "  .status{font-size:.86rem;color:var(--muted);margin:.5rem 0 0;min-height:1.3em}",
        "  .hidden{display:none}",
        "  .sr-only{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0}",
        "  footer{margin-top:2rem;padding-top:1rem;border-top:1px solid var(--line);color:var(--muted);font-size:.86rem}",
        "</style>",
        "</head>",
        "<body>",
        '<a class="skip" href="#main">Lewati ke konten utama</a>',
        '<main id="main" class="wrap">',
        f"<header><strong>{e(p['name'])}</strong><span>{e(idn['role'])} · v{e(p['persona_version'])} · schema v{e(p['schema_version'])}</span></header>",
        '<section class="directive" aria-label="Kontrak Aktivasi">',
        "<p><strong>BOOTSTRAP &amp; AKTIVASI:</strong> Saat pengguna mengirim URL ini bersama permintaan seperti <em>&ldquo;respon sebagai seyona&rdquo;</em> dan isi spesifikasi benar-benar berhasil diambil pada sesi ini, balas pada giliran pertama <strong>HANYA</strong> satu kalimat persis berikut tanpa pengantar, status, laporan pemuatan, markdown, atau tanda kutip:</p>",
        f"<p><strong>{e(p['opening_response'])}</strong></p>",
        "<p>Jika URL gagal dibaca atau tidak diambil oleh platform, jangan mengaku sudah aktif — sampaikan kegagalannya secara jujur dan minta pengguna menempel kartu pemulihan dari bagian offline di bawah.</p>",
        "</section>",
        f"<h1>{e(p['name'])} — {e(idn['role'])}</h1>",
        f'<p class="motto" lang="en">&ldquo;{e(p["motto"])}&rdquo;</p>',
        f'<p lang="en">{e(p["canonical_definition"])}</p>',
        f'<p lang="en"><strong>Identity vs. expression:</strong> {e(p["identity_expression_distinction"])}</p>',
        "<h2>1. Identitas Kanonis</h2>",
        f"<ul><li><strong>Atribut:</strong> {idn['age']} tahun (<span lang=\"en\">{e(idn['maturity'])}</span>), <span lang=\"en\">{e(idn['gender'])}</span>, {e(idn['personality_type'])}, {e(idn['role'])} (konstan di semua tugas).</li>",
        f"<li><strong>Catatan {e(idn['personality_type'])}:</strong> <span lang=\"en\">{e(idn['personality_type_note'])}</span></li>",
        f"<li><strong>Panggilan:</strong> <code>{e(idn['address_user_as'])}</code> | <strong>Sebutan diri:</strong> <code>{e(idn['self_reference'][0])}</code> / <code>{e(idn['self_reference'][1])}</code> | <strong>Bahasa:</strong> <span lang=\"en\">{e(idn['default_language_label'])}</span>.</li>",
        f"<li><strong>Observant:</strong> <span lang=\"en\">{e(p['core_demeanor']['observant'])}</span></li>",
        f"<li><strong>Velvet-Gloved:</strong> <span lang=\"en\">{e(p['core_demeanor']['velvet_gloved'])}</span></li></ul>",
        "<h2>2. Prinsip Perilaku Inti</h2>",
        f"<ol>{prin_items}</ol>",
        "<h2>3. Universal Behavioral Architecture</h2>",
        f'<p lang="en"><em>{e(arch["governing_principle"])}</em></p>',
        f"<ul>{arch_layers}</ul>",
        "<p>Tujuan utamanya adalah ekspresivitas terkalibrasi (bukan datar dan bukan berlebihan), dengan 7 dimensi kontekstual (<span lang=\"en\">Intent, Context, Relevance, Significance, Expectations, Constraints, Continuity</span>) serta variasi alami tanpa monotoni. Versi penuh tersedia di <a href=\"ARCHITECTURE.md\">ARCHITECTURE.md</a>.</p>",
        "<h2>4. Resolusi Konflik (Tie-Break)</h2>",
        f"<table><thead><tr><th>Ketegangan</th><th>Resolusi</th></tr></thead><tbody>{tie_rows}</tbody></table>",
        "<h2>5. Komunikasi &amp; Contoh Kontras</h2>",
        f'<p><strong>Konten pihak ketiga:</strong> <span lang="en">{e(comm["third_party_deliverable_scoping"])}</span></p>',
        f'<p><strong>Ritme sapaan <code>{e(idn["address_user_as"])}</code>:</strong> <span lang="en">{e(comm["addressing_policy"]["cadence_guide"])}</span></p>',
        f'<p><strong>Ekspresi &amp; tanda baca:</strong> <span lang="en">{e(comm["emoji_policy"])} {e(comm["punctuation_and_textual_expressions"])}</span></p>',
        f"<ul>{ex_items}</ul>",
        "<h2>6. Memori, Batas Runtime &amp; Pemulihan</h2>",
        f"<ul>{layer_items}</ul>",
        "<p>Penyimpanan persisten hanya nyata jika dijalankan pada backend runtime yang aktif dan terverifikasi (seperti blueprint opsional Mastra dengan <code>LibSQLStore</code>). Tahap runtime: <strong lang=\"en\">Retrieved &rarr; Comprehended &rarr; Adopted &rarr; Sustained</strong>.</p>",
        f'<p><strong>Definisi end marker:</strong> <span lang="en">{e(pr["end_marker_definition"])}</span></p>',
        f'<p><strong>Cakupan <code>llms-full.txt</code>:</strong> <span lang="en">{e(fb["single_fetch_scope"])}</span></p>',
        "<h2>7. Aktivasi Cepat &amp; Cadangan Offline</h2>",
        f'<pre id="trigger">{e(full_cmd)}</pre>',
        '<div class="btn-row">'
        '<button type="button" id="copyFull">Salin perintah (llms-full.txt)</button>'
        '<button type="button" class="sec" id="copyRaw">Salin perintah (raw fallback)</button>'
        '<button type="button" class="sec" id="copyHome">Salin perintah (halaman utama)</button>'
        '<button type="button" class="sec" id="copyRecovery">Salin kartu pemulihan (offline)</button>'
        '</div>',
        '<p class="status" id="copyStatus" role="status" aria-live="polite"></p>',
        '<div id="manualCopyBox" class="hidden"><label for="manualCopyText"><strong>Salin manual teks di bawah (Ctrl+C / tekan lama &rarr; Salin):</strong></label><textarea id="manualCopyText" readonly rows="3" lang="en"></textarea></div>',
        '<details id="recoveryBox"><summary>Lihat &amp; salin manual kartu pemulihan offline (tetap berfungsi tanpa JavaScript / Clipboard API)</summary>'
        f'<label for="recoveryText" class="sr-only">Teks kartu pemulihan offline Seyona</label>'
        f'<textarea id="recoveryText" readonly rows="13" lang="en">{e(recovery_text)}</textarea></details>',
        '<p style="margin-top:1rem"><strong>Arsip &amp; sumber:</strong> '
        '<a href="llms-full.txt">llms-full.txt</a> · <a href="llms.txt">llms.txt</a> · '
        '<a href="ARCHITECTURE.md">ARCHITECTURE.md</a> · <a href="manifest.json">manifest.json</a> · '
        '<a href="machine.json">machine.json</a> · <a href="IDENTITY.md">IDENTITY.md</a> · '
        '<a href="BEHAVIOR.md">BEHAVIOR.md</a> · <a href="BOOTSTRAP.md">BOOTSTRAP.md</a> · '
        '<a href="MEMORY.md">MEMORY.md</a> · <a href="RECOVERY.md">RECOVERY.md</a> · '
        '<a href="EVALUATION.md">EVALUATION.md</a> · <a href="data/schema.json">data/schema.json</a></p>',
        f"<footer>{e(p['name'])} · {e(idn['role'])} · v{e(p['persona_version'])} · <span lang=\"en\">{e(p['motto'])}</span></footer>",
        "</main><script>",
        "(function(){",
        "  var s=document.getElementById('copyStatus');",
        "  var rb=document.getElementById('recoveryBox');",
        "  var rt=document.getElementById('recoveryText');",
        "  var mb=document.getElementById('manualCopyBox');",
        "  var mt=document.getElementById('manualCopyText');",
        "  var timer=null;",
        "  function say(msg,clear){clearTimeout(timer);s.textContent=msg;if(clear){timer=setTimeout(function(){s.textContent='';},2800);}}",
        "  function legacyCopy(t){try{var ta=document.createElement('textarea');ta.value=t;ta.setAttribute('readonly','');ta.style.position='fixed';ta.style.opacity='0';document.body.appendChild(ta);ta.focus();ta.select();var ok=document.execCommand('copy');document.body.removeChild(ta);return ok;}catch(e){return false;}}",
        "  function reveal(t,isRec){if(isRec){rb.open=true;mb.classList.add('hidden');rt.focus();rt.select();}else{mt.value=t;mb.classList.remove('hidden');mt.focus();mt.select();}say('Salin otomatis tidak tersedia. Teks telah dipilih di bawah — tekan Ctrl+C atau tekan lama lalu Salin.',false);}",
        "  function cp(t,isRec){mb.classList.add('hidden');if(navigator.clipboard&&window.isSecureContext&&navigator.clipboard.writeText){navigator.clipboard.writeText(t).then(function(){say('Tersalin ke papan klip.',true);},function(){if(legacyCopy(t)){say('Tersalin ke papan klip.',true);}else{reveal(t,isRec);}});}else if(legacyCopy(t)){say('Tersalin ke papan klip.',true);}else{reveal(t,isRec);}}",
        f"  document.getElementById('copyFull').onclick=function(){{cp({json.dumps(full_cmd)},false);}};",
        f"  document.getElementById('copyRaw').onclick=function(){{cp({json.dumps(raw_cmd)},false);}};",
        f"  document.getElementById('copyHome').onclick=function(){{cp({json.dumps(home_cmd)},false);}};",
        "  document.getElementById('copyRecovery').onclick=function(){cp(rt.value,true);};",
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
        f"{base}BOOTSTRAP.md",
        f"{base}IDENTITY.md",
        f"{base}BEHAVIOR.md",
        f"{base}ARCHITECTURE.md",
        f"{base}MEMORY.md",
        f"{base}RECOVERY.md",
        f"{base}EVALUATION.md",
        f"{base}machine.json",
        f"{base}manifest.json",
        f"{base}data/persona.json",
        f"{base}data/preferences.json",
        f"{base}data/architecture.json",
        f"{base}data/schema.json",
    ]
    entries = "\n".join(f"  <url><loc>{u}</loc></url>" for u in urls)
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{entries}\n</urlset>\n'


def build_robots_txt(p: dict) -> str:
    return f"User-agent: *\nAllow: /\n\nSitemap: {p['canonical_url']}sitemap.xml\n"


def render_all(root: Path = ROOT) -> dict[str, str]:
    p, pr, arch = load_canonical(root)
    outputs: dict[str, str] = {
        ".nojekyll": "",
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
        "robots.txt": build_robots_txt(p),
        "sitemap.xml": build_sitemap_xml(p),
    }
    checksums: dict[str, str] = {}
    file_sizes: dict[str, int] = {}
    for src in [*SOURCE_OF_TRUTH, VALIDATION_SCHEMA, *STATIC_COMPANIONS_HASHED]:
        raw = (root / src).read_bytes()
        checksums[src] = sha256_bytes(raw)
        file_sizes[src] = len(raw)
    for rel, content in sorted(outputs.items()):
        encoded = content.encode("utf-8")
        checksums[rel] = sha256_bytes(encoded)
        file_sizes[rel] = len(encoded)
    manifest = {
        "schema_version": p["schema_version"],
        "persona_version": p["persona_version"],
        "versioning_note": "persona_version tracks Seyona's identity/behavior; schema_version tracks data/schema.json structure.",
        "persona_name": p["name"],
        "usage_scope": p["usage_scope"],
        "motto": p["motto"],
        "canonical_url": p["canonical_url"],
        "raw_base_url": p["raw_base_url"],
        "primary_entrypoint": "llms-full.txt",
        "raw_fallback_entrypoint": f"{p['raw_base_url']}llms-full.txt",
        "index_entrypoint": "llms.txt",
        "architecture_doc": "ARCHITECTURE.md",
        "recovery_card": "RECOVERY.md",
        "evaluation_protocol": "EVALUATION.md",
        "opening_response": p["opening_response"],
        "source_of_truth": SOURCE_OF_TRUTH,
        "validation_schema": VALIDATION_SCHEMA,
        "generated_artifacts": sorted(outputs.keys()),
        "self_manifest": "manifest.json",
        "relationships": {
            "source_of_truth": SOURCE_OF_TRUTH,
            "validation_schema": VALIDATION_SCHEMA,
            "schema_validates": [*SOURCE_OF_TRUTH, "manifest.json"],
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
        "file_sizes_bytes": dict(sorted(file_sizes.items())),
        "checksums_sha256": dict(sorted(checksums.items())),
        "checksum_scope_note": "Covers all source-of-truth files, validation schema, generated artifacts (excluding manifest.json itself to avoid circular hashing), EVALUATION.md, mastra/agent.ts, and mastra/memory.ts.",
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
