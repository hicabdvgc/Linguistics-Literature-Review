---
name: review-meta-analysis
description: "Conduct or reproduce a meta-analysis of extracted evidence, from effect construction and dependence checks through statistical models, sensitivity analyses, forest plots and a numerical handoff. Use for quantitative synthesis or a pooling decision. Use write-meta-analysis to write from finished results."
---

# Analyze evidence across studies

Start at the first unfinished decision. For an eligibility or feasibility request, decide which comparisons can be estimated and what would make the others answerable. For an analysis, execute the calculations, inspect them and preserve the inputs, code and results. Respect the user's protocol and software.

## Define the quantity before fitting a model

Read the question, eligibility decisions, section briefs, extracted values, appraisal and amendments. For each question specify whose response is being compared, the outcome, comparison, timing, direction, scale, adjustment and unit of inference. Write down the exact quantity the summary would represent. Check a positive and a contrary case against it. The inclusion decision for the review remains separate from eligibility for this estimate.

Use [the comparison guide](references/comparisons.md) to check the source tables, conversions, missing values, dependence and alternatives. Identify reports of one study, reused cohorts, shared controls, repeated conditions and stimulus sets. Resolve the sampling unit before assigning any weight. Preserve a reported zero. Never give an unavailable value a zero or a guessed standard error.

## Run the analysis

- With independent estimates, use a suitable statistical package. The optional [reproducible workflow](../../quantitative/analysis.md) handles correlations, independent and paired mean differences, standardized group differences, ratios and reported estimates.
- With dependent outcomes or moderator questions, read [related effects and explanations](references/dependence.md). Choose a defensible contrast, covariance model or robust analysis. Use the paired-task R script only when its sampling structure fits the evidence.
- For each model record the actual subset, working scale, estimator, uncertainty method and rationale. Evaluate heterogeneity and influential studies. Test consequential assumptions, then assess selective availability of studies and results. Keep planned, sensitivity and exploratory analyses identifiable. Explain any departure from the plan.

When values fail a check, isolate the affected comparison. Recover the exact source or seek the missing input. Continue independent work. If no meaningful pool remains, return the findings, reasons and a question-specific synthesis to review-synthesize or write-systematic-review.

## Verify the handoff

Recalculate representative effects from the source, including a reversal and an atypical result. Check the model independently and reproduce the run in a fresh directory. Reconcile estimates, weights, intervals, plots, excluded observations and study counts. Resolve discrepancies before reporting. Distinguish a second calculation from an independent human review.

Return the analysis requested, with stable model IDs, source locations, input and code versions, tables, figures, diagnostic findings and unresolved questions. For an article, send this record and the selection, appraisal and synthesis materials to write-meta-analysis. Update any earlier claim the calculations change.
