"""Read an analysis plan, preserve its sources and enforce the independent-effect design."""
import hashlib
import importlib.util
import json
import math
import re
from collections import defaultdict
from pathlib import Path


def require(ok, why):
    if not ok:
        raise ValueError(why)


def nonempty(s):
    return isinstance(s, str) and s.strip() != ""


def text_fields(row, required, where):
    require(isinstance(row, dict), f"{where} must be an object")
    for name in required.split():
        require(nonempty(row.get(name)), f"{where} needs {name}")


def allowed(row, names, where):
    require(isinstance(row, dict), f"{where} must be an object")
    extra = set(row) - set(names.split())
    require(not extra, f"{where} unrecognized field(s): {sorted(extra)}")


def rows(values, prefix, where, empty=False):
    require(isinstance(values, list) and (values or empty), f"{where} needs a list of entries")
    out = {}
    for value in values:
        text_fields(value, "id", where)
        key = value["id"]
        require(re.fullmatch(prefix + r"[A-Z0-9_-]+", key) and key not in out,
                f"Invalid or duplicate {prefix} identifier {key}")
        out[key] = value
    return out


def unique(pairs):
    result = {}
    for k, v in pairs:
        require(k not in result, f"Repeated key {k}")
        result[k] = v
    return result


def invalid(token):
    raise ValueError(f"Invalid number {token}")


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"), object_pairs_hook=unique,
                      parse_constant=invalid)


def dump(obj):
    return json.dumps(obj, indent=2, ensure_ascii=False, allow_nan=False) + "\n"


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(262144), b""):
            h.update(block)
    return h.hexdigest()


def component(root, name):
    require(nonempty(name) and not Path(name).is_absolute(), "Use project-relative filenames")
    path = (root / name).resolve()
    require(path.is_relative_to(root.resolve()) and path.is_file(), f"Missing or outside project: {name}")
    return path


