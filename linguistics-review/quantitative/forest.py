"""Self-contained forest plots and a local, filterable inspection view."""
from html import escape
import math
import textwrap

from ledger import display, interval


def esc(value):
    return escape(str(value), quote=True)


def fmt(row):
    return f"{display(row['estimate'])}  {interval(row)}"


def axis(model):
    values = [v for r in [model["result"], *model["rows"]]
              for v in (r["low"], r["high"], r.get("pred_low"), r.get("pred_high")) if v is not None]
    ratio = model["metric"] in ("log_or", "log_rr")
    corr = model["metric"] == "r"
    if ratio:
        values = list(map(math.log, values))
    low, high = min([0]+values), max([0]+values)
    width = (high - low) or 1
    base = 10**math.floor(math.log10(width/4))
    step = next(i*base for i in (1, 2, 2.5, 5, 10, 20) if i*base >= width/5)
    low = math.floor((low - width*.045) / step)*step
    high = math.ceil((high + width*.045) / step)*step
    if corr:
        low, high = max(-1.0, low), min(1.0, high)
    def pos(x):
        return 275 + 427*(x-low)/(high-low)
    def xcoord(value):
        return pos(math.log(value) if ratio else value)
    ticks = []
    places = max(0, min(8, 1 - math.floor(math.log10(step))))
    for i in range(math.ceil(low/step-1e-9), math.floor(high/step+1e-9)+1):
        value = i*step
        if ratio and abs(value) > 700:
            continue
        number = math.exp(value) if ratio else value
        if ratio:
            label = f"{number:.4g}"
        else:
            label = display(number, places)
            if "." in label and "e" not in label:
                label = label.rstrip("0").rstrip(".")
        ticks.append((pos(value), label))
    return xcoord, pos(0), ticks


def forest(model, publication=False):
    x, null, ticks = axis(model)
    result = model["result"]
    title = model["id"] + " · " + model["role"].capitalize()
    unit = model["unit"]
    if publication:
        title = {"md":"Mean difference", "r":"Correlation", "g":"Standardized mean difference",
                 "log_or":"Odds ratio", "log_rr":"Risk ratio", "generic":"Summary estimate"}[model["metric"]]
        title += " · 95% confidence intervals"
    detail = model["positive"].strip().rstrip(".")
    caption = "Positive on the analysis scale · " + detail
    if model["metric"] in ("log_or", "log_rr"):
        caption = "Above 1 · " + detail + ". Logarithmic axis"
    wrap = textwrap.wrap(caption, 110)
    top = 106 + max(0, len(wrap)-1)*19
    bottom = top + len(model["rows"])*44
    summary = bottom+29
    baseline = summary + (74 if "prediction" in model else 35)
    height = baseline + 75
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1040 {height}" '
           f'width="1040" height="{height}" role="img" aria-labelledby="t d">',
           f'<title id="t">{esc(title)} · {esc(unit)}</title><desc id="d">{esc(caption)}. '
           f'Pooled estimate and 95% confidence interval {esc(fmt(result))}.</desc>',
           '<style>text{font-family:Arial,sans-serif;font-size:15px;fill:#1a3141}'
           '.hd{font-size:24px;font-family:Georgia,serif}.lab{font-size:12px;fill:#47606c;font-weight:bold;letter-spacing:1px}'
           '.sub{font-size:13px;fill:#475b6d}.strong{font-weight:bold}.small{font-size:12px;fill:#5d6a7c}</style>',
           '<rect width="100%" height="100%" fill="#ffffff"/>']
    def text(px, py, value, style="", align="start"):
        out.append(f'<text x="{px:.2f}" y="{py}" class="{style}" text-anchor="{align}">{esc(value)}</text>')
    def line(x1,y1,x2,y2,color,w=1,dash=""):
        out.append(f'<line x1="{x1:.2f}" y1="{y1}" x2="{x2:.2f}" y2="{y2}" stroke="{color}" '
                   f'stroke-width="{w}"' + (f' stroke-dasharray="{dash}"' if dash else "") + '/>')
    text(22,32, title, "hd")
    for j, sentence in enumerate(wrap):
        text(22,55+19*j, sentence, "sub")
    text(22,top-14,"STUDY" if publication else "STUDY   /   EFFECT", "lab")
    text(738,top-14,"ESTIMATE   [95% CI]", "lab")
    text(1016,top-14,"WEIGHT", "lab","end")
    line(22,top-3,1018,top-3,"#9eafb9")
    out.append(f'<rect x="10" y="{bottom+3}" width="1020" height="44" fill="#e8f4f2"/>')
    for px,label in ticks:
        line(px,top-3,px,baseline,'#e3e8e9')
        text(px,baseline+20,label,"small","middle")
    line(null,top-3,null,baseline,"#985034",1.4,"5 4")
    peak=max(row["weight"] for row in model["rows"])
    for i,row in enumerate(model["rows"]):
        y=top+20+44*i
        name = row.get("label",row["study"]) if publication else row["study"]
        short = name if len(name)<=22 else name[:21]+"…"
        hint = name if publication else f"{name} · {row['finding']} · {row['locator']}"
        out.append('<g><title>'+esc(hint)+'</title>')
        if publication:
            lines = textwrap.wrap(name, 26)
            text(22,y+5 if len(lines)==1 else y-1,lines[0],"strong")
            if len(lines)>1:
                text(22,y+15,lines[1]+("…" if len(lines)>2 else ""),"small")
        else:
            text(22,y-1,short,"strong")
            text(22,y+15,row["report"]+" / "+row["id"],"small")
        line(x(row["low"]),y,x(row["high"]),y,'#315877',2)
        radius=10*math.sqrt(row["weight"]/peak)
        out.append(f'<rect x="{x(row["estimate"])-radius:.2f}" y="{y-radius:.2f}" '
                   f'width="{2*radius:.2f}" height="{2*radius:.2f}" fill="#14665f"/>')
        text(738,y+5,fmt(row))
        text(1016,y+5,f"{row['weight']*100:.1f}%","sub","end")
        out.append('</g>')
    text(22,summary,"Pooled estimate","strong")
    text(738,summary,fmt(result),"strong")
    mid=x(result["estimate"])
    out.append(f'<polygon points="{x(result["low"]):.2f},{summary-5} {mid:.2f},{summary-15} '
               f'{x(result["high"]):.2f},{summary-5} {mid:.2f},{summary+5}" fill="#162f4b"/>')
    if "prediction" in model:
        y=summary+39
        text(22,y,"Prediction interval","sub")
        a,b=x(result["pred_low"]),x(result["pred_high"])
        line(a,y-5,b,y-5,'#a14f31',2)
        for px in (a,b):
            line(px,y-10,px,y,'#a14f31',2)
        text(738,y,interval(result,keys=("pred_low","pred_high")),"sub")
    line(275,baseline,702,baseline,"#8c9ea9")
    text(488,baseline+45,unit,"strong","middle")
    text(22,baseline+62,"Square area reflects model weight. Bars show 95% confidence intervals. The dashed line marks the null.","small")
    out.append("</svg>")
    return "\n".join(out)


