"""Validate editorial observations against the supplied copy. Never edit a manuscript."""
import argparse
import json
from pathlib import Path
import re
import sys

from locations import ERRORS, anchor, compact, index, read_json, require, write_text


KINDS = {"content": "A · Content and language", "format": "B · Format and references"}


def detail(row, fields, name):
    require(isinstance(row, dict) and set(row) == set(fields.split()), f"Expected {fields} for {name}.")
    for key, value in row.items():
        if key not in ("items", "resolved"):
            require(isinstance(value, str) and value.strip(), f"Supply {key} for {name}.")


def record(notes, paths, previous=None):
    detail(notes, "check scope basis limits summary items resolved", "a check")
    check = notes["check"]
    require(check in KINDS, "Choose content or format.")
    files, records, warnings = index(paths)
    before, history = {}, []
    if previous is not None:
        require(isinstance(previous, dict) and previous.get("check") == check and previous.get("version") == 1
                and isinstance(previous.get("items"), list) and isinstance(previous.get("closed"), list),
                "Supply the preceding record from the same check.")
        for item in previous["items"]:
            require(isinstance(item, dict) and isinstance(item.get("id"), str) and item["id"] not in before
                    and all(isinstance(item.get(k), str) for k in ("issue", "at", "quote")), "Invalid prior finding.")
            before[item["id"]] = item
        history = previous["closed"]
        require(all(isinstance(k, str) for k in history), "Invalid issue history.")
    # These IDs represent an editorial judgment about the passage in context.
    # Never classify a sentence from its syntax, a connective or its polarity.
    blocking = []
    manuscript = None
    seen = set()
    for group in ("items", "resolved"):
        require(isinstance(notes[group], list), f"Use a list for {group}.")
        for row in notes[group]:
            detail(row, ("id at quote status issue consequence evidence repair" if group == "items"
                         else "id at quote verification"), group)
            label = row["id"]
            require(re.fullmatch(r"[A-Z][A-Za-z0-9_-]*", label) and label not in seen and label not in history,
                    f"Give each finding a distinct, stable ID. Check {label}.")
            seen.add(label)
            anchor(row, records)
            if group == "items":
                require(row["status"] in ("open", "query"), "Use open for a defect or query for an unresolved fact.")
                if check == "content" and label.startswith("DEF-"):
                    require(row["status"] == "open", f"Mark defensive writing {label} as open.")
                    blocking.append(label)
            else:
                require(label in before, f"No prior open issue {label} to resolve.")
                if check == "content" and label.startswith("DEF-"):
                    if manuscript is None:
                        manuscript = compact(" ".join(r["text"] for r in records.values())).casefold()
                    phrase = compact(before[label]["quote"]).casefold()
                    require(phrase not in manuscript,
                            f"{label} still appears in this copy. Recheck the passage in context.")
    lost = sorted(set(before) - seen)
    require(not lost, f"Revisit each previous finding. Missing {', '.join(lost)}")
    prior = {k: {f: v[f] for f in ("issue", "at", "quote")} for k, v in before.items()}
    return dict(notes, version=1, files=files, reading_notes=warnings, prior=prior, blocking=blocking,
                closed=history + [r["id"] for r in notes["resolved"]])


def md(state):
    lines = ["# " + KINDS[state["check"]], "", state["summary"], "",
             "## Scope", "", state["scope"], "", state["basis"], "", state["limits"], ""]
    if state.get("blocking"):
        lines[2:2] = ["**Revision required.** Defensive writing remains at " +
                      ", ".join(state["blocking"]) + ". Recheck the revised argument before acceptance.", ""]
    for file in state["files"]:
        lines += [f"- {file['id']} · {file['name']}"]
    lines.append("")
    for item in state["items"]:
        lines += [f"## {item['id']} · {item['status']} · {item['at']}", "",
                  "> " + item["quote"].replace("\n", "\n> "), "",
                  item["issue"], "", item["consequence"], "", "**Evidence**", "", item["evidence"],
                  "", "**Proposed repair**", "", item["repair"], ""]
    if state["resolved"]:
        lines += ["## Rechecked in this copy", ""]
        for item in state["resolved"]:
            old = state["prior"][item["id"]]
            lines += [f"### {item['id']} · {item['at']}", "", old["issue"], "",
                      "> " + item["quote"].replace("\n", "\n> "), "", item["verification"], ""]
    if state["reading_notes"]:
        lines += ["## Text extraction", "", "These notes apply to the location check. The scope above records the editorial work.", ""]
        lines += ["- " + n for n in state["reading_notes"]]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("notes", type=Path)
    parser.add_argument("documents", type=Path, nargs="+")
    parser.add_argument("--previous", type=Path, help="record.json from the previous check")
    parser.add_argument("--out", type=Path, help="new directory")
    args = parser.parse_args()
    try:
        result = record(read_json(args.notes), args.documents, read_json(args.previous) if args.previous else None)
        report = md(result)
        if args.out:
            args.out.mkdir(parents=True)
            write_text(args.out / "record.json", json.dumps(result, ensure_ascii=False, indent=2))
            write_text(args.out / (result["check"] + "-audit.md"), report)
            print(f"{len(result['items'])} outstanding, {len(result['resolved'])} rechecked. Locations match.")
            if result["blocking"]:
                print("Revision required for defensive writing: " + ", ".join(result["blocking"]))
        else:
            print(report)
    except ERRORS as error:
        print("Cannot issue audit. " + str(error), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
