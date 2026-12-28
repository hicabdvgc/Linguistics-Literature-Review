"""Check a supplied-literature record and produce a reproducible writing handoff."""
import argparse
import csv
import io
import json
import re
import sys
from pathlib import Path

STAGES = (1, 4, 5, 6, 7)
KINDS = "observation argument interpretation example proposal synthesis missing"
ROLES = "support qualify challenge explain define illustrate context proposal gap"
REPORT = "id citation source access status note duplicate_of locator annotation summary"
CLAIM = "id question working reports test decision retired"
FINDING = "id report study sample kind locator record author appraisal statistics reserve"
SECTION = "id question answer synthesis consequence uses"
USE = "claim finding role why"
ROOT = "scope reports working claims findings sections conclusion revision models"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def fields(obj, allowed, required, where):
    require(isinstance(obj, dict), f"{where} must be an object")
    extra = set(obj).difference(allowed.split())
    require(not extra, f"{where} has unexpected fields {sorted(extra)}")
    for key in required.split():
        require(isinstance(obj.get(key), str) and obj[key].strip(),
                f"{where} needs nonempty text in {key}")


def text_fields(obj, skip, where):
    for k, v in obj.items():
        if k not in skip.split():
            require(isinstance(v, str), f"{where}.{k} must be text")


def objects(data, group, prefix, allowed, required):
    rows = data.get(group)
    require(isinstance(rows, list) and rows, f"Supply a nonempty {group} array")
    index = {}
    for no, row in enumerate(rows, 1):
        where = f"{group}[{no}]"
        fields(row, allowed, "id " + required, where)
        key = row["id"]
        require(re.fullmatch(prefix + r"[A-Z0-9_-]+", key),
                f"{where} needs a stable {prefix} ID, found {key!r}")
        require(key not in index, f"Duplicate ID {key}")
        index[key] = row
    return index


def usable(r):
    return r["access"] == "full" and r["status"] in ("include", "context")


def issues(data):
    return [f"{r['id']} ({r['status']}, {r['access']}) — {r['note']}"
            for r in data.get("reports", [])
            if r["status"] == "pending" or
            (r["status"] in ("include", "context") and r["access"] != "full")]


def check_reports(data, stage):
    reports = objects(data, "reports", "R", REPORT, "citation source access status")
    for k, r in reports.items():
        text_fields(r, "", k)
        a, status = r["access"], r["status"]
        require(a in ("full", "partial", "abstract", "missing"), f"{k} unknown access")
        require(status in ("include", "context", "pending", "exclude", "duplicate"),
                f"{k} unknown status")
        if status != "include" or a != "full":
            fields(r, REPORT, "note", k)
        if status == "duplicate":
            target = r.get("duplicate_of")
            require(target in reports and reports[target]["status"] != "duplicate",
                    f"{k} needs a distinct canonical report")
        else:
            require(not r.get("duplicate_of"), f"{k} has a duplicate target but is distinct")
        if a == "missing" or status == "duplicate":
            require(not r.get("annotation") and not r.get("summary"),
                    f"{k} cannot supply a reading")
        elif a == "full" or r.get("annotation"):
            fields(r, REPORT, "locator annotation", k)
        if a != "full":
            require(not r.get("summary"), f"{k} cannot supply a full-work summary")
        if stage >= 6 and usable(r):
            fields(r, REPORT, "summary", k)
    return reports


def check_claims(data, stage, reports):
    fields(data, ROOT, "working", "project")
    claims = objects(data, "claims", "C", CLAIM, "question working test")
    for k, row in claims.items():
        text_fields(row, "reports retired", k)
        sources = row.get("reports")
        require(isinstance(sources, list) and all(isinstance(x, str) for x in sources),
                f"{k}.reports must be a list of report IDs")
        require(len(set(sources)) == len(sources), f"{k} repeats a report")
        for key in sources:
            require(key in reports and usable(reports[key]),
                    f"{k} relies on a missing or ineligible report {key}")
        require(type(row.get("retired", False)) is bool, f"{k}.retired must be a boolean")
        if stage >= 7 or row.get("retired"):
            fields(row, CLAIM, "decision", k)
    return claims


