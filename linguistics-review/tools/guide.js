"use strict";
const get=id=>document.getElementById(id),source=JSON.parse(get("data").textContent);
function el(name,classes="",words=""){const item=document.createElement(name);item.className=classes;item.textContent=words;return item}
function a(label,href,classes=""){const l=el("a",classes,label);l.setAttribute("href",href);return l}
function field(target,list){get(target).replaceChildren(...list.map(([value,caption])=>new Option(caption,value)))}
function lookup(num){return source.skills.find(s=>s.n===num)}
async function copy(t,status){
 const message=get(status);message.textContent="";
 let ok=false;
 try{await navigator.clipboard.writeText(t);ok=true}
 catch(e){const box=el("textarea");box.value=t;box.style.cssText="position:fixed;top:0;opacity:0";document.body.append(box);box.select();try{ok=document.execCommand("copy")}catch(error){}box.remove()}
 message.textContent=ok?"Prompt copied.":(status==="copied"?"Select and copy the prompt above.":t)
}
const product=()=>source.products.find(p=>p.id===get("product").value);
const selectedInput=()=>product().options.find(o=>o.id===get("material").value);
const defaultStyle=DEFAULT_STYLE_HERE;
function reviewStyle(){
 const chosen=get("review-style").value.trim();
 return chosen?"The assigned style is "+chosen+".":defaultStyle;
}
const currentPlan=()=>{
 const p=JSON.parse(JSON.stringify(selectedInput().plan));
 p.project=get("topic").value.trim()||p.project;
 if(product().id!=="analysis")for(const step of p.steps){
  step.note=step.note.replace(defaultStyle,()=>reviewStyle());
 }
 return p
};
const materials={
 topic:"Define a workable scope. Search and screen, collect the reports and decide eligibility from the full texts. Keep unresolved access requests visible.",
 collection:"Use the supplied collection. Check each report and decide its fit. State the actual basis for selection.",
 screened:"Resume from the documented selection. Address outstanding access or eligibility decisions before relying on those reports.",
 findings:"Use the extracted evidence and appraisal. Check fit to each comparison and synthesize within questions.",
 models:"Check the supplied models against their studies and outcomes. Reopen calculations only where needed.",
 briefs:"Use the tested section briefs and evidence. Recheck claims as you write.",
 draft:"Use my existing draft. Preserve supported claims, exact forms, attribution, citations and scholarly judgments.",
 notes:"Use my completed analysis and notes. Keep the established interpretation and its limits.",
 outline:"Write from the established argument and outline. Retain the specified claims and their order.",
 alone:"Use the supplied manuscript alone. Distinguish internal inconsistencies from matters requiring the original sources.",
 supported:"Check the manuscript against the supporting evidence, venue rules and any rendered copy. State what remains unverified."
};
const writingGoals={
 section:"the literature section of my empirical paper. Lead into our actual question and design. Leave the outcome open.",
 narrative:"a narrative review. Defend one thesis through distinct claims that explain the findings in each category.",
 opinion:"an opinion article. Address the strongest competing account and show which scholarly judgment should change.",
 systematic:"a systematic review without pooling. Reconcile the selection record, appraisal, synthesis, tables and reporting checklist.",
 meta:"a meta-analytic review. Explain each model, its uncertainty, sensitivity analyses and the findings outside the pool."
};
const stepTitle={scope:"Scope",screen:"Search",collect:"Collect",eligible:"Eligibility",annotate:"Annotate",questions:"Argument",extract:"Extract",compare:"Synthesize",estimate:"Analyze",verify:"Verify",interpret:"Interpret",answer:"Retest",design:"Genre",structure:"Academic Content",prose:"Academic Language",assemble:"Assemble",claims:"Check A",references:"Check B"};
function choose(){
 const prior=get("material").value,opts=product().options;
 field("material",opts.map(o=>[o.id,o.title]));
 if(opts.some(o=>o.id===prior))get("material").value=prior;
 propose();
}
function propose(){
 const n=product().id,k=selectedInput().id,plan=currentPlan(),topic=get("topic").value.trim();
 const genre=writingGoals[n],check=["claims","references","audit"].includes(n);
 const writing=["content","language","passage"].includes(n);
 const direct={content:"content",language:"language",claims:"A",references:"B",analysis:"12"};
 let cmd="$linguistics-review:"+lookup(direct[n]||"Start").id;
 const parts=["Use "+cmd+" for this assignment."];
 if(topic)parts.push("Focus on “"+topic+"”");
 get("style-control").hidden=n==="analysis";
 if(n!=="analysis")parts.push(reviewStyle());
 if(["systematic","meta"].includes(n))parts.push(k==="topic"?"Set the formal protocol before searching.":"Retain the actual protocol, search record and amendments. Identify any gap affecting coverage.");
 parts.push(n==="analysis"?(k==="models"?"Reproduce the supplied estimates and identify any model that needs revision.":"Identify comparable effects in the extraction. Conduct the justified analyses."):materials[k]);
 if(genre){
  parts.push((k==="draft"?"Revise ":"Write ")+genre);
  if(k==="draft")parts.push("Reconstruct the comparisons and retest the central answer from the draft and supplied evidence before rewriting.");
  parts.push("Within each category, explain what the studies establish together and why. Keep those inferences in the manuscript and show how the supporting claims warrant the overall answer.");
  parts.push("Write for academically trained readers outside the specialty. Apply the genre skill. When permitted, assign Academic Content and Academic Language to distinct subagents in that order. Inspect each result before the next pass. Run both checks separately on the assembled version. Keep a brief record of the actual roles, skills and decisions outside the manuscript.");
 }else if(n==="analysis"){
  parts.push("Check direction, dependence and uncertainty. Return reproducible results, diagnostics, sensitivity analyses and plots. Stop before drafting the article.");
 }else if(check){
  if(n!=="references")parts.push("Reconstruct the thesis from the body. Flag accurate summaries that omit the comparison within a category or fail to show why the claims support the thesis. Check support for non-obvious premises and borrowed ideas. Test formal register and the necessity of each sentence and paragraph separately. Reject defensive writing in any part of the article, including disclaimers about claims the paper never makes. Flag conversational framing, abrupt joins, fragments, reader commands and difficult syntax.");
  if(n!=="claims")parts.push("Check for missing or late citations, including named studies. Reconcile uses and entries in both directions and check examples, tables, notes and layout.");
  parts.push("Return audit findings with locations, evidence, consequences and specific repairs. Leave the manuscript unchanged.");
 }else if(n==="content"){
  parts.push(k==="draft"?"Reorganize the argument and supporting material for the intended reader. Explain the essential concepts. Return the revised structure and reasons for each major move.":"Prepare a plan for the writer. Order the claims and evidence, show why each step follows and identify the definitions the reader needs. Stop at the plan.");
 }else if(n==="language"){
  parts.push("Apply the language pass only. Connect sentences and paragraphs through their content. Introduce technical terms where needed and test the order of ideas. Keep linguistic forms and evidence exact. Return only the finished prose.");
 }else{
  parts.push("Use Academic Content and then Academic Language to "+(k==="draft"?"revise this passage":"write a connected passage")+". Lead from what the reader knows into the argument. Preserve linguistic forms, necessary conditions and citations. Return only the finished passage.");
 }
 if(genre||writing)parts.push("Cite every non-obvious premise and borrowing at first use. Put the citation immediately after a named author. Write only in a formal academic register. Defensive writing is forbidden throughout. Delete asides about conclusions the paper never draws. State the supported claim directly. Remove conversational framing and decorative sentences. Use complete, clear sentences without reader commands. Reading aloud tests intelligibility only.");
 get("prompt").textContent=parts.join("\n\n");get("copied").textContent="";get("downloaded").textContent="";
 get("route").replaceChildren(...plan.steps.map(step=>{
  const li=el("li"),link=a(stepTitle[step.id],"#skill-"+step.stage);
  link.title=step.note;
  if(["content","language"].includes(step.stage))link.className="writing";
  li.append(link);return li;
 }));
 get("decision").textContent=check?"Each check leaves the manuscript unchanged. Any corrections need an editing request.":writing?"Start with the established analysis or text. These passes can be used without conducting a review.":n==="analysis"?"Keep the studies outside each model available for synthesis.":n==="meta"?"Keep questions without a defensible pool in the synthesis. Return to the evidence when a model changes.":"The genre shapes the argument. The two writing passes develop the passages before assembly and checking.";
}
function downloadPlan(){
 const data=JSON.stringify(currentPlan(),null,2)+"\n";
 const url=URL.createObjectURL(new Blob([data],{type:"application/json;charset=utf-8"}));
 const link=a("Save project",url);link.download="project.json";document.body.append(link);
 link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(url),5000);
 get("downloaded").textContent="Keep project.json with your materials. All steps start as planned. Attach it to your request to track progress.";
}
field("product",source.products.map(p=>[p.id,p.title]));
get("product").value="narrative";choose();
get("product").onchange=choose;get("material").onchange=propose;get("topic").oninput=propose;get("review-style").oninput=propose;
get("copy").onclick=()=>copy(get("prompt").textContent,"copied");
get("download").onclick=downloadPlan;

