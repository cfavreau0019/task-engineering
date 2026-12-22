"""Fields, IDs, paths and documents: what makes one entry of a plan valid."""

import os

from support import (REMOVE, SAFE_IDS, STAGES, UNSAFE_IDS, UNSAFE_PLAN_IDS, HelperTestCase, edited,
                     leaf, make_plan, names, sample_plan, snapshot, to_toml)

UNSAFE_PATHS = ["/spec.md", "//server/share/spec.md", "C:/spec.md", "C:\\spec.md", "../outside.md",
                "docs/../spec.md", "docs/../../outside.md", "docs//notes.md", "docs/",
                "docs\\notes.md", "..\\outside.md", "./spec.md", "docs/./notes.md", ".", "C:spec.md",
                "docs/notes.md:1"]
REPOSITORY_DOCUMENT = {"id": "api", "repo": "https://example.com/team/service",
                       "commit": "0123456789abcdef0123456789abcdef01234567",
                       "paths": ["docs/requirements.md", "docs/decisions"]}


def with_document(document):
    plan = sample_plan()
    plan["documents"].append(document)
    return plan


class Parsing(HelperTestCase):
    def test_file_that_is_not_utf8_toml(self):
        cases = {
            "not TOML": b"format = = 1",
            "a key twice": b"format = 1\nformat = 1\n",
            "not UTF-8": b'format = 1\n[plan]\ngoal = "\xff"\n',
            "byte order mark": b"\xef\xbb\xbf" + to_toml(sample_plan()).encode("utf-8"),
        }
        for name, content in cases.items():
            for stage in STAGES:
                with self.subTest(name, stage=stage):
                    workspace = self.workspace()
                    workspace.save(content)
                    self.assert_invalid(workspace, stage, "parse")