def check_findings(data, reports):
    findings = objects(data, "findings", "F", FINDING,
                       "report kind locator record author appraisal")
    seen = set()
    for k, row in findings.items():
        text_fields(row, "statistics", k)
        rid = row["report"]
        require(rid in reports and usable(reports[rid]), f"{k} cannot draw on {rid}")
        require(row["kind"] in KINDS.split(), f"{k} unknown kind")
        if row["kind"] == "observation":
            fields(row, FINDING, "study sample", k)
        stat = row.get("statistics", {})
        require(isinstance(stat, dict) and
                all(key.strip() and isinstance(v, str) and v.strip() for key, v in stat.items()),
                f"{k}.statistics needs named, nonempty text values")
        seen.add(rid)
    for rid, r in reports.items():
        if usable(r):
            require(rid in seen, f"{rid} has no extraction or documented missing result")
    return findings


def check_sections(data, reports, claims, findings):
    fields(data, ROOT, "conclusion revision", "project")
    sections = objects(data, "sections", "S", SECTION, "question answer synthesis consequence")
    used_f, used_c = set(), set()
    for sid, s in sections.items():
        text_fields(s, "uses", sid)
        uses = s.get("uses")
        require(isinstance(uses, list) and uses, f"{sid} needs evidence links")
        pairs = set()
        for u in uses:
            fields(u, USE, USE, sid + " link")
            f, c, role = u["finding"], u["claim"], u["role"]
            require(f in findings, f"{sid} unknown finding {f}")
            require(c in claims and not claims[c].get("retired"),
                    f"{sid} absent or retired claim {c}")
            require((f, c) not in pairs, f"{sid} repeats {f} for {c}")
            pairs.add((f, c))
            require(role in ROLES.split(), f"{sid} unknown role {role}")
            row = findings[f]
            if reports[row["report"]]["status"] == "context":
                require(role in ("context", "define"), f"{sid} overstates contextual {f}")
            if row["kind"] == "missing":
                require(role in ("gap", "context"), f"{sid} treats missing {f} as evidence")
            if row["kind"] == "proposal":
                require(role in ("proposal", "context"), f"{sid} misstates proposal {f}")
            used_f.add(f)
            used_c.add(c)
        # Bracketed evidence keys are optional, but must agree with local links.
        marked = set(re.findall(r"\[(F[0-9][A-Z0-9_-]*)\]",
                                " ".join(s[x] for x in ("answer", "synthesis", "consequence"))))
        require(marked <= {f for f, _ in pairs}, f"{sid} cites a finding outside its links")
    for fid, f in findings.items():
        held = bool(f.get("reserve", "").strip())
        require(held != (fid in used_f), f"{fid} must be used or reserved with a reason")
    for cid, row in claims.items():
        require(cid in used_c or row.get("retired"), f"{cid} is unsupported or needs retirement")


def validate(data, stage=7):
    require(stage in STAGES, "Invalid stage")
    fields(data, ROOT, "scope", "project")
    if "models" in data:
        require(isinstance(data["models"], list) and
                all(isinstance(n, str) and n.strip() for n in data["models"]),
                "models must be a list of reading notes")
    if stage >= 4:
        reports = check_reports(data, stage)
    if stage >= 5:
        claims = check_claims(data, stage, reports)
    if stage >= 6:
        findings = check_findings(data, reports)
    if stage == 7:
        check_sections(data, reports, claims, findings)


def md(parts):
    return "\n\n".join(x.strip() for x in parts if x and x.strip()) + "\n"


def table(rows, names):
    output = io.StringIO(newline="")
    writer = csv.writer(output, lineterminator="\r\n")
    writer.writerow(names.split())
    for row in rows:
        values = [row.get(k, "") for k in names.split()]
        writer.writerow([json.dumps(v, ensure_ascii=False, sort_keys=True)
                         if isinstance(v, dict) else v for v in values])
    return output.getvalue()


