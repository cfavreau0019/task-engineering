"""Builders, expected hashes and assertions shared by the helper's tests.

Everything here follows the helper's description and
skills/decompose-tasks/references/task-plan-format.md, not the helper's code.
"""

import contextlib
import copy
import functools
import hashlib
import importlib.util
import io
import json
import re
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path
from typing import NamedTuple

REPOSITORY = Path(__file__).resolve().parents[1]
EXAMPLES = REPOSITORY / "examples"
SCRIPT = REPOSITORY / "skills" / "decompose-tasks" / "scripts" / "task_plan.py"

STAGES = ("structure", "final")
PLAN_ID = "demo/plan"
OTHER_HASH = "0" * 64
REMOVE = object()

DEVICE_NAMES = ["con", "prn", "aux", "nul",
                *(f"{port}{number}" for port in ("com", "lpt") for number in range(1, 10))]
UNSAFE_IDS = ["a b", ".a", "_a", "-a", "a.", "a:b", "a\\b", "..", "a\n", "caf\u00e9", "\uff11",
              "CON", "Nul", "NUL.txt", "aux.tar.gz", "com1.log", *DEVICE_NAMES]
# Plan IDs may contain slashes and reserve the folder names inside a plan.
UNSAFE_PLAN_IDS = ["../a", "a/../b", "/a", "a/", "a//b", "a/.b", "a/b.", "a/nul", "aux/b",
                   "draft", "a/draft", "a/draft/b", "v1", "v12", "a/v2", "a/v2/b",
                   "DRAFT", "a/Draft", "V1", "a/V2/b", "a/Con.txt"]
# Valid, although some look reserved or unsafe.
SAFE_IDS = ["a", "7", "A-b_c.d", "a..b", "console", "com10", "nul-1", "con_.txt", "v1.0", "version",
            "drafts"]


# Building plans. A plan is the dictionary its TOML would parse to.

def code(criterion_id, **fields):
    return {"id": criterion_id, "description": f"{criterion_id} holds.",
            "requirements": ["spec:behaviour"], "verification": "code", **fields}


def judge(criterion_id, **fields):
    return {"id": criterion_id, "description": f"{criterion_id} scores the share of true claims.",
            "requirements": ["spec:quality"], "verification": "judge",
            "rubric": "rubrics/quality.toml", **fields}


def review(criterion_id, **fields):
    return {"id": criterion_id, "description": f"An editor confirms {criterion_id}.",
            "requirements": ["spec:quality"], "verification": "review", **fields}


def task(task_id, *criteria, **fields):
    """A task with the given criteria. Without any, it can serve as a group."""
    result = {"id": task_id, "goal": f"Reach {task_id}.", **fields}
    if criteria:
        result["criterion"] = list(criteria)
    return result


def leaf(task_id, **fields):
    """A leaf that can be a prerequisite: its code criterion is its gate."""
    return task(task_id, code(f"{task_id}.ok"), **fields)


def advisory(task_id, **fields):
    """A leaf with an empty default gate, so nothing may wait for it."""
    return task(task_id, review(f"{task_id}.look"), **fields)


def make_plan(*tasks):
    return {
        "format": 1,
        "plan": {"id": PLAN_ID, "goal": "Show that the sample works."},
        "documents": [{"id": "spec", "path": "spec.md"}, {"id": "notes", "path": "docs/notes.md"}],
        "input": [
            {"id": "app", "role": "subject", "description": "The application."},
            {"id": "readings", "role": "source", "description": "Files to compare with."},
        ],
        "task": list(tasks),
    }


def sample_plan():
    """A valid plan with a group, two state branches and every kind of criterion.

    Nothing refers to the task `quality`, the document `notes` or the input
    `readings`, so a test can break any of them without side effects.
    """
    return make_plan(
        leaf("setup"),
        task("area", depends_on=["setup"]),
        leaf("save", parent="area"),
        leaf("edit", parent="area", state_from="save"),
        leaf("remove", parent="area", state_from="save"),
        task("quality", judge("quality.facts", pass_mark=0.8), judge("quality.style"),
             review("quality.look")),
    )


def edited(plan, item_id, /, **changes):
    """A copy of the plan with fields of one item set, or dropped with REMOVE.

    item_id is any ID in the plan, "plan" for that table or None for the top level.
    """
    plan = copy.deepcopy(plan)
    if item_id is None:
        item = plan
    elif item_id == "plan":
        item = plan["plan"]
    else:
        criteria = [c for t in plan["task"] for c in t.get("criterion", [])]
        items = plan["documents"] + plan["input"] + plan["task"] + criteria
        item = next(i for i in items if i["id"] == item_id)
    for key, value in changes.items():
        if value is REMOVE:
            del item[key]
        else:
            item[key] = value
    return plan


