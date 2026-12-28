"""Offline reading aid for linked prose. The Markdown or text files remain authoritative."""
from html import escape
import re
from pathlib import Path

from ledger import display, interval


def h(x):
    return escape(str(x),quote=True)


def paragraph(raw, keys, documents):
    def link(match):
        text,dest = match.groups()
        if dest in documents:
            return f'<button type="button" class="doclink" data-page="{documents[dest]}">{text}</button>'
        if dest.startswith("https://"):
            return f'<a href="{dest}" rel="noreferrer">{text}</a>'
        return text
    def plain(s):
        s = h(s)
        s = re.sub(r"\[([^]\n]+)\]\(([^)\n]+)\)",link,s)
        s = re.sub(r"\*\*([^*\n]+)\*\*",r"<b>\1</b>",s)
        return re.sub(r"(?<!\*)\*([^*\n]+)\*",r"<i>\1</i>",s)
    parts = re.split(r"(\x01\d+\x02)",raw)
    out = []
    for s in parts:
        if not s.startswith("\x01"):
            out.append(plain(s))
            continue
        row = keys[int(s[1:-1])][0]
        label = row["model"]+" · "+row["field"]
        out.append(f'<button type="button" class="value" data-key="K{row["ref"]}" '
                   f'aria-controls="source" title="{h(label)}">{h(row["rendered"])}</button>')
    return "".join(out)


def page(source, records, names, tag):
    it = iter(records.keys())
    source = source.replace("\x01","").replace("\x02","")
    marked = tag.sub(lambda m: "\x01"+str(next(it))+"\x02", source)
    lines = marked.splitlines()
    text = lambda s: paragraph(s,records,names)
    out = []
    table = False
    for line in lines + [""]:
        line = line.strip()
        if line.startswith("|") and line.endswith("|"):
            if re.fullmatch(r"[|:\- ]+",line):
                continue
            cell = "td" if table else "th"
            if not table:
                out.append('<div class="wrap" tabindex="0"><table>')
                table = True
            parts = line.strip("|").split("|")
            out.append("<tr>"+"".join(f"<{cell}>{text(p.strip())}</{cell}>" for p in parts)+"</tr>")
            continue
        if table:
            out.append("</table></div>")
            table = False
        if not line:
            continue
        head = re.fullmatch(r"(#{1,4})\s+(.+)",line)
        pic = re.fullmatch(r"!\[([^]]*)\]\(\x01(\d+)\x02\)",line)
        if head:
            level = len(head[1])
            out.append(f"<h{level}>{text(head[2])}</h{level}>")
        elif pic and records[int(pic[2])][0]["field"] == "figure":
            row = records[int(pic[2])][0]
            out.append(f'<figure><img src="{h(row["rendered"])}" alt="{h(pic[1])}">'
                       f'<figcaption><button type="button" class="value" data-key="K{row["ref"]}" '
                       'aria-controls="source">Inspect figure data</button></figcaption></figure>')
        elif line.startswith("> "):
            out.append("<blockquote>"+text(line[2:])+"</blockquote>")
        else:
            out.append("<p>"+text(line)+"</p>")
    return "".join(out)


def trace(rows, data):
    r = rows[0]
    m = data["models"][r["model"]]
    c = next(x for x in data["comparisons"] if x["id"]==m["comparison"])
    name = {"i2":"I²","tau2":"τ²","q":"Cochran’s Q","ci":"95% confidence interval",
            "n":"Analyzed count","k":"Effects","df":"Degrees of freedom","se":"Standard error",
            "omit_min":"Lowest estimate after omission","omit_max":"Highest estimate after omission",
            "result":"Estimate and 95% CI","prediction":"Prediction interval","mu":"Working estimate",
            "q_p":"Q test probability","p":"Test probability","figure":"Forest plot"}.get(
                r["field"],r["field"].replace("_"," ").capitalize())
    parent = f' of {m["parent"]}' if "parent" in m else ""
    label = r["rendered"] if r["field"]!="figure" else m["id"]
    place = f'{m["id"]} · {m["role"]}{parent}'
    out = [f'<div class="label">{h(place)}</div><h3>{h(name)}</h3><div class="amount">{h(label)}</div>',
           f'<div class="meta">{h(r["unit"])} · {h(r["file"])}, line {r["line"]}</div>',
           f'<p class="question">{h(c["question"])}</p><p>{h(m["why"])}</p>']
    if "section" in c:
        out.append(f'<p class="meta">Section {h(c["section"])} · Claim {h(c["claim"])}</p>')
    if m.get("assume_r"):
        out.append('<p class="warn">Assumed correlation · '+
                   h(", ".join(f'{k} = {v}'for k,v in m["assume_r"].items()))+'</p>')
    for loc in rows:
        selected = set(loc["effects"].split())
        if loc["omitted_study"]:
            out.append(f'<p class="warn">Omitted study · {h(loc["omitted_study"])}</p>')
        items = [e for e in m["rows"] if e["id"] in selected]
        out.append(f'<h4>Contributing effects · {len(items)}</h4>')
        for e in items:
            out.append(f'<details><summary>{h(e["study"])} <span>{h(display(e["estimate"]))} '
                       f'{h(m["unit"])}</span></summary><div><p><b>{h(e["id"])} → {h(e["finding"])} → '
                       f'{h(e["report"])}</b></p><p>{h((e["citation"] or e["report"]).rstrip("."))}, {h(e["locator"])}</p>'
                       f'<p>Sample · {h(e["sample"])}</p><p>{h(e["reason"])}</p>')
            out.append('<dl>'+"".join(f'<dt>{h(k)}</dt><dd>{h(v)}</dd>' for k,v in e["raw"].items())+'</dl>')
            out.append(f'<p class="meta">{h(e["formula"])}</p></div></details>')
    if m["excluded"] or c["outside_rows"]:
        out.append('<details class="excluded"><summary>Outside this model</summary><div>')
        for e in m["excluded"]+c["outside_rows"]:
            out.append(f'<p><b>{h(e["finding"])}</b> · {h(e["reason"])}</p>')
        out.append("</div></details>")
    out.append('<div class="meta bottom">The model supplies the linked value. Check the interpretation against the study and the surrounding argument.</div>')
    return "".join(out)

