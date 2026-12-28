"""Portable result record. Fingerprints identify revisions, not the quality of a source."""
import csv
import io
import json
import math
import tempfile
from pathlib import Path

from design import component, dump, load, require, sha


def csv_file(names, rows):
    f = io.StringIO(newline="")
    keys = names.split()
    writer = csv.DictWriter(f, fieldnames=keys, lineterminator="\n", extrasaction="ignore")
    writer.writeheader()
    for row in rows:
        writer.writerow({k: json.dumps(v, ensure_ascii=False, sort_keys=True) if isinstance(v, (dict, list))
                         else v for k, v in row.items()})
    return f.getvalue()


def publish(folder, items, inputs, kind):
    folder = Path(folder)
    require(not folder.exists(), f"Choose a fresh output directory: {folder}")
    folder.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=folder.parent) as work:
        staging = Path(work) / "files"
        staging.mkdir()
        for name, text in items.items():
            file = staging / name
            file.parent.mkdir(exist_ok=True, parents=True)
            file.write_bytes(text.encode("utf-8"))
        record = dict(kind=kind, inputs=inputs, outputs={n: sha(staging/n) for n in items})
        (staging / "manifest.json").write_bytes(dump(record).encode("utf-8"))
        require(not folder.exists(), f"Output appeared during calculation: {folder}")
        staging.rename(folder)


def verify_files(folder, kind):
    manifest = load(folder / "manifest.json")
    require(manifest.get("kind") == kind, "Wrong result type")
    for name, value in manifest["outputs"].items():
        require(sha(component(folder, name)) == value, f"Changed output {name}. Reconcile or regenerate it.")
    return manifest


def recorded(path, folder):
    path, folder = Path(path).resolve(), Path(folder).resolve()
    manifest = verify_files(folder, "meta-v1")
    require(manifest["inputs"].get(path.name) == sha(path), "Plan changed. Re-run the affected analysis.")
    for name, value in manifest["inputs"].items():
        require(sha(component(path.parent, name)) == value, f"Changed input {name}. Re-run the affected analysis.")
    require("results.json" in manifest["outputs"], "Missing results record")
    result = load(folder / "results.json")
    require(result["inputs"] == manifest["inputs"], "Inconsistent input versions")
    return result


def equivalent(old, new, loc="results"):
    if isinstance(old, dict) and isinstance(new, dict):
        require(old.keys() == new.keys(), f"Different fields at {loc}")
        for k in old:
            equivalent(old[k], new[k], loc + "." + str(k))
    elif isinstance(old, list) and isinstance(new, list):
        require(len(old) == len(new), f"Different lengths at {loc}")
        for i, (a, b) in enumerate(zip(old, new)):
            equivalent(a, b, f"{loc}[{i}]")
    elif isinstance(old, float) and isinstance(new, float):
        require(math.isclose(old, new, rel_tol=1e-8, abs_tol=1e-10), f"Mismatch at {loc}: {old} vs {new}")
    else:
        require(type(old) == type(new) and old == new, f"Mismatch at {loc}")


def display(number, places=2):
    if number is None:
        return "—"
    value = f"{number:.{places}f}"
    if float(value) == 0:
        return "0" if number == 0 else f"{number:.2g}"
    return value


def interval(row, places=2, keys=("low", "high")):
    return "[" + ", ".join(display(row[k], places) for k in keys) + "]"


def tables(bundle):
    models = bundle["models"]
    estimates, effects, exclusions, influence = [], [], [], []
    for c in bundle["comparisons"]:
        x = c["id"]
        for f in c["outside_rows"]:
            exclusions.append(dict(comparison=x, scope="comparison", **f))
        if c.get("no_pool"):
            exclusions.append(dict(comparison=x, scope="no pool", reason=c["no_pool"]))
    for m in models.values():
        base = dict(model=m["id"], comparison=m["comparison"], role=m["role"], parent=m.get("parent"),
                    metric=m["metric"], unit=m["unit"], method=m["method"], interval=m["interval"])
        estimates.append(dict(**base, why=m["why"], positive=m["positive"], prediction=m.get("prediction"),
                              disjoint=m.get("disjoint"), **m["result"]))
        for row in m["rows"]:
            effects.append(dict(model=m["id"], comparison=m["comparison"], metric=m["metric"], **row))
        for row in m["excluded"]:
            exclusions.append(dict(comparison=m["comparison"], scope=m["id"], **row))
        for item in m["influence"]:
            influence.append(dict(**base, **item))
    prefix = "comparison model role parent metric unit method interval"
    results = "reports studies samples k estimate low high mu se work_low work_high p q df q_p i2 tau2 scale multiplier solver"
    return {
        "results.json": dump(bundle),
        "estimates.csv": csv_file(f"{prefix} {results} pred_low pred_high why positive prediction disjoint", estimates),
        "effects.csv": csv_file("comparison model id finding report study sample locator metric method n raw fields "
                                "formula sign factor assumed_r yi vi weight estimate low high shared reason citation", effects),
        "influence.csv": csv_file(f"{prefix} removed kept {results}", influence),
        "exclusions.csv": csv_file("comparison scope id finding report study sample locator reason", exclusions)
    }


