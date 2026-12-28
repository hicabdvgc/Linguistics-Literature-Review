"""Capture a bounded bibliographic search or a public full text. Python 3.9+."""
import argparse
import csv
import hashlib
import html
import ipaddress
import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from xml.etree import ElementTree as ET

EPMC = "https://www.ebi.ac.uk/europepmc/webservices/rest/"
CROSSREF = "https://api.crossref.org/works"
COLUMNS = "id title authors year doi venue abstract url pmcid".split()
AGENT = "ReviewWorkflow/0.3 (literature review metadata and authorized full texts)"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def public_url(url):
    part = urlsplit(url)
    require(part.scheme == "https" and part.hostname and not part.username and not part.password,
            "Use an HTTPS address without credentials.")
    try:
        addr = ipaddress.ip_address(part.hostname)
    except ValueError:
        require("." in part.hostname and not part.hostname.endswith((".local", ".localhost")),
                "Use a public scholarly service.")
    else:
        require(addr.is_global, "Use a public scholarly service.")
    return url


class Redirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return super().redirect_request(req, fp, code, msg, headers, public_url(newurl))


def get(url, limit):
    req = Request(public_url(url), headers={"User-Agent": AGENT, "Accept-Encoding": "identity"})
    try:
        with build_opener(Redirect).open(req, timeout=35) as response:
            require(response.status == 200, f"Unexpected status {response.status}")
            data = response.read(limit + 1)
            require(0 < len(data) <= limit, "Response empty or exceeds the size limit.")
            return data
    except HTTPError as exc:
        hint = {401: "Use the provider's sign-in page.", 403: "Check provider access.",
                429: "Rate limited. Respect Retry-After before trying again."}
        raise ValueError(f"HTTP {exc.code}. " + hint.get(exc.code, "Check the public endpoint.")) from None
    except (URLError, TimeoutError, OSError) as exc:
        raise ValueError(f"Could not reach the provider ({type(exc).__name__}).") from None


def clean(value):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", str(value or ""))).split())


def first(items):
    return items[0] if items else ""


def row(item, source):
    if source == "epmc":
        values = [str(item.get("source", "")) + ":" + str(item.get("id", "")),
                  item.get("title"), item.get("authorString"), item.get("pubYear"), item.get("doi"),
                  item.get("journalTitle") or item.get("journalInfo", {}).get("journal", {}).get("title"),
                  item.get("abstractText"), "", item.get("pmcid")]
    else:
        auth = " | ".join(p.get("name") or " ".join([p.get("given", ""), p.get("family", "")])
                          for p in item.get("author", []))
        date = first((item.get("published") or item.get("issued") or {}).get("date-parts"))
        values = [item.get("DOI"), first(item.get("title")), auth, first(date), item.get("DOI"),
                  first(item.get("container-title")), item.get("abstract"), item.get("URL"), ""]
    result = dict(zip(COLUMNS, map(clean, values)))
    if not result["url"] and result["doi"]:
        result["url"] = "https://doi.org/" + result["doi"]
    if not result["title"]:
        require(result["doi"] or result["id"].strip(":"), "An untitled record needs an identifier.")
        result["title"] = "[Title unavailable] " + (result["doi"] or result["id"])
    return result


def page_request(a, cursor):
    if a.service == "epmc":
        return EPMC + "search?" + urlencode(dict(query=a.query, format="json", resultType="core",
                                                   cursorMark=cursor, pageSize=a.rows))
    params = {a.field: a.query, "rows": a.rows, "cursor": cursor}
    if a.filter:
        params["filter"] = a.filter
    return CROSSREF + "?" + urlencode(params)


def page_meta(raw, service):
    data = json.loads(raw)
    if service == "epmc":
        return data["hitCount"], data["resultList"]["result"], data.get("nextCursorMark")
    m = data["message"]
    return m["total-results"], m["items"], m.get("next-cursor")


