"""Prepare a proposed review or writing project. No research is run or marked complete."""
import argparse
import json
from pathlib import Path
import sys


# Stages recur when a decision changes. Each occurrence has its own identifier.
STAGES = {
    "01": "review-scope", "02": "review-search-select", "03": "review-collect",
    "04": "review-annotate", "05": "review-argument", "06": "review-extract",
    "07": "review-synthesize", "08": "write-review-section", "09": "write-narrative-review",
    "10": "write-opinion-piece", "11": "write-systematic-review",
    "12": "review-meta-analysis", "13": "write-meta-analysis",
    "content": "academic-content", "language": "academic-language",
    "A": "check-review-content", "B": "check-review-references",
}

# The guide uses the same routes as the command line.
WRITERS = {
    "section": ("08", "Literature section of an empirical study",
                "Motivate the host study's actual design. Leave the research question open."),
    "narrative": ("09", "Narrative review",
                  "Build one thesis from distinct claims. Draft the reasoning that joins studies within each category and explains how the claims support the answer."),
    "opinion": ("10", "Opinion article",
                "Defend a specific change in judgment and consider the strongest competing view."),
    "systematic": ("11", "Systematic review without pooling",
                   "Reconcile the selection, appraisal, narrative synthesis, tables and reporting record."),
    "meta": ("13", "Meta-analysis article",
             "Explain the verified estimates, uncertainty, robustness and unpooled evidence by question."),
}
PRODUCTS = {k: v[1] for k, v in WRITERS.items()}
PRODUCTS.update({
    "analysis": "Quantitative analysis only",
    "content": "Academic Content only",
    "language": "Academic Language only",
    "passage": "Academic passage with both writing passes",
    "claims": "Check content and language",
    "references": "Check format and references",
    "audit": "Run both manuscript checks",
})
INPUTS = {
    "topic": "A topic or question",
    "collection": "A supplied collection of works",
    "screened": "Eligible reports and selection records",
    "findings": "Extracted evidence and appraisal",
    "briefs": "Tested section briefs and supporting evidence",
    "models": "Existing models and supporting evidence",
    "draft": "A draft for revision",
    "notes": "Completed analysis and notes",
    "outline": "An established argument or outline",
    "supported": "A manuscript and supporting files",
    "alone": "The manuscript alone",
}
OPTIONS = {
    "analysis": ("findings", "models"),
    "content": ("notes", "draft"),
    "language": ("draft", "outline"),
    "passage": ("notes", "draft"),
    "claims": ("supported", "alone"),
    "references": ("supported", "alone"),
    "audit": ("supported", "alone"),
}
for name in WRITERS:
    OPTIONS[name] = ("topic", "collection", "screened", "findings") + (
        ("models",) if name == "meta" else ("briefs",)
    ) + ("draft",)

DEFAULT_STYLE = ("Reviews default to APA 7. Use author and year alone for paraphrases. Keep pages in "
                 "the evidence notes and retain required locators for quotations or reproduced examples.")


# A step carries a scholarly decision, even when a file has yet to be supplied.
TASKS = {
    "scope": ("01", "Define the contribution, readers, comparison, format and eligibility rules."),
    "screen": ("02", "Search and screen records. Retain strategies, dates, exports and decisions."),
    "collect": ("03", "Verify copies, versions and supplements. Keep missing reports in the access queue."),
    "eligible": ("02", "Decide full-text eligibility. Connect reports to studies and shared observations."),
    "annotate": ("04", "Annotate the eligible works with locations, coverage and proposed uses."),
    "questions": ("05", "Propose an argument to test or preserve open protocol questions and alternatives."),
    "extract": ("06", "Read and appraise the works. Preserve forms, units, conditions and contrary evidence."),
    "compare": ("07", "Relate findings within each category. Draft what they jointly establish and why. Identify which evidence can be combined."),
    "estimate": ("12", "Analyze compatible comparisons. Verify direction, dependence and uncertainty."),
    "verify": ("12", "Reproduce existing estimates from the inputs. Identify any model needing revision."),
    "interpret": ("07", "Verify each estimate's basis and interpret it alongside evidence outside that model."),
    "answer": ("05", "Retest the central answer. State each supporting claim, its grounds, and why the claims together warrant the conclusion."),
    "structure": ("content", "Defensive writing is forbidden. Draft from the claims and their grounds. Exclude objections to claims the passage never makes. Keep the reasoning within and between categories in the actual prose. Cite every non-obvious premise and borrowing at first use."),
    "prose": ("language", "Preserve the inferences that connect studies to claims and claims to the thesis. Use formal academic prose in complete, clear sentences. Remove defensive writing, conversational framing, dispensable sentences and reader commands. Keep citations with their claims."),
    "claims": ("A", "Recover the argument from the manuscript alone. Check what each category establishes across studies and how the claims warrant the thesis. Reject defensive writing anywhere, even in a clause or note. Test attribution, register and the purpose of each sentence and paragraph."),
    "references": ("B", "Find uncited uses and late attributions before matching names, dates and entries. Check the rendered format."),
}


