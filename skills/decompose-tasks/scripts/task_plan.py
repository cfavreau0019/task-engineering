#!/usr/bin/env python3
"""Validate task plans and record or check their approval.

Needs Python 3.11 or later and nothing else. The rules come from
references/task-plan-format.md. This text says how the helper reports on them.

Commands
  validate PLAN --stage structure|final   check a plan file and print its hashes
  approve-structure PLAN_ID --hash HASH   record the owner's structure approval
  approve-plan PLAN_ID --hash HASH        record the owner's final approval
  check PLAN_ID                           compare the draft with every version
  check PLAN_ID --structure               is the structure approval still current?
  check PLAN_ID --version N               is version N intact?

Every command takes --root, the workspace folder that paths in the plan are
relative to. It defaults to the current folder. PLAN is an ordinary file path.
PLAN_ID finds plans/<plan-id>/ inside the workspace. It must be the id written in
the draft, in the same case. If the draft has another id, that is error[id].

Run an approve command only after the owner explicitly approves, with the hash
the owner was shown. To approve both at once, run approve-structure and then
approve-plan.

Exit codes
  0  Valid, recorded, or the answer to the check is yes.
  1  Invalid, refused, missing, or the answer to the check is no.
  2  The command line is wrong. This is decided without reading the workspace.
     It includes a PLAN_ID that is unsafe or reserved, and a HASH that isn't
     exactly 64 lowercase hex characters.

What makes a check exit 0
  check PLAN_ID      The draft matches a version and every version is intact.
                     One altered or unverifiable version means exit 1, even if
                     the draft matches another.
  check --structure  The structure approval is current.
  check --version    That version is intact. Other versions don't matter.

Results go to standard output as "name: value" lines:
  validate           valid: structure|final
                     plan: <plan-id>
                     structure_sha256: <hash>
                     plan_sha256: <hash>              final stage only
                     planned: <task-id>, ...          only if there are any
                     An invalid plan prints only errors.
  approve-structure  approved: structure
                     structure_sha256: <hash>
  approve-plan       approved: version <N>
                     plan_sha256: <hash>
  check              draft: matches version <N>|not approved|missing
                     changed document: <document-id>  one line for each
                     version <N>: intact|altered|unverifiable
                     Changed documents are listed only for a draft that isn't
                     approved. They include documents added to or removed from
                     the plan, and repository documents with other fields.
  check --structure  structure approval: current|outdated|missing
  check --version    version <N>: intact|altered|unverifiable|missing

When something isn't there (all of these exit 1)
  No workspace folder, or    error[missing] and no results, for every command
  no PLAN file               that needs it.
  No plan folder             error[missing] and no results. A folder with
                             neither a draft nor a version counts as none.
  No draft/plan.toml         check PLAN_ID prints "draft: missing", then the
                             versions. check --version isn't affected. The
                             other commands give error[missing].
  No versions yet            check PLAN_ID prints "draft: not approved".
  No such version            check --version prints "version <N>: missing".
  No structure approval      check --structure prints "structure approval:
                             missing". approve-plan gives error[approval].
  A file missing from a      The version is unverifiable.
  version's folder

A draft that can't be hashed, because a document is gone, a field is wrong or its
id isn't PLAN_ID, is "not approved". Its structure approval, if one was recorded, is "outdated". The
draft's errors are printed too. A draft that can be hashed but breaks other rules
is "not approved" without errors. Run validate to see them.

A version is "altered" if its plan or documents no longer match approval.toml, or
if a value in either approval file was changed or the file can't be parsed. If a
file is missing too, it is "unverifiable". A draft's structure approval that was
changed in this way is "outdated".

A version whose plan.toml can't be parsed is always "unverifiable", and error[parse]
says why. It may be undamaged: newer Python versions accept TOML syntax that
older ones reject, so check it with the Python version that approved it.

Problems go to standard error, one per line, as many as can be found at once:
  error[<code>]: <what is wrong, naming the exact IDs>

  missing     The workspace, PLAN file, plan folder or draft doesn't exist.
  parse       The file can't be read as UTF-8 TOML.
  field       A key is unknown or missing, or a value has the wrong type, is
              empty or is out of range. Includes an unsupported format.
  id          An ID is unsafe, reserved or used twice.
  path        A path is unsafe, leaves the workspace or isn't a file.
  reference   A parent, dependency, state source or requirement names an ID
              that doesn't exist, or a requirement has no locator.
  group       A group has criteria, a gate or state_from, or supplies state.
  dependency  A task depends on itself, on planned work or on a group with no
              active leaves, or no leaf is active.
  cycle       Parents or prerequisites form a loop.
  criteria    An active leaf has no criteria, or a criterion breaks the rules
              for its verification method.
  gate        A gate is empty, or selects a criterion that can't be in it.
  approval    An approval is refused or can't be recorded. Includes a hash that
              doesn't match the current draft.

Where the format leaves a choice
  - Letters and digits in IDs are ASCII. References must match an ID's case.
  - Reserved names are reserved in any case, and Windows device names with any
    extension too, as in "NUL.txt".
  - Paths use forward slashes, with no "." or ".." segments and no colons. A
    folder in a repository has no trailing slash.
  - Text that is only spaces counts as empty. No text field may be empty.
  - format must be the integer 1, not 1.0. A byte order mark is a parse error.
  - A full commit hash has 40 or 64 hex digits, in either case.
  - A plan with no tasks has no active leaf.
  - Groups may not have criteria or a gate at either stage.
  - The structure stage checks the fields and IDs of any criteria and gates
    already present, and nothing else about them.
  - Dependency and cycle rules cover active tasks. A planned task still needs
    valid fields, IDs and references. The rules for verification methods and
    gates don't apply to it, and it doesn't make its prerequisites need a gate.
  - "planned:" lists every inactive task in plan order, including those inside a
    planned group.
  - A rubric reference must be a safe path, but the file need not exist yet.
  - Approving again with nothing changed keeps the first approval.
  - A final approval needs review.md, because a version holds a copy of it.
  - Only an intact version is reused or matched. A new version is numbered one
    above the highest existing version, even if that one is damaged.
  - Changed documents are named by comparing with the highest intact version.
  - A version folder that was deleted leaves a gap in the numbers. check PLAN_ID
    reports only the versions that exist.
  - Edits to a version's review.md or to an approval date aren't detected, because
    no hash covers them. Comments, spacing and line endings never matter.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import secrets
import shutil
import sys
import tomllib
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass, field
from datetime import datetime, timezone
from graphlib import CycleError, TopologicalSorter
from pathlib import Path

VERSION_FILES = ("plan.toml", "review.md", "structure-approval.toml", "approval.toml")


# Command line


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="task_plan.py",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        allow_abbrev=False,
    )
    commands = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")

    def add(name: str, summary: str) -> argparse.ArgumentParser:
        command = commands.add_parser(
            name, help=summary, description=summary, allow_abbrev=False
        )
        command.add_argument(
            "--root",
            type=Path,
            default=Path("."),
            help="workspace folder (default: current folder)",
        )
        return command

    validate = add("validate", "Check a plan file and print its hashes.")
    validate.add_argument("plan", type=Path, metavar="PLAN", help="path to plan.toml")
    validate.add_argument("--stage", choices=("structure", "final"), required=True)
    validate.set_defaults(run=validate_plan)

    structure = add("approve-structure", "Record the owner's structure approval.")
    structure.add_argument("plan_id", type=safe_plan_id, metavar="PLAN_ID")
    structure.add_argument(
        "--hash",
        type=sha256_hex,
        required=True,
        help="structure hash the owner was shown",
    )
    structure.set_defaults(run=approve_structure)

    final = add("approve-plan", "Record the owner's final approval.")
    final.add_argument("plan_id", type=safe_plan_id, metavar="PLAN_ID")
    final.add_argument(
        "--hash", type=sha256_hex, required=True, help="plan hash the owner was shown"
    )
    final.set_defaults(run=approve_plan)

    check = add("check", "Check a draft or an approved version.")
    check.add_argument("plan_id", type=safe_plan_id, metavar="PLAN_ID")
    question = check.add_mutually_exclusive_group()
    question.add_argument(
        "--structure",
        action="store_true",
        help="ask whether the structure approval is still current",
    )
    question.add_argument(
        "--version",
        type=positive_integer,
        metavar="N",
        help="ask whether this version is intact",
    )
    check.set_defaults(run=check_plan)
    return parser


def positive_integer(text: str) -> int:
    if not (text.isascii() and text.isdigit()) or int(text) < 1:
        raise argparse.ArgumentTypeError("must be a positive whole number")
    return int(text)


def sha256_hex(text: str) -> str:
    if not re.fullmatch(r"[0-9a-f]{64}", text):
        raise argparse.ArgumentTypeError("must be 64 lowercase hex characters")
    return text


def safe_plan_id(text: str) -> str:
    if problem := plan_id_problem(text):
        raise argparse.ArgumentTypeError(f"{text!r} {problem}")
    return text


# Output


class Problems(list[tuple[str, str]]):
    def add(self, code: str, message: str) -> None:
        if (code, message) not in self:
            self.append((code, message))


def write_line(stream, text: str) -> None:
    """Write exactly one line, escaping whatever the stream can't show."""
    text = "".join(c if c.isprintable() else repr(c)[1:-1] for c in text)
    encoding = getattr(stream, "encoding", None) or "utf-8"
    stream.write(text.encode(encoding, "backslashreplace").decode(encoding) + "\n")