CSS = """
:root{--ink:#192f42;--teal:#125c55;--soft:#516270;--egg:#f7f7f2;--rule:#d6dbda}
*{box-sizing:border-box}[hidden]{display:none!important}
body{margin:0;background:var(--egg);color:var(--ink);font:16px/1.52 "Segoe UI",sans-serif}
header{background:#162f46;color:#fff}.top,.bar,main{max-width:1300px;margin:auto;padding-inline:clamp(16px,4vw,54px)}
.top,.bar{display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap}
.top{font:700 19px Georgia,serif;padding-block:17px}.top small,.label,h4{font:650 11px/1.45 "Segoe UI",sans-serif;text-transform:uppercase;letter-spacing:.1em}
.top small{color:#bfddd6}.bar{padding-block:16px}nav{display:flex;gap:8px;flex-wrap:wrap}
a{color:var(--teal)}button,summary{cursor:pointer}button{background:none;padding:0;border:none;font:inherit;color:var(--teal)}
nav button,#close{background:white;border:1px solid #a7bdb9;border-radius:4px;font-size:14px;font-weight:600;padding:7px 12px}
nav button[aria-pressed=true]{background:var(--teal);border-color:var(--teal);color:white}
main{display:grid;grid-template-columns:minmax(0,1fr) minmax(330px,34%);gap:clamp(18px,2.8vw,44px);align-items:start;padding-bottom:80px}
article{min-width:0;background:white;border:1px solid var(--rule);padding:clamp(22px,4vw,53px);font:19px/1.64 Cambria,Georgia,serif;overflow-wrap:anywhere}
h1,h2,h3{font:400 29px/1.19 Cambria,Georgia,serif;letter-spacing:-.012em;margin:1.1em 0 .35em}
h1{font-size:clamp(31px,3.5vw,45px);margin:0 0 .55em;letter-spacing:-.026em}
article h3{font-size:23px}h1:first-child+h2,article h2:first-child{margin-top:0}
p{margin:.62em 0}.value{display:inline;padding:0 2px;line-height:1.27;text-align:inherit;background:#dcf0e7;border-bottom:1px solid #4d8272;overflow-wrap:anywhere}
.value:hover,.value[aria-pressed=true]{background:#ffdfac;color:#583713;border-bottom-color:#8f411f}
.doclink{text-decoration:underline;text-underline-offset:4px}blockquote{font-style:italic;border-left:3px solid #bc7244;margin:1em 0;padding-left:18px}
.wrap{overflow:auto;margin-block:18px}table{border-collapse:collapse;width:100%;min-width:540px;font:14px/1.5 "Segoe UI",sans-serif}
td,th{border-bottom:1px solid var(--rule);text-align:left;vertical-align:top;padding:8px}th{background:var(--egg)}
figure{margin:18px 0}img{width:100%;height:auto}figcaption{font:14px "Segoe UI",sans-serif}
aside{background:white;border:1px solid var(--rule);border-top:3px solid var(--teal);position:sticky;top:12px;max-height:calc(100vh - 24px);overflow:auto;padding:23px 24px;font-size:15px;overflow-wrap:anywhere}
.label,h4{color:var(--teal)}h4{margin:20px 0 9px}.meta{font-size:14px;color:var(--soft)}.bottom{border-top:1px solid var(--rule);margin-top:20px;padding-top:12px}
aside h3{margin-top:13px;font-size:25px}.amount{font:36px/1.13 Georgia,serif;color:var(--teal);margin-bottom:7px}
.question{border-top:1px solid var(--rule);padding-top:13px;margin-top:18px;font-weight:600}
summary{font-weight:600;padding:10px 0;color:var(--teal)}summary span{float:right;font-weight:400}
details{border-top:1px solid var(--rule)}details>div{font-size:14px;padding-bottom:12px}
.excluded summary{color:#93452d}.warn{background:#f8efe3;border-left:2px solid #b06a3a;padding:8px}
dl{display:grid;grid-template-columns:1fr 1fr;background:var(--egg);padding:9px 12px}
dt,dd{margin:0;padding:3px}dd{text-align:right;font-weight:600}#close,.back{display:none}
:focus-visible{outline:3px solid #ad5f32;outline-offset:3px}
@media(max-width:860px){.top small{display:none}main{display:block}article{font-size:18px}
aside{display:none;position:fixed;inset:auto 0 0 0;top:auto;max-height:75vh;border-radius:12px 12px 0 0;z-index:2;box-shadow:0 -10px 40px #0002}
body.open aside{display:block}#close{display:block;position:sticky;top:0;float:right;padding:5px 8px}
body.open .back{display:block;position:fixed;inset:0;background:#10283544;z-index:1}}
@media print{header,.bar,aside,.back,figcaption{display:none!important}main{display:block;padding:0}article{font-size:12pt;border:none;padding:0;display:block!important}.value{background:none;border:0;padding:0;color:inherit}}
"""
JS = """
const tabs=document.querySelectorAll(".bar button"), docs=document.querySelectorAll("article"),
buttons=[...document.querySelectorAll(".value")], cards=document.querySelectorAll(".source"),
aside=document.querySelector("aside"), closeBtn=document.querySelector("#close"), small=matchMedia("(max-width:860px)");
let last;
function select(b,show){
 if (!b) return;
 buttons.forEach(x=>x.setAttribute("aria-pressed",String(b===x)));
 cards.forEach(c=>{c.hidden=c.id!==b.dataset.key});
 last=b;
 if (show && small.matches){document.body.classList.add("open");closeBtn.focus()}
 aside.scrollTop=0;
}
function closeCard(){
 document.body.classList.remove("open");
 if(last) last.focus({preventScroll:true});
}
buttons.forEach(b=>b.addEventListener("click",()=>select(b,true)));
document.querySelectorAll("[data-page]").forEach(b=>b.addEventListener("click",()=>{
 docs.forEach(x=>x.hidden=x.id!==b.dataset.page);
 tabs.forEach(t=>t.setAttribute('aria-pressed',String(t.dataset.page===b.dataset.page)));
 const first=document.querySelector("article:not([hidden]) .value");
 if(first)select(first,false);else cards.forEach(x=>x.hidden=true);
 window.scrollTo(0,0);
}));
closeBtn.addEventListener("click",closeCard);
document.querySelector(".back").addEventListener("click",closeCard);
document.addEventListener("keydown",e=>{if(e.key==="Escape"&&document.body.classList.contains("open"))closeCard()});
select(buttons[0],false);
"""


