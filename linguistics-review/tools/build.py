"""Build the local marketplace and self-contained skills from this source tree (Python 3.10+)."""
import argparse
from html.parser import HTMLParser
import json
from pathlib import Path
import posixpath
import re
import subprocess
import sys
import tempfile
from urllib.parse import unquote, urlsplit
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"
NAME = "linguistics-review"
COORDINATOR = "review-workflow"
SCOPE = "skills/review-scope/scripts/review.py"
ANALYST, META = "review-meta-analysis", "write-meta-analysis"
SYSTEMATIC = "write-systematic-review"
CONTENT, FORMAT = "check-review-content", "check-review-references"
BRIEFS = {"review-annotate", "review-argument", "review-extract", "review-synthesize"}
ATTRIBUTION = "skills/academic-content/references/attribution.md"
VOICE = "skills/academic-language/references/voice.md"
SYNTHESIS = "skills/academic-content/references/synthesis.md"
MARKET = {
    "name": NAME + "-local",
    "interface": {"displayName": "Linguistics Review Workflow"},
    "plugins": [{"name": NAME, "source": {"source": "local", "path": "./" + NAME},
                 "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"},
                 "category": "Education & Research"}]
}


def members(folder):
    for path in sorted(folder.rglob("*")):
        rel = path.relative_to(folder)
        if any(p.startswith(".") or p == "__pycache__" for p in rel.parts):
            continue
        if path.is_symlink():
            raise ValueError(f"Package a real file instead of a link: {rel}")
        if path.is_file() and path.suffix.lower() not in {".tmp", ".pyc", ".pyo", ".bak"}:
            yield rel.as_posix(), path.read_bytes()


def payload():
    items = {key: (ROOT / key).read_bytes() for key in (".codex-plugin/plugin.json", "README.md")}
    for group in ("skills", "acquisition", "writing", "quantitative", "audit", "tools"):
        for key, data in members(ROOT / group):
            path = Path(key)
            if (path.suffix.casefold() not in {".md", ".py", ".yaml", ".r", ".txt", ".in", ".js"}
                    or any(part.casefold() in {"tests", "fixtures", "trials", "examples", "example", "seminars"}
                           for part in (*path.parts[:-1], path.stem))
                    or path.name.startswith("test_")):
                raise ValueError(f"Unexpected source material: {key}")
            items[group + "/" + key] = data
    return items


def destination(name, key):
    """Choose the path of a maintained resource in a single-skill distribution."""
    prefix = f"skills/{name}/"
    if key.startswith(prefix):
        return key[len(prefix):]
    writer = name.startswith("write-")
    if name == COORDINATOR:
        if not key.startswith(("skills/", "writing/", "quantitative/", "audit/", "acquisition/")):
            return None
        if key.endswith("/agents/openai.yaml"):
            return None
        return "references/toolkit/" + key.replace("/SKILL.md", "/guide.md")
    if (writer or name == CONTENT) and key.startswith(("skills/academic-content/", "skills/academic-language/")):
        if key.endswith("/agents/openai.yaml"):
            return None
        return "references/writing/" + key[len("skills/"):].replace("/SKILL.md", "/guide.md")
    if name in {"review-argument", "review-synthesize"} and key == SYNTHESIS:
        return "references/synthesis.md"
    if (name in BRIEFS and key in {ATTRIBUTION, VOICE}) or (name == FORMAT and key == ATTRIBUTION):
        return "references/" + Path(key).name
    if writer and key.startswith("writing/"):
        return "references/" + key
    if name in {SYSTEMATIC, "review-search-select", "review-collect"} and key.startswith("acquisition/"):
        return "references/" + key
    if name in {CONTENT, FORMAT} and key.startswith("audit/"):
        if name != CONTENT or not key.startswith("audit/inventory."):
            return "references/" + key
    if name in {ANALYST, META} and key.startswith("quantitative/"):
        if name == ANALYST and key.endswith(("/reader.py", "/manuscript.py", "/results.md")):
            return None
        if name == META and key.endswith("/paired-tasks.R"):
            return None
        return "references/" + key
    return None


def relocate(text, key, paths):
    """Recalculate links between resources, including files in different directories."""
    def rewrite(match):
        link = match[1]
        if link.startswith(("#", "https://")):
            return match[0]
        address, sep, anchor = link.partition("#")
        old = posixpath.normpath(posixpath.join(posixpath.dirname(key), unquote(address)))
        if old not in paths:
            raise ValueError(f"Missing dependency {link} of {key}")
        new = posixpath.relpath(paths[old], posixpath.dirname(paths[key]) or ".")
        return "](" + new + sep + anchor + ")"
    return re.sub(r"\]\(([^)]+)\)", rewrite, text)


