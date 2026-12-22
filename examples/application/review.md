# Review notes · catalog/entries

An example of the notes that accompany a plan. They explain the plan and are not part of what is approved.

## Coverage

| Obligation | Covered by | Status |
|---|---|---|
| `spec:start` A fresh catalog opens with zero entries | `start` | Covered |
| `spec:start` The title is visible | `start` | Covered, outside the gate |
| `spec:save` The original value is readable by the returned identifier | `save` | Covered |
| `spec:edit` Editing updates the value and keeps the identifier | `edit` | Covered |
| `spec:delete` Deleting makes the identifier unavailable | `delete` | Covered |
| `spec:archive` Deleted entries are preserved | `archive` | Planned. The brief places it outside the current decision |

## Dependencies

| Task | Waits for | Reason |
|---|---|---|
| `entries` | `start` | Entries can't be tested if the catalog doesn't open. A wrong title doesn't matter, so it isn't in the gate |
| `edit` | `save` | Needs a saved entry and its identifier |
| `delete` | `save` | Needs the original entry, so it starts from its own copy and not after `edit` |

## Open questions

None.