def render(sources, locations, data, tag):
    names = {n: "D"+str(i) for i,n in enumerate(sources)}
    tabs, docs, cards = [], [], []
    for i, (name, source) in enumerate(sources.items()):
        records = {}
        for row in locations:
            if row["file"]==name:
                records.setdefault(row["ref"],[]).append(row)
        heading = Path(name).stem.replace("_", " ").replace("-", " ").strip() or name
        heading = heading[:1].upper() + heading[1:]
        tabs.append(f'<button type="button" data-page="{names[name]}" aria-pressed="{str(i==0).lower()}">{h(heading)}</button>')
        docs.append(f'<article id="{names[name]}"'+(" hidden" if i else "")+'>'+
                    page(source,records,names,tag)+'</article>')
        for key, rows in records.items():
            cards.append(f'<section class="source" id="K{key}" hidden>'+trace(rows,data)+'</section>')
    return ('<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; img-src \'self\' file:; '
            'style-src \'unsafe-inline\'; script-src \'unsafe-inline\'">'
            '<title>Reading copy · '+h(data["title"])+'</title><style>'+CSS+'</style></head><body>'
            '<header><div class="top">Linguistics Review Workflow<small>Reading copy · Evidence links</small></div></header>'
            '<div class="bar"><nav aria-label="Reading copy">'+"".join(tabs)+'</nav>'
            '<span class="meta">Select a highlighted value to inspect its sources.</span></div>'
            '<main>'+"".join(docs)+'<div class="back"></div><aside id="source" aria-label="Source details">'
            '<button type="button" id="close">Close</button>'+"".join(cards)+'</aside></main>'
            '<script>'+JS+'</script></body></html>')