function catalog(){
 const groups={Start:"Run the project",content:"Write from completed analysis","01":"Prepare and compare the literature","08":"Write for the intended purpose","12":"Conduct and report a meta-analysis",A:"Check an existing or newly written manuscript"};
 for(const s of source.skills){
  if(groups[s.n])get("catalog").append(el("div","band",groups[s.n]));
  const row=el("div","row"),txt=el("div"),tools=el("div","tools"),btn=el("button","tool","Copy"),zip=a("ZIP","standalone/"+s.id+".zip");
  zip.download=s.id+".zip";zip.setAttribute("aria-label","Download "+s.label);row.id="skill-"+s.n;
  btn.setAttribute("aria-label","Copy prompt for "+s.label);
  const status=el("span","small");status.setAttribute("role","status");
  btn.onclick=async()=>{await copy(s.ask,"selected");status.textContent=get("selected").textContent==="Prompt copied."?"Copied":"";if(status.textContent)setTimeout(()=>status.textContent="",2300)};
  txt.append(el("strong","",s.label),el("code","",s.id));
  tools.append(btn,zip,status);
  row.append(el("span","tag",({content:"W1",language:"W2"})[s.n]||s.n),txt,el("p","",s.detail+"."),tools);get("catalog").append(row)
 }
}
catalog();
function openPage(){
 const [key,num]=location.hash.slice(1).split("-");
 const page=key==="skills"||key==="skill"?"skills":"start";
 for(const section of document.querySelectorAll("main>section"))section.hidden=section.id!=="area-"+page;
 document.querySelectorAll("nav a").forEach(n=>n.getAttribute("href")==="#"+page?n.setAttribute("aria-current","page"):n.removeAttribute("aria-current"));
 document.querySelectorAll("#catalog .current").forEach(n=>n.classList.remove("current"));
 const row=key==="skill"?get("skill-"+num):null;
 if(row){row.classList.add("current");row.scrollIntoView({block:"center"})}
 else window.scrollTo(0,0);
}
window.addEventListener("hashchange",openPage);openPage();