def reason(error: OSError) -> str:
    return error.strerror or str(error)


# IDs and paths


def id_problem(value: str) -> str | None:
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", value):
        return (
            "must start with an ASCII letter or digit and continue with letters, "
            "digits, dots, underscores or hyphens"
        )
    if value.endswith("."):
        return "can't end with a dot"
    # Windows reserves these names with any extension too, as in "nul.txt".
    if re.fullmatch(r"con|prn|aux|nul|(com|lpt)[1-9]", value.split(".")[0].lower()):
        return "is reserved, because Windows uses that name for a device"
    return None


def plan_id_problem(value: str) -> str | None:
    for segment in value.split("/"):
        if problem := id_problem(segment):
            return f"isn't a safe plan ID: the segment {segment!r} {problem}"
        if re.fullmatch(r"draft|v[0-9]+", segment.lower()):
            return f"isn't a safe plan ID: {segment!r} is a folder name inside a plan"
    return None


def path_problem(path: str) -> str | None:
    if "\\" in path:
        return "contains a backslash. Use forward slashes"
    if path.startswith("/") or re.match("[A-Za-z]:", path):
        return "is absolute. Use a relative path"
    if ":" in path or any(ord(c) < 32 or ord(c) == 127 for c in path):
        return "contains a colon or a control character. Rename the file"
    segments = path.split("/")
    if "" in segments:
        return "has an empty segment. Remove the extra slash"
    if "." in segments or ".." in segments:
        return "has a '.' or '..' segment. Name the file or folder directly"
    return None


def is_inside(path: Path, root: Path) -> bool:
    """Follow links, then tell whether the path is still in the workspace."""
    return Path(os.path.realpath(path)).is_relative_to(os.path.realpath(root))


def read_file(path: Path, root: Path) -> bytes:
    """Read a workspace file. Every failure is an OSError."""
    if not is_inside(path, root):
        raise OSError("it leads outside the workspace")
    if not os.path.isfile(path):
        raise OSError("it's a folder" if os.path.isdir(path) else "it doesn't exist")
    return path.read_bytes()


