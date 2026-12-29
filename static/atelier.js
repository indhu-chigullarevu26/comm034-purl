"use strict";
const $ = selector => document.querySelector(selector);
const node = (tag, text, cls) => {
  const el = document.createElement(tag);
  if (text != null) el.textContent = text;
  if (cls) el.className = cls;
  return el;
};
async function api(path, options) {
  const response = await fetch(path, options);
  const result = await response.json().catch(() => ({}));
  if (!response.ok) throw Error(result.error || "The service is unavailable. Try again shortly.");
  return result;
}
const labels = {lengths:"Lengths", words:"Frequent words", starts:"Openings"};
const hints = {
  lengths:"Each bar counts sentences of that length. SD measures the spread in words across all sentences.",
  words:"Up to 50 terms per pattern, excluding the supplied stop words. Ties are alphabetical.",
  starts:"Up to 30 sentence openings, including common words. Counts include the word Row."
};
let files = [], result, active;
function add(list) {
  $("#error").textContent = "";
  if (list.length + files.length > 8 || list.some(f => !/\.txt$/i.test(f.name) || !f.size || f.size>65536)) {
    $("#error").textContent = "Choose up to eight non-empty .txt files, at most 64 KiB each.";
    return;
  }
  files.push(...list);
  const buttons = files.map((f,i) => {
    const button = node("button", f.name + " ×");
    button.setAttribute("aria-label","Remove " + f.name);
    button.onclick = () => {files.splice(i,1); add([]);};
    return button;
  });
  $("#queue").replaceChildren(...buttons);
  $("#clear").hidden = files.length === 0;
}
function plot(container, pairs, length) {
  const top = Math.max(...pairs.map(([,n])=>n),1);
  if (!pairs.length) container.append(node("p","No ranked terms."));
  for (const [key, count] of pairs) {
    const el = node("div",null,"hist");
    const bar = node("progress");
    bar.max = top; bar.value = count;
    bar.setAttribute("aria-label",String(key));
    el.append(node("b",length ? key+" words" : key),bar,node("span",count));
    container.append(el);
  }
}
function show(k) {
  active = k;
  $("#hint").textContent = hints[k];
  for (const b of $("#tabs").children) b.setAttribute("aria-pressed",b.value===k);
  $("#details").replaceChildren(...result.items.map(row=>{
    const block = node("article");
    block.append(node("h3",row.file));
    const reading = row.readings[k];
    if (k==="lengths") {
      const line=node("div",null,"nums");
      for (const [name,val] of [["Mean",reading.mean],["Median",reading.median],["SD",reading.sd],["Max",reading.maximum]]) {
        const item = node("div");
        item.append(node("b",Number(val.toFixed(2))),node("small",name));
        line.append(item);
      }
      block.append(line);
      plot(block,reading.histogram,true);
    } else plot(block,reading,false);
    return block;
  }));
}
async function check(event) {
  const button=event.currentTarget;
  const warning = $("#input").hidden ? $("#problem") : $("#error");
  warning.textContent="";
  const selected = Array.from(document.querySelectorAll("input:checked"),e=>e.value);
  if (!files.length || !selected.length) {
    warning.textContent="Add a pattern and select at least one reading."; return;
  }
  button.disabled=true;
  const form=new FormData();
  for(const f of files) form.append("pattern",f);
  for(const k of selected) form.append("reading",k);
  try{
    result = await api("/check",{method:"POST",body:form});
    const hits=result.items.filter(r=>r.origin==="Cached").length;
    $("#readout").textContent=result.distinct+" distinct · "+hits+" cached";
    $("#overview").replaceChildren(...result.items.map(row=>{
      const item=node("article"), title=node("div",null,"line");
      title.append(node("h3",row.file),node("span",row.origin,"pill"));
      item.append(title,node("p",row.tokens+" words · "+row.sentences+" sentences","fine"));
      const info=row.rows;
      item.classList.toggle("flag",info.issues>0);
      const message = info.issues ? "Check "+info.examples.map(([a,b])=>a===b?"repeated row "+a:"row "+a+" → "+b).join(", ")+(info.issues>8?" …":"")
        :info.count<2 ? "No sequence to check" : info.count+" rows in sequence";
      item.append(node("p",message,info.issues?"alert":"good"));
      return item;
    }));
    $("#tabs").replaceChildren(...Object.keys(labels).filter(k=>selected.includes(k)).map(k=>{
      const tab=node("button",labels[k]); tab.value=k; tab.onclick=()=>show(k); return tab;
    }));
    show(selected.includes(active)?active:$("#tabs").firstChild.value);
    $("#input").hidden=true;$("#results").hidden=false;
    window.scrollTo(0,0);
  } catch(err) {warning.textContent=err.message;} finally {button.disabled=false;}
}
if ($("#input")) {
  $("#sample").onclick=async()=>{
    try {
      const demos=await api("/samples");
      add(Object.entries(demos).map(([name,text])=>new File([text],name,{type:"text/plain"})));
    } catch(err) {$("#error").textContent=err.message;}
  };
  $("#files").onchange=e=>{add([...e.target.files]); e.target.value="";};
  $("#drop").ondragover=e=>{e.preventDefault();$("#drop").classList.add("over");};
  $("#drop").ondragleave=()=>$("#drop").classList.remove("over");
  $("#drop").ondrop=e=>{e.preventDefault();$("#drop").classList.remove("over");add([...e.dataTransfer.files]);};
  $("#clear").onclick=()=>{files=[];add([]);};
  $("#check").onclick=$("#repeat").onclick=check;
  $("#back").onclick=()=>{$("#input").hidden=false;$("#results").hidden=true;window.scrollTo(0,0);};
  $("#save").onclick=()=>{
    const url=URL.createObjectURL(new Blob([JSON.stringify(result,null,2)],{type:"application/json"}));
    const a=node("a");a.href=url;a.download="pattern-notes.json";a.click();
    setTimeout(()=>URL.revokeObjectURL(url),2000);
  };
} else {
  $("#transfer").onclick=async e=>{
    const button=e.currentTarget;
    button.disabled=true;
    try{
      const run=await api("/rollup",{method:"POST",headers:{"X-Purl":"transfer"}});
      if(run.processed) location.reload();
      else $("#status").textContent="All checked patterns have already been transferred.";
    } catch(err){$("#status").textContent=err.message;} finally {button.disabled=false;}
  };
}
