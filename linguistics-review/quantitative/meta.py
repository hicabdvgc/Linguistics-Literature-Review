"""Fit, reproduce or inspect a versioned quantitative synthesis."""
import argparse
import sys
from pathlib import Path

from design import read_plan, require, sha
from ledger import equivalent, handoff, publish, recorded, tables


def source_row(f, why, key=None):
    row = dict(finding=f["id"], report=f["report"], study=f.get("study"), sample=f.get("sample"),
               locator=f["locator"], reason=why)
    if key:
        row["id"] = key
    return row


def compute(path):
    plan, inputs, findings = read_plan(path)
    from pool import analyze
    import numpy, scipy, statsmodels
    here = Path(__file__).resolve().parent
    versions = dict(Python=sys.version.split()[0], NumPy=numpy.__version__,
                    SciPy=scipy.__version__, statsmodels=statsmodels.__version__)
    code = {name: sha(here/name) for name in ("meta.py", "design.py", "pool.py", "ledger.py", "forest.py")}
    models, comparisons = {}, []
    for comp in plan["comparisons"]:
        c = {k: v for k, v in comp.items() if k not in ("effects", "models", "outside")}
        c["models"] = []
        c["outside_rows"] = [source_row(findings[k], reason) for k, reason in comp.get("outside", {}).items()]
        candidates = {e["id"]: e["finding"] for e in comp.get("effects", [])}
        for model in comp.get("models", []):
            key = model["id"]
            result = analyze(comp, model, findings)
            result["excluded"] = [source_row(findings[candidates[e]], why, e)
                                  for e, why in model.get("omit", {}).items()]
            models[key] = result
            c["models"].append(key)
        comparisons.append(c)
    return dict(version=1, title=plan["title"], inputs=inputs, software=versions, code=code,
                comparisons=comparisons, models=models)


def compare(path, folder):
    old = recorded(path, folder)
    new = compute(path)
    for key in ("software", "code"):
        if new[key] != old[key]:
            print(f"Changed {key}. Comparing full results with numeric tolerances.")
    for key in ("version", "title", "inputs", "comparisons", "models"):
        equivalent(old[key], new[key], key)
    return new


def export(path, folder):
    from forest import graphics
    bundle = compute(path)
    items = tables(bundle)
    items.update(graphics(bundle))
    items["handoff.md"] = handoff(bundle)
    publish(folder, items, bundle["inputs"], "meta-v1")
    return bundle


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    for action in ("run", "check", "plan"):
        cmd = sub.add_parser(action)
        cmd.add_argument("plan", type=Path)
        if action != "plan":
            cmd.add_argument("--out" if action == "run" else "--results", dest="directory",
                             type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.action == "plan":
            plan, _, _ = read_plan(args.plan)
            print("Design links checked. Numeric conversions and models require a run.")
            print("Comparisons · " + ", ".join(c["id"] for c in plan["comparisons"]))
            return
        if args.action == "run":
            bundle = export(args.plan, args.directory)
            print(f"Saved {args.directory}. Reproduce before writing.")
        else:
            bundle = compare(args.plan, args.directory)
            print("Inputs, saved files and recomputed results agree.")
        for c in bundle["comparisons"]:
            print(c["id"], "·", ", ".join(c["models"]) or c["no_pool"])
    except ModuleNotFoundError as exc:
        parser.exit(1, f"Missing {exc.name}. Use the analysis environment described in the guide.\n")
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RuntimeError, ArithmeticError) as exc:
        parser.exit(1, f"Analysis stopped · {exc}\n")


if __name__ == "__main__":
    main()