def parse_toml(source: bytes) -> dict:
    """Parse UTF-8 TOML. Every failure is a ValueError."""
    if source.startswith(b"\xef\xbb\xbf"):
        raise ValueError("it starts with a byte order mark. Save it without one")
    try:
        return tomllib.loads(source.decode("utf-8"))
    except RecursionError:
        raise ValueError("its values are nested too deeply") from None


# Fields. Each check returns what is wrong with a value, or None.


def is_text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def text(value: object) -> str | None:
    return None if is_text(value) else "must be a nonempty string"


def texts(value: object) -> str | None:
    if isinstance(value, list) and all(map(is_text, value)):
        return None
    return "must be an array of nonempty strings"


def some_texts(value: object) -> str | None:
    return "must name at least one file or folder" if value == [] else texts(value)


def one_of(*options: str) -> Callable[[object], str | None]:
    wrong = f"must be one of: {', '.join(options)}"
    return lambda value: None if value in options else wrong


def table(value: object) -> str | None:
    return None if isinstance(value, dict) else "must be a table"


def tables(value: object) -> str | None:
    if isinstance(value, list) and all(isinstance(item, dict) for item in value):
        return None
    return "must be an array of tables, with double brackets around its name"


def format_number(value: object) -> str | None:
    # Comparing alone would accept true and 1.0.
    if type(value) is int and value == 1:
        return None
    return "isn't supported. This helper supports format = 1"


def commit_hash(value: object) -> str | None:
    if isinstance(value, str) and re.fullmatch(
        r"[0-9a-fA-F]{40}|[0-9a-fA-F]{64}", value
    ):
        return None
    return "must be a full commit hash, not a branch, tag or short hash"


def pass_mark(value: object) -> str | None:
    if type(value) in (int, float) and 0 <= value <= 1:
        return None
    return "must be a number from 0 to 1"


FIELD_CHECKS = {
    "format": format_number,
    "plan": table,
    "documents": tables,
    "input": tables,
    "task": tables,
    "criterion": tables,
    "id": text,
    "goal": text,
    "label": text,
    "description": text,
    "path": text,
    "repo": text,
    "commit": commit_hash,
    "paths": some_texts,
    "role": one_of("subject", "source"),
    "parent": text,
    "state_from": text,
    "depends_on": texts,
    "gate": texts,
    "status": one_of("active", "planned"),
    "verification": one_of("code", "judge", "review"),
    "requirements": texts,
    "rubric": text,
    "pass_mark": pass_mark,
}


def read_fields(
    raw: dict,
    where: str,
    required: Iterable[str],
    optional: Iterable[str],
    problems: Problems,
) -> dict:
    """Report every wrong field and return the values that are usable."""
    allowed = [*required, *optional]
    for key in raw:
        if key not in allowed:
            problems.add(
                "field",
                f"{where} has an unknown key {key!r}. Remove it or fix its "
                f"spelling. Allowed keys: {', '.join(allowed)}.",
            )
    usable = {}
    for key in allowed:
        if key not in raw:
            if key in required:
                problems.add("field", f"{where} has no {key}. Add it.")
        elif wrong := FIELD_CHECKS[key](raw[key]):
            problems.add("field", f"{where}: {key} {wrong}.")
        else:
            usable[key] = raw[key]
    return usable


@dataclass(eq=False)
class Entry:
    """One table from a plan: as written, and the values that passed."""

    name: str
    raw: dict
    values: dict

    @property
    def id(self) -> str | None:
        return self.values.get("id")


@dataclass(eq=False)
class Task(Entry):
    criteria: list[Entry] = field(default_factory=list)
    duplicate: bool = False
    parent: Task | None = None
    is_group: bool = False
    # None means a reported problem leaves it unknown. Rules then stay silent.
    active: bool | None = None
    # The active leaves inside a group, or an active leaf itself.
    leaves: list[Task] = field(default_factory=list)
    has_unknown: bool = False


@dataclass
class Plan:
    source: bytes
    raw: dict = field(default_factory=dict)  # Empty if the file can't be interpreted
    id: str | None = None
    documents: list[Entry] = field(default_factory=list)
    tasks: list[Task] = field(default_factory=list)
    contents: dict[str, bytes] = field(default_factory=dict)
    file_hashes: dict[str, str] = field(default_factory=dict)
    structure_hash: str | None = None
    plan_hash: str | None = None

    def set_hashes(self, contents: dict[str, bytes]) -> None:
        """Keep the documents that were read, so copies match what is hashed."""
        self.contents = contents
        self.file_hashes = {key: file_hash(data) for key, data in contents.items()}
        structure = dict(self.raw)
        if "task" in structure:
            structure["task"] = [
                {k: v for k, v in task.items() if k not in ("criterion", "gate")}
                for task in structure["task"]
            ]
        self.structure_hash = object_hash(structure, self.file_hashes)
        self.plan_hash = object_hash(self.raw, self.file_hashes)


def file_hash(content: bytes) -> str:
    if b"\0" not in content:
        try:
            content.decode("utf-8")
            content = content.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
        except UnicodeDecodeError:
            pass
    return hashlib.sha256(content).hexdigest()