def handoff(bundle):
    lines = ["# " + bundle["title"], "", "## Quantitative results", "",
             "Intervals are 95% confidence intervals unless identified as prediction intervals. "
             "Keep each model's eligible reports and studies with that model. The same sample may occur in several comparisons.",
             "", "[Interactive forest plots and source rows](index.html) · [Estimates](estimates.csv) · "
             "[Inputs and conversions](effects.csv) · [Disposition](exclusions.csv) · [Influence](influence.csv)", ""]
    for c in bundle["comparisons"]:
        lines += [f"## {c['id']} · {c['question']}", "", c["target"], "",
                  f"Positive values on the analysis scale indicate {c['positive']}.", ""]
        if c.get("section"):
            lines += [f"Evidence links · {c['section']} / {c['claim']}", ""]
        if c.get("no_pool"):
            lines += ["**No pooled estimate.** " + c["no_pool"], ""]
        else:
            lines += [c["independence"], ""]
        for key in c["models"]:
            m = bundle["models"][key]
            r = m["result"]
            method = "Common effect" if m["method"] == "common" else "Random effects, Paule–Mandel"
            ci = "normal interval" if m["interval"] == "z" else f"modified Knapp–Hartung, t({r['df']})"
            lines += [f"### {key} · {m['role']}" + (" for " + m["parent"] if "parent" in m else ""),
                      "", m["why"], "", f"{method}, {ci}. {r['reports']} reports · {r['studies']} studies · "
                      f"{r['samples']} samples · {r['k']} effects.", "",
                      f"**{display(r['estimate'])} {m['unit']}** {interval(r)}. "
                      f"Q({r['df']}) = {display(r['q'])}, I² = {display(r['i2'],1)}%."
                      + ("" if r["tau2"] is None else f" τ² = {display(r['tau2'],4)} on the working scale."),
                      "", f"[Forest plot]({key}.svg) · " + ", ".join(
                          f"{e['id']} → {e['finding']} ({e['report']}, {e['locator']})" for e in m["rows"]), ""]
            if "prediction" in m:
                lines += [f"Approximate prediction interval {interval(r, keys=('pred_low','pred_high'))}. "
                          + m["prediction"], ""]
            if r["k"] < 5:
                lines += ["Few independent estimates. Inspect the width of the interval and uncertainty in variation.", ""]
            if m.get("assume_r"):
                lines += ["Assumed within-pair correlations · " +
                          ", ".join(f"{k} = {v}" for k, v in m["assume_r"].items()), ""]
            if m["influence"]:
                vals = [i["estimate"] for i in m["influence"]]
                lines += [f"Omitting one study at a time gave estimates from {display(min(vals))} to "
                          f"{display(max(vals))} {m['unit']}.", ""]
            else:
                lines += ["No study deletion left two independent estimates.", ""]
            for e in m["excluded"]:
                lines += [f"- Outside {key} · {e['id']} / {e['finding']} · {e['reason']}"]
            lines += [""]
        if c["outside_rows"]:
            lines += ["**Other evidence for this question**", ""]
            lines.extend(f"- {e['finding']} · {e['report']}, {e['locator']} · {e['reason']}" for e in c["outside_rows"])
            lines.append("")
    lines += ["## Reproduction", "", " · ".join(k+" "+str(v) for k, v in bundle["software"].items()),
              "", "The result file retains estimation and display scales. For correlations, μ and τ² refer to Fisher z. "
              "For ratios, they refer to the log scale. Q and I² use the common-effect weights. "
              "The file manifest identifies the inputs and outputs for this run.", ""]
    return "\n".join(lines)
