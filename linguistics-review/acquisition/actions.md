# Record decisions and new files

Use a JSON object with the date `on` (YYYY-MM-DD), reviewer `by` and an ordered array of `events`. Every event identifies the `report`, operation `op` and substantive reason `why`. The date and reviewer apply to the entire batch unless an event supplies its own.

After a successful retrieval, a new batch can both record verification and apply the eligibility criteria if the relevant material has been read.

## Operation fields

| op | Additional fields and meaning |
|---|---|
| merge | `target` is the active report to keep. Merge the fresh redundant record before screening it. Preserve differences in separate publications. |
| distinct | `target` is the other ID in a potential match. State how the reports differ. |
| screen | `decision` is seek, unclear or exclude. Give a `criterion` for exclusion. Both seek and unclear advance to retrieval. For a supplied full report, explain why it was taken straight to assessment. |
| attempt | `provider`, `route`, `result`, `next`. Record each unsuccessful attempt, including an unavailable fallback. Resuming after closure reopens access. |
| need | `part` is a named attachment, `purpose` is eligibility or extraction, `next` gives the action. An eligibility need reopens the full-text decision. |
| verify | `source`, `version`, `path` of a file already checked by the reviewer. A fingerprint is recorded. A new or replacement file reopens the full-text decision. Confirm the other attachments still match the same version. |
| close | Give the documented stopping decision in `why`. Only an outstanding item with an unsuccessful attempt can be closed. A later verify can restore it. |
| full | `decision` is include, exclude, unclear or awaiting. Record one `criterion`, `locator` and a precise `why`. Include requires a list of qualifying `studies`. Use unclear for an active question. Awaiting records unresolved classification when necessary eligibility material has been closed without retrieval. |
| reopen | `stage` is screen or full. Record the amendment, correction or new information in `why`. For reports already sought, preserve retrieval history and revisit eligibility at full text. |

An attempt, verify or close applies to the main text by default. For a supplement first record need, then use exactly the same `part` name. A file digest already assigned to a different report or component requires investigation. For a compilation keep the original and separate the relevant ranges into identified working copies. Preserve page or entry locators.

For screen and full, use `votes` when actual independent decisions exist. Each entry has `by`, `decision` and `why`. Add `resolution` for disagreement. Use the relevant stage's decision values. Never simulate another reviewer. Previously unrecognized duplicates found after a completed decision should retain their history. Document the stage and rationale, apply the applicable duplicate exclusion there and avoid counting their material again.

For a decision based on several passages, combine their locations in the locator field. Use a common study ID across companion publications and list several IDs for distinct experiments reported together. Track overlap with sample or textual IDs during extraction. A reviewer's judgment that two reports describe the same sample does not turn either publication into a duplicate record.