def pending(data):
    todo = issues(data)
    if todo:
        return "## Open coverage issues\n\n" + "\n".join("- " + x for x in todo)
    return ""


def report_label(r):
    return f"{r['id']} · {r['citation']} ({r['status']}, {r['access']})"


def ref(key):
    return f"[{key}](#{key.lower()})"


def evidence(f):
    pieces = ["### " + f["id"],
              f"{ref(f['report'])} · {f['kind']} · {f['locator']}",
              " · ".join(x for x in (f.get("study"), f.get("sample")) if x),
              f["record"]]
    if f.get("statistics"):
        pieces.append("\n".join(f"- **{k}** {v}" for k, v in f["statistics"].items()))
    pieces.extend(["**Author's reading** " + f["author"],
                   "**Appraisal** " + f["appraisal"]])
    if f.get("reserve"):
        pieces.append("**Held aside** " + f["reserve"])
    return md(pieces)


def shared_units(findings):
    """Show recorded overlaps without treating unknown IDs as independent samples."""
    lines = []
    for field in ("study", "sample"):
        index = {}
        for row in findings:
            if row.get(field):
                index.setdefault(row[field], []).append(row)
        for name, group in index.items():
            if len(group) > 1:
                labels = ", ".join(f"{x['id']} ({x['report']})" for x in group)
                lines.append(f"- **{field.title()} · {name}** {labels}")
    if lines:
        return md(["## Shared units to check",
                   "Repeated identifiers link records. Check overlap before counting independent evidence.",
                   "\n".join(lines)])
    return ""


def dossier(data, key=None):
    rs, cs, fs, ss = ({r["id"]: r for r in data[name]}
                      for name in ("reports", "claims", "findings", "sections"))
    known = set(rs) | set(cs) | set(fs) | set(ss)
    require(key is None or key in known, f"Unknown ID {key}")
    parts = ["# Writing handoff" if key is None else "# Evidence trace · " + key,
             pending(data)]
    if not key:
        parts.extend(["## Scope", data["scope"], "## Answer", data["conclusion"],
                      "## What changed", data["revision"]])
    sources, findings, claims = set(), set(), set()
    if key in rs:
        sources.add(key)
        if rs[key].get("duplicate_of"):
            sources.add(rs[key]["duplicate_of"])
        claims.update(c for c in cs if key in cs[c]["reports"])
    if key in cs:
        claims.add(key)
    if key:
        findings.update(f for f in fs if key in (f, fs[f]["report"]))
    briefs = []
    for sid, s in ss.items():
        matches = [u for u in s["uses"] if key in (None, sid, u["claim"],
                                                    u["finding"], fs[u["finding"]]["report"])]
        if not matches:
            continue
        briefs.extend([f"## {sid} · {s['question']}", s["answer"], s["synthesis"],
                       "**Consequence** " + s["consequence"]])
        links = []
        for u in matches:
            cid, fid = u["claim"], u["finding"]
            claims.add(cid)
            findings.add(fid)
            links.append(f"- {cid} · {ref(fid)} · {u['role']} · {u['why']}")
        briefs.append("\n".join(links))
    if claims:
        parts.append("## Claim decisions")
        for cid, row in cs.items():
            if cid in claims:
                prefix = "Retired · " if row.get("retired") else ""
                parts.append(f"**{prefix}{cid}** {row['decision']}")
    parts.extend(briefs)
    records = [f for fid, f in fs.items() if fid in findings]
    if records:
        parts.extend([shared_units(records), "## Evidence"])
        for f in records:
            parts.append(evidence(f))
            sources.add(f["report"])
    if sources:
        parts.append("## Sources")
        for rid, r in rs.items():
            if rid in sources:
                parts.extend(["### " + rid, r["citation"], r["source"],
                              r["status"] + " · " + r["access"], r.get("note")])
    return md(parts)


