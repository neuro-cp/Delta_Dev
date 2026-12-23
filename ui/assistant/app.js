import {icons} from "./icons.js";

const $ = id => document.getElementById(id);
const dialog = document.querySelector("dialog");
const mobile = matchMedia("(max-width:760px)");
let token, state, thread = localStorage.deltaThread || "", busy = false, timer;

function element(tag, text="", style="") {
  const node = document.createElement(tag);
  node.className = style;
  node.textContent = text;
  return node;
}
function icon(name) {
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns,"svg");
  for (const [attr,value] of Object.entries({viewBox:"0 0 24 24",fill:"none",stroke:"currentColor",
    "stroke-width":"1.8","stroke-linecap":"round","stroke-linejoin":"round","aria-hidden":"true"}))
    svg.setAttribute(attr,value);
  for (const [tag,attrs] of icons[name]) {
    const item = document.createElementNS(ns,tag);
    for (const [key,value] of Object.entries(attrs)) item.setAttribute(key,value);
    svg.append(item);
  }
  return svg;
}
function button(label, symbol, fn, style="") {
  const b = element("button",style==="icon" ? "" : label,style);
  b.type="button";
  if (symbol) b.prepend(icon(symbol));
  b.setAttribute("aria-label",label);
  b.title=label;
  b.onclick=fn;
  return b;
}
for (const el of document.querySelectorAll("[data-icon]")) {
  el.prepend(icon(el.dataset.icon));
  if (el.ariaLabel) el.title=el.ariaLabel;
}
function notify(text) {
  clearTimeout(timer);
  $("notice").textContent=text;
  $("notice").hidden=false;
  timer=setTimeout(()=>$("notice").hidden=true,4500);
}
function fail(error) {
  if (dialog.open) $("warning").textContent=error.message;
  else notify(error.message);
}
async function api(path,data={}) {
  const response=await fetch("/"+path,{method:"POST",headers:{"Content-Type":"application/json",
    "X-Delta-Session":token},body:JSON.stringify(data)});
  const result=await response.json();
  if (!response.ok) throw Error(result.error || "Connection failed.");
  return result;
}
function modal(title,...content) {
  $("title").textContent=title;
  $("warning").textContent="";
  $("panel").replaceChildren(...content);
  if (!dialog.open) dialog.showModal();
  $("panel").querySelector("input,textarea,select")?.focus();
}
function field(label,value="",placeholder="",tag="input") {
  const box=element("label",label);
  const input=element(tag);
  input.value=value;
  input.placeholder=placeholder;
  input.required=true;
  box.append(input);
  return {box,input};
}
function form(title, fields, action, handler) {
  const body=element("form");
  const save=element("button",action,"primary");
  save.type="submit";
  body.append(...fields, save);
  body.onsubmit=async e=>{
    e.preventDefault();
    if(save.disabled) return;
    save.disabled=true;
    try {
      const message=await handler();
      dialog.close();
      await refresh();
      notify(message);
    } catch(err) {fail(err);}
    finally {save.disabled=false;}
  };
  modal(title,body);
}
function option(label,description,symbol,fn) {
  const b=button(label,symbol,fn,"option");
  b.lastChild.remove();
  const content=element("span",label);
  content.append(element("small",description));
  b.append(content);
  return b;
}
function teach() {
  modal("Teach Delta",
    option("A memory","A name, a preference, or a project detail","BookOpen",()=>note()),
    option("A skill","A calculation learned from examples","Calculator",skill));
}
function note(existing={},suggestion="") {
  const key=field("Title",existing.key || suggestion,"Atlas / owner");
  const value=field("Note",existing.value || "","Mina","textarea");
  key.input.maxLength=100;
  key.input.readOnly=!!existing.id;
  value.input.maxLength=1000;
  const parts=[key.box,value.box];
  if(existing.id) parts.push(element("p","Version "+(existing.revisions+1)+" · Your earlier versions stay in history."));
  form(existing.id?"Edit memory":"New memory",parts,"Save memory",async()=>{
    await api("teach",{key:key.input.value,value:value.input.value,replaces:existing.id||""});
    return "Memory saved.";
  });
}
function skill() {
  const name=field("Skill name","","Blend");
  const examples=field("Examples · first input, second input, result","","2, 6, 4\n3, 9, 6\n7, 5, 6","textarea");
  const check=field("Separate check","","11, 3, 7");
  const row=text=>{
    const values=text.split(",").map(s=>s.trim());
    if(values.length!==3 || values.some(s=>!s || !Number.isFinite(Number(s))))
      throw Error("Use three numbers per row, separated by commas.");
    return values.map(Number);
  };
  form("Learn a calculation",[name.box,examples.box,check.box],"Run experiment",async()=>{
    const r=await api("train",{name:name.input.value,
      examples:examples.input.value.trim().split(/\r?\n/).map(row),check:row(check.input.value)});
    if(r.outcome!=="accepted") throw Error(({ambiguous:"Several rules fit. Add a more varied example.",
      check_failed:"The predicted result was "+r.prediction+". The check failed. No skill was saved.",
      no_match:"No allowed calculation fit these examples."})[r.outcome]);
    $("question").value=name.input.value+" ";
    return "Skill learned: "+r.formula;
  });
}
function feedback(turn) {
  const target=field("Correct memory","","","select");
  target.input.add(new Option("Select a memory",""));
  for(const n of state.notes) target.input.add(new Option(n.key,n.id));
  const check=field("Another way to ask (optional)");
  check.input.required=false;
  form("Correct recall",[element("p",turn.question),target.box,check.box],"Test correction",async()=>{
    const r=await api("feedback",{turn:turn.turn,target:target.input.value,check:check.input.value});
    if(!r.accepted) return ({already_selected:"That memory already wins.",transfer_failed:"Transfer check failed. No change."})[r.reason] || "No safe improvement. Nothing changed.";
    return "Learned the association. Earlier examples checked: "+r.replayed+".";
  });
}
function boundary(turn) {
  const reason=field("Why is this the wrong context?","","This is private, not for a public introduction.");
  form("Wrong context",[element("p",turn.question),reason.box],"Keep it out here",async()=>{
    await api("withhold",{turn:turn.turn,reason:reason.input.value});
    return "Context boundary saved. The note is unchanged.";
  });
}
function why(turn) {
  const trace=turn.trace;
  const routes={
    linked_recall:"Linked memories",neural_recall:"Memory selected by attention",
    learned_skill:"Learned calculation",knowledge_gap:"Missing information",
    information_proposal:"Unverified local reference",deterministic_solver:"Arithmetic",
    context_boundary:"Context boundary",clarify:"No clear winner",source_unavailable:"Source unavailable",
    interrupted:"No recorded answer",skill_limit:"Calculation outside limits",
    external_reference:"Unverified public reference"
  };
  const content=[element("strong",routes[turn.route] || turn.route)];
  if(trace.skill) content.push(element("p",trace.skill.formula));
  if(turn.route==="information_proposal") content.push(element("p",$("model").querySelector('option[value="'+trace.model+'"]')?.text || trace.model),
    element("p","Not saved as knowledge."));
  for(const step of trace.focus || []) {
    if(!step.circuit) continue;
    const c=step.circuit;
    content.push(element("p",step.candidates.length+" candidates · "+c.steps+" steps · "+c.sustained+" sustained"));
    for(const id of step.candidates.slice(0,5)){
      const n=state.notes.find(n=>n.id===id);
      content.push(element("div",(c.winner===id?"Selected: ":"")+(n?.key || "Earlier version")));
      content.push(element("small","Word match "+step.lexical[id].toFixed(2)+" · Learned gain "+step.learned[id].toFixed(2)+" · Dominance "+c.dominance[id].toFixed(2)));
      const count=step.support?.[id]?.length;
      if(count) content.push(element("small",count+" supporting correction"+(count===1?"":"s")));
    }
  }
  modal("Why this answer?",...content);
}
function renderTurn(turn) {
  const article=element("article");
  const actions=element("div","","actions");
  article.append(element("div",turn.question,"question"),
    element("div",turn.answer || (turn.pending?"Working…":"Answer interrupted."),"answer"));
  if(!turn.pending) {
    actions.append(button("Why?", "Info",()=>why(turn)));
    if(!turn.trace.anchor && ["neural_recall","clarify","knowledge_gap","information_proposal"].includes(turn.route)) {
      if(state.notes.length) actions.append(button("Correct recall","RefreshCw",()=>feedback(turn)));
      if(turn.route==="neural_recall") actions.append(button("Wrong context","Ban",()=>boundary(turn)));
    }
    article.append(actions);
  }
  $("messages").append(article);
}
function entry(title,detail,...buttons) {
  const el=element("div","","row entry");
  const text=element("div");
  text.append(element("strong",title),element("p",detail));
  el.append(text,...buttons);
  return el;
}
function usePrompt(text){
  $("question").value=text;
  showChat();
  $("question").focus();
}
function library(){
  const panel=$("records");
  panel.replaceChildren();
  const term=$("filter").value.trim().toLowerCase();
  const match=text=>text.toLowerCase().includes(term);
  const groups=[
    ["Notes",state.notes.filter(n=>match(n.key+" "+n.value)).map(n=>entry(n.key,n.value,
      button("Ask about "+n.key,"MessageSquare",()=>usePrompt("What is "+n.key+"?"),"icon"),
      button("Edit "+n.key,"Pencil",()=>note(n),"icon")))],
    ["Skills",state.skills.filter(s=>match(s.name)).map(s=>entry(s.name,s.formula,
      button("Use "+s.name,"Calculator",()=>usePrompt(s.name+" "),"icon"),
      button("Disable "+s.name,"Ban",()=>form("Disable skill",[element("p",s.name)],"Disable",async()=>{
        await api("retire",{target:s.id});return "Skill disabled.";
      }),"icon")))],
    ["Context boundaries",state.boundaries.filter(s=>match(s.question)).map(s=>entry(s.key,s.question+" · "+s.reason))],
    ["Questions",state.research.questions.filter(q=>match(q.title)).map(q=>{
      const actions=[button("Teach "+q.title,"BookPlus",()=>note({},q.title),"icon")];
      if(q.kind==="definition")actions.push(button("Research "+q.title,"Search",()=>research(q.title),"icon"));
      return entry(q.question,q.kind==="prediction"?"Blind prediction · "+q.peers+" matching examples":q.sources.length+" linked notes",...actions);
    })],
    ["Prediction checks",state.research.experiments.recent.filter(p=>match(p.title)).reverse().map(p=>entry(
      p.title,(p.status==="supported"?"Matched":"Did not match")+" the later lesson · Predicted: "+p.expected))],
    ["Public research",state.research.pending.filter(q=>match(q.title)).map(q=>entry(q.title,
      q.waiting?"Waiting until tomorrow":state.research.enabled?"Queued for idle time":"Paused in Settings"))],
    ["References",state.research.references.filter(r=>match(r.title+" "+r.text)).map(r=>{
      const link=element("a","Wikipedia · unverified");
      link.href=r.url;
      link.rel="noopener noreferrer";
      link.target="_blank";
      const row=entry(r.title,r.text);
      row.firstChild.append(link);
      return row;
    })],
    ["Repeated questions",state.suggestions.filter(match).map(q=>entry(q,"Not yet answered",
      button("Teach","Plus",()=>note({},q.slice(0,100)))))]
  ];
  for(const [name,rows] of groups) if(rows.length) panel.append(element("h2",name),...rows);
  if(!panel.children.length) panel.append(element("p",term?"No matches.":"No memories yet."));
}
function closeNav(){document.body.classList.remove("open");}
function showChat(){
  closeNav();
  $("library").hidden=true;
  $("chat").hidden=false;
  $("memory").classList.remove("chosen");
}
function showMemory(){
  closeNav();
  $("library").hidden=false;
  $("chat").hidden=true;
  $("memory").classList.add("chosen");
  $("filter").value="";
  library();
  $("filter").focus();
}
function research(title=""){
  const publicName=field("Public topic",title,"Inertia");
  publicName.input.maxLength=72;
  const info=element("p","During idle time Delta looks up this title and up to one related public concept on Wikipedia. References stay unverified.");
  form("Queue public research",[publicName.box,info],"Queue topic",async()=>{
    await api("topic",{title:publicName.input.value});
    return state.research.enabled?"Queued for idle time.":"Queued. Idle research is paused in Settings.";
  });
}
function renderHistory(){
  const messages=$("messages");
  messages.replaceChildren();
  if(state.earlier){
    const older=button("Earlier messages","ArrowUp",async()=>{
      const current=state;
      older.disabled=true;
      try {
        const page=await api("state",{thread,before:current.turns[0].turn});
        if(state!==current || busy) return;
        const offset=messages.scrollHeight-messages.scrollTop;
        state.turns.unshift(...page.turns);
        state.earlier=page.earlier;
        renderHistory();
        messages.scrollTop=messages.scrollHeight-offset;
      } catch(e){fail(e);}
      finally {older.disabled=false;}
    });
    messages.append(older);
  }
  for(const turn of state.turns)renderTurn(turn);
}
async function refresh(){
  const current=thread;
  const fresh=await api("state",{thread:current});
  if(current!==thread)return;
  state=fresh;
  $("history").replaceChildren();
  for(const c of state.chats){
    const b=button(c.title,null,()=>openChat(c.id),thread===c.id?"chosen":"");
    $("history").append(b);
  }
  if(!state.chats.length) $("history").append(element("p","No conversations yet."));
  $("chat").classList.toggle("started",state.turns.length>0);
  renderHistory();
  $("messages").scrollTop=$("messages").scrollHeight;
  library();
}
async function openChat(id=""){
  if(busy) return notify("Wait for the current answer.");
  thread=localStorage.deltaThread=id;
  $("question").value="";
  showChat();
  try {await refresh();$("question").focus();}catch(e){fail(e);}
}
function settings(){
  const researchState=state.research;
  const toggle=element("label","","toggle");
  const checkbox=element("input");
  checkbox.type="checkbox";
  checkbox.checked=researchState.enabled;
  toggle.append(checkbox,document.createTextNode("Research public topics while idle"));
  checkbox.onchange=async()=>{
    checkbox.disabled=true;
    try{
      await api("research",{enabled:checkbox.checked});
      await refresh();
    }catch(e){checkbox.checked=!checkbox.checked;fail(e);}
    finally{checkbox.disabled=false;}
  };
  const items=[element("p","Local storage · "+state.notes.length+" notes · "+state.changes+" active attention updates"),
    element("p","Information source: "+$("model").selectedOptions[0].text),
    toggle,element("p",researchState.worker_stopped?"Idle worker stopped. Check the console.":researchState.remaining+" of 8 public lookups left today (UTC)"),
    button("Queue public topic","Search",()=>research()),
    button("Review memory","BookOpen",()=>{dialog.close();showMemory();})];
  if(state.last_change) items.push(button("Undo last attention update","Undo2",async()=>{
    try {await api("undo",{expected:state.last_change});dialog.close();await refresh();notify("Update undone.");}
    catch(e){fail(e);}
  }));
  items.push(button("Stop Delta","X",()=>{
    if(busy)return fail(Error("Wait for the current answer."));
    modal("Stop Delta?",element("p","Stops this local session and idle work. Saved lessons and conversations stay on this computer."),
      button("Stop session","X",async()=>{
        try {
          await api("stop",{confirm:"stop"});
          dialog.close();
          state=null;
          $("status").textContent="Stopped";
          $("status").classList.add("offline");
          for(const el of document.querySelectorAll("button, textarea, input, select"))el.disabled=true;
          notify("Delta stopped. Reopen with Start Delta.cmd.");
        } catch(e){fail(e);}
      }));
  }));
  modal("Settings",...items);
}
$("composer").onsubmit=async e=>{
  e.preventDefault();
  const text=$("question").value.trim();
  if(busy || !text)return;
  busy=$("send").disabled=true;
  $("question").value="";
  $("chat").classList.add("started");
  renderTurn({pending:true,question:text});
  $("messages").scrollTop=$("messages").scrollHeight;
  try {
    const r=await api("ask",{thread,text,model:$("model").value});
    localStorage.deltaThread=thread=r.thread;
    await refresh();
  } catch(err){
    $("question").value=text;
    $("messages").lastChild?.remove();
    fail(err);
  } finally {busy=$("send").disabled=false;$("question").focus();}
};
$("question").onkeydown=e=>{
  if(e.key==="Enter" && !e.shiftKey && !e.isComposing){e.preventDefault();$("composer").requestSubmit();}
};
$("close").onclick=()=>dialog.close();
$("collapse").onclick=()=>mobile.matches?closeNav():document.body.classList.add("collapsed");
$("expand").onclick=()=>mobile.matches?document.body.classList.add("open"):document.body.classList.remove("collapsed");
$("backdrop").onclick=closeNav;
$("new").onclick=()=>openChat();
$("add").onclick=$("teach").onclick=teach;
$("recall").onclick=$("memory").onclick=showMemory;
$("settings").onclick=settings;
$("filter").oninput=library;
setInterval(()=>{
  if(state && !$("library").hidden && !dialog.open && !busy && !document.hidden)
    refresh().catch(fail);
},15000);
$("example").onclick=()=>usePrompt("What is (18 + 6) * 4?");
$("model").onchange=()=>localStorage.deltaModel=$("model").value;
try{
  const session=await (await fetch("/session")).json();
  token=session.token;
  for(const [id,label] of Object.entries(session.models))$("model").add(new Option(label,id));
  $("model").value=Object.hasOwn(session.models,localStorage.deltaModel)?localStorage.deltaModel:"none";
  await refresh();
  if(thread && !state.turns.length)await openChat();
}catch(e){
  $("status").textContent="Disconnected";
  $("status").classList.add("offline");
  fail(e);
}
