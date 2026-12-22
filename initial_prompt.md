Read handoff/BUILD_PROMPT.md first, then every other file in handoff/, including the examples.

Build the first release of the Task Engineering repository in a new folder named task-engineering, next to handoff/. This release is one agent skill, `decompose-tasks`, with a small helper for validation and approvals. The skill turns requirements into a task plan that a person can review and approve. Build nothing the handoff lists as out of scope.

Before writing code, reply with a short summary of what you will build, the order you will work in, and any inconsistencies you found in the handoff. Then continue without waiting, unless something needs my decision.

Ask me before you:
- change the plan format or the approval rules
- add a dependency outside the Python standard library
- do anything the handoff doesn't cover that would be hard to undo

For smaller questions, choose the simplest reading and list it in your final report.

Test in two separate parts:
1. The helper, with offline automated tests.
2. The skill itself, in fresh agent sessions, on briefs you write that are not in examples/. A passing validator does not show that the skill decomposes work well. In these test runs you may stand in for the owner, but label every such approval as a test approval. If you can't start a fresh session, tell me and leave that part open.

Commit locally as you go. Do not push, publish, choose a license or call paid services. Do not commit the handoff folder or BUILD_PROMPT.md. The repository should contain only what its users need. Do not look at other repositories on this machine.

Finish with a report covering:
- what you built, and how to install and use it
- the commands you ran and their results, with helper tests and skill tests listed separately
- the plans and review notes from your skill tests, so I can read them
- decisions you made, anything that doesn't work or wasn't tested, and what I need to decide before release
