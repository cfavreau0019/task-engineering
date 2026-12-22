"""Recording approvals, numbering versions and checking them later.

Every approval in these tests is a test approval in a temporary workspace. No
owner approved anything, and real plans are approved only by their owners.
"""

import re
import shutil
import tomllib

from support import (OTHER_HASH, PLAN_ID, REMOVE, HelperTestCase, document_hash, edited, judge, leaf,
                     make_plan, sample_plan, snapshot, task, to_toml, with_tasks,
                     without_criteria)

NEW_NOTES = "# Notes\n\nKeep it smaller.\n"


def changed_criterion():
    return edited(sample_plan(), "setup.ok", description="It opens within a second.")


class FullFlow(HelperTestCase):
    def test_structure_then_criteria_then_final_approval(self):
        workspace = self.workspace(without_criteria(sample_plan()))
        structure_hash = workspace.hashes.structure
        self.assert_valid(workspace, "structure")
        self.assert_invalid(workspace, "final", "criteria", "setup")
        self.assert_result(self.check(workspace, "--structure"), 1, "structure approval: missing")

        self.assert_result(self.approve_structure(workspace), 0,
                           "approved: structure", f"structure_sha256: {structure_hash}")
        self.assert_result(self.check(workspace, "--structure"), 0, "structure approval: current")
        self.assert_result(self.check(workspace), 1, "draft: not approved")
        self.assert_error(self.approve_plan(workspace), "criteria", "setup")
        self.assertEqual([], workspace.versions)

        workspace.save(sample_plan())
        self.assertEqual(structure_hash, workspace.hashes.structure)
        self.assert_result(self.check(workspace, "--structure"), 0, "structure approval: current")
        self.assert_valid(workspace, "final")
        self.assert_plan_approved(workspace, version=1)
        self.assert_result(self.check(workspace), 0, "draft: matches version 1", "version 1: intact")
        self.assert_result(self.check(workspace, "--version", "1"), 0, "version 1: intact")

    def test_single_leaf(self):
        self.approved_workspace(make_plan(leaf("only")))

    def test_structure_approval_file(self):
        workspace = self.workspace()
        self.approve_structure(workspace)
        path = workspace.folder / "draft" / "structure-approval.toml"
        record = tomllib.loads(path.read_text(encoding="utf-8"))
        self.assertEqual({"plan_id", "approved_at", "structure_sha256"}, set(record))
        self.assertEqual(PLAN_ID, record["plan_id"])
        self.assertEqual(workspace.hashes.structure, record["structure_sha256"])
        self.assertIsInstance(record["approved_at"], str)
        self.assertRegex(record["approved_at"], r"\d{4}-\d{2}-\d{2}")

    def test_version_folder(self):
        plan = sample_plan()
        plan["documents"].append({"id": "more", "path": "docs/api/notes.md"})
        workspace = self.workspace(plan)
        workspace.write("docs/api/notes.md", b"More,\r\nwith a null byte.\0\r\n")
        self.approve_both(workspace, version=1)
        files = snapshot(workspace.version(1))
        copies = {
            "plan.toml": workspace.plan_file.read_bytes(),
            "review.md": (workspace.folder / "draft/review.md").read_bytes(),
            "documents/spec/spec.md": (workspace.root / "spec.md").read_bytes(),
            "documents/notes/notes.md": (workspace.root / "docs/notes.md").read_bytes(),
            "documents/more/notes.md": (workspace.root / "docs/api/notes.md").read_bytes(),
        }
        self.assertEqual({*copies, "approval.toml", "structure-approval.toml"}, set(files))
        for name, content in copies.items():
            self.assertEqual(content, files[name], name)

        record = tomllib.loads(files["approval.toml"].decode("utf-8"))
        self.assertEqual({"plan_id", "version", "approved_at", "structure_sha256", "plan_sha256",
                          "document_hash"}, set(record))
        self.assertEqual((PLAN_ID, 1, *workspace.hashes),
                         (record["plan_id"], record["version"], record["structure_sha256"],
                          record["plan_sha256"]))
        self.assertIsInstance(record["approved_at"], str)
        expected = [{"id": name, "sha256": document_hash(files[f"documents/{name}/{file}"])}
                    for name, file in (("more", "notes.md"), ("notes", "notes.md"), ("spec", "spec.md"))]
        self.assertEqual(expected, sorted(record["document_hash"], key=lambda entry: entry["id"]))
        structure = tomllib.loads(files["structure-approval.toml"].decode("utf-8"))
        self.assertEqual(workspace.hashes.structure, structure["structure_sha256"])

    def test_repository_documents_have_no_file_hash(self):
        plan = make_plan(leaf("only"))
        plan["documents"] = [{"id": "spec", "repo": "https://example.com/team/service",
                              "commit": "0123456789abcdef0123456789abcdef01234567",
                              "paths": ["docs"]}]
        workspace = self.approved_workspace(plan)
        text = (workspace.version(1) / "approval.toml").read_text(encoding="utf-8")
        self.assertEqual([], tomllib.loads(text).get("document_hash", []))
        self.assert_result(self.check(workspace), 0, "draft: matches version 1", "version 1: intact")