CSS = """
:root{--ink:#172f46;--paper:#f7f7f2;--teal:#12615d;--sub:#506374;--edge:#ced9db;--russet:#964629}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font:16px/1.55 "Segoe UI",sans-serif}
header{background:#162f46;color:white}.top,main{max-width:1160px;margin:auto;padding-inline:clamp(18px,4vw,46px)}
.top{display:flex;justify-content:space-between;align-items:center;padding-block:16px;font:bold 19px Georgia,serif}
main{padding-block:32px 60px}h1,h2,h3{font:400 30px/1.16 Georgia,serif;margin:0 0 12px}
h1{font-size:clamp(33px,4vw,46px);max-width:1010px;letter-spacing:-.02em}
h2{font-size:27px}h3{font-size:22px;margin-top:22px}p{margin:8px 0}a{color:var(--teal);text-underline-offset:3px}
.small,.tag,.top span{font:650 11px/1.45 "Segoe UI",sans-serif;letter-spacing:.11em;text-transform:uppercase}
.small{color:var(--teal);margin-bottom:8px}.top span{color:#c4dddd}
p,summary,td,.tag,h2,h1,strong{overflow-wrap:anywhere}.lead{color:var(--sub);max-width:880px}
nav{display:flex;gap:9px;flex-wrap:wrap;margin:21px 0 25px}button{padding:9px 13px;border:1px solid #afc1c6;
border-radius:4px;background:white;color:var(--teal);font:600 15px/1.25 "Segoe UI",sans-serif;cursor:pointer}
button[aria-pressed=true]{background:var(--teal);color:white;border-color:var(--teal)}
:focus-visible{outline:3px solid #ad5f32;outline-offset:3px}.stats{margin:20px 0 0;display:grid;
grid-template-columns:1.1fr 1.4fr 1fr 1fr;background:white;border:1px solid var(--edge);border-top:3px solid var(--teal)}
.stats>div{padding:16px 19px;min-width:0;border-right:1px solid var(--edge)}.stats>div:last-child{border:0}
.val{color:var(--teal);font:30px/1.2 Georgia,serif;margin:4px 0;overflow-wrap:anywhere}
.note,.desc{font-size:14px;color:var(--sub)}.note{border-left:3px solid #c27851;background:#f6eee5;padding:10px 14px;margin-top:14px}
.plot{overflow-x:auto;background:white;border:1px solid var(--edge);border-top:0}
.plot svg{display:block;min-width:870px;width:100%;height:auto}
.panel{margin:25px 0 38px}.twocol{display:grid;grid-template-columns:1.4fr 1fr;gap:22px 35px}
.twocol>div{min-width:0}.detail{border-top:1px solid var(--edge);margin-top:11px}
details{border-bottom:1px solid var(--edge);background:#fff}summary{cursor:pointer;padding:13px 14px;font-weight:600}
details>div{padding:0 14px 12px;font-size:14px;overflow-wrap:anywhere}
table{width:100%;border-collapse:collapse;font-size:14px;text-align:left}th,td{padding:7px 9px;border-bottom:1px solid var(--edge)}
li{margin-bottom:9px;overflow-wrap:anywhere}ul{padding-left:20px}.tail{font-size:14px;border-top:1px solid var(--edge);padding-top:14px}
.hint{display:none}footer{margin-top:24px;font-size:13px;color:var(--sub)}
@media(max-width:950px){.hint{display:block;color:var(--sub);font-size:13px}.stats{grid-template-columns:1fr 1fr}}
@media(max-width:760px){.top span{display:none}.twocol{display:block}.stats>div{padding:12px}
.val{font-size:24px}button{font-size:14px}h2{font-size:24px}main{padding-top:25px}}
@media print{nav,header,.hint{display:none}.panel[hidden]{display:block}.plot svg{min-width:0}
.panel{break-before:page}.panel:first-of-type{break-before:auto}.plot,.stats,details{break-inside:avoid}body{background:white}}
"""
JS = """
const buttons=document.querySelectorAll('nav button');
function activate(key) {
  for (const b of buttons) b.setAttribute('aria-pressed',String(b.dataset.target===key));
  for (const section of document.querySelectorAll('.panel')) section.hidden=section.id!==key;
}
for(const b of buttons) b.addEventListener('click',()=>activate(b.dataset.target));
if (buttons.length) activate(buttons[0].dataset.target);
"""


