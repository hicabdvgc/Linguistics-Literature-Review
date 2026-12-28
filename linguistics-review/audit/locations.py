"""Read local files as addressable text for an audit. No modifications or network calls."""
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET
import zipfile


def require(test, message):
    if not test:
        raise ValueError(message)


def read_json(path):
    def unique(entries):
        data = {}
        for key, value in entries:
            require(key not in data, f"Repeated key {key!r} in {path.name}.")
            data[key] = value
        return data
    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)


def write_text(path, text):
    with path.open("xb") as output:
        output.write((text.rstrip() + "\n").encode("utf-8"))


def csv_file(path, fields, rows):
    with path.open("x", newline="", encoding="utf-8-sig") as output:
        w = csv.writer(output, lineterminator="\n")
        w.writerow(fields)
        for row in rows:
            cells = [str(row.get(key, "")) for key in fields]
            w.writerow(["'" + c if c.lstrip().startswith(("=", "+", "-", "@")) else c for c in cells])


def compact(text):
    return " ".join(text.split())


def anchor(row, records):
    """Reject stale or ambiguous locations within a block. Accept normalized spacing only."""
    loc, excerpt = row.get("at"), row.get("quote")
    require(isinstance(loc, str) and loc in records, f"Location absent from this copy: {loc!r}")
    require(isinstance(excerpt, str) and compact(excerpt), f"Missing quote at {loc}.")
    block = compact(records[loc]["text"])
    value = compact(excerpt)
    require(block.find(value) >= 0 and block.find(value) == block.rfind(value),
            f"Use a current, distinctive quote at {loc}: {excerpt[:85]!r}")
    return records[loc]


REF = re.compile(r"(?i)(?:references(?: cited)?|bibliography|works (?:cited|consulted)|literature cited|références|obras citadas|参考文献)\s*[:：]?")
STOP = re.compile(r"(?i)(?:appendix|appendices|supplement(?:ary materials?)?|notes|acknowledg[e]?ments?|author contributions?|declarations?)\b.*")
LINK = re.compile(r"\[([^\]\n]*)\]\(([^()\s]+(?:\([^()\s]*\)[^()\s]*)*)\)")
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
MC = "{http://schemas.openxmlformats.org/markup-compatibility/2006}"


def plain(raw, warnings):
    fence = ""
    for n, line in enumerate(raw.decode("utf-8-sig").splitlines(), 1):
        line = line.strip()
        mark = re.match(r"^(`{3,}|~{3,})", line)
        if fence:
            if line.startswith(fence) and not line[len(fence):].strip():
                fence = ""
            continue
        if mark:
            fence = mark[1]
            warnings.add("Fenced material omitted. Check code, examples and glosses in the original.")
            continue
        if not line:
            continue
        style = re.match(r"^(#{1,6})\s+", line)
        kind = ("heading" if style else "table" if line.startswith("|")
                else "note" if re.match(r"\[\^[^]]+\]:", line) else "text")
        if re.search(r"!\[|<img\b", line, re.I):
            warnings.add("Inspect images and their credits separately.")
        yield f"L{n}", kind, line, LINK.findall(line), ""


def visible(element):
    skip = {W + "del", W + "moveFrom", W + "txbxContent", MC + "Fallback"}
    if element.tag in skip:
        return ""
    if element.tag == W + "t":
        return element.text or ""
    if element.tag in (W + "tab", W + "br", W + "cr"):
        return " "
    return "".join(visible(child) for child in element)


