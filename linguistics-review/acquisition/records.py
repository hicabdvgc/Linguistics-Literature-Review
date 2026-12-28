"""Read and preserve bibliographic exports for the review selection record."""
import csv
import hashlib
import io
import json
import re
import unicodedata
from datetime import date
from pathlib import Path


def check(test, message):
    if not test:
        raise ValueError(message)


def distinct(pairs):
    result = {}
    for k, v in pairs:
        check(k not in result, f"Repeated key {k}")
        result[k] = v
    return result


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"), object_pairs_hook=distinct)


def write(path, data):
    with Path(path).open("x", encoding="utf-8", newline="") as f:
        f.write(json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def fields(obj, keys, where):
    check(isinstance(obj, dict), f"{where} must be an object")
    for k in keys.split():
        check(isinstance(obj.get(k), str) and obj[k].strip(), f"{where} needs {k}")


def dated(value):
    check(isinstance(value, str) and re.fullmatch(r"\d{4}-\d\d-\d\d", value),
          "Use dates in YYYY-MM-DD form")
    return date.fromisoformat(value)


def local(folder, path):
    file = (folder / path).resolve()
    check(file.is_relative_to(folder.resolve()) and file.is_file(), f"Missing or outside project: {path}")
    return file


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 256), b""):
            h.update(block)
    return h.hexdigest()


def normalize(value):
    return " ".join(re.findall(r"\w+", unicodedata.normalize("NFKC", value).casefold()))


def doi(value):
    return re.sub(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)", "", value.strip().lower()).strip()


ALIASES = {
    "id": ("id", "accession number", "record id", "ut", "eid", "pmid"),
    "title": ("title", "article title", "document title", "ti"),
    "authors": ("authors", "author", "author full names", "au"),
    "year": ("year", "publication year", "pubyear", "py"),
    "doi": ("doi", "di", "digital object identifier"),
    "venue": ("venue", "source title", "journal", "publication title", "so"),
    "abstract": ("abstract", "abstract note", "ab"),
    "url": ("url", "link", "uri"),
    "pmcid": ("pmcid", "pmc id"),
    "citation": ("citation", "reference")
}


def delimited(text, delimiter, mapping):
    reader = csv.DictReader(io.StringIO(text, newline=""), delimiter=delimiter)
    names = reader.fieldnames or []
    names = [normalize(n) for n in names]
    check("title" in mapping or set(ALIASES["title"]).intersection(names),
          "No title column. Supply the run's columns mapping.")
    check(len(names) == len(set(names)), "Repeated column name")
    check(isinstance(mapping, dict) and set(mapping) <= ALIASES.keys()
          and all(normalize(n) in names for n in mapping.values()), "Invalid columns mapping")
    for raw in reader:
        check(None not in raw and None not in raw.values(), f"Incorrect columns at line {reader.line_num}")
        row = {normalize(k): v.strip() for k, v in raw.items()}
        yield {key: row[normalize(mapping[key])] if key in mapping else
               next((row[n] for n in candidates if row.get(n)), "")
               for key, candidates in ALIASES.items()}


def ris(text):
    record = {}
    tag = None
    for line in text.splitlines():
        if not line.strip():
            continue
        m = re.match(r"^([A-Z0-9]{2})\s*-\s?(.*)", line)
        if not m:
            check(tag is not None and line[0].isspace(), "Malformed RIS line")
            record[tag][-1] += " " + line.strip()
            continue
        tag, value = m.groups()
        if tag == "ER":
            check("TY" in record, "RIS record without TY")
            def pick(*keys):
                return next((record[k] for k in keys if record.get(k)), [])
            def one(*keys):
                return (pick(*keys) or [""])[0]
            year = one("PY", "Y1", "DA")
            yield dict(id=one("AN", "ID"), title=one("TI", "T1", "CT"),
                       authors=" | ".join(pick("AU", "A1")), year=year[:4], doi=one("DO"),
                       venue=one("JO", "JF", "T2", "JA"), abstract=" ".join(pick("AB", "N2")),
                       url=one("UR", "L1"), pmcid="", citation="")
            record, tag = {}, None
        else:
            check(tag != "TY" or not record, "Unclosed RIS record")
            record.setdefault(tag, []).append(value.strip())
    check(not record, "RIS export ended before ER")


