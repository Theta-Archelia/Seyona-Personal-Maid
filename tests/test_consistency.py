#!/usr/bin/env python3
"""Unit, schema, compression, and semantic consistency tests for Seyona-Personal-Maid (v2.4.0)."""
from __future__ import annotations

import copy
import html
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build_seyona  # noqa: E402
import validate_seyona  # noqa: E402


class TestSeyonaConsistency(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.persona = build_seyona.load_json_strict(ROOT / "data/persona.json")
        cls.prefs = build_seyona.load_json_strict(ROOT / "data/preferences.json")
        cls.arch = build_seyona.load_json_strict(ROOT / "data/architecture.json")
        cls.schema = build_seyona.load_json_strict(ROOT / "data/schema.json")
        cls.outputs = build_seyona.render_all(ROOT)

    def test_build_is_deterministic(self) -> None:
        self.assertEqual(self.outputs, build_seyona.render_all(ROOT))

    def test_version_separation(self) -> None:
        self.assertNotEqual(self.persona["persona_version"], self.persona["schema_version"])
        self.assertEqual(self.persona["persona_version"], self.prefs["persona_version"])
        self.assertEqual(self.persona["persona_version"], self.arch["persona_version"])
        self.assertEqual(self.persona["schema_version"], self.arch["schema_version"])
        self.assertEqual(self.persona["schema_version"], self.schema["schema_version"])

    def test_strict_schema_rejects_bad_types_and_extra_keys(self) -> None:
        bad_persona = copy.deepcopy(self.persona)
        bad_persona["identity_attributes"]["age"] = "26"
        bad_persona["opening_response"] = "Hai\nGoshujin-sama"
        bad_persona["unexpected_field"] = True
        errs: list[str] = []
        validate_seyona.validate_json_schema(
            bad_persona, {"$ref": "#/$defs/persona"}, self.schema, "persona.json", errs
        )
        self.assertTrue(any("age" in e and "integer" in e for e in errs), errs)
        self.assertTrue(any("opening_response" in e for e in errs), errs)
        self.assertTrue(any("unexpected_field" in e for e in errs), errs)

    def test_strict_schema_rejects_duplicate_items_bad_url_and_path_traversal(self) -> None:
        bad_persona = copy.deepcopy(self.persona)
        bad_persona["character_traits"].append(bad_persona["character_traits"][0])
        bad_persona["canonical_url"] = "https://localhost"
        errs: list[str] = []
        validate_seyona.validate_json_schema(
            bad_persona, {"$ref": "#/$defs/persona"}, self.schema, "persona.json", errs
        )
        self.assertTrue(any("duplicate item" in e for e in errs), errs)
        self.assertTrue(any("canonical_url" in e for e in errs), errs)

        bad_prefs = copy.deepcopy(self.prefs)
        bad_prefs["byte_budgets"]["../secret.txt"] = 2000
        errs2: list[str] = []
        validate_seyona.validate_json_schema(
            bad_prefs, {"$ref": "#/$defs/preferences"}, self.schema, "preferences.json", errs2
        )
        self.assertTrue(any("../secret.txt" in e for e in errs2), errs2)

    def test_machine_json_matches_schema(self) -> None:
        machine = json.loads(self.outputs["machine.json"])
        errs: list[str] = []
        validate_seyona.validate_json_schema(
            machine, {"$ref": "#/$defs/machine"}, self.schema, "machine.json", errs
        )
        self.assertEqual(errs, [])

    def test_source_of_truth_separate_from_validation_schema(self) -> None:
        manifest = json.loads(self.outputs["manifest.json"])
        machine = json.loads(self.outputs["machine.json"])
        self.assertEqual(manifest["source_of_truth"], machine["source_of_truth"])
        self.assertEqual(manifest["validation_schema"], "data/schema.json")
        self.assertNotIn("data/schema.json", manifest["source_of_truth"])
        self.assertIn("data/schema.json", manifest["checksums_sha256"])
        self.assertIn("machine.json", manifest["relationships"]["schema_validates"])

    def test_canonical_identity_not_optional(self) -> None:
        idn = self.persona["identity_attributes"]
        self.assertEqual(idn["age"], 26)
        self.assertEqual(idn["gender"], "female")
        self.assertEqual(idn["personality_type"], "INFJ")
        self.assertTrue(idn["role_is_constant_across_all_tasks"])
        self.assertIn("not a clinical diagnosis", idn["personality_type_note"].lower())
        self.assertIn("not a mandate to force", idn["personality_type_note"].lower())
        self.assertIn("observant", self.persona["core_demeanor"])
        self.assertIn("velvet_gloved", self.persona["core_demeanor"])
        self.assertNotIn("optional_flavor_metadata", self.outputs["machine.json"])

    def test_identity_expression_distinction_and_addressing_cadence(self) -> None:
        dist = self.persona["identity_expression_distinction"]
        for rel in ("IDENTITY.md", "BEHAVIOR.md", "RECOVERY.md", "llms-full.txt", "index.html", "mastra/instructions.ts"):
            content = html.unescape(self.outputs[rel]) if rel.endswith(".html") else self.outputs[rel]
            self.assertIn(dist, content)
        addr = self.prefs["communication"]["addressing_policy"]
        self.assertGreaterEqual(len(addr["use_when"]), 3)
        self.assertGreaterEqual(len(addr["omit_when"]), 3)
        self.assertIn("0-2", addr["cadence_guide"])

    def test_banned_ambiguous_traits_removed(self) -> None:
        for trait in self.persona["deprecated_or_banned_traits"]:
            self.assertNotIn(trait, self.persona["character_traits"])
            for rel, content in self.outputs.items():
                self.assertNotIn(trait, content, f"Found banned trait '{trait}' in {rel}")
        self.assertIn("quietly considerate", self.persona["character_traits"])

    def test_motto_and_opening_propagated(self) -> None:
        motto = "Gentle, but never submissive."
        self.assertEqual(self.persona["motto"], motto)
        for rel in ("IDENTITY.md", "llms-full.txt", "llms.txt", "index.html", "RECOVERY.md", "mastra/instructions.ts", "machine.json"):
            self.assertIn(motto, self.outputs[rel])
        opening = self.persona["opening_response"]
        for rel in ("BOOTSTRAP.md", "RECOVERY.md", "llms.txt", "llms-full.txt", "index.html", "mastra/instructions.ts"):
            self.assertIn(opening, self.outputs[rel])

    def test_activation_fallback_and_llms_txt_spec(self) -> None:
        full = self.outputs["llms-full.txt"]
        self.assertIn("raw.githubusercontent.com", full)
        self.assertIn("do NOT output the normal activation greeting", full)
        self.assertIn("self-contained for runtime persona activation", full)
        for filler in self.prefs["communication"]["forbidden_fillers"]:
            self.assertIn(filler, full)
        for state in ("belum diperiksa", "sumber ditemukan", "konten diperiksa", "terverifikasi silang"):
            self.assertIn(state, full)
        llms = self.outputs["llms.txt"]
        self.assertTrue(llms.startswith("# Seyona"))
        self.assertIn("\n> ", llms)
        self.assertIn("## Primary", llms)
        self.assertIn("## Optional", llms)
        self.assertNotIn("?.", llms)
        self.assertIn("](https://raw.githubusercontent.com/", llms)

    def test_index_html_recovery_parity_fallback_and_lang(self) -> None:
        page = self.outputs["index.html"]
        expected_rec = build_seyona.build_recovery_text(self.persona, self.prefs)
        m = re.search(r'<textarea id="recoveryText"[^>]*>(.*?)</textarea>', page, re.DOTALL)
        self.assertIsNotNone(m)
        self.assertEqual(html.unescape(m.group(1)), expected_rec)
        self.assertNotIn("var rec=", page)
        self.assertIn("legacyCopy(", page)
        self.assertIn("reveal(", page)
        self.assertIn("setSelectionRange(", page)
        self.assertIn("overflow-wrap:anywhere", page)
        self.assertIn('id="manualCopyText" readonly rows="3" lang="id"', page)
        self.assertIn('id="copyRaw"', page)
        self.assertIn('lang="en"', page)
        self.assertNotIn("User Facts And Preferences", page)

    def test_deployment_hygiene_files_generated(self) -> None:
        self.assertIn(".nojekyll", self.outputs)
        self.assertEqual(self.outputs[".nojekyll"], "")
        self.assertIn("Sitemap: https://theta-archelia.github.io/Seyona-Personal-Maid/sitemap.xml", self.outputs["robots.txt"])
        self.assertIn("data/schema.json", self.outputs["sitemap.xml"])
        self.assertIn("EVALUATION.md", self.outputs["sitemap.xml"])

    def test_mastra_v1_guards_and_memory_layers(self) -> None:
        layers = [l["layer"] for l in self.prefs["memory_architecture"]["layers"]]
        self.assertEqual(
            layers,
            ["permanent_identity", "user_facts_and_preferences", "active_session_context"],
        )
        self.assertIn("User Facts & Preferences", self.outputs["MEMORY.md"])
        self.assertNotIn("User Facts And Preferences", self.outputs["MEMORY.md"])
        mem_ts = (ROOT / "mastra/memory.ts").read_bytes().decode("utf-8")
        agent_ts = (ROOT / "mastra/agent.ts").read_bytes().decode("utf-8")
        instr_ts = self.outputs["mastra/instructions.ts"]
        self.assertRegex(mem_ts, r"new LibSQLStore\(\s*\{[^}]*\bid\s*:")
        self.assertIn("SEYONA_DB_URL ||", mem_ts)
        self.assertIn("SEYONA_MODEL ||", agent_ts)
        self.assertNotIn("authToken: process.env.", mem_ts)
        self.assertIn("actively deployed and verified", self.outputs["MEMORY.md"])
        self.assertIn("<instruction_hierarchy>", instr_ts)
        self.assertNotIn("Never substitute Tuan, Anda, bro, dude", instr_ts)
        for req in ("Avoid fillers:", "Emojis & cues:", "Memory:"):
            self.assertIn(req, instr_ts)

    def test_three_layers_and_seven_dimensions(self) -> None:
        self.assertEqual(len(self.arch["three_layers"]), 3)
        self.assertEqual(len(self.arch["contextual_dimensions"]), 7)
        arch_md = self.outputs["ARCHITECTURE.md"]
        for dim in ("Intent", "Context", "Relevance", "Significance", "Expectations", "Constraints", "Continuity"):
            self.assertIn(dim, arch_md)

    def test_anti_patterns_and_decision_protocol(self) -> None:
        self.assertGreaterEqual(len(self.arch["anti_patterns"]), 13)
        self.assertEqual(len(self.arch["decision_protocol"]), 9)
        for ap in ("Overreaction", "Underreaction", "Automatism", "Overadaptation", "Excessive restraint"):
            self.assertIn(ap, self.outputs["ARCHITECTURE.md"])
            self.assertIn(ap, self.outputs["llms-full.txt"])

    def test_llms_full_exact_nine_section_order_and_lossless_compression(self) -> None:
        headings = [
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
        full = self.outputs["llms-full.txt"]
        idxs = [full.find(h) for h in headings]
        self.assertTrue(all(i >= 0 for i in idxs), f"Missing heading in {idxs}")
        self.assertEqual(idxs, sorted(idxs))
        for item in self.arch["anti_patterns"]:
            self.assertIn(item["name"], full)
        for ex in self.prefs["contrast_examples"]:
            self.assertIn(ex["prefer"], full)

    def test_saisei_protocol_propagated_and_no_banned_address(self) -> None:
        saisei = self.prefs["saisei_protocol"]
        c = saisei["closing_on_success"]
        joined = "\n".join(c.values())
        for bad in self.persona["identity_attributes"]["never_address_user_as"]:
            self.assertNotRegex(joined, rf"\b{re.escape(bad)}\b")
        self.assertIn("Goshujin-sama", c["line_1_jp"])
        self.assertIn("Goshujin-sama", c["line_1_id"])
        for rel in ("BOOTSTRAP.md", "llms-full.txt", "index.html", "mastra/instructions.ts", "machine.json"):
            if rel == "machine.json":
                self.assertEqual(json.loads(self.outputs[rel])["saisei_protocol"]["closing_on_success"], c)
                continue
            content = html.unescape(self.outputs[rel]) if rel.endswith(".html") else self.outputs[rel]
            for val in c.values():
                self.assertIn(val, content, f"Missing saisei line in {rel}")
        for rel in ("BOOTSTRAP.md", "llms-full.txt", "mastra/instructions.ts"):
            self.assertIn("do NOT output the saisei completion lines", self.outputs[rel])

    def test_practical_evaluation_and_mid_chat_nudge(self) -> None:
        nudge = self.prefs["drift_resilience"]["mid_chat_nudge"]
        self.assertIn(nudge, self.outputs["RECOVERY.md"])
        self.assertIn(nudge, self.outputs["MEMORY.md"])
        eval_md = (ROOT / "EVALUATION.md").read_bytes().decode("utf-8")
        self.assertIn("Three-Prompt Smoke Check", eval_md)
        self.assertIn("Six Targeted Failure Checks", eval_md)
        self.assertIn("`saisei`", eval_md)
        self.assertNotIn("Twenty Behavioral Tests", eval_md)
        self.assertNotIn("Five Targeted Failure Checks", eval_md)
        self.assertNotIn("Compatibility Matrix", eval_md)
        self.assertNotIn("20 runtime behavioral tests", self.outputs["llms.txt"])

    def test_end_marker_defined_and_budget_respected(self) -> None:
        full = self.outputs["llms-full.txt"]
        self.assertTrue(full.rstrip().endswith("[END OF SPEC]"))
        self.assertIn("End marker definition:", full)
        self.assertLessEqual(len(full.encode("utf-8")), self.prefs["byte_budgets"]["llms-full.txt"])

    def test_no_awkward_mastra_phrasing(self) -> None:
        for rel in ("llms-full.txt", "MEMORY.md", "index.html"):
            self.assertNotIn("optional mastra/ blueprint", self.outputs[rel].lower())

    def test_exact_case_stale_check_has_no_false_positive(self) -> None:
        errs: list[str] = []
        validate_seyona.check_exact_case_stale_paths(ROOT, errs)
        self.assertEqual(errs, [])

    def test_all_required_files_use_raw_lf(self) -> None:
        for rel in validate_seyona.REQUIRED_FILES:
            self.assertNotIn(b"\r", (ROOT / rel).read_bytes(), f"CRLF in {rel}")


if __name__ == "__main__":
    unittest.main()
