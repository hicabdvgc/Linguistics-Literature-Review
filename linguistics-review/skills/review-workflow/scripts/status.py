"""Trace the impact of changed files through a declared review workflow. Python 3.10+."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys


STAGES = {f"{i:02}" for i in range(1, 14)} | {"content", "language", "A", "B"}


def require(ok, why):
    if not ok:
        raise ValueError(why)


def unique(fields):
    result = {}
    for key, value in fields:
        require(key not in result, f"Repeated key {key}")
        result[key] = value
    return result


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)


def label(text):
    return isinstance(text, str) and text.strip() and len(text.splitlines()) == 1


def labels(values):
    return isinstance(values, list) and all(map(label, values)) and len(values) == len(set(values))


def fingerprint(folder, name):
    rel = Path(name)
    require(not rel.anchor and not re.match(r"^[A-Za-z]:|^[\\/]", name), f"Use a relative path for {name}")
    file = (folder / rel).resolve()
    require(file.is_relative_to(folder), f"Path outside the project: {name}")
    if not file.exists():
        return None
    require(file.is_file(), f"Name the individual file, not a directory: {name}")
    h = hashlib.sha256()
    with file.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def outstanding_revisions(folder, files):
    """Read the current anchored content audit when one is attached."""
    open_ids = []
    for name, fingerprint_value in files.items():
        if fingerprint_value is None or Path(name).name != "record.json":
            continue
        report = load(folder / name)
        if not isinstance(report, dict) or report.get("check") != "content" or report.get("version") != 1:
            continue
        required = report.get("blocking", [])
        require(labels(required), f"Invalid list of required revisions in {name}")
        open_ids.extend(required)
    return open_ids


def inspect(path, before=None, confirm=()):
    plan = load(path)
    require(isinstance(plan, dict) and set(plan) == {"project", "deliverable", "steps"},
            "Provide project, deliverable and steps.")
    require(label(plan["project"]) and label(plan["deliverable"]), "Name the project and deliverable.")
    require(isinstance(plan["steps"], list) and plan["steps"], "Supply the stages in dependency order.")
    state = {"version": 1, "project": plan["project"], "deliverable": plan["deliverable"], "steps": {}}
    old = {}
    if before is not None:
        prev = load(before)
        require(isinstance(prev, dict) and prev.get("project") == plan["project"] and prev.get("version") == 1,
                "Use a snapshot from this project.")
        old = prev.get("steps")
        require(isinstance(old, dict) and old and all(isinstance(v, dict) and
                isinstance(v.get("files"), dict) and "status" in v for v in old.values()), "Invalid snapshot.")
    require(not confirm or old, "Confirm a review against the previous snapshot.")
    require(len(set(confirm)) == len(confirm), "Repeated confirmation.")
    seen = state["steps"]
    cache = {}
    for step in plan["steps"]:
        require(isinstance(step, dict) and set(step) == {"id", "stage", "after", "files", "state", "note"},
                "Each step needs id, stage, after, files, state and note.")
        key = step["id"]
        require(isinstance(key, str) and re.fullmatch("[A-Za-z][A-Za-z0-9_-]*", key)
                and key not in seen, f"Invalid or repeated step {key}")
        require(label(step["stage"]) and step["stage"] in STAGES and label(step["note"]),
                f"{key} needs a stage and short decision or next action.")
        require(step["state"] in ("done", "planned", "waiting", "partial"), f"Invalid state for {key}")
        after = step["after"]
        require(labels(after) and set(after) <= seen.keys(), f"List dependencies before {key}.")
        require(labels(step["files"]), f"Invalid file list for {key}")
        require(step["state"] != "done" or step["files"], f"Name the material checked at {key}.")
        for f in step["files"]:
            if f not in cache:
                cache[f] = fingerprint(path.parent.resolve(), f)
        row = seen[key] = dict(step, files={f: cache[f] for f in step["files"]})
        previous = old.get(key, {})
        missing = [f for f, v in row["files"].items() if v is None]
        upstream = [k for k in after if seen[k]["status"] != "current"]
        changed = []
        if old:
            if not previous:
                changed.append("new step")
            else:
                prior_files = previous["files"]
                changed.extend(f for f in sorted(row["files"].keys() | prior_files.keys())
                               if f not in row["files"] or f not in prior_files or row["files"][f] != prior_files[f])
                if any(row[k] != previous.get(k) for k in ("after", "note", "stage", "state")):
                    changed.append("decision or dependencies changed")
                if previous["status"] != "current":
                    changed.append("previously awaiting confirmation" if key in confirm
                                   else "confirmation outstanding")
            changed.extend("updated " + k for k in after if seen[k]["revisit"])
        blocked = outstanding_revisions(path.parent, row["files"]) if step["stage"] == "A" else []
        row["revisit"] = bool(blocked or changed or missing or upstream or step["state"] != "done")
        if key in confirm:
            require(not blocked, f"{key} requires revision for defensive writing: {', '.join(blocked)}")
            require(step["state"] == "done" and not missing and not upstream,
                    f"{key} still has missing work or unconfirmed dependencies.")
        row["reasons"] = (["missing " + f for f in missing] + ["depends on " + k for k in upstream] + changed)
        if blocked:
            row["status"] = "blocked"
            row["reasons"].append("Defensive writing requires revision: " + ", ".join(blocked))
        elif step["state"] != "done":
            row["status"] = step["state"]
        elif missing:
            row["status"] = "missing"
        elif upstream:
            row["status"] = "dependent"
        elif changed and key not in confirm:
            row["status"] = "recheck"
        else:
            row["status"] = "current"
        row["confirmed"] = key in confirm
    require(set(confirm) <= seen.keys(), "Unknown step to confirm.")
    state["removed"] = sorted(old.keys() - seen.keys())
    if before is not None and prev.get("deliverable") != plan["deliverable"]:
        state["changed_deliverable"] = True
    return state


def summary(state):
    lines = [f'# {state["project"]}', "", state["deliverable"], "",
             "Current means the declared record agrees with this snapshot. Check the scholarship separately.", ""]
    if state.get("changed_deliverable"):
        lines += ["The requested product changed. Check route and coverage against the new request.", ""]
    if state["removed"]:
        lines += ["Removed steps to account for: " + ", ".join(state["removed"]), ""]
    for key, row in state["steps"].items():
        status = row["status"] + (" (confirmed)" if row["confirmed"] else "")
        lines += [f'## {row["stage"]} · {key} · {status}', "", row["note"], ""]
        if row["confirmed"] and row["reasons"]:
            lines += ["Changes reviewed in this confirmation", ""]
        for text in row["reasons"]:
            lines.append("- " + text)
        if row["reasons"]:
            lines.append("")
    return "\n".join(lines)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan", type=Path)
    p.add_argument("--previous", type=Path)
    p.add_argument("--confirm", nargs="+", default=[])
    p.add_argument("--out", type=Path, help="New directory for status.md and snapshot.json")
    args = p.parse_args()
    try:
        state = inspect(args.plan, args.previous, args.confirm)
        report = summary(state)
        if args.out:
            args.out.mkdir(parents=True)
            (args.out / "status.md").write_bytes(report.encode())
            (args.out / "snapshot.json").write_bytes((json.dumps(state, ensure_ascii=False, indent=2)+"\n").encode())
        print(report)
    except (OSError, ValueError) as error:
        print(f"Cannot check project. {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