def inspection(m):
    out = ['<div class="twocol"><div><h3>From source to estimate</h3>'
           '<p class="desc">Open an effect to inspect the values, direction and working scale.</p><div class="detail">']
    for r in m["rows"]:
        out.append('<details><summary>'+esc(f"{r['id']} · {r['study']} · {fmt(r)}")+'</summary><div>')
        out.append(f'<p>{esc(r["citation"])}</p><p><b>{esc(r["report"])} / {esc(r["finding"])}</b> · '
                   f'{esc(r["locator"])} · Sample {esc(r["sample"])}</p><p>{esc(r["reason"])}</p>')
        out.append('<table><tr><th>Input</th><th>Source field</th><th>Value</th></tr>')
        for k, name in r["fields"].items():
            out.append(f'<tr><td>{esc(k)}</td><td>{esc(name)}</td><td>{esc(r["raw"][name])}</td></tr>')
        out.append("</table>")
        if r["assumed_r"] is not None:
            out.append(f'<p class="note">Assumed pairing correlation · {esc(r["assumed_r"])}</p>')
        out.append(f'<p>{esc(r["formula"])}</p><p>Signed multiplier {r["sign"]*r["factor"]:g} · '
                   f'Working estimate {r["yi"]:.7g} · Sampling variance {r["vi"]:.7g}</p></div></details>')
    out.append('</div></div><div><h3>Influence of each study</h3>')
    if m["influence"]:
        out.append('<p class="desc">Refit after removing every effect from the named study.</p>'
                   '<table><tr><th>Omitted</th><th>Effects left</th><th>Estimate [95% CI]</th></tr>')
        for r in m["influence"]:
            out.append(f'<tr><td>{esc(r["removed"])}</td><td>{r["k"]}</td><td>{esc(fmt(r))}</td></tr>')
        out.append('</table>')
    else:
        out.append('<p>Each omission would leave fewer than two estimates.</p>')
    out.append('</div></div>')
    return "".join(out)


