# Run a supplied-literature project

Use this procedure when the assignment runs from supplied works through synthesis. For a single skill, honor the requested deliverable directly. Existing evidence tables, reports and argument maps can enter at the first unfinished stage. Keep the user's format and bridge their identifiers to the record below only when useful.

## Run the work

1. **01 · Scope.** Establish the contribution, reader, working definitions, genre, criteria, planned comparisons and corpus boundary. Inventory the supplied items, reconcile duplicates and keep any retrieval problems visible. Preserve the user's selection decisions. Where no selection record exists, label the set as supplied and document how the brief applies. Never invent a systematic search or independent decisions.
2. **04 · Annotate.** Use `review-annotate`. Reconcile the inventory with the notes. Keep contextual, unavailable, partially read, duplicate and excluded items identifiable.
3. **05 · Propose.** Use `review-argument`. Save the first thesis or open questions before close reading. Give each claim its own ID, reasons, plausible alternative and test. Include the observations that would weaken the answer.
4. **06 · Read.** Use `review-extract` on the works themselves. Preserve a summary per work, finding records, appraisal and gaps. Return to the argument as evidence arrives. Keep the reading order and coverage explicit across batches.
5. **07 · Compare.** Use `review-synthesize`. Assign findings within sections, explain agreements and disagreements, and identify what each comparison establishes. Return to `review-argument` to update the claims and thesis. Revise any section whose role changes. Preserve the initial version and record why the current one differs.

In the plugin, read the corresponding sibling skill instructions from the installed skills directory as each stage begins. Use only the references needed for the current decision. In a standalone installation with a missing companion, use the stage descriptions above and the user's material. State what remains incomplete if a source or capability is missing.

Keep a supplied writing model separate from the evidence. Its use as a source for a substantive claim requires an independent eligibility decision.

**Return** the requested materials. A full handoff includes reader orientation, scope and constraints, tested answer, ordered claims and section briefs, exact evidence links, uncertainties and outstanding coverage. Keep provenance and working notes out of reader-facing prose. If no eligible findings are available, report the coverage problem and the last defensible stage. Never manufacture a finding to satisfy a file format.

## Persist a project when useful

For a complete file-based run, create one UTF-8 `review.json` in the user's project area. Use the record below, verify it and export the readable documents. The script uses only the Python standard library. For a short chat response, use the same reasoning without a file requirement. If the user has a different data format, retain their originals.

Use the path to `scripts/review.py` in this skill. These commands assume the working directory is the skill directory and `PROJECT` stands for an absolute path outside the plugin. Use the available Python 3 executable.

```text
python scripts/review.py "PROJECT/review.json" --through 04
python scripts/review.py "PROJECT/review.json" --export "PROJECT/results-v1"
python scripts/review.py "PROJECT/review.json" --trace C01
```

A check through 01, 04, 05, 06 or 07 validates the stages completed so far. The default is 07. Export to a new directory. The script leaves existing directories alone. Keep the JSON as the working record. Preserve an earlier version before substantial revisions. Read CSV cells as text to retain punctuation, forms and statistical precision.

## Record fields

IDs start with R, C, F or S followed by one or more uppercase letters, digits, underscores or hyphens. Keep the same ID for the same object across revisions. Use strings except where an array, object or boolean is indicated. Omit optional keys when inapplicable.

### 01 · Scope

Start with an object containing `scope`, the complete brief in Markdown. An optional `models` array holds individual source and use notes as strings.

### 04 · Reports

Add a `reports` array with one object per report. Include the following fields.

- `id`, `citation`, `source` (path, DOI, archive key or other identifier), `access` (full, partial, abstract, missing), and `status` (include, context, pending, exclude, duplicate).
- `note` gives the decision, unresolved issue or next step. Required except for fully available included reports. A duplicate also gives `duplicate_of`, a canonical report ID. Link separate reports of one study in the notes and through shared study IDs.
- `annotation` and `locator` for every full distinct work. A partial or abstract entry can have a clearly marked annotation with a locator. Missing and duplicate copies receive no invented reading.

Only fully available included or contextual works can supply findings. An included report can still be awaiting access. Update access only after checking the actual file. Pending cases and incomplete included or contextual reports appear in the exported coverage notes.

### 05 · Argument

Add `working`, the initial thesis or open comparison plan, and `claims`, an ordered array. Each claim has `id`, `question`, `working` (assertion or open comparison and reasoning), `reports` (array of eligible starting IDs, possibly empty for an open question), and `test` (rival account, evidence needed and implication for the next step).

### 06 · Findings

Add `summary` to each full included or contextual report. Add a `findings` array. Each item has `id`, `report`, `kind`, `locator`, `record` (conditions, comparison and evidence), `author` (source interpretation or an explicit absence), and `appraisal` (reviewer's judgment, grounds and consequence).

- Use `observation`, `argument`, `interpretation`, `example`, `proposal`, `synthesis` or `missing` for kind. For an observation give `study` and `sample` as stable keys, identifying the text or corpus where appropriate. Preserve unknown overlap explicitly. Retain these fields for other kinds when helpful.
- Optional `statistics` is an object of named strings. Use meaningful keys such as "analyzed speakers", "time", "reference condition", "coefficient" and "95% CI". Preserve direction, estimates, uncertainty, missing details and model labels.
- For a full, otherwise eligible report lacking a needed outcome, record what was unavailable and where that was established. Reserve that finding or use it only to delimit a gap. An unread report belongs in the access queue.

### 07 · Sections and revision

Add `sections`, an ordered array. Each item has `id`, `question`, `answer`, `synthesis` (comparison in connected prose), `consequence` (why this matters or enables the next step) and a `uses` array. Each use needs the claim ID in `claim`, finding ID in `finding`, a `role` and the reasoning behind the link in `why`.

Use roles `support`, `qualify`, `challenge`, `explain`, `define`, `illustrate`, `context`, `proposal` or `gap`. A contextual report can supply only context or a definition. Mark a proposal as proposal or context. A missing result can document a gap or context. Record a given claim–finding pair once in each section where it matters. Use `why` to identify the proposition it warrants. Optional inline keys such as [F02] must match local links.

For any unused finding give `reserve` on that finding with its reason. Give each claim a `decision` with the updated assertion and rationale. Where the claim is abandoned, set `retired` to true and remove its active uses. Add the project's `conclusion` and `revision` explaining the tested answer, evidence that changed it and important uncertainty.

## Verify and resume

`--trace` accepts a report, finding, claim or section ID. It follows the recorded uses and displays the locations. The links table also gives the report, locator, study and sample for each use. The summary file groups repeated study and sample identifiers. Reuse a sample key for linked subsets, describe any loss to follow-up and retain the denominator for each occasion.

A clean check establishes structural consistency only. Reopen the cited source and test the inference. Verify that all eligible reports were covered, every claim has support at its stated level, adverse cases remain visible and no duplicated sample is counted twice. Unmatched IDs alone cannot prove that two samples are independent.

If a source changes, trace its old ID before editing, reopen the affected reading, recheck related sections and update dependent claims. Preserve out-of-scope and unresolved items in the register. If the scope changes, reconsider eligibility across the whole set. Store new results in a new version. The exporter produces scope, reports, annotations, argument, summaries, findings, sections, links and a writing handoff. It also exports model notes when provided.
