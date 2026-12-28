# Trace passages to the evidence

Use this only for a requested source trail or an editorial handoff that needs one. The map supplements citations in the manuscript. It cannot discharge either [first-use obligation](../skills/academic-content/references/attribution.md). The simplest record quotes a distinctive phrase, identifies the source and location and explains the inference. Mark a host detail or a new recommendation in its own terms. When one report informs two passages, give the reason for each use.

## Optional check for a completed review.json

After the language pass, save a JSON list of notes separately. Use a short, unique passage from the final body for each `anchor`. Maintain exact spelling and punctuation, including Markdown. Capture the pivotal comparisons. Use a single entry with several links when a claim depends on several findings.

Each note takes an `anchor`, `kind`, `why` and, where applicable, a `uses` array. Give one stable section/claim/finding path per use, joining the three IDs with slashes. Explain in `why` how the passage follows from those observations or the supplied host design.

Use `source` for an attributed observation, account or proposal, `inference` for reasoning from the evidence, `proposal` for the current writer's proposed decision and `host` for an established detail from the host brief. Source and inference entries require at least one section/claim/finding link from the existing section briefs. Proposals may include links. Host entries identify the supplied basis in `why` and take no literature links.

From the directory containing [the checker](evidence_map.py), use Python 3 with paths to the four project files.

```text
python evidence_map.py review.json article.md notes.json --out passages.md
```

Omit `--out` for a preview. Output goes to a new file in reading order. The checker validates the project through synthesis, checks each exact evidence link and looks for a unique anchor after collapsing whitespace. It stops at a Markdown heading named References, Works Cited, Bibliography, Materials cited or Materials reviewed. For other heading conventions use the manuscript body alone.

## Optional trace of the argument

Where a manuscript's argument needs an audit, first reconstruct it from the body without consulting the outline. Keep the actual inference sentences in the manuscript. For the checked passage notes, use the relevant comparison sentence as an `inference` anchor. Link the findings that jointly warrant it in `uses` and give the analytical reason in `why`.

The optional `--argument argument.json` adds a separate editorial view to the same map. It accepts an object with `thesis` (the exact answer as written in the article) and `claims` (an array of objects). Each claim takes five text fields.

| Field | Content |
| --- | --- |
| `category` | The question or comparison the claim addresses. |
| `claim` | The distinct proposition as it appears in the manuscript. |
| `inference` | The exact anchor of an inference note for this claim. It can be the claim itself if the passage already explains the relation. |
| `basis` | Use `studies` for a cross-study inference, `reports` for a comparison of texts or reports, or `reasoning` for a deduction or interpretation from supplied evidence. |
| `contribution` | Why this claim matters to the next inference or the thesis. |

```text
python evidence_map.py review.json article.md notes.json --argument argument.json --out argument.md
```

Choose a distinct passage for each inference. The trace locates quotations, presents claims in manuscript order and checks the declared comparison against the recorded study or report IDs. Two reports may concern one study, and two studies may share participants. The trace exposes the recorded IDs for inspection. A claim with a single source can supply a premise. This option imposes no quota on citations or studies in the article. A handoff in ordinary prose is sufficient when no structured record is needed.

Read the linked source whenever wording, design, evidence or argument changes. A valid link can still accompany an incorrect interpretation. This tool cannot assess meaning, completeness or citation style.
