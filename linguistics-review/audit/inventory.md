# Optional local citation inventory

Use this to locate material and test a mapping. A brief manuscript or an unsupported format can be checked directly. The [inventory tool](inventory.py) and [location reader](locations.py) use the Python 3.10+ standard library. They read local files and never fetch or rewrite anything. Store extracts privately. A spreadsheet can reinterpret a citation, date or formula-like text. Treat the original as authoritative.

## Locate the material

Give paths to the actual script and files. Use a new directory for each run.

```text
python inventory.py article.docx supplement.md --style apa --out first
python inventory.py article.docx supplement.md --style apa --catalog works.json --links links.json --out checked
```

Read `inventory.md`, then inspect the original files. `locations.csv` gives working addresses. `inventory.json` includes the full blocks, identifiers, direct links, matches and file fingerprints. The first input is D1 and the next D2. Retain file order. The codes are physical locations, so re-anchor after changes.

- **Markdown and UTF-8 text.** L counts original lines including blank lines. A long line can contain several sentences. Fenced blocks are omitted. Check code, examples, images and wrapped references in the source.
- **DOCX.** P counts paragraphs within the indicated part. T, R and C identify a table, row and cell. F and E give note IDs. Check running material, field contents, comments, revisions, hidden text, alternative representations and objects manually. Inspect actual pages to judge the layout.
- **Other formats.** Read the PDF, TeX source, bibliography or rendered pages with the appropriate tools. A text export is a finding aid. Record its connection to the final page or source version.

APA is the default. The options `--style mla` and `--style other` turn off APA-specific checks. For a conventional author–year draft the inventory adds tentative matches for dates in parentheses and one-block entries under a recognizable list heading. It can expose an ambiguous short form. Names, particles, abbreviations, suffixes, nested citations, multiple dates, non-English headings, split records, specialized lists and exceptions need editorial review. For MLA and other conventions use `--style mla` or the default with explicit links. Never infer absence or style compliance from a scan.

## Check pages in running citations

The APA inventory lists possible pages or ranges after a citation year under `citation_pages`. Check the original sentence. Ordinary paraphrases use author and year alone by default. Preserve a locator that identifies a quotation, a reproduced example or another required pinpoint. Page numbers in the reference list and evidence notes serve different purposes. The inventory neither rewrites the manuscript nor treats an optional APA locator as a style error. Other style modes omit this check.

## Examine placement before counting

In APA mode the first-use section highlights some named teams followed by a reporting verb without an immediate date. It also asks about a possible opening statement before the first dated attribution. A premise needs its support there even if the next sentence names the authors. It also compares manually linked uses to blocks with author–date candidates. A mapped premise with no local candidate deserves a look even when its reference entry is present. A paragraph can contain a citation to the wrong source or one that begins too late. A wrapped line, repeated reference or quoted form can raise a question that is easy to resolve in context.

These prompts are deliberately limited. They do not recognize every name, decide what readers know, read a source or judge whether a claim follows. The editor still reads the introduction, transitions and discussion for premises with no marker, and checks every borrowed item from first use.

## Compare identifiers

A local catalog can be a CSL-JSON array restricted to entries with a unique string `id`, `title` and `DOI`. Keep the full library unchanged. Use independently verified metadata.

The check compares normalized titles and DOI candidates within recognizable reference blocks. It also flags repeated identifiers and differences between displayed identifiers and direct link destinations. A punctuation difference, a short title inside a longer one or a different version can produce a misleading match. Verify the complete record, author order and actual destination. DOI punctuation may be part of the identifier. Do not edit on the strength of a stripped string.

## Confirm the two directions

Create a JSON object with separate `entries` and `uses` arrays. After an independent reading, connect every required entry to its uses, including uses in captions, tables, notes and glosses.

Each row needs `at`, a unique `quote` in the block and **one** disposition.

- `key` connects a use and entry. Use a stable identifier for that work and version. Record every distinct use, including in a caption or table. Split grouped uses. Add context to distinguish repeated wording. A bibliography containing the work twice under one key is flagged.
- `exception` explains why a listed item or a use legitimately stands alone. Check the governing rule before taking this option.
- `need` records an unresolved identity or missing credit. Anchor an uncredited table to a distinctive part of the row and name the evidence needed. Do not invent a citation.

Entries with no linked use and uses with no unique entry require investigation within the declared scope. Inspect unmapped material, including candidate dates on a line with some other recorded use. Only the submitted links enter the two-way accounting. Empty inventories cannot clear a paper. For separate reference lists use distinct keys or run the inventories separately. Keep the final findings and proposed corrections in the editorial report.