class Fields(HelperTestCase):
    # Item to change, the change, and the IDs the error must name.
    CASES = [
        (None, {"format": REMOVE}, []),
        (None, {"format": 2}, []),
        (None, {"format": "1"}, []),
        (None, {"format": True}, []),
        (None, {"format": 1.0}, []),
        (None, {"extra": 1}, []),
        (None, {"input": REMOVE}, []),
        ("plan", {"id": REMOVE}, []),
        ("plan", {"id": 5}, []),
        ("plan", {"goal": REMOVE}, []),
        ("plan", {"goal": 5}, []),
        ("plan", {"label": 5}, []),
        ("plan", {"status": "draft"}, []),
        ("plan", {"version": 1}, []),
        ("notes", {"id": REMOVE}, []),
        ("notes", {"path": REMOVE}, ["notes"]),
        ("notes", {"path": 5}, ["notes"]),
        ("notes", {"title": "Notes"}, ["notes"]),
        ("readings", {"id": REMOVE}, []),
        ("readings", {"role": REMOVE}, ["readings"]),
        ("readings", {"role": "candidate"}, ["readings"]),
        ("readings", {"role": "subject"}, ["app", "readings"]),
        ("app", {"role": "source"}, []),
        ("readings", {"description": REMOVE}, ["readings"]),
        ("readings", {"path": "runs/readings"}, ["readings"]),
        ("quality", {"id": REMOVE}, []),
        ("quality", {"id": ["quality"]}, []),
        ("quality", {"goal": REMOVE}, ["quality"]),
        ("quality", {"goal": 5}, ["quality"]),
        ("quality", {"depends": ["setup"]}, ["quality"]),
        ("quality", {"parent": ["area"]}, ["quality"]),
        ("quality", {"state_from": ["save"]}, ["quality"]),
        ("quality", {"depends_on": "setup"}, ["quality"]),
        ("quality", {"depends_on": [1]}, ["quality"]),
        ("quality", {"depends_on": [["setup"]]}, ["quality"]),
        ("quality", {"status": "done"}, ["quality"]),
        ("quality", {"status": True}, ["quality"]),
        ("quality", {"gate": "quality.facts"}, ["quality"]),
        ("quality", {"gate": [1]}, ["quality"]),
        ("quality.look", {"id": REMOVE}, []),
        ("quality.look", {"description": REMOVE}, ["quality.look"]),
        ("quality.look", {"verification": REMOVE}, ["quality.look"]),
        ("quality.look", {"verification": "manual"}, ["quality.look"]),
        ("quality.look", {"evidence": "A note."}, ["quality.look"]),
        ("quality.look", {"requirements": "spec:quality"}, ["quality.look"]),
        ("quality.look", {"requirements": [1]}, ["quality.look"]),
        ("quality.facts", {"rubric": 5}, ["quality.facts"]),
        ("quality.facts", {"pass_mark": "0.8"}, ["quality.facts"]),
        ("quality.facts", {"pass_mark": True}, ["quality.facts"]),
        ("quality.facts", {"pass_mark": -0.1}, ["quality.facts"]),
        ("quality.facts", {"pass_mark": 1.1}, ["quality.facts"]),
        ("quality.facts", {"pass_mark": float("nan")}, ["quality.facts"]),
        ("quality.facts", {"pass_mark": float("inf")}, ["quality.facts"]),
    ]

    def test_sample_is_valid(self):
        """Every other test in this file breaks one thing in this plan."""
        for stage in STAGES:
            with self.subTest(stage):
                self.assert_valid(self.workspace(), stage)

    def test_field_errors_at_both_stages(self):
        for item, change, ids in self.CASES:
            workspace = self.workspace(edited(sample_plan(), item, **change))
            for stage in STAGES:
                with self.subTest(item=item, change=change, stage=stage):
                    self.assert_invalid(workspace, stage, "field", *ids)

    def test_empty_text(self):
        """In every text field but IDs, which test_empty_ids covers."""
        cases = [("plan", "goal", []), ("plan", "label", []), ("notes", "path", ["notes"]),
                 ("readings", "description", ["readings"]), ("quality", "goal", ["quality"]),
                 ("quality", "parent", ["quality"]), ("quality", "state_from", ["quality"]),
                 ("quality.look", "description", ["quality.look"]),
                 ("quality.facts", "rubric", ["quality.facts"])]
        for item, field, ids in cases:
            for text in ("", "   "):
                workspace = self.workspace(edited(sample_plan(), item, **{field: text}))
                for stage in STAGES:
                    with self.subTest(item=item, field=field, text=text, stage=stage):
                        self.assert_invalid(workspace, stage, "field", *ids)

    def test_missing_tables(self):
        # Without documents, requirement references have nothing to point at.
        # Without tasks no leaf is active. The empty or missing key may be named too.
        cases = [("plan", REMOVE, "field", ()),
                 ("documents", REMOVE, "field", ("reference",)),
                 ("documents", [], "field", ("reference",)),
                 ("task", REMOVE, "dependency", ("field",)),
                 ("task", [], "dependency", ("field",))]
        for table, value, codes, also in cases:
            workspace = self.workspace(edited(sample_plan(), None, **{table: value}))
            for stage in STAGES:
                with self.subTest(table=table, value=value, stage=stage):
                    self.assert_invalid(workspace, stage, codes, also=also)

    def test_unsupported_format_says_what_is_supported(self):
        result = self.validate(self.workspace(edited(sample_plan(), None, format=2)), "final")
        self.assert_error(result, "field")
        self.assertRegex(result.stderr, r"\b1\b")

    def test_optional_fields(self):
        plan = edited(sample_plan(), "plan", label="A label for humans")
        plan = edited(plan, "setup", status="active")
        plan["input"].pop()  # no source entries at all
        for stage in STAGES:
            with self.subTest(stage):
                self.assert_valid(self.workspace(plan), stage)

    def test_independent_problems_are_reported_together(self):
        plan = edited(sample_plan(), "quality", depends_on=["nowhere"])
        plan = edited(plan, "remove", depends_on=["nobody"])
        self.assert_invalid(self.workspace(plan), "structure", "reference", "nowhere", "nobody")


