"""Connect annotated manuscript passages to an existing review project."""
import argparse
import importlib.util
import re
import sys
from pathlib import Path


def load_checker():
    here = Path(__file__).resolve().parent
    path = here / "review.py"  # Bundled alongside this file in a single-skill archive.
    if not path.is_file():
        path = here.parent / "skills" / "review-scope" / "scripts" / "review.py"
    spec = importlib.util.spec_from_file_location("review_record", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


review = load_checker()
LABELS = {"source": "Source account", "inference": "Review inference",
          "proposal": "Proposed decision", "host": "Host study"}
END = re.compile(r"(?im)^[ \t]*#{1,6}[ \t]+(?:references|works cited|bibliography|"
                 r"materials (?:cited|reviewed))[ \t]*#*[ \t]*\r?$")


def words(value):
    return " ".join(value.split())


def locate(body, phrase, label):
    at = body.find(phrase)
    review.require(at >= 0, f"{label} is absent from the manuscript body")
    review.require(body.find(phrase, at + 1) == -1, f"{label} matches multiple passages")
    return at


def argument_lines(plan, body, entries, findings, edges):
    """Find the actual argument in the article and expose the declared evidence for review."""
    review.fields(plan, "thesis claims", "thesis", "Argument")
    thesis = words(plan["thesis"])
    locate(body, thesis, "Thesis")
    claims = plan.get("claims")
    review.require(isinstance(claims, list) and claims, "Supply the claims for this argument")
    by_phrase = {p: (i, kind, why, links)
                 for i, (_, (p, kind, why, links)) in enumerate(sorted(entries.items()), 1)}
    seen, used, ordered = {thesis}, set(), []
    for i, row in enumerate(claims, 1):
        label = f"Claim {i}"
        schema = "category claim inference basis contribution"
        review.fields(row, schema, schema, label)
        claim, inference = words(row["claim"]), words(row["inference"])
        pos = locate(body, claim, label)
        review.require(claim not in seen, f"{label} repeats the thesis or another claim")
        seen.add(claim)
        review.require(inference in by_phrase, f"{label} needs a matching passage note")
        number, kind, why, links = by_phrase[inference]
        review.require(kind == "inference", f"{label} must point to the reviewer's inference")
        review.require(number not in used, f"{label} repeats an inference. Identify its distinct contribution.")
        used.add(number)
        records = [findings[edges[link]["finding"]] for link in links]
        reports = sorted({f["report"] for f in records})
        studies = sorted({f["study"] for f in records if f.get("study")})
        samples = sorted({f["sample"] for f in records if f.get("sample")})
        basis = row["basis"]
        review.require(basis in {"studies", "reports", "reasoning"}, f"{label} has unknown basis")
        if basis == "studies":
            review.require(len(studies) >= 2, f"{label} needs distinct study IDs for a cross-study inference")
        if basis == "reports":
            review.require(len(reports) >= 2, f"{label} needs distinct report IDs for a cross-report inference")
        lines = [f"### {words(row['category'])}", "", "> " + claim, ""]
        if claim != inference:
            lines.extend(["The reasoning in the manuscript", "", "> " + inference, ""])
        lines.extend([why, "", words(row["contribution"]), "",
                      f"Passage {number} · {basis} · reports {', '.join(reports)}"])
        if studies:
            lines[-1] += " · studies " + ", ".join(studies)
        if samples:
            lines[-1] += " · samples " + ", ".join(samples)
        ordered.append((pos, lines))
    lines = ["## Thesis", "", "> " + thesis, "", "## How the claims support it", "",
             "The quotations come from the manuscript. The explanations are editorial notes. "
             "Distinct identifiers alone do not establish independence or a valid inference.", ""]
    for _, section in sorted(ordered, key=lambda item: item[0]):
        lines.extend(section + [""])
    return lines


def evidence_map(project, manuscript, notes, argument=None):
    review.validate(project)
    review.require(isinstance(notes, list) and notes, "Supply a nonempty list of passage notes")
    body = words(END.split(manuscript, maxsplit=1)[0])
    reports = {r["id"]: r for r in project["reports"]}
    findings = {f["id"]: f for f in project["findings"]}
    edges = {"/".join([s["id"], u["claim"], u["finding"]]): u
             for s in project["sections"] for u in s["uses"]}
    entries = {}
    for i, row in enumerate(notes, 1):
        label = f"Note {i}"
        review.fields(row, "anchor kind uses why", "anchor kind why", label)
        phrase, kind = words(row["anchor"]), row["kind"]
        review.require(kind in LABELS, f"{label} has unknown kind {kind}")
        at = locate(body, phrase, label)
        review.require(at not in entries, f"{label} reuses a passage opening")
        uses = row.get("uses", [])
        review.require(isinstance(uses, list) and all(isinstance(u, str) for u in uses),
                       f"{label} needs a list of evidence links")
        review.require(len(uses) == len(set(uses)), f"{label} repeats an evidence link")
        if kind == "host":
            review.require(not uses, f"{label} gives a host detail a literature source")
        elif kind != "proposal":
            review.require(uses, f"{label} needs at least one evidence link")
        for link in uses:
            review.require(link in edges, f"{label} has no such section/claim/finding link {link}")
        entries[at] = (phrase, kind, words(row["why"]), uses)

    lines = ["# Passage map", ""]
    if argument is not None:
        lines += argument_lines(argument, body, entries, findings, edges)
    used = {}
    for i, (_, (phrase, kind, why, uses)) in enumerate(sorted(entries.items()), 1):
        lines.extend([f"## {i} · {LABELS[kind]}", "", "> " + phrase, "", why, ""])
        for link in uses:
            u = edges[link]
            f = findings[u["finding"]]
            rid = f["report"]
            used[rid] = reports[rid]
            lines.append(f"- {link} · {u['role']} · {rid} · {f['kind']} · {words(f['locator'])}")
        if uses:
            lines.append("")
    if used:
        lines.extend(["## Sources for these passages", ""])
        for rid, report in used.items():
            lines.extend([f"**{rid}** · {report['status']} · {words(report['citation'])}",
                          "", words(report["source"]), ""])
    return "\n".join(lines).rstrip() + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path, help="Completed review.json")
    parser.add_argument("manuscript", type=Path, help="Final Markdown or plain text")
    parser.add_argument("notes", type=Path, help="JSON array of passage notes")
    parser.add_argument("--argument", type=Path, help="Optional thesis and claim links in JSON")
    parser.add_argument("--out", type=Path, help="New Markdown file. Default is standard output.")
    args = parser.parse_args(argv)
    try:
        argument = review.read(args.argument) if args.argument else None
        review.require(not args.argument or argument is not None, "Supply an argument object")
        result = evidence_map(review.read(args.project),
                              args.manuscript.read_text(encoding="utf-8-sig"),
                              review.read(args.notes), argument)
        if args.out:
            with args.out.open("x", encoding="utf-8", newline="") as file:
                file.write(result)
        else:
            sys.stdout.write(result)
    except (ValueError, OSError, RecursionError) as exc:
        parser.exit(1, f"Passage map error · {exc}\n")


if __name__ == "__main__":
    main()
