"""Instruction packaging tests; predicates remain owned by profile prose."""
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import shutil
import tempfile
import unittest
from unittest.mock import patch

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "klaude-plugin/skills/review-code/scripts/prepare_instructions.py"
spec = importlib.util.spec_from_file_location("prepare_instructions", SCRIPT)
helper = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helper)


class PacketTests(unittest.TestCase):
    def packet(self, phase, profiles=(), selected=(), skipped=()):
        sources, outcomes = helper.select_sources(helper.ROOT, phase, profiles, selected, skipped)
        result = helper.write_packet(helper.ROOT, phase, sources, outcomes)
        if result["parts"]:
            destination = Path(result["parts"][0]["path"]).parent
            self.addCleanup(shutil.rmtree, destination)
        text = b""
        for entry in result["parts"]:
            path = Path(entry["path"])
            content = path.read_bytes()
            self.assertEqual(hashlib.sha256(content).hexdigest(), entry["sha256"])
            self.assertLessEqual(len(content), helper.PART_BYTES + 200)
            # Strip framing on each part before reconstructing original bytes.
            text += content.split(b"\n\n", 1)[1].rsplit(b"\nEND PACKET PART", 1)[0]
        for source, content in sources:
            self.assertIn(content, text)
        self.assertIn("NOT ESTABLISHED", result["gate"])
        return result

    def test_bootstrap_matches_direct_workflow_and_known_detection(self):
        packet = self.packet("bootstrap")
        # The standard workflow links its direct reads. Derive the expected
        # sources independently so an omission from COMMON fails this test.
        skill = helper.ROOT / "skills/review-code"
        workflow = (skill / "SKILL.md").read_text().split("## Workflow\n", 1)[1]
        direct = {skill / name for name in re.findall(r"\]\((?:\./)?([\w-]+\.md)\)", workflow)}
        direct.update(helper.ROOT / "profiles" / p / "DETECTION.md"
                      for p in helper.known_profiles(helper.ROOT))
        self.assertCountEqual([entry["source"] for entry in packet["sources"]], map(str, direct))
        self.assertEqual(packet["routing_outcomes"], [])

    def test_profiles_then_all_python_checklists(self):
        indexes = self.packet("profiles", ["python"])
        self.assertEqual(len(indexes["sources"]), 1)
        selected = ["python/" + name for name in helper.checklist_entries(helper.ROOT, "python")]
        packet = self.packet("checklists", ["python"], selected)
        self.assertEqual(len(packet["sources"]), 4)

    def test_missing_decision_and_skipped_always_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "Every active-profile"):
            helper.select_sources(helper.ROOT, "checklists", ["python"], ["python/code-quality-checklist.md"])
        entries = list(helper.checklist_entries(helper.ROOT, "python"))
        with self.assertRaisesRegex(ValueError, "always-load"):
            helper.select_sources(helper.ROOT, "checklists", ["python"],
                ["python/" + n for n in entries[1:]], ["python/" + entries[0] + "=small diff"])

    def test_false_conditional_is_retained_without_loading(self):
        entries = helper.checklist_entries(helper.ROOT, "skill-md")
        load = ["skill-md/" + n for n, required in entries.items() if required]
        skip = ["skill-md/" + n + "=standalone skill outside provider/plugin tree" for n, required in entries.items() if not required]
        result = self.packet("checklists", ["skill-md"], load, skip)
        self.assertEqual(len(result["sources"]), 1)
        self.assertEqual(len(result["routing_outcomes"]), 2)

    def test_no_profile_means_no_invented_checklist(self):
        sources, outcomes = helper.select_sources(helper.ROOT, "checklists")
        self.assertEqual((sources, outcomes), ([], []))

    def test_project_profile_without_quality_phase(self):
        # The PROJECT fixture exercises detection. The helper receives its match.
        profile = "k8s-operator"
        indexes, outcomes = helper.select_sources(helper.ROOT, "profiles", [profile])
        self.assertEqual(indexes, [])
        self.assertEqual(outcomes, [{"path": "profiles/k8s-operator/review-code", "outcome": "phase absent"}])
        self.assertEqual(helper.checklist_entries(helper.ROOT, profile), {})
        sources, _ = helper.select_sources(helper.ROOT, "checklists", [profile])
        self.assertEqual(sources, [])
        with self.assertRaisesRegex(ValueError, "Every active-profile"):
            helper.select_sources(helper.ROOT, "checklists", [profile], ["k8s-operator/invented.md"])

    def test_project_does_not_exclude_python_guidance(self):
        profiles = ["k8s-operator", "python"]
        indexes = self.packet("profiles", profiles)
        self.assertEqual([s["source"] for s in indexes["sources"]],
                         [str(helper.ROOT / "profiles/python/review-code/index.md")])
        selected = ["python/" + name for name in helper.checklist_entries(helper.ROOT, "python")]
        self.assertEqual(self.packet("checklists", profiles, selected)["sources"],
                         self.packet("checklists", ["python"], selected)["sources"])
        with self.assertRaisesRegex(ValueError, "Every active-profile"):
            helper.select_sources(helper.ROOT, "checklists", profiles)

    def test_present_phase_requires_a_working_index(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            detection = Path("skills/review-code/shared-profile-detection.md")
            (root / detection).parent.mkdir(parents=True)
            shutil.copyfile(helper.ROOT / detection, root / detection)
            phase = root / "profiles/k8s-operator/review-code"
            phase.parent.mkdir(parents=True)

            def assert_missing_index(state):
                for step in ("profiles", "checklists"):
                    with self.subTest(state=state, step=step), self.assertRaises(FileNotFoundError):
                        helper.select_sources(root, step, ["k8s-operator"])

            phase.symlink_to("missing", target_is_directory=True)
            assert_missing_index("dangling phase")
            phase.unlink()
            phase.mkdir()
            assert_missing_index("missing index")
            index = phase / "index.md"
            index.symlink_to("missing.md")
            assert_missing_index("dangling index")
            index.unlink()
            index.write_text("No checklist entries")
            with self.assertRaisesRegex(ValueError, "Empty or unsupported"):
                helper.select_sources(root, "checklists", ["k8s-operator"])

    def test_unreadable_index_and_selected_checklist_block_preparation(self):
        selected = ["python/" + name for name in helper.checklist_entries(helper.ROOT, "python")]
        read_bytes = Path.read_bytes

        def read(path):
            if path == denied:
                raise PermissionError(str(path))
            return read_bytes(path)

        for step, name, loads in [("profiles", "index.md", []), ("checklists", "security-checklist.md", selected)]:
            denied = helper.ROOT / "profiles/python/review-code" / name
            with self.subTest(name=name), patch.object(Path, "read_bytes", read):
                with self.assertRaisesRegex(PermissionError, name):
                    helper.select_sources(helper.ROOT, step, ["python"], loads)

    def test_unknown_profile_and_unlisted_checklist_rejected(self):
        for args in [("profiles", ["../python"], [], []),
                     ("checklists", ["python"], ["python/../../oracle/gold.md"], [])]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                helper.select_sources(helper.ROOT, *args)

    def test_external_symlink_cannot_enter_instruction_packet(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "plugin"
            root.mkdir()
            (root / "instruction.md").symlink_to(SCRIPT)
            with self.assertRaisesRegex(ValueError, "boundary"):
                helper.read_instruction(root, "instruction.md")

    def test_evaluator_paths_are_rejected_even_inside_plugin(self):
        with self.assertRaisesRegex(ValueError, "boundary"):
            helper.read_instruction(helper.ROOT, "skills/review-code/evals/test.md")

    def test_internal_link_to_evaluator_material_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "evals").mkdir()
            (root / "evals/answer.md").write_text("grader-only")
            (root / "instruction.md").symlink_to("evals/answer.md")
            with self.assertRaisesRegex(ValueError, "boundary"):
                helper.read_instruction(root, "instruction.md")


if __name__ == "__main__":
    unittest.main(verbosity=2)
