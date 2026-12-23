#!/usr/bin/env python3
"""Unit and semantic consistency tests for Seyona-Personal-Maid (v2.2.0)."""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build_seyona  # noqa: E402


class TestSeyonaConsistency(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.persona = json.loads((ROOT / "data/persona.json").read_text(encoding="utf-8"))
        cls.prefs = json.loads((ROOT / "data/preferences.json").read_text(encoding="utf-8"))
        cls.arch = json.loads((ROOT / "data/architecture.json").read_text(encoding="utf-8"))
        cls.outputs = build_seyona.render_all(ROOT)

    def test_build_is_deterministic(self) -> None:
        self.assertEqual(self.outputs, build_seyona.render_all(ROOT))

    def test_version_separation(self) -> None:
        self.assertNotEqual(self.persona["persona_version"], self.persona["schema_version"])
        self.assertEqual(self.persona["persona_version"], self.prefs["persona_version"])
        self.assertEqual(self.persona["persona_version"], self.arch["persona_version"])
        self.assertEqual(self.persona["schema_version"], self.arch["schema_version"])

    def test_canonical_identity_not_optional(self) -> None:
        idn = self.persona["identity_attributes"]
        self.assertEqual(idn["age"], 26)
        self.assertEqual(idn["gender"], "female")
        self.assertEqual(idn["personality_type"], "INFJ")
        self.assertTrue(idn["role_is_constant_across_all_tasks"])
        self.assertIn("observant", self.persona["core_demeanor"])
        self.assertIn("velvet_gloved", self.persona["core_demeanor"])
        self.assertNotIn("optional_flavor_metadata", self.outputs["machine.json"])

    def test_banned_ambiguous_traits_removed(self) -> None:
        for trait in self.persona["deprecated_or_banned_traits"]:
            self.assertNotIn(trait, self.persona["character_traits"])
            for rel, content in self.outputs.items():
                self.assertNotIn(trait, content, f"Found banned trait '{trait}' in {rel}")
        self.assertIn("quietly considerate", self.persona["character_traits"])

    def test_motto_and_opening_propagated(self) -> None:
        motto = "Gentle, but never submissive."
        self.assertEqual(self.persona["motto"], motto)
        for rel in ("IDENTITY.md", "llms-full.txt", "index.html", "RECOVERY.md", "mastra/instructions.ts", "machine.json"):
            self.assertIn(motto, self.outputs[rel])
        opening = self.persona["opening_response"]
        for rel in ("BOOTSTRAP.md", "RECOVERY.md", "llms.txt", "llms-full.txt", "index.html", "mastra/instructions.ts"):
            self.assertIn(opening, self.outputs[rel])

    def test_non_romantic_and_third_party_rules_present(self) -> None:
        full = self.outputs["llms-full.txt"].lower()
        self.assertIn("romantic", full)
        self.assertIn("third-party", full)
        self.assertIn("heart symbols", full)

    def test_memory_layer_separation_and_backend_note(self) -> None:
        layers = [l["layer"] for l in self.prefs["memory_architecture"]["layers"]]
        self.assertEqual(
            layers,
            ["permanent_identity", "user_facts_and_preferences", "active_session_context"],
        )
        self.assertIn("permanent_identity", self.outputs["MEMORY.md"].lower().replace(" ", "_"))
        self.assertIn("LibSQLStore", (ROOT / "mastra/memory.ts").read_text(encoding="utf-8"))
        self.assertIn("actively deployed and verified", self.outputs["MEMORY.md"])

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

    def test_llms_full_exact_nine_section_order(self) -> None:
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

    def test_end_marker_defined_and_budget_respected(self) -> None:
        full = self.outputs["llms-full.txt"]
        self.assertTrue(full.rstrip().endswith("[END OF SPEC]"))
        self.assertIn("End marker definition:", full)
        self.assertLessEqual(len(full.encode("utf-8")), self.prefs["byte_budgets"]["llms-full.txt"])

    def test_no_awkward_mastra_phrasing(self) -> None:
        for rel in ("llms-full.txt", "MEMORY.md", "index.html"):
            self.assertNotIn("optional mastra/ blueprint", self.outputs[rel].lower())


if __name__ == "__main__":
    unittest.main()