def portable(name, source):
    paths = {key: target for key in source if (target := destination(name, key))}
    if len(set(paths.values())) != len(paths):
        raise ValueError(f"Two resources share the same path in {name}")
    items = {}
    for key, path in paths.items():
        data = source[key]
        if path == "agents/openai.yaml":
            data = data.replace(("$" + NAME + ":").encode(), b"$")
        if path.endswith(".md"):
            text = data.decode("utf-8-sig")
            if key.endswith("/SKILL.md") and path.endswith("/guide.md"):
                text = text.split("---", 2)[2].lstrip()
            text = relocate(text, key, paths)
            if name == ANALYST and path == "references/dependence.md":
                text = text.replace("../../../quantitative/", "quantitative/")
            data = text.encode("utf-8")
        items[path] = data
    if name.startswith("write-"):
        items["references/writing/review.py"] = source[SCOPE]
    if name in {ANALYST, META}:
        items["references/quantitative/review.py"] = source[SCOPE]
    if [p for p in items if Path(p).name == "SKILL.md"] != ["SKILL.md"]:
        raise ValueError(f"Unexpected entry points in {name}")
    return items


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = []

    def handle_starttag(self, tag, attrs):
        self.urls.extend(value for key, value in attrs if key in {"href", "src", "poster"} and value)


def verify(items):
    for path, blob in items.items():
        if path.endswith(".html"):
            doc = Links()
            doc.feed(blob.decode("utf-8-sig"))
            doc.close()
            links = doc.urls
        elif path.endswith(".md"):
            links = re.findall(r"\]\(([^)]+)\)", blob.decode("utf-8-sig"))
        else:
            continue
        for link in links:
            parsed = urlsplit(link)
            if parsed.scheme in {"http", "https", "data"} or link.startswith("#"):
                continue
            target = posixpath.normpath(posixpath.join(posixpath.dirname(path), unquote(parsed.path)))
            if target not in items:
                raise ValueError(f"Unresolved {link} in {path}")


def archive(path, items):
    with zipfile.ZipFile(path, "x") as z:
        for key, data in sorted(items.items()):
            entry = zipfile.ZipInfo(key, (2026, 12, 27, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            z.writestr(entry, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    with zipfile.ZipFile(path) as z:
        if z.testzip() is not None:
            raise ValueError(f"Unusable archive {path}")


def assemble(out, complete):
    source = payload()
    verify(source)
    manifest = json.loads(source[".codex-plugin/plugin.json"])
    if manifest["name"] != NAME or manifest["skills"] != "./skills/":
        raise ValueError("Check the package name and skill directory.")
    names = sorted(f.parent.name for f in SKILLS.glob("*/SKILL.md"))
    if len(names) != 18 or COORDINATOR not in names:
        raise ValueError("Expected two writing skills, thirteen review stages, two checks and the coordinator.")
    releases = {}
    for name in names:
        if f"${NAME}:{name} ".encode() not in source[f"skills/{name}/agents/openai.yaml"]:
            raise ValueError(f"Check the qualified prompt for {name}")
        bundle = portable(name, source)
        verify(bundle)
        releases[name] = {name + "/" + k: v for k, v in bundle.items()}
    main = {NAME + "/" + k: v for k, v in source.items()}
    # Keep the introduction visible before installation and in the installed plugin.
    main["README.md"] = source["README.md"]
    main[".agents/plugins/marketplace.json"] = (json.dumps(MARKET, indent=2) + "\n").encode()
    verify(main)
    (out / "standalone").mkdir()
    archive(out / (NAME + ".zip"), main)
    for name, items in releases.items():
        archive(out / "standalone" / (name + ".zip"), items)
    if complete:
        subprocess.run([sys.executable, "-B", "-X", "utf8", str(ROOT / "tools/guide.py"),
                        "--out", str(out)], check=True)
        edition = {**main, **dict(members(out))}
        verify(edition)
        archive(out / f"{NAME}-{manifest['version']}-complete.zip", edition)
    return len(releases)


def build(out, complete=False):
    out = Path(out).resolve()
    if out.exists() or out.is_relative_to(ROOT):
        raise ValueError("Use a new directory outside the plugin source tree.")
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent, prefix="review-build-") as work:
        staging = Path(work) / "release"
        staging.mkdir()
        count = assemble(staging, complete)
        if out.exists():
            raise FileExistsError(out)
        staging.rename(out)
    return count


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path, help="A fresh output directory outside this plugin")
    parser.add_argument("--complete", action="store_true", help="Include the offline launcher and setup guide")
    args = parser.parse_args()
    print("Skills packaged:", build(args.out, args.complete))
