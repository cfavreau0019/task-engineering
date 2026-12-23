# Task Engineering

Task Engineering helps people turn high-level objectives into structured, verifiable tasks. Its first skill, `decompose-tasks`, breaks requirements into independently reportable outcomes, identifies prerequisites and defines what counts as success. A reviewer approves the structure and then the criteria. The result is a reusable task plan in `plan.toml`.

> **Tested only in Claude Code, on one model (claude-opus-5-5).** Other agents and models may behave differently. See [Limitations](#limitations).

## The problem

A brief says what someone wants. It rarely says how to tell whether they got it. Whoever checks the work tends to fill the gaps while looking at a finished submission, so the standard bends towards what was submitted, and the next submission is held to a different one.

A task plan settles this first. It lists what will be judged, what has to work before something else can be judged, and what passing means. You approve it before anyone looks at a submission, and use the same version for every submission after that.

You can plan the evaluation of an application, a document, a dataset or a collection of files. You don't need Git or an evaluation framework.

## Install

You need an agent that can use skills. The helper script needs Python 3.11 or later and no other packages.

In Claude Code, copy the folder `skills/decompose-tasks` into one of these places:

- `.claude/skills/` inside a project, to use it in that project
- `.claude/skills/` in your home folder, to use it everywhere

The folder is complete by itself. You don't need the rest of this repository.

## Use

Put your brief in a folder, open the agent there and ask in your own words:

> brief.md says what our reports have to do. Break it down into a task plan that I can review and approve.

You don't have to name the skill. In Claude Code you can also type `/decompose-tasks`.

| Step | What happens | What you do |
|---|---|---|
| 1. Structure | The skill lists the obligations in the brief and proposes tasks and prerequisites. A separate reviewer checks them | Challenge it, answer the questions, then approve or ask for changes |
| 2. Criteria | It writes what each task must meet to pass. A separate reviewer checks again | Approve or ask for changes |
| 3. Version | Your approval is recorded and version 1 is saved | Use that version for every submission |

**Approving.** Each stop shows a long code, the hash, which identifies exactly what you are approving. Say that you approve it. The skill then records your approval. If anything changes afterwards, the approval no longer applies and the skill asks again.

**Coming back later.** Everything is in files, so you can stop at any point. Open the same folder in a new session and ask to carry on with the plan.

**Changing an approved plan.** Edit the brief or say what should change, and ask for an update. Version 1 stays as it was, and your next approval creates version 2.

Your plan lives beside your brief:

```text
brief.md
plans/my-plan/draft/plan.toml     the working plan
plans/my-plan/draft/review.md     reasons, coverage and open questions
plans/my-plan/v1/                 the approved version, never edited
```

## Five-minute walkthrough: a document

[`examples/document`](examples/document) has a short [brief](examples/document/brief.md) for a report that compares sources, and the finished [plan](examples/document/plan.toml).

| The brief says | The plan has | Decided by |
|---|---|---|
| Each citation must resolve to a supplied source | `references` | A computation |
| Every numerical claim must agree with its cited passage | `accuracy`, with a pass mark of 1.0 | A judge with a rubric |
| Score how clearly the report explains disagreement, but only once the figures are right | `synthesis`, which waits for `accuracy` and has no pass mark, because the score is advisory | A judge with a rubric |
| An editor confirms that each figure has a text explanation | `figures` | A person |

Only `synthesis` waits for something, because the brief says so. A broken citation doesn't stop anyone from checking the figures.

Check the plan from the root of this repository:

```text
python skills/decompose-tasks/scripts/task_plan.py validate examples/document/plan.toml --stage final --root examples/document
```

```text
valid: final
plan: reports/source-comparison
structure_sha256: 5e39ea3cf851dafa596fc99ac10930229cbd5fee62242fc355b792553048159f
plan_sha256: 6d299c126b1377ee4ff245a1be544282df9bd4a3dba6dc855da2d96ff5a13820
```

**One plan, many submissions.** The plan names two roles: the `report` being judged and the `readings` it is compared with. It holds no file names for either. Give it another report with its own readings and the tasks, criteria and hash stay the same, so the results can be compared.

## A software example

[`examples/application`](examples/application) plans the evaluation of a small catalog program. Its [review notes](examples/application/review.md) show the reasons that go with a plan.

```text
start                opens empty; a wrong title is reported but blocks nothing
entries              waits for start
  save               leaves a saved entry for the next two
  changes
    edit             starts from its own copy of what save left
    delete           starts from its own copy of what save left
  archive            planned for a later release, so never counted as passed
```

`edit` and `delete` both need a saved entry, but neither needs the other. If editing is broken, deleting is still tested.

## What is checked, and by whom

| The helper script checks | A reviewer has to judge |
|---|---|
| Required fields, names, references and paths | Whether an obligation is missing |
| That prerequisites exist and don't form a loop | Whether a prerequisite is justified |
| That gates only use results that can settle them | Whether a gate holds up too much |
| Whether an approval still matches the plan and documents | Whether a criterion would catch a real failure |

"Valid" means well formed. It doesn't mean that the plan is good.

The skill runs these commands for you. To run them yourself, start in the folder that contains `plans/`:

```text
python PATH/TO/decompose-tasks/scripts/task_plan.py --help
python PATH/TO/decompose-tasks/scripts/task_plan.py validate plans/my-plan/draft/plan.toml --stage structure --root .
python PATH/TO/decompose-tasks/scripts/task_plan.py approve-structure my-plan --hash HASH --root .
python PATH/TO/decompose-tasks/scripts/task_plan.py approve-plan my-plan --hash HASH --root .
python PATH/TO/decompose-tasks/scripts/task_plan.py check my-plan --root .
```

The [plan format](skills/decompose-tasks/references/task-plan-format.md) defines every field and rule. The [guidance](skills/decompose-tasks/references/task-decomposition-guidance.md) explains the reasoning behind a good plan.

## Limitations

- **Tested in Claude Code only, on claude-opus-5-5.** The skill is plain text and one Python script, so other hosts may work, but none has been tried.
- **Plans vary between runs.** Two runs on the same brief found the same obligations but split the tasks differently, and differed in what had to pass before a person was asked to confirm. Read the prerequisites before you approve.
- **A plan can settle an open question without saying so.** In trials, some goals quietly decided something the brief left open. Look for this before you approve.
- **Some criteria pass when there is nothing to check.** A rule such as "no caption is too long" holds if there are no captions. Make sure another criterion fails when a required output is missing.
- **Revisions need checking too.** Early trials changed more than was asked. The skill now limits this and names each change, but compare the new draft with the approved version yourself.
- **The independent review helps but misses things.** Two reviewers of the same draft didn't always find the same problems. If the agent can't start a separate reviewer, it gives you requests to pass on to someone else.
- **Approval is a record, not a signature.** The files show what was approved and when, but not by whom.
- **The helper doesn't warn about newer TOML syntax.** Python 3.15 accepts some that older versions reject. The skill avoids it, but take care if you edit a plan by hand.

## What it doesn't do

The work stops at the approved plan. Writing the checks and judge rubrics, running them and grading a submission are separate. A later exporter could turn a plan into scaffolding for an evaluation framework, but runnable tasks would still need checks, rubrics and an environment.

Benchmark construction, task variation, curricula and reinforcement learning are possible future uses, and none is part of this release. A criterion for evaluation isn't automatically a useful training reward.

## Tests

```text
python -m unittest discover -s tests
```

These test the helper script. They need no network and no packages.