class Refusals(HelperTestCase):
    def assert_refused(self, workspace, result, codes, *ids, also=()):
        self.assert_error(result, codes, *ids, also=also)
        self.assertFalse([line for line in result.lines if line.startswith("approved:")])
        self.assertEqual(self.before, snapshot(workspace.root))

    def remember(self, workspace):
        self.before = snapshot(workspace.root)

    def test_wrong_hash(self):
        workspace = self.workspace()
        self.remember(workspace)
        for sha256 in (OTHER_HASH, workspace.hashes.plan):
            with self.subTest("structure", sha256=sha256):
                self.assert_refused(workspace, self.approve_structure(workspace, sha256), "approval")
        self.approve_structure(workspace)
        self.remember(workspace)
        for sha256 in (OTHER_HASH, workspace.hashes.structure):
            with self.subTest("plan", sha256=sha256):
                self.assert_refused(workspace, self.approve_plan(workspace, sha256), "approval")
        self.assert_plan_approved(workspace, version=1)

    def test_outdated_structure_hash(self):
        changes = {"plan": lambda w: w.save(edited(sample_plan(), "save", goal="Changed.")),
                   "document": lambda w: w.write("docs/notes.md", NEW_NOTES)}
        for name, change in changes.items():
            with self.subTest(name):
                workspace = self.workspace()
                shown = workspace.hashes.structure
                change(workspace)
                self.remember(workspace)
                self.assert_refused(workspace, self.approve_structure(workspace, shown), "approval")

    def test_outdated_plan_hash(self):
        # The structure approval stays current, so only the hash is wrong.
        workspace = self.workspace()
        shown = workspace.hashes.plan
        self.approve_structure(workspace)
        workspace.save(changed_criterion())
        self.remember(workspace)
        self.assert_refused(workspace, self.approve_plan(workspace, shown), "approval")
        self.assert_plan_approved(workspace, version=1)

    def test_final_approval_without_structure_approval(self):
        workspace = self.workspace()
        self.remember(workspace)
        self.assert_refused(workspace, self.approve_plan(workspace), "approval")

    def test_final_approval_after_the_structure_changed(self):
        plan = sample_plan()
        changes = {
            "goal": edited(plan, "save", goal="Changed."),
            "dependency": edited(plan, "quality", depends_on=["setup"]),
            "parent": edited(plan, "quality", parent="area"),
            "state source": edited(plan, "remove", state_from="edit"),
            "new task": with_tasks(plan, leaf("extra")),
            "document": None,
        }
        for name, changed in changes.items():
            with self.subTest(name):
                workspace = self.workspace()
                self.approve_structure(workspace)
                if changed:
                    workspace.save(changed)
                else:
                    workspace.write("docs/notes.md", NEW_NOTES)
                self.remember(workspace)
                self.assert_result(self.check(workspace, "--structure"), 1,
                                   "structure approval: outdated")
                self.assert_refused(workspace, self.approve_plan(workspace), "approval")
                # Approving the new structure clears the way, and v1 is still free.
                self.approve_both(workspace, version=1)

    def test_restored_structure_is_current_again(self):
        workspace = self.workspace()
        self.approve_structure(workspace)
        workspace.save(edited(sample_plan(), "save", goal="Changed."))
        self.assert_result(self.check(workspace, "--structure"), 1, "structure approval: outdated")
        workspace.save(sample_plan())
        self.assert_result(self.check(workspace, "--structure"), 0, "structure approval: current")

    def test_invalid_draft(self):
        cases = {
            "cycle": (edited(sample_plan(), "setup", depends_on=["edit"]), "cycle", ["setup", "edit"]),
            "reference": (edited(sample_plan(), "edit", parent="nowhere"), "reference", ["nowhere"]),
        }
        for name, (plan, expected, ids) in cases.items():
            with self.subTest(name):
                workspace = self.workspace(plan)
                self.remember(workspace)
                self.assert_refused(workspace, self.approve_structure(workspace), expected, *ids)

    def test_final_approval_of_invalid_criteria(self):
        cases = {"criteria": (edited(sample_plan(), "quality", criterion=REMOVE), "quality"),
                 "gate": (edited(sample_plan(), "quality", gate=["quality.look"]), "quality.look")}
        for expected, (plan, item_id) in cases.items():
            with self.subTest(expected):
                workspace = self.workspace(plan)
                self.approve_structure(workspace)
                self.remember(workspace)
                self.assert_refused(workspace, self.approve_plan(workspace), expected, item_id)

    def test_final_approval_without_review_notes(self):
        workspace = self.workspace()
        self.approve_structure(workspace)
        (workspace.folder / "draft/review.md").unlink()
        self.remember(workspace)
        self.assert_refused(workspace, self.approve_plan(workspace), "approval")


