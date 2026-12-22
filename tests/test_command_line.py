"""Things that aren't there, wrong command lines and running the script itself."""

import os
import shutil
import subprocess
import sys

from support import (OTHER_HASH, PLAN_ID, SAFE_IDS, SCRIPT, UNSAFE_IDS, UNSAFE_PLAN_IDS,
                     HelperTestCase, code, edited, make_plan, run_helper, sample_plan, snapshot,
                     task, to_toml)

PLAN_ID_COMMANDS = {
    "approve-structure": ("--hash", OTHER_HASH),
    "approve-plan": ("--hash", OTHER_HASH),
    "check": (),
    "check --structure": ("--structure",),
    "check --version": ("--version", "1"),
}


def run_command(name, plan_id, root):
    return run_helper(name.split()[0], plan_id, *PLAN_ID_COMMANDS[name], "--root", root)


class MissingThings(HelperTestCase):
    def assert_nothing_there(self, result, *ids):
        self.assert_error(result, "missing", *ids)
        self.assertEqual([], result.lines)

    def test_no_workspace_folder(self):
        workspace = self.workspace()
        nowhere = workspace.outer / "nowhere"
        for name in PLAN_ID_COMMANDS:
            with self.subTest(name):
                self.assert_nothing_there(run_command(name, PLAN_ID, nowhere))
        with self.subTest("validate"):
            self.assert_nothing_there(run_helper("validate", workspace.plan_file, "--stage", "final",
                                                 "--root", nowhere))
        self.assertFalse(nowhere.exists())

    def test_no_plan_file(self):
        workspace = self.workspace()
        workspace.plan_file.unlink()
        for stage in ("structure", "final"):
            with self.subTest(stage):
                self.assert_nothing_there(self.validate(workspace, stage))

    def test_no_plan_folder(self):
        workspace = self.workspace()
        (workspace.root / "plans/empty").mkdir()
        # "demo" is only the first part of "demo/plan", not a plan.
        for plan_id in ("nowhere", "demo/other", "empty", "demo"):
            for name in PLAN_ID_COMMANDS:
                with self.subTest(name, plan_id=plan_id):
                    self.assert_nothing_there(run_command(name, plan_id, workspace.root), plan_id)

    def test_no_draft(self):
        workspace = self.approved_workspace()
        shutil.rmtree(workspace.folder / "draft")
        result = self.check(workspace)
        self.assertEqual((1, ["draft: missing", "version 1: intact"]),
                         (result.exit_code, result.lines))
        self.assert_result(self.check(workspace, "--version", "1"), 0, "version 1: intact")
        for name in ("approve-structure", "approve-plan", "check --structure"):
            with self.subTest(name):
                self.assert_nothing_there(run_command(name, PLAN_ID, workspace.root))

    def test_no_versions(self):
        workspace = self.workspace()
        result = self.check(workspace)
        self.assertEqual((1, ["draft: not approved"]), (result.exit_code, result.lines))

    def test_no_such_version(self):
        for name, workspace in (("no versions", self.workspace()),
                                ("another version", self.approved_workspace())):
            with self.subTest(name):
                result = self.check(workspace, "--version", "2")
                self.assertEqual((1, ["version 2: missing"]), (result.exit_code, result.lines))

    def test_no_structure_approval(self):
        workspace = self.workspace()
        result = self.check(workspace, "--structure")
        self.assertEqual((1, ["structure approval: missing"]), (result.exit_code, result.lines))
        self.assert_error(self.approve_plan(workspace), "approval")

    def test_draft_that_cannot_be_hashed(self):
        workspace = self.workspace()
        (workspace.root / "docs/notes.md").unlink()
        result = self.check(workspace)
        self.assert_error(result, "path", "notes")
        self.assertEqual(["draft: not approved"], result.lines)

    def test_folder_that_does_not_match_the_plan_id(self):
        # The folder is plans/demo/plan. A last part alone or other case isn't enough.
        for plan_id in ("demo/other", "plan", "more/demo/plan", "Demo/Plan"):
            workspace = self.workspace()
            self.approve_structure(workspace)
            workspace.save(edited(sample_plan(), "plan", id=plan_id))
            before = snapshot(workspace.root)
            for name, run in {
                "approve-structure": lambda: self.approve_structure(workspace),
                "approve-plan": lambda: self.approve_plan(workspace),
                "check": lambda: self.check(workspace),
                "check --structure": lambda: self.check(workspace, "--structure"),
            }.items():
                with self.subTest(name, plan_id=plan_id):
                    # An outdated structure approval is a fair second report.
                    self.assert_error(run(), "id", plan_id, also=("approval",))
            self.assertEqual(before, snapshot(workspace.root))


