---
name: decompose-tasks
description: Turn a brief, specification or set of requirements files into a reviewable task plan (plan.toml) that defines what an application, document, dataset or collection of files will be evaluated on, with separately reportable tasks, their prerequisites and the criteria for passing. The owner approves the structure first and the criteria second. Use when someone wants to break requirements into verifiable tasks, define what counts as success before work is evaluated or benchmarked, or resume, check, approve or revise a task plan made this way. Not for ordinary to-do lists, project schedules, sprint planning or implementation steps, and not for writing tests or grading a submission.
---

# Decompose tasks

Turn fixed requirements into a task plan that a person, the *owner*, approves twice: first the structure (which tasks, and how they relate), then the criteria (what passing means). Between those points, stop and wait. The work ends at the approved plan.

| Read | When |
|---|---|
| [Decomposition guidance](references/task-decomposition-guidance.md) | Before either pass. How to reason about the work. |
| [Plan format](references/task-plan-format.md) | Before writing `plan.toml`. Fields, folders, rules and approval records. |
| [Structure rubric](references/structure-rubric.toml) | Pass 1 review |
| [Criteria rubric](references/criteria-rubric.toml) | Pass 2 review |

The format mentions example plans in `examples/`. They are test fixtures and not part of this skill. Don't look for them or open them, because their task trees would influence yours.

## Before you start

Take what you can from the request, state your assumptions, and ask only about what would change the plan.