def search(a, transport=get):
    require(1 <= a.rows <= 1000 and 1 <= a.pages, "Set a positive page count and 1 to 1000 rows.")
    require(re.fullmatch(r"Q[A-Z0-9_-]+", a.id), "Choose a stable run ID such as Q01.")
    require(a.query.strip(), "Supply the search expression.")
    require(a.service == "crossref" or not (a.filter or a.field),
            "Express Europe PMC filters and fields within its query.")
    if a.service == "crossref":
        a.field = a.field or "query.bibliographic"
    date = datetime.now(timezone.utc).date().isoformat()
    a.folder.mkdir(parents=True, exist_ok=False)
    cursor, hits, count, archive, complete = "*", None, 0, [], False
    reason = "The requested page ceiling was reached."
    seen = set()
    path = a.folder / "records.csv"
    with path.open("x", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        for number in range(1, a.pages + 1):
            try:
                if number > 1:
                    time.sleep(1)
                raw = transport(page_request(a, cursor), 48 * 1024 * 1024)
                total, items, nxt = page_meta(raw, a.service)
                require(type(total) is int and total >= 0 and isinstance(items, list),
                        "Unexpected result format.")
                name = f"page-{number:04}.json"
                (a.folder / name).write_bytes(raw)
                archive.append(name)
                if hits is None:
                    hits = total
                require(total == hits, "The result count changed during retrieval.")
                rows = [row(it, a.service) for it in items]
                keys = [r["id"] or (r["title"], r["year"]) for r in rows]
                require(not set(keys).intersection(seen), "A previous page recurred in this search.")
                seen.update(keys)
                writer.writerows(rows)
                count += len(rows)
                if count == hits:
                    complete, reason = True, "All returned records captured."
                    break
                if count > hits or not nxt or len(items) < a.rows:
                    reason = "The returned pages and reported total do not reconcile."
                    break
                cursor = nxt
            except (ValueError, KeyError, TypeError, AttributeError, IndexError) as exc:
                reason = str(exc) if type(exc) is ValueError else "Unrecognized metadata response."
                break
    name = "Europe PMC" if a.service == "epmc" else "Crossref"
    run = dict(id=a.id, kind="database", source=name, platform=name + " REST API",
               date=date, query=a.query, fields=a.field or "In query or provider default",
               limits=a.filter or "No additional filters", hits=hits,
               coverage="complete" if complete else ("partial" if hits is not None else "unavailable"),
               note=f"{reason} Page size {a.rows}, ceiling {a.pages} pages.", archive=archive)
    if hits is not None:
        run["file"] = path.name
    (a.folder / "searches.json").write_text(json.dumps([run], ensure_ascii=False, indent=2) + "\n",
                                            encoding="utf-8")
    print(f"{a.id} · {run['coverage']} · {count} rows · {hits} reported. {reason}")
    return 0 if complete else 2


def fulltext(data, suffix, doi=None):
    beginning = data.lstrip()[:1024].lower()
    require(b"<html" not in beginning and b"<!doctype html" not in beginning,
            "HTML returned. Check the provider page for sign-in or an error.")
    if suffix == ".pdf":
        require(data.startswith(b"%PDF-") and b"%%EOF" in data[-4096:],
                "Not a complete PDF container. Inspect the provider response.")
        require(not doi, "Automatic DOI comparison is for JATS XML. Inspect PDF title pages.")
        return "PDF container"
    require(suffix == ".xml", "Save a PDF or a JATS XML article.")
    try:
        root = ET.fromstring(data)
    except ET.ParseError:
        raise ValueError("Malformed full-text XML.") from None
    for elem in root.iter():
        elem.tag = elem.tag.split("}")[-1]
    body = root.find("body")
    require(root.tag == "article" and body is not None and "".join(body.itertext()).strip(),
            "An article body is missing.")
    meta = root.find("./front/article-meta")
    require(meta is not None, "No article metadata.")
    ids = [x.text.strip().lower() for x in meta.findall("article-id")
           if x.get("pub-id-type") == "doi" and x.text]
    if doi:
        require(doi.strip().lower() in ids, "The article DOI does not match the requested report.")
    title = meta.find("./title-group/article-title")
    require(title is not None, "No article title.")
    return " ".join("".join(title.itertext()).split())


def fetch(a, transport=get):
    require(not a.output.exists(), "Choose a new filename.")
    url = (EPMC + a.address + "/fullTextXML" if re.fullmatch("PMC[0-9]+", a.address)
           else a.address)
    data = transport(url, 96 * 1024 * 1024)
    desc = fulltext(data, a.output.suffix.lower(), a.doi)
    a.output.parent.mkdir(parents=True, exist_ok=True)
    with a.output.open("xb") as f:
        f.write(data)
    print(f"{desc}\nSHA-256 {hashlib.sha256(data).hexdigest()}\nCheck identity and completeness before verification.")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("search", help="Save a new search directory and importable searches.json")
    p.add_argument("service", choices=("epmc", "crossref"))
    p.add_argument("query")
    p.add_argument("folder", type=Path)
    p.add_argument("--id", default="Q01")
    p.add_argument("--rows", type=int, default=100)
    p.add_argument("--pages", type=int, default=1, help="Upper bound. A partial run is flagged.")
    p.add_argument("--field", choices=("query.title", "query.bibliographic", "query.author", "query"))
    p.add_argument("--filter", help="Crossref filter expression")
    p = sub.add_parser("fetch", help="Download one public full text without user credentials")
    p.add_argument("address", help="Public HTTPS URL or open Europe PMC article ID, e.g. PMC8319465")
    p.add_argument("output", type=Path)
    p.add_argument("--doi", help="Require this DOI in a JATS XML article")
    a = parser.parse_args(argv)
    try:
        return search(a) if a.command == "search" else fetch(a)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"Source error · {exc}\n")


if __name__ == "__main__":
    sys.exit(main())