def graphics(bundle):
    result = {}
    body = []
    nav = []
    for c in bundle["comparisons"]:
        for key in c["models"] or [c["id"]]:
            m = bundle["models"].get(key)
            role = m["role"].capitalize() if m else "No pool"
            title = f"{key} · {role}"
            nav.append(f'<button data-target="{key}" type="button" aria-controls="{key}">{esc(title)}</button>')
            body.append(f'<section class="panel" id="{key}"><div class="small">{esc(c["id"])} / {esc(title)}</div>'
                        f'<h2>{esc(c["question"])}</h2><p>{esc(c["target"])}</p>')
            if m:
                r = m["result"]
                method = "Paule–Mandel" if m["method"] == "pm" else "Common effect"
                test = f"Modified Knapp–Hartung, df = {r['df']}" if m["interval"] == "modified_hk" else "Normal interval"
                body.append(f'<p class="lead">{esc(m["why"])}</p>')
                if m.get("assume_r"):
                    vals = ", ".join(f"{k} = {v}" for k,v in m["assume_r"].items())
                    body.append(f'<p class="note">This analysis uses assumed within-pair correlations · {esc(vals)}</p>')
                body.append('<div class="stats">')
                for label, val, sub in [("Estimate",display(r["estimate"]),m["unit"]),
                                        ("95% interval",interval(r),test),
                                        ("Studies",r["studies"],f"{r['samples']} samples · {r['k']} effects"),
                                        ("I²",display(r["i2"],1)+"%",method)]:
                    body.append(f'<div><div class="small">{label}</div><div class="val">{esc(val)}</div>'
                                f'<div class="desc">{esc(sub)}</div></div>')
                body.append('</div>')
                fig = forest(m)
                result[key+".svg"] = fig
                inline = fig.replace('id="t"',f'id="{key}_t"').replace('id="d"',f'id="{key}_d"').replace(
                    'aria-labelledby="t d"', f'aria-labelledby="{key}_t {key}_d"')
                body.append(f'<div class="plot" tabindex="0" aria-label="Forest plot for {key}">{inline}</div>'
                            '<p class="hint">Scroll across the plot to see individual intervals. The source rows below also give every estimate.</p>')
                body.append(f'<p class="desc"><a href="{key}.svg">Open vector figure</a> · '
                            f'Q({r["df"]}) = {display(r["q"])}' +
                            (f' · τ² = {display(r["tau2"],4)} on the analysis scale' if r["tau2"] is not None else "") +
                            f' · {esc(c["independence"])}</p>')
                if "prediction" in m:
                    body.append(f'<p class="desc">Approximate prediction interval · {esc(m["prediction"])}</p>')
                if r["k"] < 5:
                    body.append('<p class="note">Few independent estimates. Inspect interval width and uncertainty in variation.</p>')
                body.append(inspection(m))
            else:
                body.append(f'<p class="note">{esc(c["no_pool"])}</p>')
            excluded = (m["excluded"] if m else []) + c["outside_rows"]
            if excluded:
                body.append('<h3>Evidence outside this estimate</h3><ul>')
                for e in excluded:
                    body.append(f'<li><b>{esc(e["finding"])} · {esc(e["report"])}</b> · {esc(e["locator"])}. {esc(e["reason"])}</li>')
                body.append('</ul>')
            body.append('</section>')
    result["index.html"] = (
        '<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; script-src \'unsafe-inline\'">'
        '<title>Quantitative synthesis</title><style>'+CSS+'</style></head><body>'
        '<header><div class="top">Linguistics Review Workflow<span>Quantitative synthesis</span></div></header>'
        '<main><div class="small">Model results</div><h1>'+esc(bundle["title"])+'</h1>'
        '<p class="lead">Choose a model to check its evidence, assumptions and uncertainty. '
        'Samples can recur across models.</p><nav aria-label="Choose an analysis">'+
        "".join(nav)+'</nav>'+"".join(body)+'<div class="tail">'
        '<a href="estimates.csv">Estimates</a> · <a href="effects.csv">Source values</a> · '
        '<a href="exclusions.csv">Exclusions</a> · <a href="influence.csv">Study omissions</a> · '
        '<a href="results.json">Full results</a></div><footer>'+
        esc(" · ".join(k+" "+str(v) for k, v in bundle["software"].items()))+'</footer></main>'
        '<script>'+JS+'</script></body></html>')
    return result