- **Workspace.** The folder that will hold `plans/`, outside this skill's folder. Paths in the plan are relative to it and can't leave it, so choose a folder that contains the requirements files, or ask before copying them in.
- **Fixed requirements.** The exact files or folders that count. If the brief exists only in the conversation, save the owner's words unchanged as a file in the workspace and tell them where it is. If there are no requirements, follow the guidance on [missing requirements](references/task-decomposition-guidance.md#ask-what-is-fixed-and-what-varies) instead of inventing them.
- **Subject and comparison sources.** What will be evaluated, and anything it will be compared with. The plan describes their roles, so you don't need the files, and the subject needn't exist yet.
- **Existing structure.** Milestones, checklists or workflows in the requirements. The guidance explains [how to treat each kind](references/task-decomposition-guidance.md#when-the-work-already-has-a-structure).
- **Prior plan.** Look for a plan folder under `plans/`. If there is one, go to [Find where the work stands](#find-where-the-work-stands).

**Open only the designated requirements and the plan's own files.** Submissions, outputs, tests, scores and results may sit in the same folder. Leave them closed, and don't search the contents of the whole folder, because a plan shaped by one candidate can adopt its mistakes as the standard. If you can't tell whether a file is a requirement, ask.

## Run the helper

`scripts/task_plan.py` validates plans, prints hashes and records approvals. It needs Python 3.11 or later and nothing else.

In the commands below, replace `SKILL_DIR` with the absolute path of the folder containing this `SKILL.md`, and `WORKSPACE` with the absolute path of the workspace. They are usually different places. On Windows, write both with forward slashes and no trailing slash, such as `"C:/work/project"`. Python may be called `python`, `python3` or, on Windows, `py -3`. Check it with `--version`.

```text
python "SKILL_DIR/scripts/task_plan.py" validate "WORKSPACE/plans/PLAN_ID/draft/plan.toml" --stage structure --root "WORKSPACE"
python "SKILL_DIR/scripts/task_plan.py" validate "WORKSPACE/plans/PLAN_ID/draft/plan.toml" --stage final --root "WORKSPACE"
python "SKILL_DIR/scripts/task_plan.py" check PLAN_ID --root "WORKSPACE"
python "SKILL_DIR/scripts/task_plan.py" check PLAN_ID --structure --root "WORKSPACE"
```

The two approve commands are under [Approvals](#approvals).

Read the printed lines as well as the exit code. Exit 1 from `check` can simply mean "not approved yet". Exit 2 means the command itself was wrong. Validation covers form, not whether an obligation is missing or a criterion is sensible.

**Without Python 3.11,** say so and don't install it unasked. You can still draft the plan and notes, arrange a review and discuss them with the owner. You can't validate, produce a hash, check an approval or record one. Leave the plan as an unvalidated draft, and never write approval files or version folders by hand, because nothing would have confirmed what was approved.

## Find where the work stands

Do this whenever a plan may already exist, and at the start of every new session. Rely on the files and not on anyone's memory of what was approved. If you don't have the plan ID, find the folder under `plans/` that contains `draft` or `v1`, `v2` and so on. Its path below `plans/` is the ID.

Run `check PLAN_ID`. If the draft is not approved, also run `check PLAN_ID --structure`.

| Draft | Structure approval | Where you are |
|---|---|---|
| `error[missing]` | | Confirm the workspace and ID. If they are right, start pass 1. |
| `not approved` | `missing` | Pass 1. The structure is being drafted or is waiting for a decision. |
| `not approved` | `outdated` | The structure or a requirements document changed after approval, or a document can't be read. Resolve any errors printed, reread the requirements, update what is affected, and return to the pass 1 stop. |
| `not approved` | `current` | Pass 2. The criteria are being drafted or are waiting for a decision. |
| `matches version N` | | Finished. Change it only if the owner asks for a [revision](#revise-an-approved-plan). |
| `missing`, with versions listed | | Approved earlier, with no working draft. See [revision](#revise-an-approved-plan). |

Tell the owner about any version reported as `altered` or `unverifiable`, and don't repair it. Before continuing a draft, read its `plan.toml` and `review.md`, the requirements and the references for that pass. Pick up at the first step not yet done. If only the owner's decision is outstanding, validate and give the reply for that stop again, because the owner may not have the earlier one.

## Pass 1: structure

1. Follow the guidance's [first review](references/task-decomposition-guidance.md#first-review--what-should-be-evaluated). List the obligations from the requirements before looking at how the author divided the work, and before proposing tasks.
2. Write `plans/PLAN_ID/draft/plan.toml` with goals and relationships but no criteria or gates. Write `review.md` beside it with the notes the guidance asks for.
3. Run `validate` with `--stage structure` and fix every error.
4. [Arrange a review](#independent-review) with the structure rubric.
5. Validate again after the last edit, then [stop for structure approval](#what-to-tell-the-owner-at-each-stop).

The tables go in this order. A key belongs to the last table header above it, so `format` comes first, and a task's `gate` goes above its criteria.

```toml
format = 1

[plan]
id = "plan-id"
goal = "..."

[[documents]]
id = "brief"
path = "requirements/brief.md"

[[input]]
id = "submission"
role = "subject"
description = "..."

[[task]]
id = "task-a"
goal = "..."

# Pass 2 only. Follows the task it belongs to.
[[task.criterion]]
id = "criterion-a"
description = "..."
verification = "code"
requirements = ["brief:Section name"]
```

Use TOML 1.0 syntax, because Python versions before 3.15 reject anything newer.

## Pass 2: criteria

1. Run `check PLAN_ID --structure`. Continue only if it prints `current`, unless the owner asked in advance to [approve both at once](#approvals).
2. Follow the guidance's [second review](references/task-decomposition-guidance.md#second-review--what-counts-as-success). Add criteria and any explicit gates to the active leaves. Consider what each criterion gives when something is missing. If the submission lacks an output that the requirements call for, the criterion fails. The result is inconclusive only when the evaluator lacks the evidence or setup to decide, such as a comparison source that is missing or unreadable. Don't word a criterion so that either case passes by default.
3. Leave everything else in `plan.toml` as it is. The structure approval covers every other field, including the wording of a goal, and the contents of the documents. If the structure turns out to be wrong, explain why, change it and return to the pass 1 stop.
4. Update the coverage in `review.md`. Run `validate` with `--stage final` and fix every error.
5. [Arrange a review](#independent-review) with the criteria rubric.
6. Validate again after the last edit and repeat the check from step 1. Then [stop for final approval](#what-to-tell-the-owner-at-each-stop).

## Independent review

Check your own work against the rubric first, but don't call that an independent review. The guidance explains [who can review](references/task-decomposition-guidance.md#who-reviews).

The review is part of each pass, so arrange it before you stop for approval.

**If the host can start a separate session or agent,** start one without this conversation's history. Don't ask the owner first or offer it as an option. If the host can't, or doesn't allow it, offer the owner two short requests to paste into a new session or give to a colleague.

Always send the two requests separately, and don't mention the draft in the first one. A reviewer who gets every path at once tends to open them all before writing anything, even when told to write first.

1. Give only the paths of the requirements. Ask for a written list of every obligation, with its section, and wait for it.
2. Then give the paths of the draft `plan.toml`, `review.md`, the rubric for this pass and the format reference. Ask for a level for each rubric entry, with evidence and the smallest correction. The notes are for judging the reasons given for exclusions, dependencies and departures.

If you can't send the same reviewer a second request, start another and include the first one's list. In both requests, set the same limit on what to open as in [Before you start](#before-you-start), and ask the reviewer to change no files. Don't say what you expect or which parts worried you.

Fix every level 0 finding and have the affected entries checked again, until none is at level 0. If a fix needs the owner's decision, ask for that decision before asking for approval.

When the plan revises an approved version, compare the draft with that version before you stop. Outside what the changed obligations affect, the only edits allowed are fixes for level 0 findings. Put everything else back as it was approved, and report the finding to the owner instead, even if the better wording is small and obvious.

Record in `review.md` who reviewed, the hash of the draft they reviewed, their findings and what you changed, so that a later session knows. If no independent review took place, continue to the stop and say so there.

## What to tell the owner at each stop

End your turn with this reply, and wait.

- The path of the draft.
- The task hierarchy, with prerequisites and any planned tasks marked.
- A short coverage summary. At the second stop, describe what each task must meet to pass, and any gates.
- Gaps: obligations left out or only partly covered, conflicts, assumptions and open questions.
- Whether an independent review took place and by whom, every level 1 finding, any entry left unresolved, and any correction that wasn't checked again.
- For a revision, what changed since the approved version. Name every task and criterion that was added, removed or reworded, and say why.
- The full hash, copied from the latest validation: `structure_sha256` at the first stop, `plan_sha256` at the second.
- The decision you need: approve the structure so that criteria can be written, or approve the finished plan.

## Approvals

Run an approve command only after the owner has seen the hash and explicitly said yes to it. Use the hash you showed them.

```text
python "SKILL_DIR/scripts/task_plan.py" approve-structure PLAN_ID --hash HASH --root "WORKSPACE"
python "SKILL_DIR/scripts/task_plan.py" approve-plan PLAN_ID --hash HASH --root "WORKSPACE"
```

- A valid plan, a clean review, silence, "looks good so far" or an earlier request to finish the whole job isn't approval. If you aren't sure, ask.
- "Yes, but change this" is a request for a change. Make it, validate, show the new hash and ask again.
- If the command refuses because the hash doesn't match, something changed after the owner looked. Find out what, then show the new hash and ask again. Don't just retry with the new one.
- If the owner says yes in a session where you haven't shown the hash, validate, show it and confirm.
- The owner may approve both at once by saying so. If they ask for that in advance, prepare both passes, make one stop with the contents of both replies and both hashes, and wait for the yes. Then run `approve-structure` followed by `approve-plan`.

After structure approval, go on to pass 2, now or in a later session. After final approval, report the version number and folder, and stop. Writing checks, rubrics for the subject, bindings or exports, and grading a submission, are separate work that this skill doesn't do.

## Revise an approved plan

Version folders are never edited. Work in the draft.

1. Run `check PLAN_ID`. If the draft is missing, copy `plan.toml`, `review.md` and `structure-approval.toml` unchanged from the latest intact version into `draft/`, and run `check PLAN_ID --structure` to see whether that approval still applies. If a draft exists and matches no version, it may hold unfinished work, so ask before replacing it.
2. List each changed obligation. The version's `documents/` folder has the text as approved, to compare with the current files. For repository documents, compare the two commits.
3. Change only the tasks and criteria those obligations affect. Keep an ID while its meaning is the same, so results stay comparable. Give a new meaning a new ID, and don't reuse a retired one.
4. If only criteria or gates changed, the structure approval is still current and you can go straight to pass 2. Any other change, including any edit to a requirements document's text, needs both approvals again.
