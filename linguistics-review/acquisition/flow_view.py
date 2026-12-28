"""Self-contained, locally viewable selection record. No external assets or requests."""
from collections import defaultdict
from html import escape

CSS = """
:root{--paper:#f8f8f3;--ink:#192e2c;--line:#d3dbd4;--teal:#15584e;--dim:#4e625d;--red:#91432a}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font:16px/1.55 "Segoe UI",system-ui,sans-serif}
header{background:#123d36;color:white}.bar,main{max-width:1280px;margin:auto;padding:0 clamp(18px,5vw,72px)}
.bar{display:flex;justify-content:space-between;align-items:center;padding-block:17px;font:600 19px Cambria,Georgia,serif}
.bar span,small,.label{font:650 11px/1.5 "Segoe UI",system-ui,sans-serif;letter-spacing:.12em;text-transform:uppercase}
.bar span{color:#dcece1}.label,small{color:var(--teal)}main{padding-block:35px 60px}
h1,h2,h3{font-family:Cambria,Georgia,serif;font-weight:500;line-height:1.14;margin:0}h1{font-size:clamp(32px,4vw,50px);letter-spacing:-.022em}h2{font-size:28px;margin-top:30px}h3{font-size:22px;margin:18px 0 6px}
p{margin:9px 0}.dim,.intro{color:var(--dim)}.intro{max-width:920px;margin:10px 0 22px}
.flow{display:grid;grid-template-columns:repeat(6,1fr);border:1px solid var(--line);border-top:3px solid var(--teal);background:#fffefa}
.metric{padding:17px 18px;border-right:1px solid var(--line);min-width:0}
.metric:last-child{border-right:0}.num{font:42px/1.2 Cambria,Georgia,serif;margin:4px 0;color:var(--teal)}
.metric>div:last-child{font-size:13px;color:var(--dim)}.num span{font:13px "Segoe UI",sans-serif;color:var(--red);margin-left:9px}
.pane{margin-top:14px;border:1px solid var(--line);background:#fffefa;padding:6px 19px}
.pane summary{padding:8px 0;color:var(--teal);font-weight:600}.pane table{margin-bottom:14px}
table{border-collapse:collapse;width:100%;font-size:14px}
th,td{padding:7px;text-align:left;border-bottom:1px solid var(--line);vertical-align:top}th{color:var(--dim)}
section,td,summary,.sources,article,.note,.info{overflow-wrap:anywhere}
summary,button{cursor:pointer}summary:focus-visible,button:focus-visible{outline:3px solid #be742c;outline-offset:2px}
nav{display:flex;flex-wrap:wrap;gap:7px;margin:17px 0}
.find{display:flex;align-items:center;gap:9px 15px;flex-wrap:wrap;margin:0 0 16px;color:var(--dim);font-size:14px}
.find input{min-width:0;width:min(100%,360px);border:1px solid #aebfb6;border-radius:4px;padding:8px 12px;background:white;color:var(--ink);font:inherit}
.find input:focus-visible{outline:2px solid var(--teal);outline-offset:1px}
button{border:1px solid #bac9c1;border-radius:4px;background:white;font:600 14px/1.35 "Segoe UI",sans-serif;color:var(--teal);padding:8px 14px}
button[aria-pressed=true]{background:var(--teal);color:white;border-color:var(--teal)}
button:hover{box-shadow:0 0 0 1px var(--teal)}
.item{border-top:1px solid var(--line);background:#fffefa}.item:last-child{border-bottom:1px solid var(--line)}
.item>summary{display:grid;grid-template-columns:71px 1fr auto;align-items:center;gap:16px;padding:16px 18px;list-style:none}
.item>summary:hover{background:#eff3ec}.item>summary::-webkit-details-marker{display:none}
.item summary .id{color:var(--teal);font-weight:650;font-size:14px}.id:before{content:'＋';padding-right:6px}
.item[open] .id:before{content:'−'}.citation{font:19px/1.34 Cambria,Georgia,serif}
.state{color:var(--teal);font-size:14px;font-weight:650}.warn{color:var(--red)}
.item main{padding:0}.info{padding:0 19px 17px 105px}.info p,.info li,.sources,.note{font-size:14px}
.info ol{padding-left:19px}.info li{padding:5px 0}.sources{color:var(--dim)}.note{border-left:3px solid #bc8853;background:#f5eddd;padding:10px 13px;margin-top:10px}
.meta{font-weight:600;color:var(--teal)}.labels{display:flex;flex-wrap:wrap;gap:9px 27px;margin-bottom:12px}
footer{margin-top:30px;font-size:13px;color:var(--dim)}
@media(max-width:930px){.flow{grid-template-columns:repeat(3,1fr)}.metric{border-bottom:1px solid var(--line)}}
@media(max-width:620px){.flow{grid-template-columns:repeat(2,1fr)}.bar span{display:none}.metric{padding:11px 14px}
.item>summary{grid-template-columns:65px 1fr;gap:5px 8px;padding:12px}.state{grid-column:2}.info{padding:0 15px 12px}
.pane{padding-inline:11px}.citation{font-size:18px}.num{font-size:33px}th,td{font-size:13px;padding:4px}}
@media print{nav,header,.find{display:none}main{padding:0}.item,.note,.flow{break-inside:avoid}body{background:white}}
"""