def number(value, label):
    ok = type(value) in (int, float) or (isinstance(value, str)
          and re.fullmatch(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?", value.strip()))
    require(ok, f"{label} needs an exact numeric value. Keep unavailable data outside this model.")
    v = float(value)
    require(math.isfinite(v), f"{label} is not finite")
    return v


def read_review(path):
    here = Path(__file__).resolve().parent
    reader = here / "review.py"
    if not reader.exists():
        reader = here.parent / "skills/review-scope/scripts/review.py"
    spec = importlib.util.spec_from_file_location("review", reader)
    review = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(review)
    data = load(path)
    review.validate(data)
    return data


def read_plan(path):
    path = Path(path).resolve()
    plan = load(path)
    allowed(plan, "version title review observations files comparisons", "Plan")
    text_fields(plan, "title", "Plan")
    require(type(plan.get("version")) is int and plan["version"] == 1, "Use plan version 1")
    require(("review" in plan) != ("observations" in plan), "Choose review or observations")
    inputs = {path.name: sha(path)}
    extras = plan.get("files", [])
    require(isinstance(extras, list), "files must be a list of project paths")
    for name in extras:
        inputs[name] = sha(component(path.parent, name))
    review = None
    if "review" in plan:
        name = plan["review"]
        source = component(path.parent, name)
        inputs[name] = sha(source)
        review = read_review(source)
        reports = {r["id"]: r for r in review["reports"] if r["status"] == "include" and r["access"] == "full"}
        findings = {f["id"]: dict(f, citation=reports[f["report"]]["citation"])
                    for f in review["findings"] if f["report"] in reports}
    else:
        findings = rows(plan["observations"], "F", "observations", empty=True)
        for key, f in findings.items():
            text_fields(f, "report locator", key)
            allowed(f, "id report study sample locator statistics citation note kind", key)
    comps = rows(plan.get("comparisons"), "X", "comparisons")
    all_ids, used = set(), set()
    for x, comp in comps.items():
        assigned = validate_comparison(x, comp, findings, review, all_ids)
        used.update(assigned)
    if review is None:
        require(not set(findings) - used, f"Account for unused observations: {sorted(set(findings)-used)}")
    return plan, inputs, findings


def validate_comparison(x, c, findings, review, identifiers):
    allowed(c, "id section claim question target metric unit positive independence effects outside models no_pool", x)
    text_fields(c, "question target metric unit positive", x)
    require(c["metric"] in ("r", "md", "g", "generic", "log_or", "log_rr"), f"{x} unknown metric")
    effects = rows(c.get("effects", []), "E", x, empty=True)
    omitted = c.get("outside", {})
    require(isinstance(omitted, dict) and all(nonempty(v) for v in omitted.values()),
            f"{x} give one reason per finding outside the analysis")
    assigned = set(omitted)
    for key, e in effects.items():
        allowed(e, "id finding method sign why fields factor shared label", key)
        text_fields(e, "finding method why", key)
        if "label" in e:
            text_fields(e, "label", key)
        fid = e["finding"]
        require(fid not in assigned, f"{key} repeated or excluded finding {fid}. Use one record per outcome.")
        assigned.add(fid)
        require(fid in findings and findings[fid].get("kind", "observation") == "observation",
                f"{key} needs an included, accessible observation {fid}")
        f = findings[fid]
        text_fields(f, "study sample locator report", fid)
        for field in ("study", "sample"):
            require(f[field].strip().casefold() not in ("unknown", "unclear", "?", "na", "n/a"),
                    f"{key} resolve {field} identity first")
        require(isinstance(f.get("statistics"), dict) and f["statistics"], f"{fid} missing statistics")
        require(type(e.get("sign")) is int and e["sign"] in (-1, 1), f"{key} sign must be 1 or -1")
        shared = e.get("shared", [])
        require(isinstance(shared, list) and all(nonempty(t) for t in shared)
                and len(shared) == len(set(shared)), f"{key} invalid shared group IDs")
    require(assigned <= findings.keys(), f"{x} unknown or ineligible findings {sorted(assigned-findings.keys())}")
    if review is not None:
        text_fields(c, "section claim", x)
        links = {u["finding"] for s in review["sections"] if s["id"] == c["section"]
                 for u in s["uses"] if u["claim"] == c["claim"]}
        require(bool(links), f"{x} no such section and claim in review")
        require(assigned <= links, f"{x} wrong section or claim: {sorted(assigned-links)}")
        unaddressed = {fid for fid in links - assigned if fid in findings
                       and findings[fid]["kind"] in ("observation", "missing")}
        require(not unaddressed, f"{x} account for remaining findings {sorted(unaddressed)}")
    else:
        require(not ({"section", "claim"} & set(c)), f"{x} section and claim require review")
    models = rows(c.get("models", []), "M", x, empty=True)
    new = set(effects) | set(models)
    require(not new & identifiers, f"{x} repeated ID {sorted(new & identifiers)}")
    identifiers.update(new)
    if not models:
        text_fields(c, "no_pool", x)
        require(not effects, f"{x} put findings under outside when no comparison can be fitted")
        return assigned
    text_fields(c, "independence", x)
    require("no_pool" not in c, f"{x} cannot both fit and rule out pooling")
    require(sum(m.get("role") == "primary" for m in models.values()) <= 1,
            f"{x} split distinct primary targets into separate comparisons")
    planned = set()
    for key, model in models.items():
        allowed(model, "id role parent method interval why omit assume_r prediction disjoint", key)
        text_fields(model, "role method interval why", key)
        require(model["role"] in ("primary", "sensitivity", "exploratory"), f"{key} unknown role")
        if model["role"] == "sensitivity":
            parent = model.get("parent")
            require(parent in models and models[parent]["role"] == "primary", f"{key} needs its primary model")
        else:
            require("parent" not in model, f"{key} only a sensitivity analysis has a parent")
        require((model["method"], model["interval"]) in
                (("common", "z"), ("pm", "z"), ("pm", "modified_hk")),
                f"{key} choose common / z, pm / z or pm / modified_hk")
        omit = model.get("omit", {})
        require(isinstance(omit, dict) and set(omit) <= effects.keys() and all(nonempty(v) for v in omit.values()),
                f"{key} give reasons for valid omitted effects")
        selected = {k: e for k, e in effects.items() if k not in omit}
        require(len(selected) >= 2, f"{key} needs at least two independent estimates. Retain single results in prose.")
        planned.update(selected)
        assumed = model.get("assume_r", {})
        need = {k for k, e in selected.items() if e["method"] == "paired_assumed"}
        require(isinstance(assumed, dict) and set(assumed) == need,
                f"{key} specify assume_r exactly for {sorted(need)}")
        for k, v in assumed.items():
            require(-1 < number(v, f"{key} assumption {k}") < 1, f"{k} invalid assumed correlation")
        if "prediction" in model:
            text_fields(model, "prediction", key)
            require(model["method"] == "pm" and len(selected) >= 3, f"{key} insufficient basis for prediction interval")
        check_independence(model, selected, findings)
    require(planned == set(effects), f"{x} move unused effects to outside: {sorted(set(effects)-planned)}")
    return assigned


def check_independence(model, selected, findings):
    owners, studies = {}, defaultdict(list)
    key = model["id"]
    for eid, effect in selected.items():
        f = findings[effect["finding"]]
        study = f["study"].strip().casefold()
        studies[study].append(eid)
        for item in (f["sample"], *effect.get("shared", [])):
            s = item.strip().casefold()
            require(s not in owners or owners[s] == eid,
                    f"{key} dependent effects {owners.get(s)}, {eid} share {item}. Select one or model their covariance.")
            owners[s] = eid
    repeated = {k for k, v in studies.items() if len(v) > 1}
    evidence = model.get("disjoint", {})
    require(isinstance(evidence, dict) and all(nonempty(v) for v in evidence.values())
            and {k.strip().casefold() for k in evidence} == repeated,
            f"{key} document genuinely disjoint samples for these repeated studies: {sorted(repeated)}")
