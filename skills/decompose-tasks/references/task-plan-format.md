# Task Engineering · Task plan format

The `decompose-tasks` skill writes `plan.toml`. This document defines format 1, which covers evaluation. Future uses in benchmarking and learning can build on it without requiring training-specific fields today.

A plan declares obligations and input roles. Each run supplies the actual files. The two examples are complete plan definitions, with no approval or execution implied.

**Terms.** *Requirements* are the fixed documents the plan is based on. A *source* is only ever an input that the subject is compared with. A *leaf* is a task with no tasks inside it. A *group* is a task that has some.

## Workspace paths

Keep user work in a caller-selected workspace outside the public distribution. Only the draft plan is needed to start.

| Relative path | When written |
|---|---|
| `plans/<plan-id>/draft/plan.toml` | Both review passes edit one working plan. |
| `plans/<plan-id>/draft/review.md` | Review notes: coverage, exclusions, correspondence with any existing structure, reasons, open questions. Updated in both passes. |
| `plans/<plan-id>/draft/structure-approval.toml` | On explicit approval of the structure. |
| `plans/<plan-id>/v<N>/` | On explicit final approval. Holds `plan.toml`, `review.md`, `structure-approval.toml`, `approval.toml` and `documents/`. Never edited afterwards. |
| `plans/<plan-id>/v<N>/documents/<document-id>/<filename>` | A copy of each `path` document as approved. |

Paths inside a plan are relative to the selected workspace root. Use the example’s own folder as its root. Reject absolute paths, empty segments, traversal or writes outside the chosen root.

`review.md` keeps the reasoning available to a later session or reader. It isn’t part of the approved content, so never put an obligation only there.

## IDs

- Every ID starts with a letter or digit and continues with letters, digits, dots, underscores or hyphens. It doesn’t end with a dot. IDs can become folder names, so also reject Windows device names such as `con` or `nul`.
- Plan IDs may have several such segments separated by slashes. Reserve `draft` and `v<digits>`, which are folder names inside a plan.
- IDs are unique within their own collection: documents, inputs, tasks, and criteria across all tasks. Compare them ignoring case, because some file systems do.
- Keep IDs stable across revisions. No hierarchy is inferred from names.

## TOML fields

Use UTF-8. All IDs, goals and descriptions are nonempty strings. Use arrays of strings for ID lists. Reject unknown keys to catch typos.

| Table | Required | Optional and conditional |
|---|---|---|
| Top level | `format = 1` | Reject any other value, and say which formats are supported. |
| `[plan]` | `id`, `goal` | `label` for humans only. No status or version here. |
| `[[documents]]` | `id` and either `path`, or all of `repo`, `commit` and `paths` | One or more fixed requirements documents. See below. |
| `[[input]]` | `id`, `role`, `description` | Exactly one `subject`, zero or more `source` entries. No candidate paths, commits or results. |
| `[[task]]` | `id`, `goal` | `parent` and `state_from` are single IDs. `depends_on` and `gate` are ID lists. `status` is `active` by default or `planned`. |
| `[[task.criterion]]` | `id`, `description`, `verification` | `requirements` is an array of `document-id:locator` references. `rubric` is a file reference. `pass_mark` is a finite number in [0, 1]. See rules below. |

**Documents in a repository.** `paths` is a nonempty list naming the files or folders that hold requirements, relative to the repository root. Without it, the entry would point at everything, including the implementation. `commit` is a full commit hash, not a branch or tag.

```toml
[[documents]]
id = "api"
repo = "https://example.com/team/service"
commit = "0123456789abcdef0123456789abcdef01234567"
paths = ["docs/requirements.md", "docs/decisions"]
```

**Requirement references.** Split at the first colon. The locator is a stable section name. When a document entry covers several files, include the file, as in `"api:docs/requirements.md#saving"`. Check that the document ID exists and the locator is nonempty. Human review verifies that the cited passage supports the claim.

**Criteria.** Each criterion belongs to the immediately preceding task.

| Verification | Requirements | Rubric | Pass mark |
|---|---|---|---|
| `code` | Required, nonempty | Omit | Omit |
| `judge` | Required with a pass mark, encouraged otherwise | Required reference | Optional, inclusive. Without it the score is advisory. |
| `review` | Required, nonempty | Omit | Omit |

Rubric and check implementations may be written after approval, and approval doesn’t cover their contents. A criterion with a `pass_mark` must therefore say in its own description what the score measures. Otherwise a later rubric edit could change what passing means without anyone approving it.

Plan validation checks references and declared semantics. Run readiness separately checks that every code criterion has a check and that each rubric exists and uses the expected scale. Keep held-out checks and their provenance external.

## State

State is the set of files a task leaves behind when it finishes: the subject’s stored data, plus any values a later task needs, saved as files. A running process or anything held in memory isn’t state.

If a later task needs a particular value, such as an identifier created earlier, the earlier task’s `goal` says that it leaves that value. How the value is stored is decided when checks are written.

A task with `state_from` starts from its own copy of that state. Two tasks that continue from the same task never see each other’s changes. A task without `state_from` starts clean.

## Structural and final validation

