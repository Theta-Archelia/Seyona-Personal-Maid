#!/usr/bin/env python3
"""Unit and semantic consistency tests for Seyona-Personal-Maid."""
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
        cls.outputs = build_seyona.render_all(ROOT)

    def test_build_is_deterministic(self) -> None:
        second = build_seyona.render_all(ROOT)
        self.assertEqual(self.outputs, second)

    def test_version_separation(self) -> None:
        self.assertNotEqual(self.persona["persona_version"], self.persona["schema_version"])
        self.assertEqual(self.persona["persona_version"], self.prefs["persona_version"])
        self.assertEqual(self.persona["schema_version"], self.prefs["schema_version"])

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

    def test_memory_layer_separation(self) -> None:
        layers = [l["layer"] for l in self.prefs["memory_architecture"]["layers"]]
        self.assertEqual(
            layers,
            ["permanent_identity", "user_facts_and_preferences", "active_session_context"],
        )
        self.assertIn("permanent_identity", self.outputs["MEMORY.md"].lower().replace(" ", "_"))
        self.assertIn("LibSQLStore", (ROOT / "mastra/memory.ts").read_text(encoding="utf-8"))

    def test_single_fetch_end_marker_and_budget(self) -> None:
        full = self.outputs["llms-full.txt"]
        self.assertTrue(full.rstrip().endswith("[END OF SPEC]"))
        self.assertLessEqual(len(full.encode("utf-8")), self.prefs["byte_budgets"]["llms-full.txt"])


if __name__ == "__main__":
    unittest.main()
