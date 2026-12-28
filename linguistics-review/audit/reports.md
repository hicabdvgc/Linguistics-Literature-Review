# Report an audit and check a revision

For a quick check give the answer directly. A consequential defect deserves a precise location, a reason grounded in this text, a consequence and a usable repair. A missing source is an open question unless a contradiction is already demonstrable. Lead with changes that affect the answer or the ability to verify it. Group repeated instances and list affected locations. Avoid padding the report to reach a quota.

## What the user receives

**A check.** State the unit, version, governing assignment or rule, sources and limits. Give prioritized findings with locations and statuses. A proposed repair can be a local phrase, what to move and why, or which record to recover. Leave the original intact. When nothing material emerges, say so within the checked scope.

**A requested edit.** Preserve the original and work on a separate copy by default. Correct the earliest demonstrated error and revisit its consequences. Recheck the changed passage in context and the affected tables, captions, notes, summary and references. Check that no new issue arose. Return the clean deliverable in the requested form, with unresolved questions kept apart. An audit trail belongs in separate files when needed.

**A recheck.** Test the correction against the original reason for the finding. Record a positive observation in the new copy. Removing the quoted words alone does not settle the issue. Keep unresolved facts open. A changed figure can require both audits. Distinguish independent checks of two kinds from independent human review.

## Optional anchored record

Defensive writing is forbidden. In an anchored content audit, use an ID such as `DEF-1` for each confirmed instance and mark it `open`. Quote the distinctive author-written clause or sentence to delete. Do not use this ID for a legitimate negative finding, accurate scope, a quotation under study or uncertainty that changes the inference. Explain which unrelated objection the text answers and how to restore the argument. A simple prose audit needs no IDs.

The tool records these findings in `blocking`. A recheck requires an anchor in the repaired passage and a verification of its meaning. It also rejects closure if the same flagged wording still appears in the submitted copy, ignoring case and whitespace. Use the complete distinctive wording, including context when needed to distinguish quoted material. Read the whole revised manuscript for paraphrases and other defenses. Identification and semantic judgment belong to the editor.

For a persistent project use the [report tool](report.py) with its [location reader](locations.py). Both use the Python 3.10+ standard library. Supply Markdown, UTF-8 text or DOCX in a stable order. For a different format inspect the original and use visible page or section locations in a direct report. No conversion is required.

Write a JSON object in `notes.json` with `check` set to `content` or `format`, a defined `scope`, `basis`, `limits` and `summary`, plus the lists `items` and `resolved`. Each item takes a stable `id` beginning with a capital letter, its location `at`, the precise `quote`, `status` (`open` or `query`), `issue`, `consequence`, `evidence` and `repair`. Use an empty list where no items apply.

Give the edition, house instructions and checked files in the basis. Set `status` to `query` for a specific unresolved question. Anchor a missing item to text that exposes its absence. Use a unique excerpt in the named block. The reader normalizes whitespace only. For plain text `D1:L1` is file 1, line 1. In Word `D1:P3` is a paragraph, `D1:T1.R2.C1.P1` a table paragraph and `D1:F2.P1` a footnote. Inspect the source separately for visual or embedded material.

Run these commands from a working folder with the script path adjusted to the installed file. Use new output directories.

```text
python report.py notes.json draft.md --out first
python report.py recheck.json revised.md --previous first/record.json --out second
```

For a recheck, update the scope and basis in `recheck.json`. Keep open items in `items`. Each resolved item requires its previous `id`, the new `at` and `quote` and a `verification` that explains how the repair answers the initial problem.

The tool checks locations and carries forward open IDs, requiring an explicit decision on each. It cannot decide whether a judgment or repair is right. Retain the separate prior record and new copy. Store the outputs privately because they contain excerpts and filenames.