class Ids(HelperTestCase):
    def assert_unsafe(self, workspace, item_id):
        for stage in STAGES:
            with self.subTest(item_id=item_id, stage=stage):
                self.assert_invalid(workspace, stage, "id")
                if item_id.isascii() and item_id.isprintable() and "\\" not in item_id:
                    self.assertIn(item_id, self.validate(workspace, stage).stderr)

    def test_unsafe_ids_in_every_collection(self):
        for item in ("notes", "readings", "quality", "quality.look"):
            for item_id in [*UNSAFE_IDS, "a/b"]:
                self.assert_unsafe(self.workspace(edited(sample_plan(), item, id=item_id)), item_id)

    def test_unsafe_and_reserved_plan_ids(self):
        for plan_id in UNSAFE_IDS + UNSAFE_PLAN_IDS:
            self.assert_unsafe(self.workspace(edited(sample_plan(), "plan", id=plan_id)), plan_id)

    def test_empty_ids(self):
        for item in ("plan", "notes", "readings", "quality", "quality.look"):
            for item_id in ("", "   "):
                with self.subTest(item, item_id=item_id):
                    workspace = self.workspace(edited(sample_plan(), item, id=item_id))
                    self.assert_invalid(workspace, "final", ("field", "id"))

    def test_safe_ids(self):
        # "draft" and "v2" are reserved only in plan IDs.
        for item_id in [*SAFE_IDS, "draft", "v2"]:
            for item in ("notes", "readings", "quality", "quality.look"):
                with self.subTest(item=item, item_id=item_id):
                    self.assert_valid(self.workspace(edited(sample_plan(), item, id=item_id)),
                                      "final")

    def test_safe_plan_ids(self):
        for plan_id in [*SAFE_IDS, "a/b/c", "2026/report_v2", "a/v1x"]:
            with self.subTest(plan_id):
                workspace = self.workspace(edited(sample_plan(), "plan", id=plan_id))
                self.assert_valid(workspace, "final", plan_id=plan_id)

    def test_ids_used_twice_in_one_collection(self):
        # "quality.look" and "setup.ok" are criteria of different tasks.
        pairs = [("spec", "notes"), ("app", "readings"), ("setup", "quality"),
                 ("setup.ok", "quality.look")]
        for first, second in pairs:
            for duplicate in (first, first.upper()):
                workspace = self.workspace(edited(sample_plan(), second, id=duplicate))
                for stage in STAGES:
                    with self.subTest(duplicate=duplicate, stage=stage):
                        result = self.validate(workspace, stage)
                        self.assertEqual(1, result.exit_code)
                        messages = " ".join(text for found, text in result.errors if found == "id")
                        for item_id in {first, duplicate}:
                            self.assertTrue(names(messages, item_id), result.stderr)

    def test_one_id_in_several_collections(self):
        plan = edited(edited(sample_plan(), "notes", id="quality"), "readings", id="quality")
        self.assert_valid(self.workspace(edited(plan, "quality.look", id="setup")), "final")

    def test_references_match_case(self):
        cases = [("quality", {"parent": "AREA"}, "AREA"),
                 ("quality", {"depends_on": ["Setup"]}, "Setup"),
                 ("quality", {"state_from": "SAVE"}, "SAVE")]
        for item, change, missing in cases:
            for stage in STAGES:
                with self.subTest(change=change, stage=stage):
                    self.assert_invalid(self.workspace(edited(sample_plan(), item, **change)),
                                        stage, "reference", missing)
        workspace = self.workspace(edited(sample_plan(), "setup.ok", requirements=["SPEC:behaviour"]))
        self.assert_invalid(workspace, "final", "reference", "SPEC")


