# Linguistics Review Workflow

[Introduction and first review](README.md) · [Plan a review](index.html) · [Browse all 18 skills](index.html#skills) · [Download the plugin](linguistics-review.zip)

## Install the plugin

The complete package and the plugin ZIP each contain one local marketplace. Extract either archive into a stable folder, preserving both `.agents` and `linguistics-review`. From the directory containing these folders, use the [Codex CLI](https://learn.chatgpt.com/docs/developer-commands?surface=cli).

```text
codex plugin marketplace add .
codex plugin add linguistics-review@linguistics-review-local
codex plugin list --marketplace linguistics-review-local --json
```

Start a new Codex session and choose a skill. If your project already registers the unified plugin, use that copy. The [plugin](https://developers.openai.com/plugins/build/plugins) includes both academic writing skills.

To install a single skill, extract its named folder from the [catalog](index.html#skills) into the project's [skills directory](https://developers.openai.com/codex/skills/) at `.agents/skills/`. Invoke it by the folder name prefixed with `$`. The standalone coordinator exposes one skill and includes the other instructions as internal resources. Prompts copied from the launcher use the combined plugin's qualified names.

## Choose a starting point

In the [offline launcher](index.html) choose a deliverable and the material you have. Add the topic if useful, then copy the prompt into Codex and supply the relevant files. The launcher prepares instructions and a plan locally. Codex carries out the work.

| Task | Entry point |
| --- | --- |
| Start or resume a review, write a section or complete a manuscript | `$linguistics-review:review-workflow` |
| Organize completed analysis around a claim and its evidence | `$linguistics-review:academic-content` |
| Write or revise connected academic prose | `$linguistics-review:academic-language` |
| Fit or check quantitative models | `$linguistics-review:review-meta-analysis` |
| Check claims, evidence, structure and prose | `$linguistics-review:check-review-content` |
| Check citations, references and presentation | `$linguistics-review:check-review-references` |

For a review, specify the genre, intended readers, length and venue when known. Keep your protocol, search history, retrieved texts, extraction and analysis files together. Record missing reports and resume collection when access becomes available. Each genre uses Academic Content and Academic Language before final assembly. The two checks can also run independently on a draft.

## How the review will read

Defensive writing is forbidden in every paper and every section. The writer states the claim the evidence supports. Any aside about a conclusion the paper never draws fails the content check. This applies to single passages and revisions as well as complete reviews.

Reviews default to APA 7 for manuscript layout, author–date citations and References. Ordinary citations give author and year only. Page numbers remain in the research notes, in required locators for quotations and reproduced examples, and in the publication details of relevant references. Your chosen style or journal requirements take precedence. The guide's style field and the optional CLI argument `--style "MLA 9"` carry the same choice into a project plan.

For a substantive revision, the writer returns to the comparisons and the thesis before drafting. The review links findings within each category, explains the claim they warrant and shows how the claims jointly support one answer. The content check recovers that argument directly from the final manuscript. A language-only edit stays within the supplied analysis.

The writer cites non-obvious premises and borrowed material when each enters the argument. The first narrative citation includes the year immediately after the author name. The writing stays formal throughout. A clear example explains a consequential distinction. An anecdote, reader prompt or decorative sentence has no place in the manuscript. The two drafting passes check how each paragraph advances the argument and whether each sentence contributes evidence or explanation. Reading aloud serves only to find difficult syntax and missing links.

## How to verify a writing run

The launcher prepares a prompt and a plan. Running that prompt in a supported session lets the coordinator assign the genre decision, substantive draft, language revision and separate checks. For a full review the content and language passes use distinct subagents when the host permits them. The coordinator inspects the work at each handoff. The two checks examine the same assembled manuscript. The author can request a separate record of which specialist used each skill, what it received, what it produced and what changed. A session without delegation can apply the same skills in sequence and should identify the work accurately.

## Track a longer project

Save the optional project plan beside your materials and ask the coordinator to maintain it. Steps begin as `planned`. Record the real decisions, paths and status as work proceeds. Keep project data outside the plugin folder.

From the root of an extracted distribution, the following optional commands use Python 3.10 or later. Replace uppercase arguments with your choices and paths. Use fresh output directories.

```text
python linguistics-review/skills/review-workflow/scripts/start.py --list
python linguistics-review/skills/review-workflow/scripts/start.py PRODUCT --from MATERIAL --out PROJECT
python linguistics-review/skills/review-workflow/scripts/status.py PROJECT/project.json --out STATUS_DIR
python linguistics-review/skills/review-workflow/scripts/status.py PROJECT/project.json --previous STATUS_DIR/snapshot.json --out NEW_STATUS_DIR
```

The status report identifies changed inputs and affected steps. Recheck the evidence and interpretation before confirming dependent work. For quantitative analysis, consult `linguistics-review/quantitative/analysis.md` and `linguistics-review/quantitative/requirements.txt` in the extracted plugin.
