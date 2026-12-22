# Build Task Engineering

Create a standalone repository named `task-engineering`. Implement and test its first portable agent skill, `decompose-tasks`. The skill turns a brief, specification or designated requirements files into a reviewable task plan for an application, document, dataset or collection of files. Users can work without Git or an evaluation framework.

## Public positioning

**Repository description**

> Tools and agent skills for decomposing, specifying and validating tasks for AI evaluation, benchmarking and learning.

**Suggested README opening**

> Task Engineering helps people turn high-level objectives into structured, verifiable tasks. Its first skill, `decompose-tasks`, breaks requirements into independently reportable outcomes, identifies prerequisites and defines what counts as success. A reviewer approves the structure and then the criteria. The result is a reusable task plan in `plan.toml`.

Introduce the project as **Task Engineering** and demonstrate task decomposition first. Show how the same approved plan can assess different submissions. Distinguish what the validator can check mechanically from what requires a reviewer’s judgment.

Describe benchmark construction, task variation, curricula and reinforcement learning as possible future applications. An evaluation criterion alone does not establish a useful training reward. Keep training, reward shaping and curriculum generation outside the first release. Do not add placeholder modules or speculative fields for them.

## Working rules

- Work in a new project folder. Use only this handoff, not other repositories on the machine. Preserve unrelated files.
- Commit locally. Do not publish, push, choose a license for the owner, install globally, call paid services or copy private project material into examples. Running the agent you already are, including in a fresh session, isn’t a paid service.
- Keep this file out of the repository.
- **If the documents conflict,** this file decides scope, `task-plan-format.md` decides fields and rules, and `task-decomposition-guidance.md` decides how the skill behaves. For a small conflict, choose the simplest reading and report it.
- **Ask the owner first** before changing the plan format or the approval rules. Both are hard to change once public.

## Read first

- `task-decomposition-guidance.md` describes how to reason about the work and conduct both reviews.
- `task-plan-format.md` defines the interchange format, approval rules, directories and error cases. Use it for field names and types.
- `structure-rubric.toml` and `criteria-rubric.toml` assess the planner’s output in pass 1 and pass 2. They are never rubrics for the subject.
- `examples/` contains synthetic fixtures for testing. Keep them out of the skill’s normal planning context. They illustrate valid decisions, not mandatory task trees.

## Build the decomposition behavior first

Make the first useful result a task breakdown that an owner can challenge. The skill should derive it from the designated requirements even when there is no candidate submission. Separate the fixed brief from the subject and comparison files that will be supplied later.

1. Identify obligations and where each is stated. Propose task boundaries. Split when independent verdicts would change what someone fixes. Keep several actions together if they establish one outcome. Check whether the children could pass while a parent goal still fails. If the author already divided the work, follow the guidance on existing structures and show how the two correspond.
2. Use hierarchy only where useful. Justify prerequisites separately from state transfer. Write a draft `plan.toml` and `review.md`, with a short coverage summary in the reply. Ask the owner to review omissions, dependencies and unresolved assumptions. Record the structure approval when it’s given.
3. Resume the approved structure, including in a new session, and add criteria, evidence expectations, methods and gates to the leaves. Request final approval. Record approval separately as defined in the format reference. Never infer approval from a validation result.
4. Keep the public promise precise. This release decomposes requirements and defines what passing means. The user receives a reusable task plan. The agent building this repository must implement that behavior, rather than merely writing a sample plan or a TOML validator.

## Deliver a small repository

| Location | Responsibility |
|---|---|
| `README.md` | Explain the problem, show a five-minute document walkthrough and a software example. Give actual setup, invocation, resume, validation and approval instructions. State limitations and supported hosts tested. |
| `skills/decompose-tasks/SKILL.md` | Short entry point with name, discovery description, inputs, review stops and relative links to the guidance, format and rubrics. |
| `skills/decompose-tasks/references/` | One authoritative copy of each of the four reference files above. |
| `skills/decompose-tasks/scripts/` | Small deterministic helpers. Prefer Python 3.11+ standard library. A single script is sufficient, with subcommands to validate (structure or final), approve the structure, approve the plan and check an approval. |
| `examples/` and `tests/` | Redistributable synthetic briefs and plans, plus focused offline tests. Keep user workspaces and real inputs out of version control. |

Use the hosting agent for interpretation and drafting. Keep validation deterministic. The skill must remain usable when its directory is copied out of this repository.

## Acceptance

Tests of the helper and tests of the skill are separate. Report them separately.

**The helper**

1. Demonstrate a structure-only draft, an approved structure resumed for criteria, and final approval in an isolated test workspace. Simulate approvals only in tests. Real users approve their own plans.
2. Validate both supplied examples and reproduce their test hashes. Test a single leaf, nested groups, inherited prerequisites, isolated state branches, missing requirements documents, invalid gates, unsafe or reserved IDs and a cycle visible only after group expansion. Show actionable errors with exact IDs.
3. Verify that these leave an approval intact: formatting-only changes, different line endings in the plan or a text document, and switching run inputs. Verify that these make the plan a draft again: changing a criterion, pass mark or fixed document. In every case an earlier version must still check as intact.
4. Verify that final approval is refused when the structure changed after its approval, and that either approval is refused when given an outdated hash. A draft never consumes a version.

**The skill**

5. Run `decompose-tasks` in a fresh agent session on at least two briefs that are not in `examples/`, one for software and one for a document. At least one must already contain both a build order and an acceptance checklist that differ from each other. Take one through both passes, with the second pass in a new session. Keep the briefs, plans and review notes for the owner to read. If the host can’t start a fresh session, say so and leave this item open instead of simulating it.
6. Repeat one of those runs with a single obligation changed, and once more with an unrelated candidate file present. The first should change only the affected part of the plan. The second should change nothing of substance.
7. Demonstrate a structurally valid plan missing an obligation. Have an independent review with `structure-rubric.toml` catch it. No judge service is required.

**The report**

8. Show the exact commands, test results, files changed, decisions made and outstanding release decisions. The owner may run further briefs of their own, so don’t tune the skill to particular wording.

Stop at the approved plan. No check authoring, target rubrics, bindings, Harbor export, scheduling, grading, network integration or general agent framework in this first release. Explain that a later exporter can generate scaffolding from a plan, while runnable tasks also require verifier assets, bindings where needed and environment configuration.

List one open item for the owner in the report: before the format is published, convert one example to Harbor by hand to confirm that the format carries enough information. Don’t do it in this assignment.