class Documents(HelperTestCase):
    def test_missing_requirements_document(self):
        workspace = self.workspace()
        (workspace.root / "docs/notes.md").unlink()
        for stage in STAGES:
            with self.subTest(stage):
                self.assert_invalid(workspace, stage, "path", "notes")

    def test_unsafe_document_paths(self):
        for path in UNSAFE_PATHS:
            workspace = self.workspace(edited(sample_plan(), "notes", path=path))
            (workspace.outer / "outside.md").write_text("Outside.\n", encoding="utf-8")
            for stage in STAGES:
                with self.subTest(path=path, stage=stage):
                    self.assert_invalid(workspace, stage, "path", "notes")

    def test_absolute_path_into_the_workspace(self):
        workspace = self.workspace()
        path = (workspace.root / "spec.md").as_posix()
        workspace.save(edited(sample_plan(), "notes", path=path))
        self.assert_invalid(workspace, "structure", "path", "notes")

    def test_folder_as_document(self):
        self.assert_invalid(self.workspace(edited(sample_plan(), "notes", path="docs")),
                            "structure", "path", "notes")

    def test_link_out_of_the_workspace(self):
        workspace = self.workspace(edited(sample_plan(), "notes", path="link.md"))
        (workspace.outer / "outside.md").write_text("Outside.\n", encoding="utf-8")
        try:
            os.symlink(workspace.outer / "outside.md", workspace.root / "link.md")
        except OSError:
            if os.name != "nt":
                raise
            self.skipTest("this Windows account can't create symbolic links")
        self.assert_invalid(workspace, "structure", "path", "notes")

    def test_repository_document(self):
        plan = edited(with_document(REPOSITORY_DOCUMENT), "setup.ok",
                      requirements=["api:docs/requirements.md#saving"])
        only = make_plan(leaf("only"))
        only["documents"] = [{**REPOSITORY_DOCUMENT, "id": "spec"}]
        for name, content in {"with files": plan, "alone": only}.items():
            for stage in STAGES:
                with self.subTest(name, stage=stage):
                    self.assert_valid(self.workspace(content), stage)

    def test_full_commit_hashes(self):
        for commit in ("0123456789ABCDEF0123456789abcdef01234567", "a" * 64, "0aF1" * 16):
            with self.subTest(commit):
                document = {**REPOSITORY_DOCUMENT, "commit": commit}
                self.assert_valid(self.workspace(with_document(document)), "structure")

    def test_incomplete_or_mixed_repository_document(self):
        changes = [{"repo": None}, {"commit": None}, {"paths": None}, {"path": "spec.md"},
                   {"repo": ""}, {"repo": "   "}, {"paths": []}, {"paths": "docs"}, {"paths": [1]},
                   {"commit": "main"}, {"commit": "v1.0"}, {"commit": "0123456"},
                   *({"commit": commit} for commit in ("a" * 39, "a" * 41, "a" * 63, "a" * 65,
                                                       "g" * 40, "a" * 40 + "\n"))]
        for change in changes:
            document = {**REPOSITORY_DOCUMENT, **change}
            document = {key: value for key, value in document.items() if value is not None}
            for stage in STAGES:
                with self.subTest(change=change, stage=stage):
                    self.assert_invalid(self.workspace(with_document(document)), stage,
                                        "field", "api")

    def test_unsafe_repository_paths(self):
        for path in UNSAFE_PATHS:
            document = {**REPOSITORY_DOCUMENT, "paths": ["docs/requirements.md", path]}
            with self.subTest(path):
                self.assert_invalid(self.workspace(with_document(document)), "structure",
                                    "path", "api")

    def test_rubric_paths(self):
        # The sample's rubrics don't exist, so test_sample_is_valid covers that.
        for path in UNSAFE_PATHS:
            with self.subTest(path):
                self.assert_invalid(self.workspace(edited(sample_plan(), "quality.facts", rubric=path)),
                                    "final", "path", "quality.facts")

    def test_validation_writes_nothing(self):
        workspace = self.workspace()
        before = snapshot(workspace.root)
        for stage in STAGES:
            self.validate(workspace, stage)
        self.assertEqual(before, snapshot(workspace.root))