class Versions(HelperTestCase):
    def test_repeated_approval_keeps_the_first(self):
        workspace = self.approved_workspace()
        # Make the recorded times recognisably old. No hash covers them.
        for path in (workspace.folder / "draft/structure-approval.toml",
                     workspace.version(1) / "approval.toml"):
            text = path.read_text(encoding="utf-8")
            old = re.sub(r"(approved_at\s*=\s*.)\d{4}", r"\g<1>2001", text)
            self.assertIn("2001", old)
            path.write_bytes(old.encode("utf-8"))
        before = snapshot(workspace.root)
        self.approve_both(workspace, version=1)
        self.assertEqual(before, snapshot(workspace.root))

    def test_changes_get_the_next_number_and_earlier_content_is_reused(self):
        workspace = self.approved_workspace()
        first = snapshot(workspace.version(1))
        workspace.save(changed_criterion())
        # The structure is unchanged, so its approval still stands.
        self.assert_plan_approved(workspace, version=2)
        self.assert_result(self.check(workspace), 0, "draft: matches version 2",
                           "version 1: intact", "version 2: intact")
        workspace.save(sample_plan())
        self.assert_result(self.check(workspace), 0, "draft: matches version 1",
                           "version 1: intact", "version 2: intact")
        workspace.write(f"plans/{PLAN_ID}/draft/review.md", "# Later notes\n")
        self.assert_plan_approved(workspace, version=1)
        self.assertEqual(["v1", "v2"], workspace.versions)
        self.assertEqual(first, snapshot(workspace.version(1)))

    def test_drafts_and_refusals_use_no_version(self):
        workspace = self.approved_workspace()
        for number in range(3):
            workspace.save(edited(sample_plan(), "setup.ok", description=f"Attempt {number}."))
            self.validate(workspace, "final")
            self.check(workspace)
            self.assert_error(self.approve_plan(workspace, OTHER_HASH), "approval")
        self.assertEqual(["v1"], workspace.versions)
        self.assert_plan_approved(workspace, version=2)

    def test_checking_writes_nothing(self):
        workspace = self.approved_workspace()
        before = snapshot(workspace.root)
        for options in ((), ("--structure",), ("--version", "1"), ("--version", "2")):
            self.check(workspace, *options)
        self.assertEqual(before, snapshot(workspace.root))

    def test_damaged_versions_keep_their_numbers(self):
        workspace = self.approved_workspace()
        for number in (9, 10):  # 10 is above 9, though not in alphabetical order
            workspace.version(number).mkdir()
        workspace.save(changed_criterion())
        self.assert_plan_approved(workspace, version=11)
        self.assert_result(self.check(workspace), 1, "draft: matches version 11",
                           "version 1: intact", "version 9: unverifiable",
                           "version 10: unverifiable", "version 11: intact")

    def test_deleted_version_leaves_a_gap(self):
        workspace = self.approved_workspace()
        workspace.save(changed_criterion())
        self.assert_plan_approved(workspace, version=2)
        shutil.rmtree(workspace.version(1))
        self.assert_result(self.check(workspace), 0, "draft: matches version 2", "version 2: intact")
        self.assert_result(self.check(workspace, "--version", "1"), 1, "version 1: missing")
        workspace.save(sample_plan())
        self.assert_plan_approved(workspace, version=3)

    def test_only_an_intact_version_is_matched_or_reused(self):
        for state, damage in (("altered", lambda path: path.write_bytes(b"Changed.\n")),
                              ("unverifiable", lambda path: path.unlink())):
            with self.subTest(state):
                workspace = self.approved_workspace()
                damage(workspace.version(1) / "documents/spec/spec.md")
                damaged = snapshot(workspace.version(1))
                self.assert_result(self.check(workspace), 1, "draft: not approved",
                                   f"version 1: {state}")
                self.assert_plan_approved(workspace, version=2)
                self.assert_result(self.check(workspace), 1, "draft: matches version 2",
                                   f"version 1: {state}", "version 2: intact")
                self.assert_result(self.check(workspace, "--version", "1"), 1, f"version 1: {state}")
                self.assert_result(self.check(workspace, "--version", "2"), 0, "version 2: intact")
                self.assertEqual(damaged, snapshot(workspace.version(1)))


