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
PLAN_ID finds plans/<plan-id>/ inside the workspace. Its last folder names must
match the id written in the plan.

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
  approve-structure  approved: structure
                     structure_sha256: <hash>
  approve-plan       approved: version <N>
                     plan_sha256: <hash>
  check              draft: matches version <N>|not approved|missing
                     changed document: <document-id>  one line for each
                     version <N>: intact|altered|unverifiable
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

A draft that can't be hashed, for example because a document is gone, is "not
approved". Its structure approval, if one was recorded, is "outdated". The
draft's errors are printed too.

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
  - Paths use forward slashes. A folder in a repository has no trailing slash.
  - Groups may not have criteria or a gate at either stage.
  - The structure stage checks the fields and IDs of any criteria and gates
    already present, and nothing else about them.
  - Dependency and cycle rules cover active tasks. A planned task still needs
    valid fields, IDs and references.
  - A rubric reference must be a safe path, but the file need not exist yet.
  - Approving again with nothing changed keeps the first approval.
  - A final approval needs review.md, because a version holds a copy of it.
  - Only an intact version is reused or matched. A new version is numbered one
    above the highest existing version, even if that one is damaged.
  - Changed documents are named by comparing with the highest intact version.
  - A version folder that was deleted leaves a gap in the numbers. check PLAN_ID
    reports only the versions that exist.
  - Edits to a version's review.md aren't detected, because no hash covers it.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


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

    structure = add("approve-structure", "Record the owner's structure approval.")
    structure.add_argument("plan_id", metavar="PLAN_ID")
    structure.add_argument(
        "--hash", required=True, help="structure hash the owner was shown"
    )

    final = add("approve-plan", "Record the owner's final approval.")
    final.add_argument("plan_id", metavar="PLAN_ID")
    final.add_argument("--hash", required=True, help="plan hash the owner was shown")

    check = add("check", "Check a draft or an approved version.")
    check.add_argument("plan_id", metavar="PLAN_ID")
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
    return parser


def positive_integer(text: str) -> int:
    if not (text.isascii() and text.isdigit()) or int(text) < 1:
        raise argparse.ArgumentTypeError("must be a positive whole number")
    return int(text)


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    parser.exit(2, f"{args.command} is not implemented yet.\n")


if __name__ == "__main__":
    sys.exit(main())