JS = r"""
const buttons=document.querySelectorAll("nav button");
const search=document.querySelector('#lookup'), matches=document.querySelector('#matches');
const fold=value=>value.normalize('NFKC').toLowerCase();
const rows=Array.from(document.querySelectorAll('.item'), row=>({
    row, tags:row.dataset.show.split(' '), text:fold(row.textContent)
}));
let category='all';
function show(){
  let count=0;
  const terms=fold(search.value.trim()).split(/\s+/);
  rows.forEach(({row,tags,text})=>{
    row.hidden=(category!=='all'&&!tags.includes(category))||!terms.every(term=>text.includes(term));
    if(!row.hidden) count++;
  });
  matches.textContent=count ? count+' of '+rows.length+' shown' : 'No matching reports';
}
search.addEventListener('input',show);
buttons.forEach(btn=>btn.addEventListener('click',()=>{
  category=btn.dataset.filter;
  buttons.forEach(other=>other.setAttribute('aria-pressed',other===btn?'true':'false'));
  show();
}));
show();
"""


def esc(value):
    return escape(str(value))


def block(rows):
    return "<table>" + "".join(
        "<tr>" + "".join(f"<{tag}>{esc(v)}</{tag}>" for v in row) + "</tr>"
        for i, row in enumerate(rows) for tag in ["th" if i == 0 else "td"]) + "</table>"