class ApprovalStaysIntact(HelperTestCase):
    def assert_still_approved(self, workspace):
        self.assert_result(self.check(workspace), 0, "draft: matches version 1", "version 1: intact")
        self.assert_result(self.check(workspace, "--structure"), 0, "structure approval: current")
        self.assert_result(self.check(workspace, "--version", "1"), 0, "version 1: intact")

    def test_formatting_and_line_endings(self):
        text = to_toml(sample_plan())
        spec = self.workspace().root.joinpath("spec.md").read_bytes()
        changes = {
            "comments": lambda w: w.save("# Changed\n" + text + "\n# The end\n"),
            "spacing": lambda w: w.save(text.replace(" = ", "=").replace("\n\n", "\n\n\n")),
            "CRLF in the plan": lambda w: w.save(text.replace("\n", "\r\n")),
            "CRLF in a document": lambda w: w.write("spec.md", spec.replace(b"\n", b"\r\n")),
            "CR in a document": lambda w: w.write("spec.md", spec.replace(b"\n", b"\r")),
        }
        for name, change in changes.items():
            with self.subTest(name):
                workspace = self.approved_workspace()
                before = snapshot(workspace.root)
                change(workspace)
                self.assertNotEqual(before, snapshot(workspace.root))
                self.assert_still_approved(workspace)
                self.assert_plan_approved(workspace, version=1)

    def test_run_inputs_and_rubrics_are_not_part_of_the_plan(self):
        workspace = self.workspace()
        workspace.write("runs/app.txt", "First submission.\n")
        workspace.write("runs/readings.txt", "First comparison file.\n")
        self.approve_both(workspace, version=1)
        for name, path in (("subject", "runs/app.txt"), ("source", "runs/readings.txt"),
                           ("another subject", "runs/other.txt"),
                           ("rubric", "rubrics/quality.toml")):
            with self.subTest(name):
                workspace.write(path, "Something else.\n")
                self.assert_still_approved(workspace)

    def test_review_notes(self):
        workspace = self.approved_workspace()
        workspace.write(f"plans/{PLAN_ID}/draft/review.md", "# Rewritten\n")
        self.assert_still_approved(workspace)
        (workspace.version(1) / "review.md").write_bytes(b"# Rewritten\n")
        self.assert_still_approved(workspace)


