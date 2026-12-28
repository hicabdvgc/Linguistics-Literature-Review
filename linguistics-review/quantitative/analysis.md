# Run a quantitative synthesis

Use the user's software when appropriate. These optional tools fit a defined set of inverse-variance models. The decision to combine findings remains a scholarly one.

## Run and reproduce

Keep the analytical project outside the skill. Retain the original material. Work in UTF-8, with a fresh destination for each fit. Commands assume this directory as the working directory. Replace PROJECT with the project directory and use the Python interpreter from an isolated environment. Install the [numerical dependencies](requirements.txt) there if needed. A practical combination is Python 3.12, NumPy 2.2.6, SciPy 1.15.3, pandas 2.2.3 and statsmodels 0.14.5. The plan check needs only Python 3.9 or later.

```text
python -m pip install -r requirements.txt
python meta.py plan PROJECT/plan.json
python meta.py run PROJECT/plan.json --out PROJECT/run-01
python meta.py check PROJECT/plan.json --results PROJECT/run-01
```

[meta.py](meta.py) reads the plan and raw observations. The plan check verifies structure and eligibility links. A run computes effects and checks the model. The check command verifies file fingerprints and reruns the numerical work. For portability retain the plan, source files, software versions and this folder with the analysis. Reproduce in a new directory before reporting.

For an independent calculation with R, metafor and jsonlite use the [R check](independent.R). It recalculates effects from the saved raw fields, fits the models with metafor and checks study omissions. It shares the field assignments and directions, so inspect them against the original reports separately.

```text
Rscript --vanilla independent.R PROJECT/run-01
```

## Specify the evidence

[The plan reader](design.py) accepts a JSON object with `version` equal to 1, a `title`, a list of `comparisons` and one source of observations.

- Use `"review": "review.json"` for a completed review project. Each comparison must identify a `section` and `claim`. The reader checks that the findings belong to this pairing, come from fully available included reports and are accounted for in this comparison. Run the selection check against the same review when available. List any remaining source documents, protocol, selection records or extraction tables under optional `files` to track their versions. Use project-relative paths under the plan directory.
- For other projects, supply `observations` in the plan. Give each a finding `id`, `report`, `locator`, `study`, `sample` and `statistics` object. A citation and note are optional. For a known gap give the report and locator, set `kind` to `missing` and document it under `outside`. Preserve native records separately.

For each comparison supply `id`, `question`, `target`, `metric`, `unit`, `positive`, `independence` and the `effects` and `models` arrays. Each effect records its `id`, `finding`, `method`, `sign` and `why`. Document the origin and scope of each standard error. Each model records its `id`, `role`, `method`, `interval` and `why`.

## Set up each comparison

Use stable IDs beginning with X for comparisons, F for findings, E for candidate effects and M for models. Follow the prefix with uppercase letters, digits, underscores or hyphens. An effect may enter several models. A finding can inform more than one comparison. Give each candidate in a new comparison a distinct E ID.

- State the question, target, metric, display unit, positive direction **on the analysis scale** and basis for independence. A candidate must retain its source finding. Explain the coding in `why`. `sign` is 1 or −1. An optional positive `factor` converts units for raw differences and generic additive estimates. Variance receives the squared multiplier. Add a short `label` such as an author and year for manuscript figures. Otherwise the study name is used.
- Use `fields` to map canonical keys to the exact source keys. Unmapped keys use their own name. Preserve reported strings in the source. Use exact numeric values, not thresholded probabilities, approximate ranges or confidence limits in place of SEs. Record any prior derivation separately.
- Maintain the same sample ID across related reports. If cohorts overlap only in part or share controls, add the same label to the `shared` list of every related effect. The independent model rejects a repeated sample or shared group. Multiple independent samples from a single study require a model's `disjoint` object keyed by study ID with the evidence for separation. The omission diagnostic removes the whole study.
- Record findings outside every model for this comparison under `outside`, a map from finding IDs to reasons. If none can be pooled, add a `no_pool` explanation and leave effects and models empty. A comparison with a single eligible result still needs a substantive account of it.
- Every model starts with all candidate effects for this comparison. `omit` maps E IDs to reasons for omissions from this model alone. A model has a unique ID, a `role` of primary, sensitivity or exploratory, its method and interval, and an explanation in `why`. A sensitivity model names its primary model in `parent`. A different target belongs in a different comparison. Name at most one primary model for a given target.
- For an explicitly assumed pairing correlation use `paired_assumed` with an `assume_r` object mapping effect IDs to model-specific correlations. The assumption must belong to an included row. Explain its basis and vary it. The original data remain unchanged.