def records(path, run):
    text = path.read_text(encoding=run.get("encoding", "utf-8-sig"))
    suffix = path.suffix.lower()
    if suffix == ".ris":
        rows = ris(text)
    else:
        check(suffix in {".csv", ".tsv"}, "Expected CSV, TSV or RIS")
        rows = delimited(text, "\t" if suffix == ".tsv" else ",", run.get("columns", {}))
    for i, row in enumerate(rows, 1):
        row["doi"] = doi(row["doi"])
        check(row["title"] or row["doi"] or row["id"], f"{run['id']}.{i} has no usable identity")
        row["citation"] = row["citation"] or " ".join(x.strip().rstrip(".") + "."
            for x in (row["authors"], row["year"], row["title"], row["venue"]) if x)
        row["citation"] = row["citation"] or row["doi"] or row["id"]
        row["record"] = f"{run['id']}.{i}"
        row["run"] = run["id"]
        yield row


def import_runs(folder, manifests):
    for manifest in manifests:
        raw = read(manifest)
        check(isinstance(raw, list) and raw, "Supply a JSON list of searches")
        for spec in raw:
            row = dict(spec)
            check("digests" not in row, "Supply the original search log for a new run")
            row["digests"] = {}

            def capture(item):
                full = (manifest.parent / item).resolve()
                rel = full.relative_to(folder.resolve()).as_posix()
                row["digests"][rel] = digest(local(folder, rel))
                return rel

            if row.get("file"):
                row["file"] = capture(row["file"])
            row["archive"] = [capture(p) for p in row.get("archive", [])]
            yield row


def expand(folder, runs):
    ids, result, counts = set(), {}, {}
    for run in runs:
        fields(run, "id kind source platform date query fields limits coverage", "Search run")
        key, status, hits = run["id"], run["coverage"], run.get("hits")
        check(re.fullmatch(r"Q[A-Z0-9_-]+", key) and key not in ids, f"Invalid or repeated run {key}")
        ids.add(key)
        check(run["kind"] in ("database", "register", "other", "supplied"), f"{key} unknown route")
        check(status in ("complete", "partial", "unavailable", "unknown"), f"{key} invalid coverage")
        check(hits is None or type(hits) is int and hits >= 0, f"{key} invalid hit count")
        if run["date"] != "unknown":
            dated(run["date"])
        else:
            check(status in ("unknown", "unavailable"), f"{key} missing date")
        if status != "complete":
            fields(run, "note", key)
        if status == "unavailable":
            check(hits is None and not run.get("file"), f"{key} inaccessible source has no known count")
        else:
            fields(run, "file", key)
        paths = list(run.get("archive", [])) + ([run["file"]] if run.get("file") else [])
        check(set(paths) == set(run["digests"]), f"{key} missing file fingerprints")
        for path in paths:
            check(digest(local(folder, path)) == run["digests"][path], f"{key} export changed: {path}")
        n = 0
        assign = run.get("assign", {})
        check(isinstance(assign, dict), f"{key} needs an object mapping row numbers to report IDs")
        reserved = set(assign.values())
        check(len(reserved) == len(assign) and all(isinstance(k, str) and
              re.fullmatch(r"R[A-Z0-9_-]+", k) for k in reserved), f"{key} invalid report IDs")
        serial = len(result) + 1
        if run.get("file"):
            for n, row in enumerate(records(local(folder, run["file"]), run), 1):
                while f"R{serial:02}" in reserved or f"R{serial:02}" in result:
                    serial += 1
                rid = assign.get(str(n), f"R{serial:02}")
                check(rid not in result, f"Repeated report ID {rid}")
                result[rid] = row
        check(all(s.isdigit() and str(int(s)) == s and 1 <= int(s) <= n for s in assign),
              f"{key} assigned an ID to a missing row")
        check(status != "complete" or hits == n,
              f"{key} has {n} imported records and {hits} reported hits. Reconcile or mark partial.")
        counts[key] = n
    return result, counts


def candidates(sources, canonical, distinct_pairs):
    """Only flag matches. Shared data, titles and even DOI strings require judgment."""
    lookup, pairs = {}, {}
    for rid, row in sources.items():
        main = canonical[rid]
        for kind, value in (("DOI", row["doi"]), ("title", normalize(row["title"])),
                            ("PMCID", row["pmcid"].lower())):
            if not value:
                continue
            group = lookup.setdefault((kind, value), set())
            for other in group:
                pair = tuple(sorted((main, other)))
                if other != main and pair not in distinct_pairs:
                    pairs.setdefault(pair, set()).add(kind)
            group.add(main)
    return [{"a": a, "b": b, "match": ", ".join(sorted(keys))}
            for (a, b), keys in sorted(pairs.items())]
