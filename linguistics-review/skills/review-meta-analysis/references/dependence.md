# Related effects and explanations

## Identify the relation

Draw one row per result. Give the report, study, cohort, eligible participants, stimuli, conditions, time, outcome and adjustment set. Mark shared controls, repeated tasks, overlapping subsamples, corpus reuse and any common stimulus bank that matters to the target. Reconcile links using recruitment periods, sites, sample descriptions and companion publications. Distinct study codes cannot establish independence.

- **Different questions.** The same speakers can inform the vocabulary and latency analyses. Keep the repeated sample key. Any comparison of those pooled results must address their overlap.
- **One question, several outcomes.** Follow a prespecified hierarchy if one outcome best represents the target. For a meaningful weighted composite with fixed weights summing to one, the estimate is the weighted sum and the variance is w′Vw using the sampling covariance matrix V. List the components, scale and weights. Averaging standard errors loses the covariance.
- **One comparison of two related estimates.** For estimates A and B, the variance of B − A is vA + vB − 2 cov(A,B). The covariance is between the two effect estimates. The correlation of two raw task scores need not identify it. A sampling correlation must be converted to a covariance using the two sampling standard errors.
- **Dependence is part of the question.** If several outcomes must be retained jointly, use an appropriate multivariate, multilevel or cluster-robust method. Represent dependence due to observation reuse separately from variation in underlying effects. Validate the ordering, symmetry, diagonal, units and definiteness of V. Check cluster definitions, leverage, effective degrees of freedom, convergence, boundary solutions and sensitivity to covariance assumptions. A random study intercept alone cannot generally account for correlated sampling errors.

If overlap cannot be resolved, retain the uncertainty. Choose an identifiable subset, run justified scenarios, or preserve the comparison in prose. Keep any changes in contributing cohorts explicit.

## Analyze paired task estimates

The [paired-task script](../../../quantitative/paired-tasks.R) fits both tasks together. Run it in an R environment with metafor and clubSandwich. From this reference directory, choose a new output folder outside the skill.

```text
Rscript --vanilla ../../../quantitative/paired-tasks.R INPUT.csv PROJECT/task-comparison
```

Use the following CSV header for the source data.

```text
model,study,sample,report_a,finding_a,locator_a,report_b,finding_b,locator_b,task_a,task_b,unit,covariance_source,y_a,var_a,y_b,var_b,cov_ab
```

Use one complete pair per independent study and a common task order, outcome scale and direction throughout. Enter the variance of each estimate and the sampling covariance in squared units. Document the source or label the assumption and repeat with plausible alternatives. Preserve the plan, raw material, script and each version. Changing the meaning or membership of the tasks requires a new design.

The model uses a two-by-two sampling block for each study, a random study intercept estimated by restricted maximum likelihood, and a fixed indicator for task B. It gives cluster-robust CR2 intervals with Satterthwaite degrees of freedom. This working model allows studies to differ in their overall level. Consider a random slope or another covariance structure when task differences themselves vary. Inspect sensitivity to influential cohorts and limited degrees of freedom before interpreting an interval.

The task coefficient estimates the difference of task B from A. The separate fit in `paired-check.csv` analyzes the difference within each independent study using the sum of the two sampling variances minus twice their covariance. Inspect the design and weights before comparing the fits. A random intercept captures common shifts across tasks, while heterogeneity of within-study differences describes variation in the contrast.

See [metafor on multivariate models](https://wviechtb.github.io/metafor/reference/rma.mv.html) and [clubSandwich on coefficient tests](https://jepusto.github.io/clubSandwich/reference/coef_test.html).

## Moderation and missing evidence

Start from a proposed explanation. Identify whether the variable varies within or between studies. Specify the coding, reference level, contrast and eligible subset. Use a direct interaction or moderator test. A difference between two significance labels cannot establish moderation. Check independence, range, collinearity, sparse cells, multiplicity and effective degrees of freedom. Refit the unmoderated model on the same cases to isolate changes due to missing moderator data. Study-level proficiency cannot recover a within-speaker association. Mark post hoc explanations as exploratory.

Compare registered or described outcomes against available estimates. Check reporting of language groups, tasks, time points, null results and unfavorable directions. Consider gray literature and unavailable reports in relation to this particular synthesis. Where justified, examine size or precision against effects using methods suitable for the effect measure and dependence. The [Cochrane Handbook, Chapter 13](https://www.cochrane.org/authors/handbooks-and-manuals/handbook/current/chapter-13) gives about ten independent studies as a usual lower guide for asymmetry tests. Adequate variation in precision and a suitable test still matter. A pattern can also reflect design differences or heterogeneity. A null test cannot establish complete reporting. State what could and could not be assessed.

## Joint evidence

For a matrix synthesis, establish construct mappings and order, verify compatible samples and missing cells, model uncertainty in the pooled matrix and test identification. Preserve the contributing observations for each direction and adjustment. Distinguish concurrent from longitudinal data and document any model that cannot be estimated.
