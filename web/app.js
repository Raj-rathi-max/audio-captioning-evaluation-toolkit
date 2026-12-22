"use strict";
const $=id=>document.getElementById(id);
const esc=x=>String(x??"").replace(/[&<>"']/g,m=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[m]));
const pct=x=>x===null||x===undefined?"—":(x*100).toFixed(1)+"%";
const display=(x,unit="")=>Number.isFinite(x)?x.toFixed(1)+unit:"—";
const tags=x=>'<span class="verdict '+esc(x.toLowerCase())+'">'+esc(x)+'</span>';
let cases=[],bench=null,byId=new Map(),results=new Map(),selected=null,currentResult=null,custom=false,filtered=[];
if("scrollRestoration" in history)history.scrollRestoration="manual";
const routeNames={overview:"Overview",lab:"Evaluation lab",quality:"Audio quality",cases:"Case library",method:"Methodology"};
async function api(path,body){const res=await fetch(path,body?{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)}:{});if(!res.ok){let message="Request failed ("+res.status+")";try{const x=await res.json();if(typeof x.detail==="string")message=x.detail;}catch{}throw Error(message);}return res.json();}
function download(name,text,type="application/json"){const u=URL.createObjectURL(new Blob([text],{type}));const a=document.createElement("a");a.href=u;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(u),1000);}
function metric(label,val,sub){return '<div class="metric"><span class="metric-label">'+esc(label)+'</span><strong>'+esc(val)+'</strong><small>'+esc(sub)+'</small></div>';}
function drawWave(el,values){el.replaceChildren();for(const v of values||[]){const i=document.createElement("i");i.style.height=Math.max(3,Math.min(100,v*100))+"%";el.append(i);}}
function navigate(){let name=location.hash.slice(1);if(!routeNames[name])name="overview";for(const k of Object.keys(routeNames))$(k).hidden=k!==name;document.querySelectorAll("[data-route]").forEach(a=>{a.classList.toggle("active",a.dataset.route===name);if(a.dataset.route===name)a.setAttribute("aria-current","page");else a.removeAttribute("aria-current");});$("crumb").textContent=routeNames[name];document.querySelector(".sidebar").classList.remove("open");$("menu").setAttribute("aria-expanded","false");if(name!=="lab")$("player").pause();if(name!=="quality")$("quality-player").pause();scrollTo(0,0);requestAnimationFrame(()=>scrollTo(0,0));}
function bar(p,cls=""){return '<div class="bar-row"><div class="bar-track"><div class="bar '+cls+'" style="width:'+Math.min(100,p*100)+'%"></div></div><small>'+pct(p)+'</small></div>';}
function renderOverview(){
 const b=bench.summary;
 $("metrics").innerHTML=metric("Evaluation cases",b.cases,"30 playable audio fixtures")+metric("Word error rate",pct(b.wer),"Micro-average · all fixtures")+metric("Character error rate",pct(b.cer),"Unicode code-point alignment")+metric("Mean rubric score",b.mean_score.toFixed(1)+"/100","Authored baseline candidates");
 $("task-chart").innerHTML=Object.entries(bench.by_task).map(([k,v])=>'<div class="chart-row"><span>'+esc(k)+'</span><div class="chart-stack">'+bar(v.wer)+bar(v.cer,"cer")+'</div></div>').join("");
 const colors={PASS:"#1f9772",REVIEW:"#e6b14f",FAIL:"#d66b7e"};let start=0;const segments=[];
 for(const [v,n] of Object.entries(b.verdicts)){let end=start+n/b.cases*100;segments.push(colors[v]+" "+start+"% "+end+"%");start=end;}
 $("donut").style.background="conic-gradient("+segments.join(",")+")";
 $("total-cases").textContent=b.cases;
 $("verdict-legend").innerHTML=Object.entries(b.verdicts).map(([v,n])=>'<div class="verdict-line"><i style="background:'+colors[v]+'"></i><span>'+esc(v)+'</span><b>'+n+'</b></div>').join("");
 $("language-table").innerHTML='<table><thead><tr><th>Language</th><th>Cases</th><th>WER</th><th>CER</th><th>Mean score</th></tr></thead><tbody>'+Object.entries(bench.by_language).map(([k,v])=>'<tr><td><b>'+esc(k)+'</b></td><td>'+v.cases+'</td><td>'+pct(v.wer)+'</td><td>'+pct(v.cer)+'</td><td>'+v.mean_score.toFixed(1)+'</td></tr>').join("")+'</tbody></table>';
 drawWave($("hero-wave"),cases[0].audio_quality.waveform.map(x=>Math.max(.06,Math.pow(x,.45))));
}
function renderCase(id){
 selected=byId.get(id);if(!selected)return;
 custom=false;$("custom-switch").textContent="Custom text evaluation";$("audio-zone").hidden=false;$("reference-box").hidden=false;$("custom-fields").hidden=true;$("case-select").disabled=false;$("case-select").value=id;
 $("case-title").textContent=selected.title;$("case-sub").textContent=selected.id+" · "+selected.language+" · "+(selected.note||"Authored synthetic fixture");$("case-tag").textContent=selected.task;
 $("audio-info").textContent=selected.audio_quality.duration.toFixed(1)+" sec · English synthetic speech";
 $("player").src=selected.audio_url;$("source-text").textContent=selected.source;drawWave($("waveform"),selected.audio_quality.waveform);
 $("reference-text").textContent=selected.reference;$("candidate").value=selected.candidate;$("lab-status").textContent="";
 presentResult(results.get(id),selected.candidate);
}
function presentResult(r,candidate){
 currentResult={case_id:custom?null:selected.id,candidate,reference:custom?$("custom-reference").value:selected.reference,...r};
 const v=$("result-verdict");v.className="verdict "+r.verdict.toLowerCase();v.textContent=r.verdict;
 $("result-summary").innerHTML='<div class="result-metrics">'+[["WER",pct(r.wer.rate)],["CER",pct(r.cer.rate)],["Score",r.score.toFixed(1)]].map(([l,v])=>'<div class="result-metric"><span>'+l+'</span><b>'+v+'</b></div>').join("")+'</div><div class="error-counts"><span>Substitutions <b>'+r.wer.substitutions+'</b></span><span>Deletions <b>'+r.wer.deletions+'</b></span><span>Insertions <b>'+r.wer.insertions+'</b></span><span>Token F1 <b>'+pct(r.token_f1)+'</b></span></div>';
 $("alignment").innerHTML=r.wer.alignment.map(x=>'<span dir="auto" class="'+esc(x.type)+'">'+esc(x.type==="substitution"?x.reference+" → "+x.candidate:x.type==="deletion"?"− "+x.reference:x.type==="insertion"?"+ "+x.candidate:x.reference)+'</span>').join("");
 const lines=[...r.required.map(x=>({text:'Required: '+x.phrase,ok:x.present})),...r.forbidden.map(x=>({text:'Forbidden: '+x.phrase,ok:!x.present}))];
 $("evidence-list").innerHTML=lines.length?lines.map(x=>'<div class="evidence-row"><span dir="auto">'+esc(x.text)+'</span><span class="'+(x.ok?"good":"bad")+'">'+(x.ok?"PASS":"FAIL")+'</span></div>').join(""):'<p class="muted">No custom phrase gates; lexical metrics only.</p>';
}
async function grade(){
 const btn=$("evaluate");btn.disabled=true;$("lab-status").textContent="Evaluating…";
 try{const candidate=$("candidate").value;const r=await api(custom?"/api/custom":"/api/evaluate",custom?{reference:$("custom-reference").value,candidate,task:$("custom-task").value}:{case_id:selected.id,candidate});presentResult(r,candidate);$("lab-status").textContent="Evaluation completed.";}catch(e){$("lab-status").textContent=e.message;}finally{btn.disabled=false;}
}
function switchCustom(){
 if(custom){renderCase($("case-select").value);return;}
 custom=true;$("player").pause();$("custom-switch").textContent="Return to case library";$("audio-zone").hidden=true;$("reference-box").hidden=true;$("custom-fields").hidden=false;$("case-select").disabled=true;$("case-title").textContent="Custom text evaluation";$("case-sub").textContent="Compare a reference and candidate in any whitespace-delimited language.";$("case-tag").textContent="CUSTOM";$("custom-reference").value=selected.reference;$("candidate").value=selected.candidate;$("result-summary").textContent="Choose Evaluate response to score your custom text.";$("alignment").textContent="";$("evidence-list").textContent="";$("result-verdict").textContent="—";$("result-verdict").className="verdict";currentResult=null;$("lab-status").textContent="";
}
function qualityCards(q){return metric("Peak level",display(q.peak_dbfs," dBFS"),"Full-scale peak")+metric("RMS level",display(q.rms_dbfs," dBFS"),"Signal energy")+metric("Clipped samples",display(q.clipped_pct,"%"),"At or near full scale")+metric("Silent frames",display(q.silence_pct,"%"),"20 ms frames below −40 dBFS");}
function renderQuality(id){const c=byId.get(id);if(!c)return;$("quality-player").src=c.audio_url;drawWave($("quality-wave"),c.audio_quality.waveform);$("quality-metrics").innerHTML=qualityCards(c.audio_quality);$("quality-notes").textContent=c.audio_quality.duration.toFixed(2)+" s · "+c.audio_quality.sample_rate+" Hz · mono · authored "+c.condition+" condition. Metrics are source PCM measurements, not perceptual quality.";}
function renderLibrary(){
 const q=$("search").value.trim().toLowerCase(),task=$("task-filter").value,lang=$("lang-filter").value,v=$("verdict-filter").value;
 filtered=cases.filter(c=>(!q||[c.title,c.id,c.source,c.reference,c.language,c.task].join(" ").toLowerCase().includes(q))&&(task==="All tasks"||task===c.task)&&(lang==="All languages"||lang===c.language)&&(v==="All verdicts"||v===results.get(c.id).verdict));
 $("case-count").textContent=filtered.length+" of "+cases.length+" cases";
 $("case-table").innerHTML=filtered.length?'<table><thead><tr><th>Case</th><th>Task</th><th>Language</th><th>WER</th><th>CER</th><th>Verdict</th><th>Action</th></tr></thead><tbody>'+filtered.map(c=>{const r=results.get(c.id);return '<tr><td><small class="muted">'+esc(c.id)+'</small><br><b>'+esc(c.title)+'</b></td><td>'+esc(c.task)+'</td><td>'+esc(c.language)+'</td><td>'+pct(r.wer.rate)+'</td><td>'+pct(r.cer.rate)+'</td><td>'+tags(r.verdict)+'</td><td><button class="text-btn open-case" data-id="'+esc(c.id)+'">Evaluate →</button></td></tr>';}).join("")+'</tbody></table>':'<div class="empty">No cases match these filters. Try a different search.</div>';
 $("case-table").querySelectorAll(".open-case").forEach(b=>b.onclick=()=>{renderCase(b.dataset.id);location.hash="lab";});
}
function csv(values){return values.map(x=>'"'+String(x??"").replace(/"/g,'""')+'"').join(",");}
async function analyzeUpload(){
 const input=$("audio-file"),f=input.files[0];$("upload-metrics").innerHTML="";$("upload-wave").hidden=true;if(!f)return;if(f.size>20*1024*1024){$("upload-status").textContent="Choose a file smaller than 20 MB.";return;}
 $("upload-status").textContent="Decoding audio locally…";let ctx;
 try{ctx=new AudioContext();const buf=await ctx.decodeAudioData(await f.arrayBuffer());if(buf.duration>600)throw Error("Choose a clip of 10 minutes or less.");const ch=buf.getChannelData(0),frame=Math.max(1,Math.floor(buf.sampleRate*.02));let energy=0,peak=0,clipped=0,silent=0,frames=0,sum=0,len=0;const wave=Array(88).fill(0);
 for(let i=0;i<ch.length;i++){const v=Math.abs(ch[i]);energy+=v*v;peak=Math.max(peak,v);clipped+=v>=.999969;sum+=v*v;len++;wave[Math.min(87,Math.floor(i*88/ch.length))]=Math.max(wave[Math.min(87,Math.floor(i*88/ch.length))],v);if(len===frame||i===ch.length-1){frames++;silent+=Math.sqrt(sum/len)<.01;sum=0;len=0;}}
 const q={peak_dbfs:20*Math.log10(Math.max(1e-8,peak)),rms_dbfs:20*Math.log10(Math.max(1e-8,Math.sqrt(energy/ch.length))),clipped_pct:100*clipped/ch.length,silence_pct:100*silent/frames};$("upload-metrics").innerHTML=qualityCards(q);$("upload-wave").hidden=false;drawWave($("upload-wave"),wave);$("upload-status").textContent=f.name+" · "+buf.duration.toFixed(2)+" s · "+buf.sampleRate+" Hz · first channel analyzed. No upload.";
 }catch(e){$("upload-status").textContent="Unable to analyze audio: "+e.message;}finally{if(ctx)await ctx.close();}
}
async function init(){
 try{[cases,bench]=await Promise.all([api("/api/cases"),api("/api/benchmark")]);byId=new Map(cases.map(c=>[c.id,c]));results=new Map(bench.rows.map(r=>[r.id,r]));const options=cases.map(c=>'<option value="'+esc(c.id)+'">'+esc(c.id+" · "+c.title)+'</option>').join("");$("case-select").innerHTML=options;$("quality-select").innerHTML=options;$("lang-filter").innerHTML+=[...new Set(cases.map(c=>c.language))].sort().map(x=>'<option>'+esc(x)+'</option>').join("");renderOverview();renderCase(cases[0].id);renderQuality(cases[0].id);renderLibrary();$("loading").hidden=true;navigate();}
 catch(e){$("loading").hidden=true;$("error").hidden=false;$("error").textContent="Unable to load AudioLens: "+e.message+". Please reload the page.";}
}
$("menu").onclick=()=>{const open=document.querySelector(".sidebar").classList.toggle("open");$("menu").setAttribute("aria-expanded",String(open));};
$("open-lab").onclick=()=>{location.hash="lab";};$("hero-case").onclick=()=>{renderCase(cases[10].id);location.hash="lab";};
$("case-select").onchange=e=>renderCase(e.target.value);$("quality-select").onchange=e=>renderQuality(e.target.value);$("custom-switch").onclick=switchCustom;$("evaluate").onclick=grade;$("reset-case").onclick=()=>custom?($("custom-reference").value=selected.reference,$("candidate").value=selected.candidate,$("lab-status").textContent="Reset reference and candidate."):renderCase(selected.id);
$("export-benchmark").onclick=()=>download("audiolens-benchmark.json",JSON.stringify(bench,null,2));$("export-result").onclick=()=>{if(currentResult)download("audiolens-result.json",JSON.stringify(currentResult,null,2));else $("lab-status").textContent="Evaluate a response before exporting.";};
$("export-cases").onclick=()=>download("audiolens-cases.csv",[csv(["id","title","task","language","wer","cer","verdict"]),...filtered.map(c=>{let r=results.get(c.id);return csv([c.id,c.title,c.task,c.language,r.wer.rate,r.cer.rate,r.verdict]);})].join("\n"),"text/csv;charset=utf-8");
for(const id of ["search","task-filter","lang-filter","verdict-filter"])$(id).addEventListener(id==="search"?"input":"change",renderLibrary);$("audio-file").onchange=analyzeUpload;
window.addEventListener("hashchange",navigate);init();