class WrongCommandLines(HelperTestCase):
    """Exit 2, decided before looking at a workspace: here there is none."""

    def setUp(self):
        self.nowhere = self.temporary_folder() / "nowhere"

    def assert_wrong(self, *arguments):
        with self.subTest(arguments):
            self.assertEqual(2, run_helper(*arguments, "--root", self.nowhere).exit_code)

    def test_arguments(self):
        for arguments in [
            ("unknown", PLAN_ID),
            ("validate", "--stage", "final"),
            ("validate", "plan.toml"),
            ("validate", "plan.toml", "--stage", "draft"),
            ("approve-structure", PLAN_ID),
            ("approve-plan", PLAN_ID),
            ("approve-plan", "--hash", OTHER_HASH),
            ("check",),
            ("check", PLAN_ID, "--version"),
            ("check", PLAN_ID, "--version", "one"),
            ("check", PLAN_ID, "--version", "0"),
            ("check", PLAN_ID, "--version", "-1"),
            ("check", PLAN_ID, "--version=-1"),
            ("check", PLAN_ID, "--structure", "--version", "1"),
            ("check", PLAN_ID, "--unknown"),
        ]:
            self.assert_wrong(*arguments)

    def test_no_command(self):
        self.assert_wrong()
        self.assertEqual(2, run_helper().exit_code)

    def test_malformed_hashes(self):
        for command in ("approve-structure", "approve-plan"):
            for sha256 in ("", "0" * 63, "0" * 65, "A" * 64, "g" * 64, " " + "0" * 63,
                           "0" * 64 + "\n", "\uff10" * 64):
                self.assert_wrong(command, PLAN_ID, "--hash", sha256)

    def test_unsafe_and_reserved_plan_ids(self):
        for name, options in PLAN_ID_COMMANDS.items():
            for plan_id in ["", *UNSAFE_IDS, *UNSAFE_PLAN_IDS]:
                self.assert_wrong(name.split()[0], plan_id, *options)

    def test_safe_plan_ids_are_looked_up(self):
        root = self.temporary_folder()
        for plan_id in [*SAFE_IDS, "a/b/c"]:
            with self.subTest(plan_id):
                self.assert_error(run_command("check", plan_id, root), "missing", plan_id)


class RunningTheScript(HelperTestCase):
    """The real command line, from a copy outside the repository."""

    def setUp(self):
        self.outer = self.temporary_folder()
        self.script = self.outer / "copy" / SCRIPT.name
        shutil.copytree(SCRIPT.parent, self.script.parent,
                        ignore=shutil.ignore_patterns("__pycache__"))

    def run_script(self, *arguments, folder):
        # Without UTF-8 mode, Windows uses a code page that can't hold every character.
        environment = {name: value for name, value in os.environ.items()
                       if not name.startswith("PYTHON")}
        environment.update(PYTHONUTF8="0", PYTHONDONTWRITEBYTECODE="1")
        return subprocess.run([sys.executable, str(self.script), *map(str, arguments)], cwd=folder,
                              env=environment, capture_output=True, timeout=30)

    def assert_output(self, process, exit_code, *lines):
        self.assertEqual((exit_code, list(lines)),
                         (process.returncode, process.stdout.decode("ascii").splitlines()),
                         process.stderr)

    def test_full_flow_in_the_current_folder_with_text_that_is_not_ascii(self):
        plan = make_plan(task("menu", code("menu.ok", description="Caf\u00e9 \u2014 \u4fdd\u5b58 \U0001f600")))
        plan["plan"].update(goal="Na\u00efve r\u00e9sum\u00e9.", label="\u041f\u043b\u0430\u043d")
        workspace = self.workspace(plan)
        workspace.write("spec.md", "# \u4ed5\u69d8\n\nCaf\u00e9.\n")
        structure, final = workspace.hashes
        run = lambda *arguments: self.run_script(*arguments, folder=workspace.root)
        relative = workspace.plan_file.relative_to(workspace.root)
        self.assert_output(run("validate", relative, "--stage", "final"), 0, "valid: final",
                           f"plan: {PLAN_ID}", f"structure_sha256: {structure}",
                           f"plan_sha256: {final}")
        self.assert_output(run("approve-structure", PLAN_ID, "--hash", structure), 0,
                           "approved: structure", f"structure_sha256: {structure}")
        self.assert_output(run("approve-plan", PLAN_ID, "--hash", final), 0,
                           "approved: version 1", f"plan_sha256: {final}")
        self.assert_output(run("check", PLAN_ID), 0, "draft: matches version 1", "version 1: intact")

    def test_plan_path_is_relative_to_the_current_folder(self):
        workspace = self.workspace()
        structure = workspace.hashes.structure
        process = self.run_script("validate", workspace.plan_file.relative_to(workspace.outer),
                                  "--stage", "structure", "--root", "workspace",
                                  folder=workspace.outer)
        self.assert_output(process, 0, "valid: structure", f"plan: {PLAN_ID}",
                           f"structure_sha256: {structure}")

    def test_exit_codes_and_streams(self):
        workspace = self.workspace()
        process = self.run_script("check", PLAN_ID, folder=workspace.root)
        self.assert_output(process, 1, "draft: not approved")
        process = self.run_script("check", "nowhere", folder=workspace.root)
        self.assert_output(process, 1)
        self.assertRegex(process.stderr, rb"^error\[missing\]: ")
        process = self.run_script("check", "../plan", folder=workspace.root)
        self.assertEqual(2, process.returncode)

    def test_errors_about_text_that_is_not_ascii(self):
        workspace = self.workspace()
        workspace.plan_file.write_bytes(
            to_toml(edited(sample_plan(), "quality", id="\u4fdd\u5b58")).encode("utf-8"))
        process = self.run_script("validate", workspace.plan_file, "--stage", "final",
                                  folder=workspace.root)
        self.assertEqual(1, process.returncode, process.stderr)
        self.assertRegex(process.stderr, rb"^error\[id\]: ")
        self.assertNotIn(b"Traceback", process.stderr)