## Construct effects

The [calculation module](pool.py) uses the following keys. Mean differences always start as A minus B. For an independent two-arm comparison, “group fields” means `mean_a, sd_a, n_a, mean_b, sd_b, n_b`.

| Method | Metric | Required inputs and calculation |
|---|---|---|
| pearson | r | `r, n` for an unadjusted Pearson coefficient with −1 < r < 1 and n > 3. Use atanh(r) and variance 1/(n−3). |
| independent | md | Group fields. Use SD(A)²/n(A) + SD(B)²/n(B) for the variance. |
| hedges | g | Group fields. Use the pooled within-group SD and the [statsmodels adjustment](https://www.statsmodels.org/stable/generated/statsmodels.stats.meta_analysis.effectsize_smd.html). With total N, multiply d by 1 − 3/(4N−9). Use 1/n(A) + 1/n(B) + g²/[2(N−3.94)] for the variance. |
| paired | md | `n, mean_a, mean_b, sd_diff`. Use the number of complete pairs and SD(A−B)²/n. |
| paired_r, paired_assumed | md | `n, mean_a, mean_b, sd_a, sd_b` and either a measured `r` or the stated assumption. Use [SD(A)² + SD(B)² − 2r SD(A) SD(B)]/n. |
| odds, risk | log_or, log_rr respectively | `events_a, n_a, events_b, n_b`. Independent arms and binary participant outcomes with all four cells positive. Fit log odds or log risk ratios. Check the adequacy of large-sample approximations. Use an appropriate alternative for sparse counts. |
| reported, reported_var | any compatible metric | `estimate` with `se` or `variance`, already on the working scale. For r this means Fisher z, for ratios the natural logarithm. Use generic for a common additive coefficient with its own unit. Confirm that adjustment and sampling variance match the target. An optional analyzed count `n` is retained for reporting. Weights use the supplied precision. |

For the ratio formulas, working-scale conversions and their assumptions see the [effect size reference](https://wviechtb.github.io/metafor/reference/escalc.html). Do not combine adjusted and unadjusted quantities just because both can be represented as an estimate and SE.

## Fit and inspect

Use `common` with `z` for a common-effect inverse-variance estimate with normal limits. For a random-effects mean choose `pm` and either `modified_hk` or `z` with justification. These are supported designs. Use a different documented analysis for other estimators, asymmetric uncertainty or complex dependence.

- The workflow checks [statsmodels](https://www.statsmodels.org/stable/generated/statsmodels.stats.meta_analysis.combine_effects.html) against the Paule–Mandel estimating equation. If Q at zero is at most k − 1 the estimate of τ² is zero. Otherwise it solves the weighted residual equation Q(τ²) = k − 1 independently by bracketing. The solver column indicates when the iterative answer required correction. Inspect these cases.
- Random-effects weights equal 1/(v + τ²). With modified Knapp–Hartung, multiply the conventional mean variance by the larger of one and the weighted residual sum of squares divided by k − 1, and use t limits with k − 1 degrees of freedom. See [Röver, Knapp and Friede](https://doi.org/10.1186/s12874-015-0091-1). Sparse sets can yield very wide intervals. Study-specific intervals use the normal approximation.
- The reported Q uses common-effect weights. I² is 100 times max(0, 1 − (k−1)/Q), set to zero for Q = 0. Other software may use a different definition. A `prediction` explanation requests an approximate 95% prediction interval under random effects with at least three independent estimates. The center is the working mean, with half-width t(.975, k−1) × √(τ² + SE²). The lower bound on k is a computational guard only. Apply [substantive guidance on prediction](https://www.cochrane.org/authors/handbooks-and-manuals/handbook/current/chapter-10) before using the result.
- The tool transforms Fisher z and log ratios back for display. Estimates and limits are shown on that reporting scale. Sampling variance, model SE, μ and τ² remain on the working scale. Changes in units affect variances quadratically.

Start with **index.html** and **handoff.md**. Inspect the model-specific SVG plots, estimates, effects, exclusions and influence CSVs. The [view](forest.py) works offline. Keep the [result record](ledger.py), manifest and source versions together. Import CSV text fields as text. Document diagnostics, interpretation and any other checks separately. The tool cannot judge comparability or verify a transcription against a paper.
