"""Bind estimates, intervals and referenced forest plots to an editable manuscript."""
import argparse
from pathlib import Path
import re

from design import require, sha
from forest import forest
from ledger import csv_file, display, interval, publish, recorded, verify_files
from reader import render as reading_copy

TAG = re.compile(r"\{\{(M[A-Z0-9_-]+)(?:\.(E[A-Z0-9_-]+))?\.([a-z0-9_]+)(?:\|([0-8]))?\}\}")
EFFECT_FIELDS = {"estimate", "low", "high", "ci", "result", "weight", "n", "yi", "vi"}
MODEL_FIELDS = {"estimate", "low", "high", "ci", "result", "prediction", "reports", "studies",
                "samples", "k", "mu", "se", "tau2", "q", "q_p", "df", "i2", "p", "figure",
                "omit_min", "omit_max"}
COUNTS = {"reports", "studies", "samples", "k", "df", "n"}


def numeric(item, field, places):
    if field in ("ci", "result"):
        limits = interval(item, places)
        return limits if field == "ci" else display(item["estimate"], places)+" "+limits
    if field == "prediction":
        require("pred_low" in item, "No prediction interval for this model")
        return interval(item, places, ("pred_low", "pred_high"))
    x = item.get(field)
    require(x is not None, f"Unavailable statistic {field}")
    if field in ("weight", "i2"):
        return display(100*x if field == "weight" else x, places)+"%"
    if field in COUNTS:
        return str(x)
    if field in ("p", "q_p") and x < 10**-places:
        return "< "+f"{10**-places:.{places}f}"
    return display(x, places)


def units(model, field):
    specific = {"i2": "%", "weight": "%", "studies": "studies", "samples": "samples",
                "reports": "reports", "k": "effects", "n": "analyzed units",
                "df": "degrees of freedom", "q": "Q statistic", "q_p": "probability",
                "p": "probability", "figure": "SVG"}
    if field in specific:
        return specific[field]
    scale = {"r":"Fisher z", "log_or":"log odds ratio", "log_rr":"log risk ratio"}.get(
        model["metric"], model["unit"])
    if field in ("mu", "se", "yi"):
        return scale
    if field in ("vi", "tau2"):
        return f"({scale})²"
    return model["unit"]


def fill(text, filename, bundle, folder, locations, figures):
    def replace(match):
        key, eid, field, precision = match.groups()
        line = text.count("\n", 0, match.start()) + 1
        where = f"{filename} line {line}, {match[0]}"
        m = bundle["models"].get(key)
        require(m is not None, f"{where} unknown model")
        require(field in (EFFECT_FIELDS if eid else MODEL_FIELDS), f"{where} invalid field")
        selected = m["rows"]
        item = m["result"]
        if eid:
            selected = [r for r in selected if r["id"] == eid]
            require(len(selected) == 1, f"{where} effect is outside this model")
            item = selected[0]
        if precision is not None:
            require(field not in COUNTS | {"figure"}, f"{where} precision does not apply")
        places = int(precision) if precision else {"i2":1, "weight":1, "tau2":4, "p":3, "q_p":3}.get(field, 2)
        if field in ("p","q_p"):
            require(places >= 2, f"{where} use at least two places for p")
        variants = [("", selected)]
        if field == "figure":
            value = f"figures/{key}.svg"
            figures[value] = forest(m, publication=True)
        elif field in ("omit_min", "omit_max"):
            seq = [r["estimate"] for r in m["influence"]]
            require(seq, f"{where} no study-omission analyses")
            bound = (min if field=="omit_min" else max)(seq)
            value = display(bound, places)
            variants = [(refit["removed"], [r for r in selected if r["id"] in refit["kept"]])
                        for refit in m["influence"] if refit["estimate"] == bound]
        else:
            value = numeric(item, field, places)
        reference = len(locations)+1
        for omitted, contributing in variants:
            locations.append(dict(file=filename, line=line, ref=reference, token=match[0], rendered=value,
                                  comparison=m["comparison"], model=key, role=m["role"], metric=m["metric"],
                                  field=field, unit=units(m,field), omitted_study=omitted,
                                  effects=" ".join(r["id"] for r in contributing),
                                  findings=" ".join(r["finding"] for r in contributing)))
        return value
    filled = TAG.sub(replace, text)
    require("{{" not in filled and "}}" not in filled, f"Unresolved marker in {filename}")
    return filled