class ApprovalNoLongerMatches(HelperTestCase):
    def test_changes_make_a_draft_and_leave_the_version_intact(self):
        plan = sample_plan()
        cases = [
            # name, changed plan, is the structure approval still current?
            ("criterion", changed_criterion(), "current"),
            ("pass mark", edited(plan, "quality.facts", pass_mark=0.9), "current"),
            ("pass mark removed", edited(plan, "quality.facts", pass_mark=REMOVE), "current"),
            ("new criterion", edited(plan, "remove", criterion=[
                *plan["task"][4]["criterion"], judge("remove.score")]), "current"),
            ("gate", edited(plan, "quality", gate=["quality.facts"]), "current"),
            ("goal", edited(plan, "save", goal="Changed."), "outdated"),
            ("task", with_tasks(plan, leaf("extra")), "outdated"),
            ("planned task", with_tasks(plan, task("later", status="planned")), "outdated"),
            ("label", edited(plan, "plan", label="For humans"), "outdated"),
            ("explicit status", edited(plan, "setup", status="active"), "outdated"),
        ]
        for name, changed, structure in cases:
            with self.subTest(name):
                workspace = self.approved_workspace()
                workspace.save(changed)
                self.assert_result(self.check(workspace), 1, "draft: not approved",
                                   "version 1: intact")
                self.assert_result(self.check(workspace, "--structure"),
                                   0 if structure == "current" else 1,
                                   f"structure approval: {structure}")
                self.assert_result(self.check(workspace, "--version", "1"), 0, "version 1: intact")

    def test_changed_document_is_named(self):
        workspace = self.approved_workspace()
        workspace.write("docs/notes.md", NEW_NOTES)
        self.assert_result(self.check(workspace), 1, "draft: not approved",
                           "changed document: notes", "version 1: intact")
        self.assert_result(self.check(workspace, "--structure"), 1, "structure approval: outdated")
        self.assert_result(self.check(workspace, "--version", "1"), 0, "version 1: intact")
        self.approve_both(workspace, version=2)
        self.assert_result(self.check(workspace), 0, "draft: matches version 2",
                           "version 1: intact", "version 2: intact")

    def test_every_changed_document_is_named(self):
        workspace = self.approved_workspace()
        workspace.write("docs/notes.md", NEW_NOTES)
        workspace.write("spec.md", "# A new spec\n")
        result = self.check(workspace)
        self.assertEqual(1, result.exit_code)
        self.assertEqual("draft: not approved", result.lines[0])
        self.assertEqual({"changed document: notes", "changed document: spec"}, set(result.lines[1:3]))
        self.assertEqual(["version 1: intact"], result.lines[3:])

    def test_documents_are_compared_with_the_highest_intact_version(self):
        workspace = self.approved_workspace()
        workspace.write("docs/notes.md", NEW_NOTES)
        self.approve_both(workspace, version=2)
        workspace.save(changed_criterion())
        both = ["version 1: intact", "version 2: intact"]
        self.assert_result(self.check(workspace), 1, "draft: not approved", *both)
        # Once version 2 is damaged, version 1 with the old notes is the highest.
        (workspace.version(2) / "documents/notes/notes.md").unlink()
        self.assert_result(self.check(workspace), 1, "draft: not approved",
                           "changed document: notes", "version 1: intact", "version 2: unverifiable")

    def test_document_that_is_gone(self):
        workspace = self.approved_workspace()
        (workspace.root / "docs/notes.md").unlink()
        result = self.check(workspace)
        self.assert_error(result, "path", "notes")
        self.assertEqual("draft: not approved", result.lines[0])
        self.assertEqual("version 1: intact", result.lines[-1])
        result = self.check(workspace, "--structure")
        self.assert_error(result, "path", "notes")
        self.assertEqual(["structure approval: outdated"], result.lines)
        self.assert_result(self.check(workspace, "--version", "1"), 0, "version 1: intact")


