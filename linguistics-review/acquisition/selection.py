"""Prepare, resume and reconcile literature searches, full texts and selection decisions."""
import argparse
import csv
import io
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from records import candidates, check, dated, digest, expand, fields, import_runs, local, normalize, read, write
from sources import fulltext
from flow_view import render

PARTS = ("screen", "full")
BASIC = "op report on by why"
OPTIONS = {
    "merge": "target", "distinct": "target", "screen": "decision criterion votes resolution",
    "attempt": "part provider route result next", "verify": "part source path version sha256",
    "need": "part purpose next", "close": "part", "reopen": "stage",
    "full": "decision criterion locator studies votes resolution"
}


def verify_file(a, folder, origin, stamp):
    fields(a, "path source version", a["report"])
    path = local(folder, a["path"])
    size = path.stat().st_size
    check(size > 0, f"{path.name} is empty")
    if stamp:
        fmt = path.suffix.lower()
        if fmt in (".pdf", ".xml"):
            fulltext(path.read_bytes(), fmt, origin["doi"] if fmt == ".xml" and origin["doi"] else None)
        elif fmt in (".md", ".txt"):
            start = path.read_bytes()[:4096].decode("utf-8-sig", errors="replace").strip().lower()
            check(start and "<html" not in start and "<!doctype html" not in start,
                  "A sign-in page is not a full text")
        current = digest(path)
        check(a.get("sha256", current) == current, "Supplied file digest does not match")
        a["sha256"] = current
    else:
        check(a.get("sha256") == digest(path), f"{a['report']} file changed: {a['path']}")


def votes(a, choices):
    if "votes" not in a:
        return
    voters, answers = set(), set()
    check(isinstance(a["votes"], list) and a["votes"], "Supply reviewer decisions")
    for vote in a["votes"]:
        fields(vote, "by decision why", "Reviewer vote")
        name = vote["by"].strip().casefold()
        check(name not in voters, f"{a['report']} repeated reviewer")
        check(vote["decision"] in choices, "Unexpected reviewer decision")
        voters.add(name)
        answers.add(vote["decision"])
    if len(answers | {a["decision"]}) > 1:
        fields(a, "resolution", "Disagreement")