def map_text(data, locations):
    lines = ["# Manuscript result map", "",
             "Line numbers refer to the accompanying Markdown files. Inspect the nearby interpretation, "
             "denominators and source context. The location table records each linked value.", ""]
    for c in data["comparisons"]:
        lines += [f"## {c['id']} · {c['question']}", "", c["target"], ""]
        if "section" in c:
            lines += [f"Section {c['section']} · Claim {c['claim']}", ""]
        if "no_pool" in c:
            lines += [c["no_pool"], ""]
        for key in c["models"]:
            m = data["models"][key]
            lines += [f"### {key} · {m['role']}", "", m["why"], "",
                      f"Positive values on the analysis scale indicate {m['positive']}.", ""]
            uses = {}
            for row in locations:
                if row["model"] == key:
                    label = row["field"]
                    if row["omitted_study"]:
                        label += " without " + row["omitted_study"] + " (" + row["effects"] + ")"
                    uses.setdefault((row["file"],row["line"]),[]).append(label)
            if not uses:
                lines += ["No linked passage in this output. Check whether the requested text calls for this model."]
            for (name, number), fields in uses.items():
                lines.append(f"- {name}, line {number} · {', '.join(fields)}")
            lines += [""]
            for e in m["rows"]:
                lines += [f"- {e['id']} → {e['finding']} → {e['report']}, {e['locator']} · "
                          f"{e['study']}, {e['sample']} · {e['reason']}"]
            for e in m["excluded"]:
                lines += [f"- Omitted from {key} · {e['finding']} · {e['reason']}"]
            lines += [""]
        for e in c["outside_rows"]:
            lines += [f"- Outside this comparison · {e['finding']} → {e['report']}, {e['locator']} · {e['reason']}"]
        lines += [""]
    return "\n".join(lines)


def compose(path, folder, templates):
    path, folder = Path(path), Path(folder)
    data = recorded(path, folder)
    items, figures, locations, sources = {}, {}, [], {}
    inputs = dict(plan=sha(path), analysis=sha(folder/"manifest.json"))
    reserved = {"manifest.json","result-map.md","locations.csv","figures"}
    for t in templates:
        t = Path(t)
        require(t.name.lower().endswith((".md.in", ".txt.in")), f"Use .md.in or .txt.in for {t}")
        name = t.name[:-3]
        require(name.casefold() not in reserved and name.casefold() not in {f.casefold() for f in items},
                f"Repeated or reserved filename {name}")
        inputs[t.name]=sha(t)
        sources[name] = t.read_text(encoding="utf-8-sig")
        items[name] = fill(sources[name], name, data, folder, locations, figures)
    require(locations, "Use at least one result marker. Ordinary drafts need no rendering.")
    items.update(figures)
    items["locations.csv"]=csv_file("file line ref token rendered comparison model role metric field unit omitted_study effects findings", locations)
    items["result-map.md"]=map_text(data, locations)
    items["reading.html"]=reading_copy(sources, locations, data, TAG)
    return items, inputs


def process(action, path, folder, templates, output):
    output = Path(output)
    items, inputs = compose(path, folder, templates)
    if action == "make":
        publish(output, items, inputs, "passages-v1")
        return
    for name, text in items.items():
        actual = (output / name).read_text(encoding="utf-8")
        if text != actual:
            a, b = text.splitlines(), actual.splitlines()
            i = next((i for i, (u,v) in enumerate(zip(a,b)) if u != v), min(len(a), len(b)))
            raise ValueError(f"{name} differs at line {i+1}. Reconcile the text with the source template and model.")
    current = verify_files(output, "passages-v1")
    require(current["inputs"] == inputs and set(current["outputs"]) == set(items),
            "The templates, results or file set changed. Reconcile and create a new version.")


def main(argv=None):
    app = argparse.ArgumentParser(description=__doc__)
    app.add_argument("action", choices=("make","check"))
    app.add_argument("plan", type=Path)
    app.add_argument("results", type=Path)
    app.add_argument("templates", type=Path, nargs="+")
    app.add_argument("--out", type=Path, required=True)
    args = app.parse_args(argv)
    try:
        process(args.action, args.plan, args.results, args.templates, args.out)
    except (OSError, ValueError, AttributeError, TypeError, KeyError) as exc:
        app.exit(1, f"Manuscript check stopped · {exc}\n")
    print("Saved linked text and result map." if args.action=="make" else
          "Files and linked values match. Check the interpretation and any free text separately.")


if __name__ == "__main__":
    main()