def propose(product, material=None, project=None, style=None):
    """Return an editable manifest in status.py format, with no assumed completed work."""
    if product not in PRODUCTS:
        raise ValueError("Choose a supported product.")
    if material is None:
        material = OPTIONS[product][0]
    if material not in OPTIONS[product]:
        raise ValueError(f"{product} accepts: " + ", ".join(OPTIONS[product]))
    title = project if project is not None else PRODUCTS[product]
    if not isinstance(title, str) or not title.strip() or len(title.splitlines()) != 1:
        raise ValueError("Give a project title on one line.")
    if style is not None and (not isinstance(style, str) or not style.strip() or len(style.splitlines()) != 1):
        raise ValueError("Give one style or venue on one line, or omit --style for the default.")
    instruction = DEFAULT_STYLE if style is None else f"The assigned style is {style.strip()}."
    steps = []

    def add(key, task=None, after=None):
        stage, note = TASKS[key] if task is None else task
        if after is None:
            after = [steps[-1]["id"]] if steps else []
        if key in ("design", "assemble", "references") or (not steps and product != "analysis"):
            note += " " + instruction
        steps.append(dict(id=key, stage=stage, after=list(after), files=[], state="planned", note=note))

    def series(*keys):
        for key in keys:
            add(key)

    if product in WRITERS:
        stage, label, purpose = WRITERS[product]
        if material == "topic":
            series("scope", "screen", "collect", "eligible")
        elif material == "collection":
            series("scope", "collect", "eligible")
        if material in {"topic", "collection", "screened"}:
            series("annotate", "questions", "extract")
        if material in {"topic", "collection", "screened", "findings"}:
            add("compare")
            if product == "meta":
                series("estimate", "interpret")
            add("answer")
        elif material == "models":
            series("interpret", "answer")
        elif material == "draft":
            add("compare", ("07", "Reconstruct the comparisons within each category from the draft and supplied evidence. Recover missing joint inferences. Preserve the actual protocol, evidence and existing analyses."))
            add("answer")
        add("design", (stage, purpose + " Defensive writing is forbidden in every part of the manuscript. Use the genre skill and assign distinct Content and Language subagents in sequence when permitted. Inspect their work before assembly. Record actual roles and decisions separately from the manuscript."))
        series("structure", "prose")
        add("assemble", (stage, "Assemble the formal manuscript. Locate each joint inference in the body and verify the thesis against the claims. Check citations at first use. Reject defensive writing, including any added in revision. Give both checks the same version."))
        add("claims", after=["assemble"])
        add("references", after=["assemble"])
    elif product == "analysis":
        add("verify" if material == "models" else "estimate")
    elif product in {"content", "language", "passage"}:
        if product != "language":
            add("structure")
        if product != "content":
            add("prose")
    else:
        if product != "references":
            add("claims", after=[])
        if product != "claims":
            add("references", after=[])
    endpoint = PRODUCTS[product] + " · " + INPUTS[material]
    return dict(project=title.strip(), deliverable=endpoint, steps=steps)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("product", nargs="?", choices=PRODUCTS)
    parser.add_argument("--from", dest="material", choices=INPUTS, help="Existing material")
    parser.add_argument("--project", help="Short project title")
    parser.add_argument("--style", help="Assigned review style or journal override. Reviews default to APA 7.")
    parser.add_argument("--out", type=Path, help="New directory for project.json. Omit to print the plan.")
    parser.add_argument("--list", action="store_true", help="List products and accepted starting points")
    args = parser.parse_args()
    if args.list:
        for key, label in PRODUCTS.items():
            print(f"{key} · {label} — " + ", ".join(OPTIONS[key]))
        return 0
    if not args.product:
        parser.error("Give a product or use --list.")
    try:
        plan = propose(args.product, args.material, args.project, args.style)
        text = json.dumps(plan, ensure_ascii=False, indent=2)
        if args.out:
            args.out.mkdir(parents=True, exist_ok=False)
            with (args.out / "project.json").open("x", encoding="utf-8", newline="\n") as stream:
                stream.write(text + "\n")
            print(f"{len(plan['steps'])} steps proposed in {args.out / 'project.json'}")
        else:
            print(text)
    except (OSError, ValueError) as exc:
        print(f"Cannot create project. {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
