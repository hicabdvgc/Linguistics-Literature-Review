# From an estimate to a sentence

## Read a supplied analysis

Use the user's data dictionary, code and saved output. For each result reconstruct one working row.

| Identify | Check |
|---|---|
| Question, claim, model ID and version | Primary, sensitivity or exploratory role. Which exact quantity does the model estimate? |
| Membership | Eligible reports, distinct studies, independent clusters, analyzed samples and effects. Which observations are absent and why? |
| Scale | Definition and positive direction, working scale, reported scale, units, conversion and rounding. What does the null value mean? |
| Model | Weighting, estimator, covariance or clustering, reference levels, effective degrees of freedom, missing-data choices and software. |
| Uncertainty | Estimate, interval type, level, limits, amount and scale of variation, influential studies and sensitivity results. |
| Destination | Every abstract statement, result sentence, figure, table cell, caption and interpretation that relies on the model. |

When the project has **results.json**, inspect the corresponding **handoff.md**, **effects.csv**, **exclusions.csv**, **influence.csv** and plots. Verify the analysis against the original plan using [the analysis guide](analysis.md) when it is available. For an external model, preserve the original output. Check its labels directly. An external coefficient can be interpreted without transforming it into this project's format.

### Detect a mismatch before drafting

Check the estimate, interval and count together against the intended model wherever the result appears. If they disagree, trace each value to its comparison and check whether a sensitivity analysis has been confused with the primary analysis. Correct every affected passage, table and figure.

If a source or coding decision changes, establish which effects, models and paragraphs depend on it. Refit affected models with review-meta-analysis or the user's workflow. Recheck the reasoning as well as the numbers. If results are unavailable, write the warranted parts and name the specific information needed to finish.

## Optional linked drafting

For the bundled analysis, [manuscript.py](manuscript.py) inserts numbers and figures into plain Markdown or text. It uses the Python standard library. The templates belong to the project. For an existing Word or LaTeX document preserve its native format and maintain an equivalent working map.

Prepare one or more UTF-8 files ending in `.md.in` or `.txt.in`. Each marker identifies exactly one model and optionally an effect in that model.

From this directory, pass the same inputs to both commands. Use a fresh folder each time you regenerate the text.

```text
python manuscript.py make PROJECT/plan.json PROJECT/results PROJECT/article.md.in PROJECT/appendix.md.in --out PROJECT/paper
python manuscript.py check PROJECT/plan.json PROJECT/results PROJECT/article.md.in PROJECT/appendix.md.in --out PROJECT/paper
```

- `{{M01.estimate}}`, `low`, `high`, `ci` and `result` use the reporting scale. `result` combines estimate and interval. `prediction` requires a fitted prediction interval. Intervals in this helper are 95%. Name the kind in prose.
- `studies`, `reports`, `samples` and `k` give different counts. Here k counts estimates. `df` is k − 1 for Q, also used for the modified Knapp–Hartung interval. `mu`, `se` and `tau2` belong to the working scale. `q`, `q_p`, `i2` and `p` give diagnostics or tests. State the relevant null. For small probabilities a marker may return a bound, so inspect the surrounding operator.
- `omit_min` and `omit_max` refer to the smallest and largest estimates from removing one study at a time. A planned subset or changed parameter has its own model ID.
- `{{M01.E02.estimate}}` addresses one contributing effect. Its available fields include `ci`, `result`, `weight`, `n` where reported or calculable, and `yi` and `vi` on the working scale. Do not sum participant counts across overlapping analyses.
- `{{M01.figure}}` draws a manuscript figure from the verified model and supplies its relative path. It can also occupy the destination of a Markdown image. A suffix such as `{{M01.estimate|1}}` chooses decimal places. Use consistent precision. Inspect endpoints that round to the null and distinguish an actual zero from a small value.
- The tool checks saved inputs and outputs, creates clean files, **result-map.md** and **locations.csv**, and compares the result with the marked drafts. Edit the templates and regenerate after revisions. Working plots show record IDs. The manuscript plots use each effect's short label or study name. Check labels, precision and venue requirements on the final proofs.

Open **reading.html** to select a highlighted value and expand its supporting effects. Keep this [offline reading copy](reader.py) and the source maps private to the project. They contain the extracted data. The preview supports simple headings, paragraphs, tables and linked figures. Use the clean Markdown or text files for publication.

The location table distinguishes counts, percentages, reporting units, the working scale and squared units. For an omission bound, each row identifies the omitted study and the effects retained in that refit. Exact ties receive separate rows. The renderer can detect a changed linked value or a misplaced effect ID. A valid marker can still identify the wrong model for the surrounding sentence. Read the map by question and model role, then read the clean text for meaning. Verify manually entered values, sign conventions, claims, references and interpretations independently.

When transferring a project, preserve the plan directory and every path listed in the analysis manifest, including supplementary inputs. If an input was omitted in transit, restore the identical version at its recorded relative path in a working copy. Verify its fingerprint and run the check again. A different file requires reconciliation and a fresh run.