class DamagedVersions(HelperTestCase):
    def assert_state(self, workspace, state):
        intact = state == "intact"
        self.assert_result(self.check(workspace, "--version", "1"), 0 if intact else 1,
                           f"version 1: {state}")
        self.assert_result(self.check(workspace), 0 if intact else 1,
                           "draft: matches version 1" if intact else "draft: not approved",
                           f"version 1: {state}")

    def test_edited_copies(self):
        def replace(path, old, new):
            content = path.read_bytes()
            self.assertIn(old, content)
            path.write_bytes(content.replace(old, new))

        def record_other_hash(folder):
            path = folder / "approval.toml"
            recorded = tomllib.loads(path.read_text(encoding="utf-8"))["plan_sha256"]
            replace(path, recorded.encode(), OTHER_HASH.encode())

        cases = [
            ("criterion", "altered", lambda v: replace(v / "plan.toml", b"setup.ok holds", b"Setup works")),
            ("goal", "altered", lambda v: replace(v / "plan.toml", b"Reach save", b"Keep entries")),
            ("pass mark", "altered", lambda v: replace(v / "plan.toml", b"0.8", b"0.1")),
            ("document", "altered", lambda v: replace(v / "documents/spec/spec.md", b"works", b"fails")),
            ("recorded hash", "altered", record_other_hash),
            ("comment", "intact", lambda v: replace(v / "plan.toml", b"[plan]", b"[plan] # Comment")),
            ("plan line endings", "intact", lambda v: replace(v / "plan.toml", b"\n", b"\r\n")),
            ("document line endings", "intact",
             lambda v: replace(v / "documents/spec/spec.md", b"\n", b"\r\n")),
        ]
        for name, state, change in cases:
            with self.subTest(name):
                workspace = self.approved_workspace()
                change(workspace.version(1))
                self.assert_state(workspace, state)

    def test_missing_files(self):
        for name in ("plan.toml", "review.md", "structure-approval.toml", "approval.toml",
                     "documents/spec/spec.md"):
            with self.subTest(name):
                workspace = self.approved_workspace()
                (workspace.version(1) / name).unlink()
                self.assert_state(workspace, "unverifiable")

    def test_plan_that_cannot_be_parsed(self):
        for name, content in (("not TOML", b"format = \n"), ("not UTF-8", b'format = "\xff"\n')):
            with self.subTest(name):
                workspace = self.approved_workspace()
                (workspace.version(1) / "plan.toml").write_bytes(content)
                damaged = snapshot(workspace.version(1))
                self.assert_state(workspace, "unverifiable")
                for options in ((), ("--version", "1")):
                    result = self.check(workspace, *options)
                    self.assert_error(result, "parse")
                    self.assertIn("v1/plan.toml", result.stderr)
                # It doesn't stand in the way of approving the draft again.
                self.assert_plan_approved(workspace, version=2)
                self.assertEqual(damaged, snapshot(workspace.version(1)))

    def test_syntax_that_only_newer_python_versions_accept(self):
        """The same plan, written with an inline table over several lines (TOML 1.1)."""
        header = "[plan]\n" + to_toml(sample_plan()["plan"])
        inline = "plan = {\n" + to_toml(sample_plan()["plan"]).replace("\n", ",\n") + ",\n}"
        text = to_toml(sample_plan())
        self.assertIn(header, text)
        newer = text.replace(header, inline)
        try:
            self.assertEqual(tomllib.loads(text), tomllib.loads(newer))
            state = "intact"
        except tomllib.TOMLDecodeError:
            state = "unverifiable"
        workspace = self.approved_workspace()
        (workspace.version(1) / "plan.toml").write_bytes(newer.encode("utf-8"))
        self.assert_state(workspace, state)

    def test_version_does_not_depend_on_the_workspace_documents(self):
        workspace = self.approved_workspace()
        (workspace.root / "spec.md").unlink()
        shutil.rmtree(workspace.root / "docs")
        self.assert_result(self.check(workspace, "--version", "1"), 0, "version 1: intact")
