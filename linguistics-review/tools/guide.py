"""Build an offline launcher and catalogue from the current skill definitions."""
import argparse
import json
from pathlib import Path
import shutil
import sys


HERE = Path(__file__).resolve().parent
PLUGIN = HERE.parent
SKILLS = PLUGIN / "skills"
sys.path.insert(0, str(SKILLS / "review-workflow/scripts"))

import start


def text(path):
    return path.read_text(encoding="utf-8-sig")


def write(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes((content.rstrip() + "\n").encode("utf-8"))


def skills():
    codes = ["Start", "content", "language", *[f"{i:02}" for i in range(1, 14)], "A", "B"]
    titles = ["Coordinate a review", "Academic Content", "Academic Language", "Define scope",
              "Search and select", "Collect full texts", "Annotate", "Develop an argument",
              "Extract evidence", "Synthesize by question", "Empirical section", "Narrative review",
              "Opinion article", "Systematic review", "Meta-analysis", "Meta-analysis article",
              "Content and language", "Format and references"]
    registry = dict(start.STAGES, Start="review-workflow")
    rows = []
    for code, title in zip(codes, titles, strict=True):
        name = registry[code]
        meta = text(SKILLS / name / "agents/openai.yaml")
        # The package maintains plain quoted scalar values for all interface strings.
        fields = {k.strip(): json.loads(v) for k, _, v in (s.partition(":") for s in meta.splitlines())
                  if k.strip() in {"short_description", "default_prompt"}}
        rows.append(dict(n=code, id=name, label=title, detail=fields["short_description"],
                         ask=fields["default_prompt"]))
    return rows


def plans():
    return [dict(id=key, title=label, options=[
        dict(id=source, title=start.INPUTS[source], plan=start.propose(key, source))
        for source in start.OPTIONS[key]
    ]) for key, label in start.PRODUCTS.items()]


def prepare(out):
    payload = dict(skills=skills(), products=plans())
    version = json.loads(text(PLUGIN / ".codex-plugin/plugin.json"))["version"]
    encoded = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    template = text(HERE / "guide.html.in").replace("VERSION_HERE", version)
    app = text(HERE / "guide.js").replace("DEFAULT_STYLE_HERE", json.dumps(start.DEFAULT_STYLE))
    if template.count("PAPER_DATA_HERE") != 1 or template.count("PAPER_APP_HERE") != 1:
        raise ValueError("The guide needs a data block and an application block.")
    template = template.replace("PAPER_APP_HERE", app)
    write(out / "index.html", template.replace("PAPER_DATA_HERE", encoded))
    shutil.copyfile(PLUGIN / "README.md", out / "README.md")
    shutil.copyfile(HERE / "Guide.md.in", out / "Guide.md")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    prepare(parser.parse_args().out)
