# Resume without starting over

For short work, record the requested endpoint, what can be reused, the earliest unresolved decision and which claims it affects. For longer work keep the user's files and identifiers intact. Separate source copies, action history and analysis inputs from supplied and revised manuscripts. A date-stamped folder or versioned record is sufficient.

## What to carry forward

- Record the assignment, paper type, reader, protocol or scope, word budget and requested review stage. Keep the style sheet distinct from the evidential brief.
- Link the original searches, versions, eligibility decisions and access queue to the study and sample IDs. Carry the annotations, claim history, findings and appraisal into each section's comparison. Link each estimate to the actual subset. Include the manuscript, captions, references, supplements and audit results. Point to existing records instead of copying each value.
- At a pause give the next action and why it matters. Continue work on unaffected sections. A missing report can leave coverage open while the available evidence supports a provisional passage. Identify the exact report, not a generic request for more access. Keep authentication and credentials out of these files.
- Trace the smallest affected branch. A new supplement reopens the relevant eligibility decision, uses and figures. A changed interpretation may leave the counts intact. A new journal style ordinarily changes only B. A change in article type may alter the argument and evidence required. Decide this from the assignment.

## Start from the material in hand

For a new project the optional [project starter](../scripts/start.py) prepares an editable plan using Python 3.10+ and the standard library. Run it from its scripts directory or give the full path to the script. Put your work outside the plugin. Use the product and material codes returned by `--list`. A plan printed to the terminal writes no files. The `--out` option requires a fresh directory.

```text
python start.py --list
python start.py PRODUCT --from MATERIAL --project "PROJECT_TITLE" --out PROJECT_DIR
```

Plans for reviews default to APA 7. The optional argument `--style "MLA 9"` records a different instruction in the relevant steps. A change of manuscript style does not reopen literature searches. Missing evidence for a newly exposed premise goes back to the affected claim.

All proposed steps start as `planned`. The planning and status tools do not start subagents. The coordinator actually assigns the [specialist handoffs](routes.md) and inspects the results in a supported session. For a visible run, use each step’s note for the actual worker, applied skill and consequential decision, and its files for the work received or produced. A status report can check file history but cannot prove who performed the work. Adapt the plan to the actual task. Give each step the paths to its real files and update its note and state as work proceeds. When a writing pass has no separate file, keep the decisions together in the genre step or link a saved passage. A project can use the older numbered stages and checks unchanged. Use `content` and `language` for separate writing decisions. Use A and B for checking.

The full review routes from a draft include 07 and 05 before genre design. These steps recover the comparisons and retest the answer from the existing evidence. They do not authorize a fresh search or a new analysis. Where a user asks for a language edit or reference check alone, select that task directly.

For a formal review starting from a supplied collection, establish selection provenance before making a coverage claim. Restore any missing search or screening step that the request actually requires. For a meta-analysis with no defensible pool, retain the comparison and change the affected route to synthesis in prose. For existing models, revisit 12 only where verification calls for new work. Never turn a suggested route into a claim that a procedure occurred.

## Optional file check

If using an anchored Check A audit, list its current `record.json` among that step's files. Keep superseded audits in the history. An unresolved defensive passage in that record blocks Check A even with `--confirm`. Replace the active record with the recheck after repair. For an ordinary prose audit the editor applies the same rule directly.

The [status tool](../scripts/status.py) reads a project plan and compares fingerprints and declared decisions. It uses Python 3.10 or newer with the standard library. It never runs research, alters a manuscript or certifies readiness. A text record is fine without the tool.

Create a UTF-8 JSON object with `project` and `deliverable` as single-line strings and `steps` as an ordered list. Each step takes exactly `id`, `stage`, `after` (prerequisite IDs), `files` (relative paths), `state` and `note`. Use the starter for a new plan.

Give each step a stable ID and its stage from the directory. Put dependencies before dependents. Use separate IDs for two passes through 02, 05 or 07. Name inputs and outputs first used at that step, with local paths relative to the plan. Keep unrelated material on separate branches. State is `planned`, `waiting`, `partial` or `done`. For an unresolved action name the missing item in the note. A completed step must have at least one file. Put changing requirements into real files and attach them to the affected steps. The deliverable label alone cannot specify these dependencies.

Run the script from its installed location, substituting its actual path. Use fresh output directories. Keep snapshots outside the set of tracked files.

```text
python status.py project.json --out first
python status.py project.json --previous first/snapshot.json --out second
python status.py project.json --previous second/snapshot.json --confirm STEP_ID --out third
```

On the first run, `current` records the user's or reviewer's declared baseline. Thereafter compare with the latest snapshot. A changed venue file reopens the style step. A changed model reopens the draft and both checks. Inspect each affected decision and update its files and state before explicitly confirming it. Confirm several IDs in dependency order after reviewing them. Missing material or an unresolved prerequisite precludes confirmation. An unconfirmed change stays open on the next comparison even when the files have stopped changing.

Keep the previous snapshot. A removed step or changed deliverable calls for a scope decision. The tool sees only declared files and dependencies. Use the underlying records for selection checks, passage verification, numerical reproduction and the actual audits.