def with_tasks(plan, *tasks):
    plan = copy.deepcopy(plan)
    plan["task"].extend(tasks)
    return plan


def without_criteria(plan):
    plan = copy.deepcopy(plan)
    for item in plan["task"]:
        item.pop("criterion", None)
        item.pop("gate", None)
    return plan


def to_toml(table, prefix=""):
    """Write the few TOML shapes that plans use, wrong types included."""
    def is_tables(value):
        return isinstance(value, list) and value and all(isinstance(v, dict) for v in value)

    def inline(value):
        if isinstance(value, list):
            return "[" + ", ".join(inline(v) for v in value) + "]"
        if isinstance(value, float):
            return repr(value)  # also right for inf and nan
        return json.dumps(value, ensure_ascii=False)

    lines = [f"{key} = {inline(value)}" for key, value in table.items()
             if not isinstance(value, dict) and not is_tables(value)]
    for key, value in table.items():
        if isinstance(value, dict):
            lines += ["", f"[{prefix}{key}]", to_toml(value, f"{prefix}{key}.")]
        elif is_tables(value):
            for item in value:
                lines += ["", f"[[{prefix}{key}]]", to_toml(item, f"{prefix}{key}.")]
    return "\n".join(lines)


# Expected hashes, from "Approval identity" in the format document.

class Hashes(NamedTuple):
    structure: str
    plan: str


def document_hash(data):
    try:
        data.decode("utf-8")
        is_text = b"\0" not in data
    except UnicodeDecodeError:
        is_text = False
    if is_text:
        data = data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    return hashlib.sha256(data).hexdigest()


def expected_hashes(plan_file, root):
    plan = tomllib.loads(plan_file.read_bytes().decode("utf-8"))
    documents = {d["id"]: document_hash((root / d["path"]).read_bytes())
                 for d in plan["documents"] if "path" in d}
    for item in plan["task"]:
        for criterion in item.get("criterion", []):
            if "pass_mark" in criterion:
                criterion["pass_mark"] = float(criterion["pass_mark"])
    structure = without_criteria(plan)

    def digest(content):
        text = json.dumps({"documents": documents, "plan": content}, ensure_ascii=False,
                          sort_keys=True, separators=(",", ":"), allow_nan=False)
        return hashlib.sha256(text.encode("utf-8")).hexdigest()

    return Hashes(digest(structure), digest(plan))


# Workspaces and running the helper.

class Workspace:
    """A workspace folder with the sample's documents and one draft plan."""

    def __init__(self, outer, plan):
        self.outer = outer
        self.root = outer / "workspace"
        self.folder = self.root / "plans" / PLAN_ID
        self.plan_file = self.folder / "draft" / "plan.toml"
        self.write("spec.md", "# Spec\n\n## behaviour\nIt works.\n\n## quality\nIt reads well.\n")
        self.write("docs/notes.md", "# Notes\n\nKeep it small.\n")
        self.write(f"plans/{PLAN_ID}/draft/review.md", "# Review notes\n\nNo open questions.\n")
        self.save(plan)

    def write(self, path, content):
        """Write exact bytes, or text as UTF-8 with its line endings untouched."""
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content if isinstance(content, bytes) else content.encode("utf-8"))

    def save(self, plan):
        """Replace the draft with a plan dictionary or with exact TOML."""
        content = to_toml(plan) if isinstance(plan, dict) else plan
        self.write(self.plan_file.relative_to(self.root), content)

    @property
    def hashes(self):
        return expected_hashes(self.plan_file, self.root)

    def version(self, number):
        return self.folder / f"v{number}"

    @property
    def versions(self):
        return sorted(path.name for path in self.folder.glob("v*"))


def snapshot(folder):
    """Every file under a folder with its bytes."""
    return {path.relative_to(folder).as_posix(): path.read_bytes()
            for path in folder.rglob("*") if path.is_file()}


class Result(NamedTuple):
    exit_code: int
    lines: list
    stderr: str

    @property
    def errors(self):
        """(code, message) for each problem line."""
        return re.findall(r"^error\[(\w+)\]: (.+)$", self.stderr, re.MULTILINE)


