"""Collect citation candidates, compare local identifiers and reconcile explicit links."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import re
import sys
import unicodedata
from urllib.parse import unquote

from locations import ERRORS, LINK, anchor, csv_file, index, read_json, require, write_text

DOI = re.compile(r"(?i)(?<![\w.])10[.]\d{4,9}/[^\s\"<>|\u201c\u201d]+")
YEAR = r"(?:(?:1[5-9]|20|21)\d{2}[a-z]?|n[.]d[.](?:-[a-z])?|in press)"
DATE = re.compile(r"(?<![\w-])(" + YEAR + r")(?![\w-])")
PAGE = re.compile(
    r"(?i)(?:^|,\s*)p{1,2}[.]\s*(?:[a-z]?\d+|[ivxlcdm]+)\b"
    r"(?:\s*[-–—]\s*(?:[a-z]?\d+|[ivxlcdm]+)\b)?"
)
ENTRY = re.compile(r"^(.+?)\s+\((" + YEAR + r")(?:,[^)]*)?\)[.]?\s+(.+)$")
NAME = re.compile(r"(?:^|,\s*(?:&\s*)?)([^,]+?),\s*(?:[^\W\d_][.])", re.UNICODE)


def norm(text):
    return " ".join(re.findall(r"[^\W_]+", unicodedata.normalize("NFC", text).casefold()))


def doi_values(text):
    """Candidates only. Preserve suffix punctuation in the original record."""
    found = set()
    for match in DOI.finditer(unquote(text)):
        val = match[0].rstrip(".,;:’*")
        for opening, closing in (("(", ")"), ("[", "]"), ("{", "}")):
            while val.endswith(closing) and val.count(closing) > val.count(opening):
                val = val[:-1]
        if val.split("/", 1)[-1]:
            found.add(val.casefold())
    return found


def words(row):
    return LINK.sub(r"\1", row["text"])


def names(byline):
    family = [norm(x) for x in NAME.findall(byline)]
    return family or [norm(byline.rstrip("."))]


def apa_candidates(records):
    """Suggest, never certify, author-year matches. Keep all other uses for manual reading."""
    refs, hits = {}, []
    for at, row in records.items():
        if row["kind"] == "references" and (m := ENTRY.match(words(row))):
            refs[at] = (names(m[1]), m[2])
    for at, row in records.items():
        if row["kind"] == "references":
            continue
        text = words(row)
        for group in re.finditer(r"\(([^()\n]+)\)", text):
            for segment in group[1].split(";"):
                prior = ""
                # Page numbers can look like publication years, especially in journals
                # with continuous pagination. Keep them out of the author–year count.
                pages = PAGE.search(segment)
                for date in DATE.finditer(segment, 0, pages.start() if pages else len(segment)):
                    if (segment[date.end():].startswith(("–", "—", "/"))
                            or segment[:date.start()].endswith(("–", "—", "/"))):
                        continue
                    left = segment[:date.start()].strip(" ,")
                    if DATE.search(left):
                        cue = prior
                    elif left:
                        cue = left
                    elif segment.strip() == group[1].strip():
                        cue = text[:group.start()].strip(" ,")[-125:]
                    else:
                        cue = ""
                    if not cue or re.search(r"[=+<>]|^(\d+|n)$", cue):
                        continue
                    prior = cue
                    tag = norm(cue)
                    matched, keep = [], 0
                    for key, (authors, year) in refs.items():
                        if year != date[1]:
                            continue
                        candidates = [authors[0]]
                        if len(authors) > 1:
                            candidates = [" ".join(authors[:-1] + [last, authors[-1]]) for last in ("and", "")]
                            candidates = [" ".join(v.split()) for v in candidates]
                        if len(authors) >= 3:
                            candidates += [" ".join(authors[:i] + ["et al"]) for i in range(1, len(authors)-1)]
                        valid = [v for v in candidates if v and (tag == v or tag.endswith(" " + v))]
                        if valid:
                            matched.append(key)
                            keep = max(keep, *(len(v.split()) for v in valid))
                    if keep:
                        tokens = list(re.finditer(r"[^\W_]+", unicodedata.normalize("NFC", cue)))
                        if keep <= len(tokens):
                            cue = unicodedata.normalize("NFC", cue)[tokens[-keep].start():]
                    elif len(cue) > 72:
                        cue = "…" + cue[-72:].partition(" ")[2]
                    hits.append({"at": at, "cue": cue, "year": date[1], "matches": matched})
    return refs, hits


def check_catalog(data):
    require(isinstance(data, list), "Use a CSL-JSON array of identified works.")
    result = []
    ids = set()
    for item in data:
        require(isinstance(item, dict) and all(isinstance(item.get(k), str) and item[k].strip()
                for k in ("id", "title", "DOI")), "Each record needs a text id, title and DOI.")
        values = doi_values(item["DOI"])
        require(len(values) == 1 and norm(item["title"]) and item["id"] not in ids,
                f"Check identifier, title and DOI for {item['id']}.")
        ids.add(item["id"])
        result.append((item["id"], norm(item["title"]), next(iter(values))))
    return result


def identifiers(records, catalog, notices):
    result = []
    groups = defaultdict(list)
    for at, row in records.items():
        visible = doi_values(words(row))
        linked = set()
        for label, target in row["links"]:
            shown, dest = doi_values(label), doi_values(target)
            if shown and dest != shown:
                notices.append((at, "link", f"Displayed {label} points to {target}. Check the intended work."))
            linked.update(dest)
        values = visible | linked
        if values:
            result.append({"at": at, "displayed": sorted(visible), "targets": sorted(linked)})
        if row["kind"] != "references":
            continue
        for value in sorted(values):
            groups[value].append(at)
        text = " " + norm(DOI.sub("", words(row))) + " "
        matches = [(key, doi) for key, title, doi in catalog if " " + title + " " in text]
        if len(matches) > 1:
            notices.append((at, "catalog", "Several catalog titles occur here. Identify the version manually."))
        elif matches:
            key, expected = matches[0]
            if values != {expected}:
                notices.append((at, "catalog", f"Title matches {key}. Its recorded DOI is {expected}. Check all displayed and linked values."))
        elif values:
            for key, title, doi in catalog:
                if doi in values:
                    notices.append((at, "catalog", f"DOI corresponds to {key} but the recorded title was not found in this block."))
    for value, locs in groups.items():
        if len(locs) > 1:
            notices.append((", ".join(locs), "duplicate", f"Repeated reference DOI {value}. Check list boundaries and versions."))
    return result


def reconcile(data, records, notices):
    """Only caller-confirmed uses and entries participate in the two-way count."""
    require(isinstance(data, dict) and set(data) == {"uses", "entries"}, "Give entries and uses in the link file.")
    by_key, seen = defaultdict(lambda: {"entries": [], "uses": []}), set()
    justified, missing = [], []
    for group in ("entries", "uses"):
        require(isinstance(data[group], list), f"Give a list of {group}.")
        for row in data[group]:
            require(isinstance(row, dict) and {"at", "quote"} <= set(row) <=
                    {"at", "quote", "key", "exception", "need"}, "Use at, quote and one of key, exception or need.")
            block = anchor(row, records)
            options = set(row) - {"at", "quote"}
            require(len(options) == 1, f"Specify exactly one disposition at {row['at']}.")
            kind = next(iter(options))
            value = row[kind]
            require(isinstance(value, str) and value.strip() == value and value and "\n" not in value,
                    f"Give a non-empty {kind} at {row['at']}.")
            identity = group, block["at"], row["quote"], kind, value
            require(identity not in seen, f"Repeated occurrence at {row['at']}.")
            seen.add(identity)
            if kind == "exception":
                justified.append(dict(row, group=group))
            elif kind == "need":
                missing.append(dict(row, group=group))
                notices.append((block["at"], "open", value))
            else:
                by_key[value][group].append(row)
    for key, pair in by_key.items():
        entries, uses = pair["entries"], pair["uses"]
        if not entries:
            notices.append((", ".join(r["at"] for r in uses), "unlisted", f"{key} has no linked entry."))
        if len(entries) > 1:
            notices.append((", ".join(r["at"] for r in entries), "ambiguous", f"{key} points to multiple entries."))
        if not uses:
            notices.append((", ".join(r["at"] for r in entries), "unused", f"{key} has no linked use."))
    return {"pairs": dict(by_key), "exceptions": justified, "open": missing}


# These are reading prompts. A missing year can be legitimate on a repeat
# narrative mention, and a date in the same block does not prove support.
TEAM = re.compile(
    r"(?<![\w’'-])(?P<name>[^\W\d_]+(?:[-’'][^\W\d_]+)*)"
    r"(?P<group>\s+and\s+colleagues\b|,?\s+et\s+al\.)"
)
IMMEDIATE_DATE = re.compile(r"^\s*(?:['’]s)?\s*\((?:" + YEAR + r")(?=[,;)])")
REPORTING = re.compile(
    r"^\s+(?:also\s+)?(?:argue[ds]?|ask(?:s|ed)?|assess(?:es|ed)?|claim(?:s|ed)?|"
    r"compar(?:e[ds]?|ing)|describ(?:e[ds]?|ing)|examin(?:e[ds]?|ing)|finds?|found|"
    r"measur(?:e[ds]?|ing)|observ(?:e[ds]?|ing)|propos(?:e[ds]?|ing)|record(?:s|ed)?|"
    r"report(?:s|ed)?|show(?:s|ed)?|suggest(?:s|ed)?|test(?:s|ed)?|tim(?:e[ds]?|ing)|"
    r"us(?:e[ds]?|ing))\b"
)


def placement_queries(records, hits, joined):
    """Surface first-use locations the author-date matcher cannot see."""
    queries = []
    dated = {hit["at"] for hit in hits}
    for at, row in records.items():
        if row["kind"] not in {"text", "caption", "box", "note", "table"}:
            continue
        text = words(row)
        # A full stop before the first dated citation can leave a premise
        # unsupported. Ask about the first statement, without labeling it an error.
        first = DATE.search(text) if at in dated else None
        if first and row["kind"] == "text":
            lead = re.search(r"[^\W\d_]{3,}[.][”’\"]?\s+(?=[^\W\d_])", text[:first.start()])
            if lead and text[lead.end()].isupper():
                opener = text[:lead.end()].strip()
                queries.append({"at": at, "cue": opener, "reason": "opening",
                                "question": "Does this opening need its own citation before the first dated attribution?"})
        cited_here = set()
        for m in TEAM.finditer(text):
            cue = m[0]
            if not m["name"][0].isupper():
                continue
            tail = text[m.end():]
            if IMMEDIATE_DATE.match(tail):
                cited_here.add(cue)
            elif cue not in cited_here and REPORTING.match(tail):
                queries.append({"at": at, "cue": cue, "reason": "named team",
                                "question": "Is the work cited at the first mention, immediately after the author expression?"})
    if joined is not None:
        for key, pair in joined["pairs"].items():
            for use in pair["uses"]:
                at = use["at"]
                if at in dated or records[at]["kind"] not in {"text", "caption", "box", "table"}:
                    continue
                queries.append({"at": at, "cue": use["quote"], "reason": "mapped use",
                                "question": f"Where does the citation to {key} begin? No author–date candidate was found in this block."})
    return queries


def page_queries(records):
    """Identify possible citation pages. Only an editor can judge the reason for them."""
    queries = []
    for at, row in records.items():
        if row["kind"] not in {"text", "caption", "box", "note", "table"}:
            continue
        text = words(row)
        for group in re.finditer(r"\(([^()\n]+)\)", text):
            for segment in group[1].split(";"):
                page = PAGE.search(segment)
                if page and DATE.search(segment[:page.start()]):
                    queries.append({"at": at, "cue": segment.strip()})
    return queries


def collect(paths, style="apa", catalog=None, ledger=None):
    files, records, warnings = index(paths)
    notices = []
    values = identifiers(records, check_catalog(catalog) if catalog is not None else [], notices)
    refs, hits = apa_candidates(records) if style == "apa" else ({}, [])
    joined = reconcile(ledger, records, notices) if ledger is not None else None
    if joined is not None:
        for group, locs in (("entries", set(refs)), ("uses", {r["at"] for r in hits})):
            missing = sorted(locs - {r["at"] for r in ledger[group]})
            for at in missing:
                notices.append((at, "inventory", f"Check APA candidates outside the recorded {group}."))
    return {"files": files, "warnings": warnings, "style": style, "blocks": list(records.values()),
            "identifiers": values, "notices": notices, "reconciled": joined, "entries": refs, "candidates": hits,
            "placement": placement_queries(records, hits, joined) if style == "apa" else [],
            "citation_pages": page_queries(records) if style == "apa" else []}


def overview(result):
    lines = ["# Reference inventory", "",
             "Check the source copy before reporting an issue. Locations and candidates do not establish coverage.", ""]
    lines += [f"- {item['id']} · {item['name']}" for item in result["files"]]
    lines += ["", *result["warnings"], "", "## Items to inspect", ""]
    for at, kind, detail in result["notices"]:
        lines += [f"- {at} · {kind} · {detail}"]
    if not result["notices"]:
        lines.append("No conflicts detected by the selected mechanical checks.")
    if result["reconciled"] is not None:
        join = result["reconciled"]
        lines += ["", "## Supplied links", ""]
        for key, pair in join["pairs"].items():
            places = [", ".join(row["at"] for row in pair[k]) or "—" for k in ("entries", "uses")]
            lines.append(f"- {key} · entries {places[0]} · uses {places[1]}")
        lines += ["", f"{len(join['exceptions'])} declared exceptions and {len(join['open'])} open items.", ""]
        lines += [f"- {r['at']} · {r['group']} · {r['exception']}" for r in join["exceptions"]]
    else:
        lines += ["", "No confirmed link inventory supplied. Reconcile the two directions manually."]
    if result["style"] == "apa":
        lines += ["", "## First-use reading", "",
                  "Each non-obvious premise and each borrowing needs support where it enters. "
                  "A later reference cannot establish attribution on its own. "
                  "The prompts below require reading in context. They cannot establish coverage.", ""]
        for item in result["placement"]:
            lines.append(f"- {item['at']} · {item['cue']} — {item['question']}")
        if not result["placement"]:
            lines.append("No automatic prompts. Read the opening, transitions and unnamed claims as well.")
        if result.get("citation_pages"):
            lines += ["", "## Page numbers to check in citations", "",
                      "Use author and year alone for ordinary paraphrases. Retain required locators for "
                      "quotations, reproduced examples and explicit style instructions. Check each use "
                      "in context. These prompts do not identify APA errors.", ""]
            for item in result["citation_pages"]:
                lines.append(f"- {item['at']} · {item['cue']}")
        hits = result["candidates"]
        matched = {key for hit in hits for key in hit["matches"] if len(hit["matches"]) == 1}
        lines += ["", "## Provisional author–year matches", "",
                  f"Found {len(hits)} candidate dates and {len(result['entries'])} candidate entries.", ""]
        for hit in hits:
            matches = ", ".join(hit["matches"]) or "no candidate"
            lines += [f"- {hit['at']} · {hit['cue']} ({hit['year']}) → {matches}"]
        unused = [at for at in result["entries"] if at not in matched]
        if unused:
            lines += ["", "No unique automatic match for " + ", ".join(unused) + ". Read the actual uses."]
    return "\n".join(lines)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("documents", nargs="+", type=Path)
    p.add_argument("--style", choices=("apa", "mla", "other"), default="apa", help="apa (default) adds author–date candidates and first-use questions")
    p.add_argument("--catalog", type=Path, help="local CSL-JSON array with text id, title and DOI")
    p.add_argument("--links", type=Path, help="hand-checked entries and uses")
    p.add_argument("--out", type=Path, help="new folder for text inventory, notes and full record")
    a = p.parse_args()
    try:
        extra = [read_json(path) if path else None for path in (a.catalog, a.links)]
        require(all(path is None or obj is not None for path, obj in zip((a.catalog, a.links), extra)),
                "An input contains null instead of records.")
        result = collect(a.documents, a.style, *extra)
        report = overview(result)
        if a.out:
            a.out.mkdir(parents=True)
            write_text(a.out / "inventory.md", report)
            write_text(a.out / "inventory.json", json.dumps(result, ensure_ascii=False, indent=2))
            csv_file(a.out / "locations.csv", ("at", "file", "kind", "section", "style", "text"), result["blocks"])
            print(f"{len(result['blocks'])} blocks. Review the inventory and original files.")
        else:
            print(report)
    except ERRORS as error:
        print("Cannot build inventory. " + str(error), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