def outputs(data, stage):
    docs = {"scope.md": md(["# Review scope", data["scope"]])}
    if data.get("models"):
        docs["models.md"] = md(["# Writing models", *data["models"]])
    if stage >= 4:
        reports = data["reports"]
        docs["reports.csv"] = table(reports, "id citation source access status note duplicate_of")
        notes = ["# Annotated bibliography", pending(data)]
        for r in reports:
            if r.get("annotation"):
                notes.extend(["## " + report_label(r), r["annotation"],
                              r["locator"] + " · " + r["source"], r.get("note")])
        docs["annotations.md"] = md(notes)
    if stage >= 5:
        plan = ["# Argument", pending(data), "## Initial position or question map", data["working"]]
        for c in data["claims"]:
            title = f"## {c['id']} · {c['question']}"
            plan.extend([title, c["working"], "**Test** " + c["test"],
                         "**Starting reports** " + (", ".join(c["reports"]) or "Open question")])
            if c.get("decision") and stage >= 6:
                plan.append(("**Retired** " if c.get("retired") else "**Decision** ") + c["decision"])
        if stage == 7:
            plan.extend(["## Answer after synthesis", data["conclusion"],
                         "## Revisions", data["revision"]])
        docs["argument.md"] = md(plan)
    if stage >= 6:
        notes = ["# Whole-work summaries", pending(data)]
        for r in reports:
            if r.get("summary"):
                notes.extend(["## " + report_label(r), r["source"], r["summary"]])
        docs["findings.csv"] = table(data["findings"], FINDING)
        notes.append(shared_units(data["findings"]))
        docs["summaries.md"] = md(notes)
    if stage == 7:
        fs = {f["id"]: f for f in data["findings"]}
        sections = ["# Section briefs", pending(data)]
        links = []
        for s in data["sections"]:
            sections.extend([f"## {s['id']} · {s['question']}", s["answer"],
                             s["synthesis"], "**Consequence** " + s["consequence"]])
            for u in s["uses"]:
                f = fs[u["finding"]]
                links.append(dict(u, section=s["id"], report=f["report"], locator=f["locator"],
                                  study=f.get("study", ""), sample=f.get("sample", "")))
                sections.append(f"- {u['claim']} / {u['finding']} · {u['role']} · {u['why']}")
        docs["sections.md"] = md(sections)
        docs["links.csv"] = table(links, "section " + USE + " report locator study sample")
        docs["handoff.md"] = dossier(data)
    return docs


def unique(pairs):
    obj = {}
    for name, value in pairs:
        require(name not in obj, f"Repeated JSON field {name}")
        obj[name] = value
    return obj


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"), object_pairs_hook=unique)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path, help="Path to review.json")
    parser.add_argument("--through", type=int, choices=STAGES, default=7,
                        help="Last stage to check, default 7")
    parser.add_argument("--trace", help="Print links for one R, C, F or S ID at stage 7")
    parser.add_argument("--export", type=Path, help="Write a new directory of Markdown and CSV files")
    args = parser.parse_args(argv)
    try:
        data = read(args.record)
        validate(data, args.through)
        require(args.trace is None or args.through == 7, "Tracing needs a stage 7 record")
        trace = dossier(data, args.trace) if args.trace is not None else None
        if args.export:
            docs = outputs(data, args.through)
            args.export.mkdir(parents=True, exist_ok=False)
            for name, content in docs.items():
                with (args.export / name).open("x", encoding="utf-8", newline="") as dest:
                    dest.write(content)
            print(f"Exported {len(docs)} files to {args.export}", file=sys.stderr)
        if trace:
            print(trace, end="")
        else:
            print(f"Structural check passed through {args.through:02d}.")
            if args.through >= 4 and issues(data):
                print(pending(data))
    except (OSError, ValueError, RecursionError) as error:
        parser.exit(1, f"Review record error · {error}\n")


if __name__ == "__main__":
    for output in (sys.stdout, sys.stderr):
        if hasattr(output, "reconfigure"):
            output.reconfigure(encoding="utf-8")
    main()