@functools.cache
def load_helper():
    """Import the script by path. Lazy, so that test modules load without it."""
    spec = importlib.util.spec_from_file_location("task_plan", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    write_no_bytecode, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = write_no_bytecode
    return module


def run_helper(*arguments):
    main = load_helper().main
    out, err = (io.TextIOWrapper(io.BytesIO(), encoding="utf-8", newline="\n") for _ in range(2))
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            exit_code = main([str(argument) for argument in arguments])
        except SystemExit as stop:  # argparse
            exit_code = stop.code
    texts = []
    for stream in (out, err):
        stream.flush()
        texts.append(stream.buffer.getvalue().decode("utf-8"))
    return Result(exit_code, texts[0].splitlines(), texts[1])


def names(message, item_id):
    """Is this exact ID in the message, and not only as part of a longer ID?"""
    return re.search(rf"(?<![\w.-]){re.escape(item_id)}(?![\w-]|\.\w)", message) is not None


class HelperTestCase(unittest.TestCase):
    maxDiff = None

    def temporary_folder(self):
        folder = tempfile.TemporaryDirectory(prefix="task-plan-test-")
        self.addCleanup(folder.cleanup)
        return Path(folder.name).resolve()

    def workspace(self, plan=None):
        return Workspace(self.temporary_folder(), plan or sample_plan())

    def approved_workspace(self, plan=None):
        """A workspace whose draft is approved as version 1."""
        workspace = self.workspace(plan)
        self.approve_both(workspace, version=1)
        return workspace

    # Commands

    def validate(self, workspace, stage):
        return run_helper("validate", workspace.plan_file, "--stage", stage,
                          "--root", workspace.root)

    def approve_structure(self, workspace, sha256=None):
        return run_helper("approve-structure", PLAN_ID, "--hash",
                          sha256 or workspace.hashes.structure, "--root", workspace.root)

    def approve_plan(self, workspace, sha256=None):
        return run_helper("approve-plan", PLAN_ID, "--hash",
                          sha256 or workspace.hashes.plan, "--root", workspace.root)

    def check(self, workspace, *options):
        return run_helper("check", PLAN_ID, *options, "--root", workspace.root)

    # Assertions

    def assert_result(self, result, exit_code, *lines):
        """The exit code and the exact standard output. Success has no problems."""
        self.assertEqual((exit_code, list(lines)), (result.exit_code, result.lines), result.stderr)
        if exit_code == 0:
            self.assertEqual("", result.stderr)

    def assert_error(self, result, codes, *ids, also=()):
        """Exit 1 with a problem of one expected code that names all the IDs.

        A test breaks one thing, so other codes would be false reports. `also`
        lists codes that are fair to report as a consequence.
        """
        codes = {codes} if isinstance(codes, str) else set(codes)
        self.assertEqual(1, result.exit_code, result)
        self.assertEqual(len(result.stderr.splitlines()), len(result.errors),
                         f"not one 'error[code]: message' per line:\n{result.stderr}")
        expected = " ".join(message for found, message in result.errors if found in codes)
        self.assertTrue(expected, f"no {codes} in:\n{result.stderr}")
        self.assertLessEqual({found for found, _ in result.errors}, codes | set(also),
                             result.stderr)
        for item_id in ids:
            self.assertTrue(names(expected, item_id), f"{item_id!r} isn't named in: {expected}")

    def assert_valid(self, workspace, stage, plan_id=PLAN_ID, planned=()):
        hashes = workspace.hashes
        lines = [f"valid: {stage}", f"plan: {plan_id}", f"structure_sha256: {hashes.structure}"]
        if stage == "final":
            lines.append(f"plan_sha256: {hashes.plan}")
        if planned:
            lines.append("planned: " + ", ".join(planned))
        self.assert_result(self.validate(workspace, stage), 0, *lines)

    def assert_invalid(self, workspace, stage, codes, *ids, also=()):
        result = self.validate(workspace, stage)
        self.assert_error(result, codes, *ids, also=also)
        self.assertEqual([], result.lines)

    def approve_both(self, workspace, version):
        hashes = workspace.hashes
        self.assert_result(self.approve_structure(workspace), 0,
                           "approved: structure", f"structure_sha256: {hashes.structure}")
        self.assert_plan_approved(workspace, version)

    def assert_plan_approved(self, workspace, version):
        self.assert_result(self.approve_plan(workspace), 0,
                           f"approved: version {version}",
                           f"plan_sha256: {workspace.hashes.plan}")