def word(raw, warnings):
    warnings.add("Word text and direct links only. Check layout, floating objects, fields and revisions in the source and rendering.")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        names = set(z.namelist())
        require("word/document.xml" in names, "Missing Word main document.")
        parts = ["document", "footnotes", "endnotes"]
        parts += sorted(Path(n).stem for n in names if re.fullmatch(r"word/(header|footer)\d+\.xml", n))
        if "word/comments.xml" in names:
            warnings.add("Comments are present. They are outside the visible citation count.")
        cited_notes = {"footnotes": set(), "endnotes": set()}
        available = {"footnotes": set(), "endnotes": set()}
        for part in parts:
            xml = f"word/{part}.xml"
            if xml not in names:
                continue
            tree = ET.fromstring(z.read(xml))
            target_map = {}
            rel = f"word/_rels/{part}.xml.rels"
            if rel in names:
                target_map = {item.get("Id"): item.get("Target", "") for item in ET.fromstring(z.read(rel))}
            parent = {child: item for item in tree.iter() for child in item}
            table_number = {t: i for i, t in enumerate(tree.iter(W + "tbl"), 1)}
            counters = {}
            if part == "document":
                for cat in cited_notes:
                    for ref in tree.iter(W + cat[:-1] + "Reference"):
                        node = ref
                        while node in parent and node.tag not in (W + "del", W + "moveFrom", MC + "Fallback"):
                            node = parent[node]
                        if node is tree:
                            cited_notes[cat].add(ref.get(W + "id", "?"))
            if any(x.tag in (W + "ins", W + "del", W + "moveFrom", W + "moveTo") for x in tree.iter()):
                warnings.add("Tracked changes present. Text omits deleted runs and includes insertions. Verify the chosen revision state.")
            if any(x.tag in (W + "instrText", W + "fldSimple", W + "altChunk", W + "drawing", W + "object") for x in tree.iter()):
                warnings.add("Embedded fields or objects present. Check displayed values, captions and targets manually.")
            for p in tree.iter(W + "p"):
                ancestors = {}
                node = p
                while node in parent:
                    node = parent[node]
                    ancestors.setdefault(node.tag, node)
                if any(tag in ancestors for tag in (W + "del", W + "moveFrom", MC + "Fallback")):
                    continue
                prefix, kind = "", "text"
                if part in ("footnotes", "endnotes"):
                    note = ancestors.get(W + part[:-1])
                    if note is None or note.get(W + "type", "normal") != "normal":
                        continue
                    uid = note.get(W + "id", "?")
                    if uid not in cited_notes[part]:
                        warnings.add(f"Unattached {part[:-1]} {uid} omitted. Inspect the note references.")
                        continue
                    if visible(p).strip():
                        available[part].add(uid)
                    prefix, kind = ("F" if part == "footnotes" else "E") + uid + ".", "note"
                elif part != "document":
                    prefix, kind = part + ".", "running"
                style = p.find(W + "pPr/" + W + "pStyle")
                style = style.get(W + "val", "") if style is not None else ""
                if W + "tc" in ancestors and W + "tr" in ancestors and W + "tbl" in ancestors:
                    t, row, cell = (ancestors[W + k] for k in ("tbl", "tr", "tc"))
                    r = [v for v in t.iter(W + "tr")].index(row) + 1
                    c = [v for v in row.iter(W + "tc")].index(cell) + 1
                    prefix += f"T{table_number[t]}.R{r}.C{c}."
                    kind = "table"
                elif W + "txbxContent" in ancestors:
                    prefix += "Box."
                    kind = "box"
                elif kind == "text" and style.lower().startswith("heading"):
                    kind = "heading"
                elif kind == "text" and style.lower() == "caption":
                    kind = "caption"
                counters[prefix] = counters.get(prefix, 0) + 1
                text = visible(p).strip()
                if not text:
                    continue
                links = []
                for link in p.iter(W + "hyperlink"):
                    n = link
                    while n in parent and n.tag not in (W + "p", W + "del", W + "moveFrom", MC + "Fallback"):
                        n = parent[n]
                    if n is p:
                        links.append((visible(link), target_map.get(link.get(R + "id"), "#" + link.get(W + "anchor", ""))))
                yield prefix + "P" + str(counters[prefix]), kind, text, links, style
        for part, expected in cited_notes.items():
            for uid in expected - available[part]:
                warnings.add(f"Missing or unreadable {part[:-1]} {uid}. Inspect the original.")


def index(paths):
    """Use document order, original line numbers and structural Word paragraph addresses."""
    files, records, warnings = [], {}, []
    require(len(paths) and len({p.resolve() for p in paths}) == len(paths), "Give distinct documents in reading order.")
    for i, path in enumerate(paths, 1):
        file_id = f"D{i}"
        raw = path.read_bytes()
        files.append({"id": file_id, "name": path.name, "sha256": sha256(raw).hexdigest()})
        notes = set()
        ext = path.suffix.casefold()
        require(ext in (".md", ".markdown", ".txt", ".docx"), f"Supply Markdown, UTF-8 text or DOCX: {path.name}")
        reader = word if ext == ".docx" else plain
        heading, refs = "", False
        for address, kind, text, links, style in reader(raw, notes):
            loc = file_id + ":" + address
            title = re.sub(r"^#{1,6}\s+", "", text).strip("*_ ").rstrip("#").strip()
            if kind in ("text", "heading") and (kind == "heading" or REF.fullmatch(title)
                                                  or (refs and STOP.fullmatch(title) and len(title) < 100)):
                heading, refs = title, bool(REF.fullmatch(title))
                kind = "heading"
            zone = "references" if refs and kind == "text" else kind
            require(loc not in records, "Repeated location " + loc)
            records[loc] = {"at": loc, "file": path.name, "kind": zone, "section": heading,
                            "style": style, "text": text, "links": links}
        require(any(k.startswith(file_id + ":") for k in records), f"No supported text found in {path.name}.")
        warnings += [f"{file_id} · " + w for w in sorted(notes)]
    return files, records, warnings


ERRORS = (OSError, ValueError, zipfile.BadZipFile, ET.ParseError, RuntimeError, NotImplementedError)
