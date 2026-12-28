# Linguistics-Literature-Review
A pipeline for writing LR in linguistics.

**Codex plugin · Version 1.4.0 · 18 skills**

[Installation](#installation) · [Your first review](#your-first-review) · [Choosing a review type](#choosing-a-review-type) · [Working on one task](#working-on-one-task) · [Resuming a project](#resuming-a-project)

Linguistics Review helps researchers turn a question about language into a literature review. The coordinator can start with a topic, a collection of papers, completed analyses or a draft. You can also use an individual skill to revise a passage or check a manuscript.

## Purpose

The plugin helps you build an argument from comparisons across studies. For example, most speakers in a classroom might switch languages at least once even if very few utterances contain a switch. A review of how common code-switching is must therefore distinguish studies that count speakers from those that count utterances. The workflow groups findings by the question they answer, compares the evidence within each group and explains how the results fit together.

## Installation

**From this repository.** Choose **Code → Download ZIP** on GitHub and extract the archive, or clone the repository. Open the folder containing `.agents/` and `linguistics-review/`. The complete package is already unpacked here. Continue with step 2 below.

[Plugin ZIP](linguistics-review.zip) · [Workflow guide](Guide.md) · [Standalone skills](standalone/) · [Plugin README](linguistics-review/README.md) · [MIT license](LICENSE)

You need the [Codex CLI](https://learn.chatgpt.com/docs/codex/cli) with support for [local plugin marketplaces](https://learn.chatgpt.com/docs/developer-commands?surface=cli). If the plugin is already enabled, you can go straight to [your first review](#your-first-review).

1. Extract **one** archive to a folder you can keep. `linguistics-review-1.4.0-complete.zip` includes the plugin, offline launcher, guide and individual skill ZIPs. The smaller `linguistics-review.zip` installs the same 18 skills.
2. Open a terminal in the extracted folder that contains **both** `.agents/` and `linguistics-review/`. The first folder may be hidden. Run these commands there.

   ```sh
   codex plugin marketplace add .
   codex plugin add linguistics-review@linguistics-review-local
   codex plugin list --marketplace linguistics-review-local --json
   ```

3. In the `installed` list, look for `linguistics-review`, version `1.4.0`, with `enabled` set to `true`. Open a new Codex session in the folder where you keep your research.

If Codex cannot find the marketplace, check that `.agents/plugins/marketplace.json` and `linguistics-review/.codex-plugin/plugin.json` both exist in the extracted folder. If the shell cannot find `codex`, follow the CLI setup link above and reopen the terminal.

## Your first review

Place the papers in a `sources/` folder inside your research project. In **Codex chat**, adapt this request to your topic, audience and word limit.

> Use `$linguistics-review:review-workflow` to write a 1,500-word narrative review of code-switching in bilingual classrooms for readers outside sociolinguistics. Draw on the papers in `sources/`. How does the choice of measurement affect estimates of how common code-switching is? Use specialist subagents where available. Return the manuscript and a separate record of the evidence and checks.

**Starting with a topic?** Replace the instruction about `sources/` with a request to define the scope, search for studies and apply explicit selection criteria. A paper awaiting library access stays on the retrieval list. Codex can ask you to sign in directly or supply a copy.

**Using the offline launcher?** In the complete package, open `index.html`, choose **Requested work** and **Material in hand**, then select **Copy prompt**. Paste the prompt into Codex with your files. The launcher prepares instructions locally. Codex performs the review.

## Choosing a review type

| Requested work | What the review should accomplish |
| --- | --- |
| Literature section of an empirical paper | Establish why the host study asks its question and how the design addresses it. |
| Narrative review | Develop an interpretation by comparing findings within each part of the argument. |
| Opinion article | Defend a position, address its strongest rival and explain what should change. |
| Systematic review without pooling | Document selection and appraisal, then synthesize eligible evidence by question. |
| Meta-analysis article | Interpret checked estimates, uncertainty and robustness alongside findings outside the pooled analysis. |

For a full review, the coordinator groups findings by question and tests the thesis against each comparison. **Academic Content** develops the argument. **Academic Language** revises that draft for precision and continuity. Two checks examine the same manuscript. The first covers evidence, argument and prose. The second covers citations, references and presentation.

Reviews default to **APA 7** unless you specify another style or venue. Ordinary citations give author and year. Quotations and reproduced examples retain required locators. The prose stays formal, defines essential terms and cites borrowed material and non-obvious premises at first use. **Defensive writing blocks acceptance.** The content check rejects qualifications that anticipate objections to claims the paper never makes.

## Working on one task

These requests go directly to a specialist in Codex. A check alone leaves your draft unchanged.

| Goal | Request to paste into Codex |
| --- | --- |
| Define a scope | Use `$linguistics-review:review-scope` to turn my topic into a review question and eligibility criteria. Stop before searching. |
| Organize completed analysis | Use `$linguistics-review:academic-content` to turn my findings into a section outline with the evidence and reasoning for each claim. |
| Revise a passage | Use `$linguistics-review:academic-language` to connect these paragraphs while preserving my argument, terminology and citations. |
| Check a claim | Use `$linguistics-review:check-review-content` to check whether the cited studies support the conclusion in my discussion. |
| Check references | Use `$linguistics-review:check-review-references` to reconcile citations and references against the attached journal instructions. |
| Check a quantitative analysis | Use `$linguistics-review:review-meta-analysis` to check the effect sizes and treatment of dependent observations in my analysis. |

To install **one standalone skill**, extract its ZIP from the complete package’s `standalone/` folder into [`.agents/skills/`](https://learn.chatgpt.com/docs/build-skills) in your project. Keep the skill folder intact. For example, if you see `.agents/skills/academic-language/SKILL.md`, invoke `$academic-language`. The longer names above refer to the combined plugin.

## Resuming a project

Keep your research files outside the plugin folder. In the launcher, **Save project plan** creates `project.json`. All steps begin as planned. Ask the coordinator to update the plan as work proceeds. To resume, provide the plan, relevant files and a short account of what has changed.

> Use `$linguistics-review:review-workflow` to resume from `project.json`. Two previously unavailable reports are now in `sources/`. Check their eligibility and update the comparisons, manuscript and checks affected by those decisions.

The complete package’s `Guide.md` covers the optional project tools, which use Python 3.10 or later. For quantitative modeling, the plugin’s `quantitative/analysis.md` explains the analysis procedure and `quantitative/requirements.txt` lists its Python dependencies.