def object_hash(plan: dict, documents: dict[str, str]) -> str:
    canonical = json.dumps(
        {"documents": documents, "plan": plan},
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def parse_plan(source: bytes, name: str, problems: Problems) -> Plan:
    """Check everything about a plan that doesn't depend on other files or tasks."""
    plan = Plan(source)
    try:
        plan.raw = raw = parse_toml(source)
    except ValueError as error:
        problems.add("parse", f"{name} can't be read as UTF-8 TOML: {error}.")
        return plan
    if type(raw.get("format")) is int and raw["format"] != 1:
        # Another format may have other fields, so checking them would mislead.
        problems.add("field", f"{name}: format {format_number(raw['format'])}.")
        plan.raw = {}
        return plan

    top = read_fields(
        raw, name, ("format", "plan", "documents", "input"), ("task",), problems
    )
    if "plan" in top:
        header = read_fields(
            top["plan"], "[plan]", ("id", "goal"), ("label",), problems
        )
        plan.id = header.get("id")
        if plan.id and (wrong := plan_id_problem(plan.id)):
            problems.add("id", f"plan ID {plan.id!r} {wrong}.")

    plan.documents = read_documents_table(top, problems)
    read_inputs(top, problems)
    for number, entry in enumerate(top.get("task", []), 1):
        where = name_entry("task", entry, number)
        optional = ("parent", "depends_on", "state_from", "status", "gate", "criterion")
        values = read_fields(entry, where, ("id", "goal"), optional, problems)
        task = Task(where, entry, values)
        for position, criterion in enumerate(values.get("criterion", []), 1):
            inner = f"{name_entry('criterion', criterion, position)} of {where}"
            required = ("id", "description", "verification")
            optional = ("requirements", "rubric", "pass_mark")
            values = read_fields(criterion, inner, required, optional, problems)
            if "pass_mark" in values:
                criterion["pass_mark"] = float(values["pass_mark"])  # 1 hashes as 1.0
            task.criteria.append(Entry(inner, criterion, values))
        plan.tasks.append(task)
    for task in check_ids(plan.tasks, problems):
        task.duplicate = True
    check_ids([c for task in plan.tasks for c in task.criteria], problems)
    return plan


def name_entry(kind: str, raw: dict, number: int) -> str:
    return f"{kind} {raw['id']!r}" if is_text(raw.get("id")) else f"{kind} #{number}"


def read_documents_table(top: dict, problems: Problems) -> list[Entry]:
    if top.get("documents") == []:
        problems.add("field", "documents is empty. Add a [[documents]] entry.")
    entries = []
    remote = ("repo", "commit", "paths")
    for number, raw in enumerate(top.get("documents", []), 1):
        where = name_entry("document", raw, number)
        has_path, has_remote = "path" in raw, any(key in raw for key in remote)
        if has_path == has_remote:
            wrong = "mixes path with" if has_path else "needs either path, or all of"
            advice = " Keep one or the other." if has_path else ""
            problems.add("field", f"{where} {wrong} repo, commit and paths.{advice}")
            required, optional = ("id",), ("path", *remote)
        else:
            required, optional = ("id", *(("path",) if has_path else remote)), ()
        values = read_fields(raw, where, required, optional, problems)
        paths = [values["path"]] if "path" in values else values.get("paths", [])
        for path in paths:
            if wrong := path_problem(path):
                problems.add("path", f"{where}: path {path!r} {wrong}.")
        entries.append(Entry(where, raw, values))
    check_ids(entries, problems)
    return entries


def read_inputs(top: dict, problems: Problems) -> None:
    entries = []
    for number, raw in enumerate(top.get("input", []), 1):
        where = name_entry("input", raw, number)
        required = ("id", "role", "description")
        values = read_fields(raw, where, required, (), problems)
        entries.append(Entry(where, raw, values))
    check_ids(entries, problems)
    subjects = [
        entry.name for entry in entries if entry.values.get("role") == "subject"
    ]
    if len(subjects) > 1:
        problems.add(
            "field",
            f"only one input can have the role subject, not {', '.join(subjects)}.",
        )
    elif "input" in top and not subjects and all("role" in e.values for e in entries):
        problems.add("field", "no input has the role subject. Add exactly one.")


def check_ids(entries: list, problems: Problems) -> list:
    """Report unsafe and repeated IDs. Return the entries that repeat one."""
    first: dict[str, Entry] = {}
    repeats = []
    for entry in entries:
        if entry.id is None:
            continue
        if wrong := id_problem(entry.id):
            problems.add("id", f"{entry.name}: the ID {wrong}.")
        earlier = first.setdefault(entry.id.casefold(), entry)
        if earlier is not entry:
            same = "" if earlier.id == entry.id else ", ignoring case"
            problems.add(
                "id",
                f"{entry.name} repeats the ID of {earlier.name}{same}. Rename one.",
            )
            repeats.append(entry)
    return repeats


# Rules about tasks


def check_rules(plan: Plan, stage: str, problems: Problems) -> None:
    if not plan.raw or FIELD_CHECKS["task"](plan.raw.get("task", [])):
        return  # The tasks weren't readable, and that is already reported.
    find_task = by_id(plan.tasks)
    place_tasks(plan.tasks, find_task, problems)
    check_groups(plan.tasks, find_task, problems)
    needs = check_dependencies(plan.tasks, find_task, problems)
    if stage == "final":
        check_criteria(plan, needs, problems)


def by_id(entries: list) -> dict:
    return {entry.id: entry for entry in reversed(entries) if entry.id is not None}


def place_tasks(
    tasks: list[Task], find_task: dict[str, Task], problems: Problems
) -> None:
    """Resolve parents, then work out groups, activity and leaves."""
    # With an ID missing, an unknown reference may be that problem again.
    if all(task.id for task in tasks):
        for task in tasks:
            values = task.values
            for verb, targets in (
                ("has the parent", [values.get("parent")]),
                ("depends on", values.get("depends_on", [])),
                ("takes state from", [values.get("state_from")]),
            ):
                for target in targets:
                    if target is not None and target not in find_task:
                        problems.add(
                            "reference",
                            f"{task.name} {verb} {target!r}, but no task has that ID."
                            f"{case_hint(target, find_task)}",
                        )
    for task in tasks:
        if parent := find_task.get(task.values.get("parent")):
            task.parent = parent
            parent.is_group = True
    for loop in find_loops({t: [t.parent] if t.parent else [] for t in tasks}):
        steps = [f"{a.id!r} is inside {b.id!r}" for a, b in zip(loop, loop[1:])]
        problems.add(
            "cycle", f"parents form a loop: {', '.join(steps)}. Change one parent."
        )

    placed: set[Task] = set()
    for task in tasks:
        chain = []
        while task and task not in placed:
            placed.add(task)
            chain.append(task)
            task = task.parent
        # A loop ends on a task of its own chain, whose activity is still unknown.
        inherited = task.active if task else True
        for task in reversed(chain):
            known = task.id and not task.duplicate
            known = known and ("status" in task.values or "status" not in task.raw)
            if inherited is False or task.values.get("status") == "planned":
                task.active = False
            elif inherited and known:
                task.active = True
            inherited = task.active

    for leaf in tasks:
        if leaf.active and not leaf.is_group:
            task = leaf
            while task:
                task.leaves.append(leaf)
                task = task.parent
        elif leaf.active is None:
            task = leaf
            while task and not task.has_unknown:
                task.has_unknown = True
                task = task.parent


def case_hint(target: str, known: dict[str, Entry]) -> str:
    for other in known:
        if other.casefold() == target.casefold():
            return f" Use {other!r}, because case matters."
    return " Fix the ID or add it."


def check_groups(
    tasks: list[Task], find_task: dict[str, Task], problems: Problems
) -> None:
    for task in tasks:
        if task.is_group:
            for key, wrong in (
                ("criterion", "criteria"),
                ("gate", "a gate"),
                ("state_from", "state_from"),
            ):
                if key in task.raw and (key != "criterion" or task.raw[key]):
                    problems.add(
                        "group",
                        f"{task.name} has {wrong}, but it's a group. Move that to "
                        "the tasks inside it.",
                    )
        source = find_task.get(task.values.get("state_from"))
        if source and source.is_group:
            problems.add(
                "group",
                f"{task.name} takes state from {source.id!r}, which is a group. "
                "Name one leaf inside it.",
            )


def check_dependencies(
    tasks: list[Task], find_task: dict[str, Task], problems: Problems
) -> dict[Task, dict[Task, str]]:
    """Return what each active leaf needs, with a note on how a group caused it."""
    needs: dict[Task, dict[Task, str]] = {
        task: {} for task in tasks if task.active and not task.is_group
    }
    if not needs and all(task.active is not None for task in tasks):
        problems.add(
            "dependency",
            "no leaf is active. Add a task, or make a planned one active.",
        )
    for task in filter(lambda task: task.active, tasks):
        targets = [
            ("depends on", target) for target in task.values.get("depends_on", [])
        ]
        source = find_task.get(task.values.get("state_from"))
        if source and not source.is_group and not task.is_group:
            targets.append(("takes state from", source.id))
        for verb, target_id in targets:
            target = find_task.get(target_id)
            if target is None or target.active is None:
                continue
            inside = set(target.leaves)
            shared = next((leaf for leaf in task.leaves if leaf in inside), None)
            if target is task:
                wrong = "itself. Remove this dependency"
            elif target.active is False:
                wrong = (
                    f"{target.id!r}, which is planned. Make that active, or "
                    "remove this dependency"
                )
            elif shared:
                wrong = (
                    f"{target.id!r}, which makes {shared.id!r} depend on itself, "
                    "because one is inside the other. Name separate tasks"
                )
            elif not target.leaves:
                if target.has_unknown:
                    continue
                wrong = (
                    f"{target.id!r}, a group with no active leaves. Remove this "
                    "dependency"
                )
            else:
                for leaf in task.leaves:
                    for needed in target.leaves:
                        note = expansion_note(task, target, leaf, needed)
                        if not note or needed not in needs[leaf]:
                            needs[leaf][needed] = note
                continue
            problems.add("dependency", f"{task.name} {verb} {wrong}.")

    for loop in find_loops(needs):
        steps = [
            f"{a.id!r} needs {b.id!r}{needs[a][b]}" for a, b in zip(loop, loop[1:])
        ]
        problems.add(
            "cycle",
            f"prerequisites form a loop: {', '.join(steps)}. Remove one of these.",
        )
    return needs


def expansion_note(task: Task, target: Task, leaf: Task, needed: Task) -> str:
    if task is leaf and target is needed:
        return ""
    if task is leaf:
        return f" (through group {target.id!r})"
    if target is needed:
        return f" (because group {task.id!r} does)"
    return f" (because group {task.id!r} needs group {target.id!r})"


def find_loops(needs: dict[Task, Iterable[Task]]) -> Iterator[list[Task]]:
    """Yield one loop from each tangle, so one mistake isn't reported many times."""
    while True:
        try:
            TopologicalSorter(needs).prepare()
            return
        except CycleError as error:
            loop = error.args[1][::-1]
        yield loop
        needed_by: dict[Task, list[Task]] = {task: [] for task in needs}
        for task, targets in needs.items():
            for target in targets:
                needed_by[target].append(task)
        tangle = reachable(needs, loop[0]) & reachable(needed_by, loop[0])
        needs = {
            task: [target for target in targets if target not in tangle]
            for task, targets in needs.items()
            if task not in tangle
        }


def reachable(links: dict[Task, Iterable[Task]], start: Task) -> set[Task]:
    found, waiting = {start}, [start]
    while waiting:
        for task in links[waiting.pop()]:
            if task not in found:
                found.add(task)
                waiting.append(task)
    return found


def check_criteria(
    plan: Plan, needs: dict[Task, dict[Task, str]], problems: Problems
) -> None:
    documents = by_id(plan.documents)
    all_documents_known = documents and all(entry.id for entry in plan.documents)
    owners = {c.id: task for task in reversed(plan.tasks) for c in task.criteria}
    needed_by: dict[Task, list[str]] = {}
    for task, targets in needs.items():
        for target in targets:
            needed_by.setdefault(target, []).append(repr(task.id))

    for task in plan.tasks:
        for criterion in task.criteria:
            for requirement in criterion.values.get("requirements", []):
                document, _, locator = requirement.partition(":")
                if document not in documents and all_documents_known:
                    problems.add(
                        "reference",
                        f"{criterion.name} has the requirement {requirement!r}, but no "
                        f"document has the ID {document!r}."
                        f"{case_hint(document, documents)}",
                    )
                if not locator.strip():
                    problems.add(
                        "reference",
                        f"{criterion.name} has the requirement {requirement!r}, which "
                        "has no locator. Write it as document-id:section.",
                    )
            rubric = criterion.values.get("rubric")
            if rubric and (wrong := path_problem(rubric)):
                problems.add("path", f"{criterion.name}: rubric {rubric!r} {wrong}.")
            if task.active is not False:
                check_verification(criterion, problems)
        if not task.active or task.is_group:
            continue
        if task.raw.get("criterion", []) == []:
            problems.add(
                "criteria",
                f"{task.name} has no criteria, and no tasks are inside it. Add a "
                "criterion, or mark it planned.",
            )
        if "gate" in task.values:
            check_gate(task, owners, problems)
        elif (
            task in needed_by
            and "gate" not in task.raw
            and task.criteria
            and all(
                c.values.get("verification") in ("judge", "review")
                for c in task.criteria
            )
        ):
            problems.add(
                "gate",
                f"{task.name} is needed by {', '.join(needed_by[task])}, but its gate "
                "is empty, because it has no code criteria. Add one, or add a gate "
                "that names a judge with a pass mark.",
            )


def check_verification(criterion: Entry, problems: Problems) -> None:
    raw, method = criterion.raw, criterion.values.get("verification")
    if method is None:
        return
    wrong = []
    if raw.get("requirements", []) == []:
        if method != "judge":
            wrong.append(f"{method} needs requirements. Add at least one")
        elif "pass_mark" in raw:
            wrong.append(
                "a judge with a pass mark needs requirements. Add at least one"
            )
    if method == "judge":
        if "rubric" not in raw:
            wrong.append("judge needs a rubric. Add one")
    else:
        for key in ("rubric", "pass_mark"):
            if key in raw:
                wrong.append(f"{method} can't have a {key}. Remove it, or use judge")
    for fault in wrong:
        problems.add("criteria", f"{criterion.name}: {fault}.")


def check_gate(task: Task, owners: dict[str, Task], problems: Problems) -> None:
    if not task.values["gate"]:
        problems.add(
            "gate",
            f"{task.name} has an empty gate. Name a criterion in it, or remove it to "
            "use all code criteria.",
        )
    local = by_id(task.criteria)
    readable = "criterion" in task.values or "criterion" not in task.raw
    all_known = readable and all(criterion.id for criterion in task.criteria)
    for name in task.values["gate"]:
        criterion = local.get(name)
        if criterion is None:
            if not all_known:
                continue
            wrong = (
                f"which belongs to {owners[name].name}"
                if name in owners
                else "which doesn't exist"
            )
            wrong += ". Use only this task's own criteria"
        elif criterion.values.get("verification") == "review":
            wrong = "a review criterion. Use code, or a judge with a pass mark"
        elif (
            criterion.values.get("verification") == "judge"
            and "pass_mark" not in criterion.raw
        ):
            wrong = "a judge without a pass mark. Add a pass mark, or take it out"
        else:
            continue
        problems.add("gate", f"the gate of {task.name} selects {name!r}, {wrong}.")


# Plans in a workspace


def load_plan(
    path: Path, name: str, root: Path, problems: Problems, plan_id: str | None = None
) -> Plan:
    """Read a working plan and its documents. It has hashes only if both are usable."""
    try:
        source = path.read_bytes() if plan_id is None else read_file(path, root)
    except OSError as error:
        problems.add("path", f"{name} can't be read: {reason(error)}.")
        return Plan(b"")
    plan = parse_plan(source, name, problems)
    if plan_id and plan.id and plan.id != plan_id:
        problems.add(
            "id",
            f"{name} has the plan ID {plan.id!r}, but its folder is for {plan_id!r}. "
            "Change the ID or move the folder.",
        )
    contents = {}
    for document in plan.documents:
        relative = document.values.get("path")
        if relative is None or path_problem(relative):
            continue
        try:
            content = read_file(root / relative, root)
        except OSError as error:
            problems.add(
                "path",
                f"{document.name}: {relative!r} can't be used: {reason(error)}. "
                "Name a file in the workspace.",
            )
        else:
            contents[document.id] = content
    if not problems:
        plan.set_hashes(contents)
    return plan


@dataclass
class Version:
    number: int
    status: str
    plan: Plan | None = None
    problems: Problems = field(default_factory=Problems)  # Why it can't be verified


@dataclass
class PlanFolder:
    """plans/<plan-id>/ in a workspace."""

    root: Path
    plan_id: str
    path: Path
    version_numbers: list[int]

    @property
    def draft(self) -> Path:
        return self.path / "draft"

    def has_draft(self) -> bool:
        return os.path.isfile(self.draft / "plan.toml")

    def load_draft(self, problems: Problems) -> Plan | None:
        name = f"plans/{self.plan_id}/draft/plan.toml"
        if not self.has_draft():
            problems.add("missing", f"{name} doesn't exist.")
            return None
        path = self.draft / "plan.toml"
        return load_plan(path, name, self.root, problems, self.plan_id)

    def structure_approval(self, plan: Plan) -> tuple[str, bytes]:
        """Say whether the approval is current, outdated or missing, and return it."""
        path = self.draft / "structure-approval.toml"
        if not os.path.isfile(path):
            return "missing", b""
        try:
            content = read_file(path, self.root)
        except OSError:
            return "outdated", b""
        current = plan.structure_hash and matches(content, structure_record, plan)
        return "current" if current else "outdated", content

    def load_version(self, number: int) -> Version:
        if number not in self.version_numbers:
            return Version(number, "missing")
        folder = self.path / f"v{number}"
        problems = Problems()
        try:
            files = {
                name: read_file(folder / name, self.root) for name in VERSION_FILES
            }
            name = f"plans/{self.plan_id}/v{number}/plan.toml"
            plan = parse_plan(files["plan.toml"], name, problems)
            if any(code == "parse" for code, _ in problems):
                return Version(number, "unverifiable", problems=problems)
            if problems:
                return Version(number, "altered")
            plan.set_hashes(
                {
                    document_id: read_file(folder / name, self.root)
                    for document_id, name in document_copies(plan)
                }
            )
        except OSError:
            return Version(number, "unverifiable")
        intact = (
            plan.id == self.plan_id
            and matches(files["structure-approval.toml"], structure_record, plan)
            and matches(files["approval.toml"], approval_record, plan, number)
        )
        return Version(number, "intact" if intact else "altered", plan)

    def load_versions(self) -> list[Version]:
        return [self.load_version(number) for number in self.version_numbers]


def open_plan_folder(args: argparse.Namespace, problems: Problems) -> PlanFolder | None:
    if not has_workspace(args.root, problems):
        return None
    path = args.root
    # Listing the names keeps case exact on file systems that ignore it.
    for segment in ("plans", *args.plan_id.split("/")):
        if not os.path.isdir(path / segment) or segment not in os.listdir(path):
            problems.add(
                "missing",
                f"there is no plan folder plans/{args.plan_id} in the workspace. "
                "Check the plan ID, including its case, and --root.",
            )
            return None
        path = path / segment
    if not is_inside(path, args.root):
        problems.add("path", f"plans/{args.plan_id} leads outside the workspace.")
        return None
    names = (re.fullmatch(r"v([1-9][0-9]*)", name) for name in os.listdir(path))
    numbers = sorted(int(name[1]) for name in names if name)
    folder = PlanFolder(args.root, args.plan_id, path, numbers)
    if not numbers and not folder.has_draft():
        problems.add(
            "missing", f"plans/{args.plan_id} has neither a draft nor a version."
        )
        return None
    return folder


def has_workspace(root: Path, problems: Problems) -> bool:
    if os.path.isdir(root):
        return True
    problems.add("missing", f"the workspace folder {str(root)!r} doesn't exist.")
    return False


def document_copies(plan: Plan) -> list[tuple[str, str]]:
    """Give the ID of each path document and where a version keeps its copy."""
    return [
        (entry.id, f"documents/{entry.id}/{entry.raw['path'].split('/')[-1]}")
        for entry in plan.documents
        if "path" in entry.raw
    ]


# Approval records


def structure_record(plan: Plan, approved_at: str) -> dict:
    return {
        "plan_id": plan.id,
        "approved_at": approved_at,
        "structure_sha256": plan.structure_hash,
    }


def approval_record(plan: Plan, approved_at: str, version: int) -> dict:
    record = {
        "plan_id": plan.id,
        "version": version,
        "approved_at": approved_at,
        "structure_sha256": plan.structure_hash,
        "plan_sha256": plan.plan_hash,
    }
    if plan.file_hashes:
        record["document_hash"] = [
            {"id": key, "sha256": value} for key, value in plan.file_hashes.items()
        ]
    return record


def matches(content: bytes, build: Callable[..., dict], plan: Plan, *args) -> bool:
    """Tell whether a stored record is what approving this plan would write."""
    try:
        record = parse_toml(content)
    except ValueError:
        return False
    approved_at = record.get("approved_at")
    return (
        is_text(approved_at)
        and type(record.get("version", 1)) is int  # true == 1 in Python
        and record == build(plan, approved_at, *args)
    )


def record_toml(record: dict) -> bytes:
    """Write a record. JSON strings and integers are also valid TOML here."""
    lines = []
    for key, value in record.items():
        if isinstance(value, list):
            for item in value:
                lines += ["", f"[[{key}]]"]
                lines += [f"{k} = {json.dumps(v)}" for k, v in item.items()]
        else:
            lines.append(f"{key} = {json.dumps(value)}")
    return ("\n".join(lines) + "\n").encode("utf-8")


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def save_structure_approval(folder: PlanFolder, plan: Plan) -> None:
    if not is_inside(folder.draft, folder.root):
        raise OSError("the draft folder leads outside the workspace")
    aside = folder.draft / f".approval-{secrets.token_hex(4)}"
    try:
        aside.write_bytes(record_toml(structure_record(plan, utc_now())))
        os.replace(aside, folder.draft / "structure-approval.toml")
    finally:
        aside.unlink(missing_ok=True)


def save_version(
    folder: PlanFolder, plan: Plan, number: int, files: dict[str, bytes]
) -> None:
    files = {
        "plan.toml": plan.source,
        "approval.toml": record_toml(approval_record(plan, utc_now(), number)),
        **files,
        **{name: plan.contents[key] for key, name in document_copies(plan)},
    }
    aside = folder.path / f".v{number}-{secrets.token_hex(4)}"
    try:
        for name, content in files.items():
            (aside / name).parent.mkdir(parents=True, exist_ok=True)
            (aside / name).write_bytes(content)
        os.rename(aside, folder.path / f"v{number}")
    finally:
        shutil.rmtree(aside, ignore_errors=True)


# Commands. Each returns its result lines and whether the answer is yes.

Result = tuple[list[str], bool]
REFUSED: Result = ([], False)


def validate_plan(args: argparse.Namespace, problems: Problems) -> Result:
    has_workspace(args.root, problems)
    if not os.path.isfile(args.plan):
        problems.add("missing", f"there is no plan file {str(args.plan)!r}.")
    if problems:
        return REFUSED
    plan = load_plan(args.plan, args.plan.name, args.root, problems)
    check_rules(plan, args.stage, problems)
    if problems:
        return REFUSED
    lines = [
        f"valid: {args.stage}",
        f"plan: {plan.id}",
        f"structure_sha256: {plan.structure_hash}",
    ]
    if args.stage == "final":
        lines.append(f"plan_sha256: {plan.plan_hash}")
    planned = [task.id for task in plan.tasks if not task.active]
    if planned:
        lines.append(f"planned: {', '.join(planned)}")
    return lines, True


def approve_structure(args: argparse.Namespace, problems: Problems) -> Result:
    folder = open_plan_folder(args, problems)
    plan = folder and folder.load_draft(problems)
    if not plan:
        return REFUSED
    check_rules(plan, "structure", problems)
    if not problems and args.hash != plan.structure_hash:
        refuse_hash("structure", problems)
    if problems:
        return REFUSED
    if folder.structure_approval(plan)[0] != "current":
        try:
            save_structure_approval(folder, plan)
        except OSError as error:
            refuse_write(error, problems)
            return REFUSED
    return ["approved: structure", f"structure_sha256: {plan.structure_hash}"], True


def approve_plan(args: argparse.Namespace, problems: Problems) -> Result:
    folder = open_plan_folder(args, problems)
    plan = folder and folder.load_draft(problems)
    if not plan:
        return REFUSED
    check_rules(plan, "final", problems)
    if not problems and args.hash != plan.plan_hash:
        refuse_hash("plan", problems)
    status, approval = folder.structure_approval(plan)
    if status == "missing":
        problems.add(
            "approval",
            f"the structure of {args.plan_id!r} isn't approved. Run approve-structure "
            "first, after the owner approves it.",
        )
    elif status == "outdated" and plan.structure_hash:
        problems.add(
            "approval",
            f"the structure of {args.plan_id!r} changed after it was approved. Show "
            "the owner the new structure and run approve-structure again.",
        )
    try:
        review = read_file(folder.draft / "review.md", folder.root)
    except OSError as error:
        problems.add(
            "approval",
            f"plans/{args.plan_id}/draft/review.md is needed for a version, but "
            f"{reason(error)}.",
        )
    if problems:
        return REFUSED

    number = find_match(plan, folder.load_versions())
    if number is None:
        number = max(folder.version_numbers, default=0) + 1
        files = {"review.md": review, "structure-approval.toml": approval}
        try:
            save_version(folder, plan, number, files)
        except OSError as error:
            refuse_write(error, problems)
            return REFUSED
    return [f"approved: version {number}", f"plan_sha256: {plan.plan_hash}"], True


def refuse_hash(kind: str, problems: Problems) -> None:
    problems.add(
        "approval",
        f"the given hash isn't the {kind} hash of the current draft, so the owner may "
        "have seen something else. Validate the draft, show the owner the result and "
        "ask again.",
    )


def refuse_write(error: OSError, problems: Problems) -> None:
    problems.add(
        "approval",
        f"the approval can't be recorded, so nothing was changed: {reason(error)}.",
    )


def find_match(plan: Plan, versions: list[Version]) -> int | None:
    """Return the highest intact version with the same plan hash."""
    for version in reversed(versions):
        if version.status == "intact" and version.plan.plan_hash == plan.plan_hash:
            return version.number
    return None


def check_plan(args: argparse.Namespace, problems: Problems) -> Result:
    folder = open_plan_folder(args, problems)
    if not folder:
        return REFUSED
    if args.version:
        version = folder.load_version(args.version)
        problems.extend(version.problems)
        lines = [f"version {version.number}: {version.status}"]
        return lines, version.status == "intact"
    if args.structure:
        plan = folder.load_draft(problems)
        if not plan:
            return REFUSED
        status, _ = folder.structure_approval(plan)
        return [f"structure approval: {status}"], status == "current"

    versions = folder.load_versions()
    match = None
    if not folder.has_draft():
        lines = ["draft: missing"]
    else:
        plan = folder.load_draft(problems)
        match = find_match(plan, versions) if plan.plan_hash else None
        if match:
            lines = [f"draft: matches version {match}"]
        else:
            lines = ["draft: not approved"]
            intact = [
                version.plan for version in versions if version.status == "intact"
            ]
            if intact and plan.plan_hash:
                lines += [
                    f"changed document: {document_id}"
                    for document_id in changed_documents(intact[-1], plan)
                ]
    for version in versions:
        lines.append(f"version {version.number}: {version.status}")
        problems.extend(version.problems)
    all_intact = all(version.status == "intact" for version in versions)
    return lines, match is not None and all_intact


def changed_documents(old: Plan, new: Plan) -> list[str]:
    """Name documents whose content differs, including added and removed ones."""

    def contents(plan: Plan) -> dict[str, object]:
        # A repository document's content is fixed by its own fields.
        return {d.id: plan.file_hashes.get(d.id, d.raw) for d in plan.documents}

    before, after = contents(old), contents(new)
    return [key for key in {**after, **before} if before.get(key) != after.get(key)]


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    problems = Problems()
    try:
        lines, answer = args.run(args, problems)
    except OSError as error:
        lines, answer = REFUSED
        problems.add("path", f"the workspace can't be read: {reason(error)}.")
    for line in lines:
        write_line(sys.stdout, line)
    for code, message in problems:
        write_line(sys.stderr, f"error[{code}]: {message}")
    return 0 if answer else 1


if __name__ == "__main__":
    sys.exit(main())