def render(project, changes=None):
    flow = project.flow()
    c = flow["counts"]
    previous = (changes or {}).get("previous_counts", {})
    unit = {"study":"Studies", "review":"Reviews", "text":"Texts", "corpus":"Corpora"}[flow["unit"]]
    title = "From records to " + unit.lower()
    name = esc(project.data.get("label", ""))
    tasks = project.unsettled()
    total = len(project.active())
    if tasks:
        intro = "Selection in progress. Check outstanding decisions, requests and source coverage below."
    else:
        intro = "Recorded decisions reconciled. Check source coverage, closed requests and eligibility before reporting."
    page = ['<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">',
            '<meta name="viewport" content="width=device-width,initial-scale=1">',
            '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; script-src \'unsafe-inline\'">',
            '<title>Literature selection</title><style>', CSS, '</style></head><body>',
            '<header><div class="bar">Linguistics Review Workflow<span>Selection record</span></div></header>',
            f'<main><div class="label">{name}</div><h1>{title}</h1><p class="intro">{intro}</p><div class="flow">']
    for label, name, detail in [
        ("Imported", "records", f"{c['duplicates']} merged as duplicates"),
        ("Screened", "screened", f"{c['screen_exclusions']} screened out"),
        ("Sought", "sought", f"{c['access_pending']} awaiting access"),
        ("Retrieved", "retrieved", f"{c['assessment_pending']} to assess"),
        ("Included", "included_reports", "Eligible reports"),
        (unit, "studies", "Distinct units")]:
        delta = ""
        if previous and previous[name] != c[name]:
            delta = f"<span>was {previous[name]}</span>"
        page.append(f'<div class="metric"><div class="label">{label}</div>'
                    f'<div class="num">{c[name]}{delta}</div><div>{detail}</div></div>')
    page.append('</div>')
    page.append('<p class="sources labels">' + "".join([
        f'<span>{c[key]} {label}</span>' for key, label in
        [("unscreened","to screen"),("to_request","to request"),("not_retrieved","unretrieved"),
         ("full_exclusions","excluded at full text"),("awaiting_classification","awaiting classification")]])
         + "</p>")
    sources = [("Run and source","Imported","Reported hits","Coverage")]
    for s in project.data["runs"]:
        sources.append((s["id"] + " · " + s["source"],project.counts[s["id"]],
                        "Unknown" if s.get("hits") is None else s["hits"],s["coverage"]))
    page.append('<details class="pane"><summary>Searches and coverage</summary>' + block(sources))
    for s in project.data["runs"]:
        page.append(f'<p class="sources"><b>{esc(s["id"])} · {esc(s["date"])} · {esc(s["platform"])}</b>'
                    f'<br>{esc(s["query"])}<br>{esc(s["fields"])} · {esc(s["limits"])} {esc(s.get("note",""))}</p>')
    page.append("</details>")
    if flow["possible_duplicates"]:
        page.append('<div class="note">Check identity before merging · '+
                    " | ".join(f"{esc(v['a'])} and {esc(v['b'])} ({esc(v['match'])})"
                               for v in flow["possible_duplicates"])+"</div>")
    if changes:
        page.append('<p class="note">Compared with the previous version · Changed reports ' +
                    esc(", ".join(changes["reports"]) or "none") + " · Access attempts updated " +
                    esc(", ".join(changes["access_updates"]) or "none") + "</p>")

    queue, events, origins = defaultdict(list), defaultdict(list), defaultdict(list)
    for item in project.queue():
        queue[item["report"]].append(item)
    for event in project.data["events"]:
        events[project.canonical[event["report"]]].append(event)
    for original, rec in project.rows.items():
        origins[project.canonical[original]].append(rec)
    groups = defaultdict(list)
    rows = []
    for rid, current in project.active().items():
        state, meta = project.status(rid), project.rows[rid]
        group = {"included":"in","excluded":"out","screened out":"out","not retrieved":"closed",
                 "awaiting classification":"closed"}.get(state,"pending")
        tags = [group] + (["queue"] if queue[rid] else [])
        for tag in tags:
            groups[tag].append(rid)
        style = "state" if group == "in" else "state warn"
        rows.append(f'<details class="item" data-show="{" ".join(tags)}">'
                    f'<summary><span class="id">{esc(rid)}</span><span class="citation">{esc(meta["citation"])}</span>'
                    f'<span class="{style}">{esc(state.capitalize())}</span></summary><div class="info">')
        rows.append('<p class="sources">Source records · ' + " | ".join(
            esc(" ".join(filter(None, (x["record"], x["id"], x["doi"], x["pmcid"])))) for x in origins[rid]) + "</p>")
        for need in queue[rid]:
            rows.append(f'<div class="note"><b>{esc(need["provider"])} · {esc(need["part"])}</b><br>'
                        f'{esc(need["next"])}<br>{esc(need["accessions"])}</div>')
        if current["full"] and current["full"].get("studies"):
            rows.append('<p class="meta">Included units · ' +
                        esc(", ".join(current["full"]["studies"])) + '</p>')
        if events[rid]:
            rows.append('<ol>')
            for e in events[rid]:
                head = [e["on"], e["by"], e["op"]]
                if e["op"] == "merge":
                    head.append(e["report"] + " → " + e["target"])
                tail = [e[k] for k in ("part","decision","result","criterion","locator","path","resolution") if e.get(k)]
                rows.append('<li><b>' + esc(" · ".join(head + tail)) + "</b><br>" + esc(e["why"]) + '</li>')
            rows.append('</ol>')
        rows.append('</div></details>')
    page.append('<h2>Report decisions</h2><p class="sources">Open a report to see its source records, requests and decision history.</p><nav aria-label="Filter reports">')
    for tag, label in [("all","All"), ("queue","Access queue"), ("pending","In progress"),
                       ("in","Included"), ("out","All exclusions"), ("closed","Unresolved at close")]:
        size = total if tag == "all" else len(groups[tag])
        if size or tag == "all":
            page.append(f'<button type="button" data-filter="{tag}" aria-pressed="{str(tag=="all").lower()}">{label} · {size}</button>')
    page.extend(['</nav><div class="find"><label for="lookup">Find in reports</label>'
                 '<input id="lookup" type="search" placeholder="ID, citation, source or decision" autocomplete="off">'
                 '<span id="matches" role="status"></span></div>', *rows])
    if not rows:
        page.append("<p>No records imported. Check the search history for coverage.</p>")
    page.append('<footer>The access filter counts reports. A report can have several requests. '
                'Merged descriptions appear with the retained report. Use the accompanying tables for export.</footer>'
                '</main><script>' + JS + '</script></body></html>')
    return "\n".join(page)
