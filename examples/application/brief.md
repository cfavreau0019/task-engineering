# Catalog requirements

## start
A fresh catalog must open with zero entries. Its title must be visible. An incorrect title does not prevent testing entries.
## save
Saving a new entry returns its identifier. Its original value must be readable by that identifier.
## edit
Editing the saved entry must update its value without changing its identifier.
## delete
Deleting the original saved entry must make that identifier unavailable.
## archive
A future release will preserve an archive of deleted entries. This is outside the current acceptance decision.