Structural validation is used in pass 1. It allows leaves without criteria and skips every rule about criteria and gates (rules 5 to 7). Final validation applies all of them.

1. Determine groups from parent references. All other tasks are leaves. Reject missing parents and hierarchy cycles. Groups may carry prerequisites but never criteria, a gate or `state_from`.
2. A `planned` task is inactive, and so is everything inside it, whatever its own `status`. Still check its fields and IDs. Its criteria are optional. Report planned work separately. At least one leaf must be active.
3. A dependency on a group means all its active leaves. A group’s own prerequisites apply to every active leaf inside it. Expand these references before checking the graph. Reject dependencies on planned targets, groups without active leaves and self-dependencies, including those introduced by expansion.
4. Only a leaf can supply state to another leaf. Add the implied prerequisite even if absent from `depends_on`. Deduplicate equivalent edges. Check for cycles again.
5. Every active leaf must have criteria.
6. A leaf’s default gate contains all its code criteria. An explicit gate selects local code criteria or judges with pass marks. Reject an empty list, review criteria, score-only judges and foreign IDs.
7. Every active prerequisite leaf, including through groups, needs a nonempty gate. A leaf that nothing depends on can have only advisory or manual criteria.

What results mean, for tools that run a plan:

- A gate clears only when every member ran and passed. A failed criterion outside the gate still fails its task.
- A blocked task has no measured result. Pending review remains incomplete. Planned or unobserved work never counts as a pass.

## Approval identity

**Two approvals, two hashes.** Both are SHA-256 hashes, written as lowercase hex, of this canonical JSON object:

```text
{"documents": {<document-id>: <file hash>, ...}, "plan": <the parsed TOML>}
```

| Hash | Covers |
|---|---|
| Structure hash | The object with `criterion` and `gate` removed from every task |
| Plan hash | The whole object |

1. Parse the TOML and validate types. Convert pass marks to finite floats.
2. Add a file hash for each `path` document. If the file is valid UTF-8 with no null bytes, first convert CRLF and lone CR line endings to LF. Otherwise hash the exact bytes. Without this step, a Git checkout on Windows can break an approval when nothing changed. Repository documents have no file hash, because their commit is already in the plan.
3. Serialize as compact UTF-8 JSON with sorted object keys and preserved array order. In Python use `ensure_ascii=False`, `sort_keys=True`, `separators=(",", ":")` and `allow_nan=False`.

TOML comments, separator whitespace and line endings don’t affect the hash, so never put obligations in comments. Every field does, including `label` and an explicit `status = "active"`.

**Test values.** With the files in `examples/` unchanged:

| Example | Structure hash | Plan hash |
|---|---|---|
| `application` | `5ed41dc430bb91c46a802442b9adc5aa11b96d4db9d552b100c3d45eccbea90c` | `6bf06a2150db0a6275a75035510cbcb40e63c4721139bc70d84f03626b0bf532` |
| `document` | `5e39ea3cf851dafa596fc99ac10930229cbd5fee62242fc355b792553048159f` | `6d299c126b1377ee4ff245a1be544282df9bd4a3dba6dc855da2d96ff5a13820` |

**Recording an approval.** Validation prints the current hash, and the review reply shows it to the owner. The approval command takes that hash as an argument and refuses if the plan or a document has changed since. Run it only after the owner explicitly approves.

| File | Fields |
|---|---|
| `structure-approval.toml` | `plan_id`, `approved_at` (UTC timestamp string), `structure_sha256` |
| `approval.toml` | `plan_id`, `version` (positive integer), `approved_at`, `structure_sha256`, `plan_sha256`, and one `[[document_hash]]` with `id` and `sha256` for each `path` document |

- **Final approval requires a structure approval that still matches.** If pass 2 changed the tasks, their relationships or a document, the structure needs approval again.
- **An owner may approve both at once** for a small plan by saying so. Record both.
- **Versions.** Drafting never uses a version number. On final approval, reuse a version with the same plan hash, or create the next positive integer. Never overwrite an earlier version.

**Checking an approval** answers two separate questions:

| Question | How | Results |
|---|---|---|
| Is version N intact? | Recompute its hash from the copies in `v<N>/` | Intact or altered. A missing file means unverifiable, never approved |
| Does the current draft match an approved version? | Compare its plan hash with each version | Matches version N, or draft. Name any document that changed |

Editing a requirements document for the next version therefore turns the current plan into a draft without damaging earlier versions.

A hash detects changes. It doesn’t authenticate the approver.

Actual subjects, comparison sources, verifier and rubric builds, bindings, environments and judge settings belong in the run record. Changing one does not rewrite the plan. Review these differences before attributing a score change to the subject.

## Future export boundary

A plan alone can generate a directory scaffold. Runnable Harbor output needs checks, rubric implementations, optional bindings, an execution environment and run inputs. Keep these outside authoring. A later deterministic exporter may map independent leaves to tasks and compatible state chains to steps, retaining IDs for reporting. Evaluate cross-task gates externally. Recheck cycles after collapsing sequences and reject unsupported mappings. A branch needs explicit snapshot and restore. Sequential execution alone does not provide that isolation. Keep any runner-specific numeric placeholder for a blocked step out of substantive scores.
