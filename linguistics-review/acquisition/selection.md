# Keep a selection record

Use this optional format for resumable work. Read [the action reference](actions.md) when recording decisions. Keep native spreadsheets or review software when they already preserve the same information. A manuscript supplied for revision needs only the evidence for the passages under review.

## Start with the actual sources

Keep a project outside the plugin. Put its dated protocol and amendments, search logs, raw exports and files in that folder or below it. Version names preserve earlier decisions. Use UTF-8. The [selection tool](selection.py) uses Python 3.9 or later with the adjacent [record reader](records.py) and [source helper](sources.py). Use absolute paths to the script and to project files, or run from this directory and replace PROJECT in these commands. No database credentials are required for a local record.

Supply a JSON array with one object per search run. Record `id`, `kind`, `source`, `platform`, `date`, `query`, `fields`, `limits`, `hits`, `coverage` and the export `file` when available. Transcribe the executed query, including fields and filters. Resolve export paths relative to the log. Use `note` for missing information, interruptions and discrepancies. The [public search helper](sources.md) writes a compatible log.

- Use `database`, `register`, `other` or `supplied`. Record citation seeds, sites and hand searches separately. Preserve any extra raw files under `archive` as a list of paths.
- `complete` requires a dated run with imported rows equal to hits, including a genuine zero. For `partial`, describe the cap, interruption or mismatch. For `unavailable`, give the attempted date, a note and null hits. Omit the file. A supplied list with unknown search history can use `unknown` for date and coverage, null hits, its actual file and an explanatory note. Enter “unknown” in other undocumented fields. Never infer missing counts from the rows.
- CSV or TSV headers can include id, title, authors, year, doi, venue, abstract, url, pmcid and citation. Use one record per row. The reader recognizes common alternate headers. For other headers supply a `columns` object mapping field names to the corresponding export headers. RIS input uses TY and ER boundaries. Specify a different `encoding` if needed. Inspect multilingual text after import. Keep an unsupported original under archive and convert a working copy with a documented mapping.
- Each record ID combines the run ID with the one-based row number, separated by a point. Initial report IDs follow import order. To retain established IDs supply an `assign` object mapping one-based row numbers to report IDs after checking the identities. Report IDs must start with R and use uppercase letters, digits, underscores or hyphens. Never renumber a prior run.

## Prepare, apply and return

```text
python selection.py prepare PROJECT/searches.json --protocol PROJECT/protocol.md --label "REVIEW_TITLE" --out PROJECT/imported.json
python selection.py check PROJECT/imported.json --export PROJECT/imported
python selection.py apply PROJECT/imported.json PROJECT/screen.json --out PROJECT/open.json
python selection.py check PROJECT/open.json --export PROJECT/open
python selection.py apply PROJECT/open.json PROJECT/resume.json --out PROJECT/settled.json
python selection.py check PROJECT/settled.json --previous PROJECT/open.json --export PROJECT/settled --settled
```

The agent writes screen.json and resume.json from actual [actions](actions.md). Use as many batches as needed. Pass one or more run logs to prepare. Omit the protocol argument if none exists. For a review of research texts, reviews or corpora use `--unit text`, `--unit review` or `--unit corpus` at creation. The technical field `studies` then holds the declared units. Sample overlap still needs separate appraisal.

New versions live in the same directory. Files in an action are relative to that directory. Keep verified originals in place. A changed input fails its fingerprint check. Restore the archived file, save the replacement separately and verify the new version. When appending another run use `prepare PROJECT/update.json --base PROJECT/settled.json --out PROJECT/updated.json`. Preserve amendments in the dated project record. Reassess affected decisions explicitly.

## Read the outputs

Open **flow.html** in a browser to inspect the [offline selection view](flow_view.py). Choose a status, then search within the reports by ID, citation, source identifier or words from the decision history. Expand a report for its source entries and decisions. The access filter counts reports, while the queue has one row per component. With a previous version, the summary shows the earlier counts beside changed totals. Keep these files private to the project.

- **searches.csv, records.csv, identity-checks.csv** preserve each route, import, tentative identity match and canonical report ID. Review title and identifier matches and look for translated or variant descriptions missed by exact matching. Only an explicit decision merges records.
- **reports.csv, decisions.csv, files.csv, access-queue.csv** show current decisions, the history, verified components and requests grouped by provider. The queue retains database accession numbers even for records without DOIs. Request outstanding items explicitly. Open raw CSV as text, including any formula-like source values.
- **study-links.csv, flow.json, flow.md** connect reports to units. A record sent to retrieval but never attempted is still to request. A report is sought once an attempt or verified receipt exists. A closed failure, an active request, and an eligibility exclusion occupy different categories. A retrieved report awaiting assessment remains visible. Count each report once regardless of the number of files.
- **annotation-input.json** starts the next stage with verified inclusions and unresolved reports. Bring the scope into review.json and add the actual annotations and locators with review-annotate. This file is an input to annotation. Keep the selection ledger alongside it for exclusions and coverage.

Use `check RECORD --review REVIEW` to reconcile included report IDs, bibliographic identities and study links with a prepared review.json. Use the foundation's own validator to check extraction and synthesis. For changes, add `--previous OLD_RECORD --prior-review OLD_REVIEW --export NEW_FOLDER` to locate affected prior findings, claims and sections. A new report can affect existing conclusions even when there is no earlier link. The `access_updates` list also identifies changed attempt histories, even if the decision itself stayed open.

The optional `--settled` check flags open decisions, unresolved duplicate candidates, active requests and partial imports. Inspect the coverage notes independently. An unavailable database, closed retrieval failure or report awaiting classification can remain in a reconciled record. Explain each in the manuscript. No script determines the adequacy of the search, independence of reviewers or strength of evidence.
