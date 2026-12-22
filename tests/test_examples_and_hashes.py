"""The supplied examples, the published hashes and what a hash covers."""

import shutil

from support import (EXAMPLES, STAGES, HelperTestCase, code, edited, expected_hashes, judge,
                     make_plan, run_helper, sample_plan, task, to_toml)

PUBLISHED = {
    "application": (
        "5ed41dc430bb91c46a802442b9adc5aa11b96d4db9d552b100c3d45eccbea90c",
        "6bf06a2150db0a6275a75035510cbcb40e63c4721139bc70d84f03626b0bf532",
    ),
    "document": (
        "5e39ea3cf851dafa596fc99ac10930229cbd5fee62242fc355b792553048159f",
        "6d299c126b1377ee4ff245a1be544282df9bd4a3dba6dc855da2d96ff5a13820",
    ),
}
PLAN_IDS = {"application": "catalog/entries", "document": "reports/source-comparison"}
PLANNED = {"application": ["planned: archive"], "document": []}


class Examples(HelperTestCase):
    def test_expected_hash_code_reproduces_the_published_values(self):
        """Checks these tests, not the helper."""
        for name, published in PUBLISHED.items():
            with self.subTest(name):
                folder = EXAMPLES / name
                self.assertEqual(published, expected_hashes(folder / "plan.toml", folder))

    def test_examples_validate_with_the_published_hashes(self):
        for name, (structure, plan) in PUBLISHED.items():
            for newline in (b"\n", b"\r\n"):
                root = self.temporary_folder() / name
                shutil.copytree(EXAMPLES / name, root)
                for path in root.iterdir():
                    text = path.read_bytes().replace(b"\r\n", b"\n")
                    path.write_bytes(text.replace(b"\n", newline))
                common = [f"plan: {PLAN_IDS[name]}", f"structure_sha256: {structure}"]
                expected = {
                    "structure": ["valid: structure", *common, *PLANNED[name]],
                    "final": ["valid: final", *common, f"plan_sha256: {plan}", *PLANNED[name]],
                }
                for stage in STAGES:
                    with self.subTest(name, newline=newline, stage=stage):
                        result = run_helper("validate", root / "plan.toml", "--stage", stage,
                                            "--root", root)
                        self.assert_result(result, 0, *expected[stage])


class HashedContent(HelperTestCase):
    def assert_same_hashes(self, before, workspace):
        self.assertEqual(before, workspace.hashes)
        self.assert_valid(workspace, "final")

    def test_document_line_endings_count_only_in_binary_files(self):
        cases = [
            ("text", b"one\ntwo\n", True),
            ("text that isn't ASCII", "caf\u00e9\n\u4fdd\u5b58\n".encode(), True),
            ("null byte", b"one\n\0two\n", False),
            ("not UTF-8", b"one\n\xfftwo\n", False),
        ]
        for name, data, ignored in cases:
            workspace = self.workspace()
            workspace.write("spec.md", data)
            before = workspace.hashes
            self.assert_valid(workspace, "final")
            for newline in (b"\r\n", b"\r"):
                with self.subTest(name, newline=newline):
                    workspace.write("spec.md", data.replace(b"\n", newline))
                    self.assertEqual(ignored, before == workspace.hashes)
                    self.assert_valid(workspace, "final")

    def test_formatting_of_the_plan_does_not_count(self):
        plan = edited(sample_plan(), "plan", goal="First line.\nSecond line.")
        text = to_toml(plan).replace('"First line.\\nSecond line."', '"""First line.\nSecond line."""')
        workspace = self.workspace(plan)
        before = workspace.hashes
        reordered = {key: plan[key] for key in reversed(plan)}
        variants = {
            "multi-line string": text,
            "CRLF, also inside a string": text.replace("\n", "\r\n"),
            "comments": "# A comment\n" + text.replace("[plan]", "[plan] # Another"),
            "spacing": text.replace(" = ", "   =\t"),
            "literal strings": text.replace('"spec.md"', "'spec.md'"),
            "order of tables": to_toml(reordered),
        }
        for name, variant in variants.items():
            with self.subTest(name):
                workspace.save(variant)
                self.assert_same_hashes(before, workspace)

    def test_whole_and_decimal_pass_marks_are_the_same(self):
        for whole in (0, 1):
            with self.subTest(whole):
                workspace = self.workspace(edited(sample_plan(), "quality.facts",
                                                  pass_mark=float(whole)))
                before = workspace.hashes
                workspace.save(edited(sample_plan(), "quality.facts", pass_mark=whole))
                self.assert_same_hashes(before, workspace)

    def test_text_that_is_not_ascii(self):
        plan = make_plan(task("menu", code("menu.ok", description="Caf\u00e9 \u2014 \u4fdd\u5b58 \U0001f600")))
        plan["plan"].update(goal="Na\u00efve r\u00e9sum\u00e9.", label="\u041f\u043b\u0430\u043d")
        workspace = self.workspace(plan)
        for stage in STAGES:
            with self.subTest(stage):
                self.assert_valid(workspace, stage)

    def test_only_the_plan_hash_covers_criteria_and_gates(self):
        plan = sample_plan()
        before = self.workspace(plan).hashes
        added = edited(plan, "quality", criterion=[judge("quality.facts", pass_mark=0.8)])
        cases = [
            ("criterion", edited(plan, "setup.ok", description="Changed."), True),
            ("criteria removed", added, True),
            ("gate", edited(plan, "setup", gate=["setup.ok"]), True),
            ("label", edited(plan, "plan", label="For humans"), False),
            ("explicit status", edited(plan, "setup", status="active"), False),
        ]
        for name, changed, structure_kept in cases:
            with self.subTest(name):
                workspace = self.workspace(changed)
                self.assertEqual(structure_kept, before.structure == workspace.hashes.structure)
                self.assertNotEqual(before.plan, workspace.hashes.plan)
                self.assert_valid(workspace, "final")