class Selection:
    def __init__(self, folder, data):
        self.folder, self.data = folder, data
        check(data["version"] == 1 and isinstance(data["events"], list), "Invalid selection record")
        self.unit = data.get("unit", "study")
        if "label" in data:
            fields(data, "label", "Project")
        check(self.unit in ("study", "text", "review", "corpus"), "Unknown synthesis unit")
        if data.get("protocol"):
            p = data["protocol"]
            check(digest(local(folder, p["path"])) == p["sha256"], "Protocol changed. Preserve the original.")
        self.rows, self.counts = expand(folder, data["runs"])
        self.canonical = {rid: rid for rid in self.rows}
        self.distinct = set()
        self.state = {rid: {"screen": None, "full": None, "attempts": defaultdict(list),
                            "files": {}, "needs": {}, "closed": {}} for rid in self.rows}
        self.holds = {}
        for i, a in enumerate(data["events"], 1):
            self.event(a, i, stamp=False)

    def apply(self, batch):
        fields(batch, "by on", "Action batch")
        check(isinstance(batch.get("events"), list) and batch["events"], "Supply a list of actions")
        for event in batch["events"]:
            a = {"on": batch["on"], "by": batch["by"], **event}
            self.event(a, len(self.data["events"]) + 1, stamp=True)
            self.data["events"].append(a)

    def event(self, a, number, stamp):
        label = f"Action {number}"
        fields(a, BASIC, label)
        dated(a["on"])
        op, rid = a["op"], a["report"]
        check(op in OPTIONS, f"{label} unknown action {op}")
        extras = set(a).difference((BASIC+" "+OPTIONS[op]).split())
        check(not extras, f"{label} unexpected fields {sorted(extras)}")
        check(rid in self.state and self.canonical[rid] == rid, f"{label} unknown or merged {rid}")
        r = self.state[rid]
        if op in ("merge", "distinct"):
            other = a.get("target")
            check(other != rid and other in self.state and self.canonical[other] == other,
                  f"{label} requires another active record")
            pair = tuple(sorted((rid, other)))
            if op == "distinct":
                self.distinct.add(pair)
            else:
                check(not r["screen"] and not r["attempts"] and not r["files"] and not r["needs"],
                      f"{label} merge only a fresh duplicate. Preserve later decisions at their stage.")
                for item, target in self.canonical.items():
                    if target == rid:
                        self.canonical[item] = other
                self.distinct = {p for p in self.distinct if rid not in p}
            return
        if op == "reopen":
            stage = a.get("stage")
            check(stage in PARTS and r[stage], f"{label} no decision to reopen")
            if stage == "screen":
                check(not r["files"] and not r["attempts"] and not r["needs"],
                      "Reassess a retrieved item at full text")
            r[stage] = None
            return
        if op == "screen":
            fields(a, "decision", label)
            choices = ("seek", "unclear", "exclude")
            check(not r["screen"] and a["decision"] in choices, f"{label} invalid or repeated screen")
            if a["decision"] == "exclude":
                fields(a, "criterion", label)
            votes(a, choices)
            r["screen"] = a
            return
        check(r["screen"] and r["screen"]["decision"] in ("seek", "unclear"),
              f"{label} send {rid} to retrieval first")
        part = a.get("part", "main")
        check(isinstance(part, str) and part.strip(), "Supply a part name")
        if op == "need":
            check(part != "main" and part not in r["needs"], f"{label} needs a new supplement name")
            fields(a, "purpose next", label)
            check(a["purpose"] in ("eligibility", "extraction"), f"{label} invalid supplement purpose")
            r["needs"][part] = a
            if a["purpose"] == "eligibility":
                r["full"] = None
            return
        check(part == "main" or part in r["needs"], f"{label} unknown part {part}")
        if op == "attempt":
            fields(a, "provider route result next", label)
            check(part not in r["files"], f"{label} a verified part is already present")
            r["attempts"][part].append(a)
            r["closed"].pop(part, None)
            if r["full"] and r["full"]["decision"] == "awaiting":
                r["full"] = None
        elif op == "close":
            check(r["attempts"].get(part) and part not in r["files"] and part not in r["closed"],
                  f"{label} closure needs an unsuccessful attempt on an outstanding item")
            r["closed"][part] = a
        elif op == "verify":
            verify_file(a, self.folder, self.rows[rid], stamp)
            current = r["files"].get(part)
            check(not current or current["sha256"] != a["sha256"], f"{label} this file was already verified")
            owner = self.holds.get(a["sha256"])
            check(not owner or owner == (rid, part), f"{label} file already assigned to {owner}")
            self.holds[a["sha256"]] = (rid, part)
            r["files"][part] = a
            r["closed"].pop(part, None)
            r["full"] = None
        elif op == "full":
            fields(a, "decision locator criterion", label)
            choices = ("include", "exclude", "unclear", "awaiting")
            decision = a["decision"]
            check("main" in r["files"] and not r["full"] and decision in choices,
                  f"{label} full-text decision needs a verified report and an open decision")
            essential = {k for k, v in r["needs"].items() if v["purpose"] == "eligibility"} - r["files"].keys()
            if decision == "awaiting":
                check(essential and essential <= r["closed"].keys(), "Close outstanding eligibility material first")
            elif decision != "unclear":
                check(not essential, f"{label} eligibility still depends on {sorted(essential)}")
            if decision == "include":
                ids = a.get("studies")
                check(isinstance(ids, list) and ids and
                      all(isinstance(k, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", k) for k in ids)
                      and len(ids) == len(set(ids)), f"{label} list distinct study IDs")
            else:
                check("studies" not in a, f"{label} assign included studies only on inclusion")
            votes(a, choices)
            r["full"] = a


    def active(self):
        return {k: r for k, r in self.state.items() if self.canonical[k] == k}

    def possible(self):
        return candidates(self.rows, self.canonical, self.distinct)

    def status(self, rid):
        r = self.state[rid]
        if self.canonical[rid] != rid:
            return "duplicate"
        if not r["screen"]:
            return "unscreened"
        if r["screen"]["decision"] == "exclude":
            return "screened out"
        if "main" in r["closed"]:
            return "not retrieved"
        if "main" not in r["files"]:
            return "access pending" if r["attempts"].get("main") else "to request"
        if not r["full"] or r["full"]["decision"] == "unclear":
            return "assessment pending"
        return {"include": "included", "exclude": "excluded", "awaiting": "awaiting classification"}[
            r["full"]["decision"]]

    def queue(self):
        result = []
        sources = {run["id"]: run["source"] for run in self.data["runs"]}
        accessions = defaultdict(list)
        for key, row in self.rows.items():
            source = sources[row["run"]]
            accessions[self.canonical[key]].append(
                f"{source} · {row['id'] or row['record']} ({row['record']})"
                if row["id"] else f"{source} · {row['record']}")
        for rid, r in self.active().items():
            if not r["screen"] or r["screen"]["decision"] == "exclude":
                continue
            for part in ["main", *r["needs"]]:
                if part in r["files"] or part in r["closed"]:
                    continue
                meta = self.rows[rid]
                attempts = r["attempts"].get(part, [])
                last = (attempts or [{}])[-1]
                result.append(dict(provider=last.get("provider", "Unassigned"), report=rid,
                    part=part, purpose=r["needs"].get(part, {}).get("purpose", "eligibility"),
                    citation=meta["citation"], doi=meta["doi"], pmcid=meta["pmcid"],
                    accessions=" | ".join(accessions[rid]),
                    routes=" | ".join(f"{x['on']} {x['route']} ({x['result']})" for x in attempts),
                    next=last.get("next", r["needs"].get(part, {}).get("next", "Locate the full report."))))
        return sorted(result, key=lambda x: (x["provider"], x["report"], x["part"]))

    def counts_for(self, ids):
        counts = Counter(self.status(rid) for rid in ids)
        canonical = len(ids) - counts["duplicate"]
        screened = canonical - counts["unscreened"]
        sought = screened - counts["screened out"] - counts["to request"]
        received = sought - counts["access pending"] - counts["not retrieved"]
        assessed = received - counts["assessment pending"]
        check(assessed == sum(counts[k] for k in ("included", "excluded", "awaiting classification")),
              "Selection counts do not reconcile")
        return dict(records=len(ids), duplicates=counts["duplicate"], unscreened=counts["unscreened"],
                    screened=screened, screen_exclusions=counts["screened out"], to_request=counts["to request"],
                    sought=sought, access_pending=counts["access pending"], not_retrieved=counts["not retrieved"],
                    retrieved=received, assessment_pending=counts["assessment pending"], assessed=assessed,
                    awaiting_classification=counts["awaiting classification"], full_exclusions=counts["excluded"],
                    included_reports=counts["included"])

    def flow(self):
        by_route = defaultdict(list)
        runs = {r["id"]:r["kind"] for r in self.data["runs"]}
        for rid, row in self.rows.items():
            by_route[runs[row["run"]]].append(rid)
        outcomes, studies = Counter(), defaultdict(list)
        for rid, r in self.active().items():
            if self.status(rid) == "excluded":
                outcomes[r["full"]["criterion"]] += 1
            if self.status(rid) == "included":
                for key in r["full"]["studies"]:
                    studies[key].append(rid)
        total = self.counts_for(list(self.rows))
        check(total["full_exclusions"] == sum(outcomes.values()), "Exclusions do not balance")
        total["studies"] = len(studies)
        return dict(unit=self.unit, counts=total, routes={k:self.counts_for(v) for k, v in by_route.items()},
                    exclusion_reasons=dict(outcomes), reports_by_study=dict(studies),
                    source_coverage={r["id"]:r["coverage"] for r in self.data["runs"]},
                    possible_duplicates=self.possible(), pending_files=len(self.queue()))

    def unsettled(self):
        outstanding = [rid for rid in self.active() if self.status(rid) in
                       ("unscreened", "to request", "access pending", "assessment pending")]
        if self.possible():
            outstanding.append("identity checks")
        if self.queue():
            outstanding.append("access queue")
        if any(s["coverage"] == "partial" for s in self.data["runs"]):
            outstanding.append("partial exports")
        return outstanding

    def outstanding_summary(self):
        tasks = self.unsettled()
        reports = [v for v in tasks if v.startswith("R")]
        if len(reports) <= 12:
            return ", ".join(tasks)
        others = [v for v in tasks if not v.startswith("R")]
        return ", ".join([f"{len(reports)} reports (first 5 · {', '.join(reports[:5])})", *others])

    def link_review(self, review):
        """Check the boundary with a synthesis record. Its own validator handles internal links."""
        linked = {r["id"]:r for r in review["reports"]}
        check(len(linked) == len(review["reports"]), "Repeated review report ID")
        included = {r for r in self.active() if self.status(r) == "included"}
        marked = {k for k, r in linked.items() if r["status"] == "include"}
        check(included == marked, f"Inclusion has changed. Revisit {sorted(included ^ marked)}")
        for rid in included:
            r, meta = linked[rid], self.rows[rid]
            check(r["access"] == "full", f"Check the file for {rid}")
            text = r["citation"] + " " + r["source"]
            check((meta["doi"] and meta["doi"] in text.lower())
                  or (meta["title"] and normalize(meta["title"]) in normalize(text))
                  or meta["citation"] == r["citation"], f"{rid} citation identity differs")
        for f in review.get("findings", []):
            rid = f["report"]
            if rid in self.state:
                check(rid in included, f"Unselected report {rid} supplied {f['id']}")
                if f.get("study") and (self.unit == "study" or f["kind"] == "observation"):
                    check(f["study"] in self.state[rid]["full"]["studies"], f"{rid} study mismatch for {f['id']}")

    def handoff(self):
        reports = []
        for rid, r in self.active().items():
            state, meta = self.status(rid), self.rows[rid]
            if state in ("screened out", "unscreened", "excluded"):
                continue
            main = r["files"].get("main")
            note = state
            if r["full"] and r["full"].get("studies"):
                note += f" · {self.unit} IDs " + ", ".join(r["full"]["studies"])
            if r["closed"]:
                note += " · " + " | ".join(f"{part}: {act['why']}" for part, act in r["closed"].items())
            if missing := set(r["needs"]) - r["files"].keys() - r["closed"].keys():
                note += " · outstanding " + ", ".join(sorted(missing))
            reports.append(dict(id=rid, citation=meta["citation"],
                 source=main["path"] if main else meta["doi"] or meta["record"],
                 access="full" if main else "abstract" if meta["abstract"] else "missing",
                 status="include" if state == "included" else "pending", note=note))
        return {"reports": reports}


    def snapshot(self, rid):
        if rid not in self.state:
            return None
        r = self.state[rid]
        return (self.canonical[rid], self.status(rid), self.rows[rid], r["screen"], r["full"],
                {k:v["sha256"] for k,v in r["files"].items()}, r["needs"], r["closed"])

    def changed(self, previous, review=None):
        ids = {rid for rid in set(self.rows) | set(previous.rows)
               if self.snapshot(rid) != previous.snapshot(rid)}
        attempts = {rid for rid in set(self.rows) | set(previous.rows)
                    if self.state.get(rid, {}).get("attempts", {}) !=
                    previous.state.get(rid, {}).get("attempts", {})}
        changed = dict(reports=sorted(ids), access_updates=sorted(attempts),
                       previous_counts=previous.flow()["counts"])
        if review:
            fs = {f["id"] for f in review["findings"] if f["report"] in ids}
            sections = [s for s in review["sections"] if any(u["finding"] in fs for u in s["uses"])]
            changed.update(findings=sorted(fs), sections=[s["id"] for s in sections],
                           claims=sorted({u["claim"] for s in sections for u in s["uses"] if u["finding"] in fs}))
        changed["action"] = ("Revisit selection, related reports, summaries, section comparisons, claims, "
                             "estimates, counts, manuscript and citations for affected questions. Map new "
                             "reports by meaning even if they have no prior links.")
        return changed

    def summary(self):
        data = self.flow()
        items = ["# Selection flow", ""]
        if self.data.get("label"):
            items.extend([self.data["label"], ""])
        open_tasks = self.outstanding_summary()
        items += ["Work outstanding · " + open_tasks if open_tasks else
                  "Recorded decisions reconciled. Inspect source coverage and unretrieved material.", ""]
        items += ["| Unit and stage | Count |","|---|---:|"]
        labels = ["Records imported", "Duplicate records merged", "Records awaiting screening",
                  "Records screened", "Records excluded on screening", "Reports still to request",
                  "Reports sought", "Reports with access pending", "Reports closed without retrieval",
                  "Reports obtained", "Reports still to assess", "Reports assessed",
                  "Reports awaiting classification after assessment", "Reports excluded at full text",
                  "Reports included", "Distinct studies included" if self.unit == "study"
                  else f"Distinct units included ({self.unit})"]
        for name, number in zip(labels, data["counts"].values()):
            items.append(f"| {name} | {number} |")
        items.extend(["", "## Primary reasons for full-text exclusions", ""])
        items.extend([f"- {k} · {v}" for k, v in data["exclusion_reasons"].items()] or ["None recorded."])
        items.extend(["", "## Search coverage", ""])
        for s in self.data["runs"]:
            hits = s.get("hits")
            coverage = "1 hit" if hits == 1 else f"{hits if hits is not None else 'unknown'} hits"
            items.append(f"- {s['id']} · {s['source']} · {s['coverage']} · {self.counts[s['id']]} imported"
                         f" · {coverage}. {s.get('note','')}".rstrip())
        items.extend(["", "## Closed access requests", ""])
        items.extend([f"- {rid} · {p} · {ev['why']}" for rid, r in self.active().items()
                      for p, ev in r["closed"].items()] or ["None recorded."])
        items += ["", f"## Reports by {self.unit}", ""]
        items.extend([f"- {key} · {', '.join(ids)}" for key, ids in data["reports_by_study"].items()]
                     or ["No units included yet."])
        return "\n".join(items) + "\n"

    def export(self, target, changes=None):
        def table(fields, rows):
            buf = io.StringIO(newline="")
            writer = csv.DictWriter(buf, fieldnames=fields.split(), extrasaction="ignore", lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
            return buf.getvalue()

        def as_json(obj):
            return json.dumps(obj, indent=2, ensure_ascii=False) + "\n"

        flow = self.flow()
        ledger, reports, files, decisions, links = [], [], [], [], []
        for rid, meta in self.rows.items():
            state = self.status(rid)
            ledger.append(dict(meta, report=self.canonical[rid], original=rid, state=state))
        for rid, r in self.active().items():
            summary = dict(self.rows[rid], report=rid, state=self.status(rid))
            screen, full = r["screen"] or {}, r["full"] or {}
            reports.append(dict(summary, screen=screen.get("decision"), full=full.get("decision"),
                           studies=" | ".join(full.get("studies", [])),
                           primary=full.get("criterion", screen.get("criterion") if screen.get("decision") == "exclude" else ""),
                           locator=full.get("locator"), reason=full.get("why", screen.get("why"))))
            for part, item in r["files"].items():
                files.append(dict(item, part=part))
            for key in full.get("studies", []):
                links.append(dict(study=key, report=rid, citation=summary["citation"]))
        for i, a in enumerate(self.data["events"], 1):
            row = dict(a, sequence=i)
            for k in ("votes", "studies"):
                if k in a:
                    row[k] = json.dumps(a[k], ensure_ascii=False)
            decisions.append(row)
        runs = [dict(s, imported=self.counts[s["id"]]) for s in self.data["runs"]]
        docs = {
            "searches.csv": table("id kind source platform date query fields limits hits imported coverage file note", runs),
            "records.csv": table("record original report state run id title authors year venue doi pmcid url abstract citation", ledger),
            "identity-checks.csv": table("a b match", flow["possible_duplicates"]),
            "reports.csv": table("report state citation doi screen full primary reason locator studies", reports),
            "decisions.csv": table("sequence on by report op target decision criterion locator why studies votes resolution "
                                   "part purpose provider route result next path source version sha256 stage", decisions),
            "files.csv": table("report part path sha256 source version on by why", files),
            "access-queue.csv": table("provider report part purpose citation doi pmcid accessions routes next", self.queue()),
            "study-links.csv": table("study report citation", links),
            "flow.json": as_json(flow),
            "flow.md": self.summary(),
            "flow.html": render(self, changes),
            "annotation-input.json": as_json(self.handoff())
        }
        if changes:
            docs["changes.json"] = as_json(changes)
        target.mkdir(parents=True, exist_ok=False)
        for filename, body in docs.items():
            with (target / filename).open("x", newline="", encoding="utf-8") as out:
                out.write(body)


def load(path):
    return Selection(path.parent.resolve(), read(path))


def main(argv=None):
    app = argparse.ArgumentParser(description=__doc__)
    commands = app.add_subparsers(dest="command", required=True)
    p = commands.add_parser("prepare", help="Index original exports in order")
    p.add_argument("searches", type=Path, nargs="+", help="One or more JSON arrays of search runs")
    p.add_argument("--protocol", type=Path, help="Original protocol inside this project")
    p.add_argument("--label", help="Short project name for the local selection views")
    p.add_argument("--unit", choices=("study", "text", "review", "corpus"),
                   help="Unit counted in addition to reports. Default is study.")
    p.add_argument("--base", type=Path, help="Append runs to a previous selection file")
    p.add_argument("--out", type=Path, required=True)
    p = commands.add_parser("apply", help="Apply the next batch of decisions to a new version")
    p.add_argument("record", type=Path)
    p.add_argument("actions", type=Path)
    p.add_argument("--out", type=Path, required=True)
    p = commands.add_parser("check", help="Reconcile records, retrieval and outcomes")
    p.add_argument("record", type=Path)
    p.add_argument("--export", type=Path, help="New output directory")
    p.add_argument("--settled", action="store_true", help="Fail on open decisions, requests or partial exports")
    p.add_argument("--review", type=Path, help="Check included IDs, identities and study links against review.json")
    p.add_argument("--previous", type=Path, help="Find affected reports since this version")
    p.add_argument("--prior-review", type=Path, help="Locate affected findings and sections in the older review")
    a = app.parse_args(argv)
    try:
        if a.command == "prepare":
            folder = a.out.parent.resolve()
            if a.base:
                check(folder == a.base.parent.resolve() and not a.protocol and not a.unit and not a.label,
                      "Append in the same folder and retain the original protocol.")
                data = load(a.base).data
            else:
                data = dict(version=1, unit=a.unit or "study", runs=[], events=[])
                if a.label:
                    data["label"] = a.label
                if a.protocol:
                    rel = a.protocol.resolve().relative_to(folder).as_posix()
                    data["protocol"] = dict(path=rel, sha256=digest(local(folder, rel)))
            data["runs"].extend(import_runs(folder, a.searches))
            project = Selection(folder, data)
            write(a.out, project.data)
        elif a.command == "apply":
            project = load(a.record)
            check(project.folder == a.out.parent.resolve(), "Keep versions in the same project folder.")
            project.apply(read(a.actions))
            write(a.out, project.data)
        else:
            project = load(a.record)
            if a.review:
                project.link_review(read(a.review))
            changes = None
            check(not a.prior_review or a.previous, "Use --prior-review with --previous")
            if a.previous:
                changes = project.changed(load(a.previous), read(a.prior_review) if a.prior_review else None)
                print(json.dumps(changes, ensure_ascii=False))
            if a.export:
                project.export(a.export, changes)
            if a.settled:
                outstanding = project.outstanding_summary()
                check(not outstanding, "Open items: " + outstanding)
        print(project.summary())
    except (OSError, ValueError, KeyError, TypeError, AttributeError, LookupError, csv.Error) as exc:
        app.exit(1, f"Selection error · {exc}\n")


if __name__ == "__main__":
    main()
