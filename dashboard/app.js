"use strict";

const $ = id => document.getElementById(id);
const icons = {
  grid:"M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z",
  list:"M4 5h1m4 0h12M4 12h1m4 0h12M4 19h1m4 0h12",
  chart:"M4 20V10h3v10z M11 20V4h3v16z M18 20V8h3v12z",
  book:"M12 6Q7 3 2 5v14q5-2 10 1 5-3 10-1V5q-5-2-10 1v14",
  download:"M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5",
  left:"m14 6-6 6 6 6", right:"m10 6 6 6-6 6", down:"m6 9 6 6 6-6",
  play:"M6 4l13 8-13 8z", pause:"M6 4h4v16H6z M14 4h4v16h-4z",
  rightArrow:"M4 12h16m-6-6 6 6-6 6", external:"M13 4h7v7m0-7L9 15m1-10H4v15h15v-6",
  reset:"M4 10a8.5 8.5 0 1 1 1 7M4 4v6h6", expand:"M4 9V4h5m6 0h5v5m0 6v5h-5m-6 0H4v-5",
  shrink:"M9 4v5H4m16 0h-5V4m0 16v-5h5M4 15h5v5", close:"m6 6 12 12M18 6 6 18",
  activity:"M2 12h5l4-9 4 18 3-9h4", line:"M3 4v16h18M6 14l5-6 4 4 6-8",
  cube:"m12 2 9 5v10l-9 5-9-5V7z M3 7l9 5 9-5m-9 5v10",
  mass:"M7 8h10l4 12H3z M9 5a3 3 0 1 0 6 0 3 3 0 1 0-6 0",
  ruler:"m2 16 14-14 6 6L8 22z M6 12l3 3m1-7 3 3m1-7 3 3",
  wind:"M3 8h10a3 3 0 1 0-3-3M2 12h17a2.5 2.5 0 1 0-2.5-2.5M4 16h10a3 3 0 1 1-3 3"
};
function icon(name) {
  const fill = ["play","pause"].includes(name) ? "currentColor" : "none";
  return `<svg aria-hidden="true" viewBox="0 0 24 24" fill="${fill}" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="${icons[name]}"/></svg>`;
}
for(const el of document.querySelectorAll("[data-icon]")) el.innerHTML=icon(el.dataset.icon);
function iconButton(id, name, text) {
  $(id).innerHTML="<i>"+icon(name)+"</i>";
  $(id).title=text;
  $(id).setAttribute("aria-label",text);
}

const {cases, predictions, metrics, wing, study} = STUDY;
const held = cases.filter(r=>r.split==="test");
const methods = {pinn:"PINN", labels:"Label-only", idw:"IDW", solver:"Direct solver"};
const colors = {pinn:"var(--cyan)", labels:"#a58afa", idw:"#648ff7", solver:"#9caec7"};
const splitNames={test:"Held out",train:"Training",validation:"Validation",end_plate:"End plate",
  missing_frequency:"Missing frequency",divergence:"Divergence",ambiguous:"Ambiguous"};
const pages = {
  overview:["Flutter boundary analysis","Physics-informed neural network · NACA TN 1594 wind-tunnel study"],
  runs:["Run explorer","Compare a held-out prediction with the experiment or browse all 96 source records."],
  performance:["Model performance","17 held-out runs · 15 weight and station configurations · One cantilever wing"],
  method:["Study methodology","From measured flutter events to physics-informed predictions"]
};
const viewer = createWing($("wing"));
const fmt = (n, digits=2)=> n==null?"—":n.toFixed(digits);
const percent = n=> n==null?"—":fmt(n)+"%";
const weight = r=>r.weight==="none"?"Bare wing":"Weight "+r.weight;
const testById = id=>held.find(r=>r.run===Number(id));
let current=testById(30), metric="U", page="overview";
const option = (text,value)=>new Option(text,value);
held.forEach(r=>$("run").add(option("Run "+r.run,r.run)));
study.training_seeds.forEach(s=>$("seed").add(option("Seed "+s,s)));

function setMotion(on) {
  viewer.play(on);
  iconButton("motion",on?"pause":"play",on?"Pause wing animation":"Animate wing");
  $("motionNote").textContent="Illustrative motion · 0.05×";
}
function expand(on) {
  $("viewer").classList.toggle("expanded",on);
  for(const el of document.querySelectorAll("header,.heading,#tour,.panels>article:not(.viewer),footer")) el.inert=on;
  iconButton("expand",on?"shrink":"expand",on?"Exit expanded view":"Expand wing view");
}
$("motion").onclick=()=>setMotion(!viewer.playing);
$("reset").onclick=viewer.reset;
$("expand").onclick=()=>expand(!$("viewer").classList.contains("expanded"));
document.addEventListener("keydown",e=>{
  if(e.key==="Escape") {
    if($("viewer").classList.contains("expanded")) expand(false);
    else stopTour();
  }
});

function renderRun() {
  const r=current, p=predictions[r.run].pinn;
  $("run").value=r.run;
  viewer.setRun(r);
  const conditions=[
    ["mass","Payload mass",r.payload_kg?fmt(r.payload_kg,3)+" kg":"Bare wing"],
    ["ruler","Span station",r.station_m==null?"—":fmt(r.station_m,4)+" m"],
    ["wind","Fluid density",fmt(r.rho_kg_m3,3)+" kg/m³"]
  ];
  $("conditions").innerHTML=conditions.map(([symbol,label,value])=>
    `<div class="condition"><i>${icon(symbol)}</i><div><span>${label}</span><b>${value}</b></div></div>`).join("");
  const reading=(label,unit,estimate,measured,error)=>`
    <div class="reading">
      <div class="panel-head">${label}<span class="error ${error<=2?"good":"warn"}">${percent(error)} error</span></div>
      <div class="pair">
        <div class="pinn"><div class="stat-label">PINN</div><b>${fmt(estimate)}<small>${unit}</small></b></div>
        <div class="measured"><div class="stat-label">Measured</div><b>${fmt(measured)}<small>${unit}</small></b></div>
      </div>
    </div>`;
  $("prediction").innerHTML=reading("Flutter speed","m/s",p.U_mps,r.reported_mps,p.U_ape_pct)
    +reading("Flutter frequency","Hz",p.f_Hz,r.reported_Hz,p.f_ape_pct);
  if(page==="overview") drawTrend();
  if(page==="runs") renderExplorer();
}

function choose(run) {
  stopTour();
  current=run;
  renderRun();
}
$("run").onchange=e=>choose(testById(e.target.value));
function cycle(step) {choose(held[(held.indexOf(current)+step+held.length)%held.length])}
$("previous").onclick=()=>cycle(-1);
$("next").onclick=()=>cycle(1);
$("detail").onclick=()=>location.hash="runs";

function setMetric(key) {
  metric=key;
  for(const b of $("metric").children) b.setAttribute("aria-pressed",b.dataset.metric===key);
  const title=key==="U"?"Speed":"Frequency";
  $("unit").textContent=key==="U"?"Speed (m/s)":"Frequency (Hz)";
  const methodsByScore=["pinn","labels","idw"].sort((a,b)=>metrics.test[a][key].mape_pct-metrics.test[b][key].mape_pct);
  const limit=Math.ceil(metrics.test[methodsByScore[2]][key].mape_pct/5)*5;
  $("summary").innerHTML=`<p>${title} · Mean absolute percentage error</p>`
    +methodsByScore.map(m=>{
      const value=metrics.test[m][key].mape_pct;
      return `<div><div class="bar-label">${methods[m]}<b>${percent(value)}</b></div>
        <div class="track"><div style="width:${100*value/limit}%;background:${colors[m]}"></div></div></div>`;
    }).join("")+`<small>17 held-out runs · Lower is better</small>`;
  drawTrend();
}
$("metric").onclick=e=>{
  if(e.target.dataset.metric) {stopTour();setMetric(e.target.dataset.metric)}
};

// Both plots use the original observation order, with distinct, equally spaced samples.
function plot(el, rows, labels, unit, interactive) {
  const w=el.clientWidth,h=el.clientHeight;
  if(!w) return;
  const left=30,right=w-14,top=12,bottom=h-26;
  const values=rows.flatMap(r=>r.values);
  const lo=Math.min(...values),hi=Math.max(...values);
  const tick=[1,2,4,5,10,15,20,25,30,50,100].find(step=>(hi-lo)/step<=5);
  const min=Math.floor(lo/tick)*tick,max=Math.ceil(hi/tick)*tick;
  const dx=(right-left)/(rows.length-1), x=i=>left+i*dx, y=v=>bottom-(v-min)/(max-min)*(bottom-top);
  const selected=interactive?held.indexOf(current):-1;
  let svg=`<svg width="${w}" height="${h}" aria-hidden="true">`;
  for(let v=min;v<=max;v+=tick) {
    svg+=`<path d="M${left} ${y(v)}H${right}" stroke="#2a3747" stroke-dasharray="4 4"/>
      <text x="${left-9}" y="${y(v)+4}" text-anchor="end">${v}</text>`;
  }
  if(interactive) svg+=`<line x1="${x(selected)}" x2="${x(selected)}" y1="${top}" y2="${bottom}" stroke="#4fe1e58c" stroke-dasharray="3 4"/>`;
  const every=Math.ceil(42/dx);
  rows.forEach((r,i)=>{
    if(interactive || (i%every===0 && i<rows.length-every) || i===rows.length-1)
      svg+=`<text x="${x(i)}" y="${h-5}" text-anchor="middle" class="${selected===i?"selected":""}">${r.id}</text>`;
  });
  for(const s of [1,0]) {
    const color=s?"var(--purple)":"var(--cyan)";
    svg+=`<polyline fill="none" stroke="${color}" stroke-width="2.3" stroke-linejoin="round" points="${rows.map((r,i)=>x(i)+","+y(r.values[s])).join(" ")}"/>`;
    if(interactive) rows.forEach((r,i)=>{
      svg+=`<circle cx="${x(i)}" cy="${y(r.values[s])}" r="${i===selected?5:3.4}" fill="${color}" stroke="${i===selected?"white":"#111923"}" stroke-width="1.4"/>`;
    });
  }
  el.innerHTML=svg+'</svg><div class="tooltip" hidden></div>';
  const tip=el.querySelector(".tooltip");
  function show(i) {
    const r=rows[i];
    tip.innerHTML=(interactive?"Run ":"Step ")+r.id+labels.map((name,j)=>
      `<span class="${j?"measured":"pinn"}">${name} &nbsp; ${fmt(r.values[j])} ${unit}</span>`).join("");
    tip.hidden=false;
    tip.style.left=Math.min(w-tip.offsetWidth,Math.max(0,x(i)+(x(i)>w/2?-tip.offsetWidth-10:10)))+"px";
  }
  el.onpointermove=e=>show(Math.max(0,Math.min(rows.length-1,Math.round((e.clientX-el.getBoundingClientRect().left-left)/dx))));
  el.onpointerleave=()=>tip.hidden=true;
  if(interactive) rows.forEach((r,i)=>{
    const hit=document.createElement("button");
    hit.style.left=x(i)-dx*.5+"px";
    hit.style.width=dx+"px";
    hit.setAttribute("aria-label",`Run ${r.id}, PINN ${fmt(r.values[0])}, measured ${fmt(r.values[1])} ${unit}`);
    hit.setAttribute("aria-pressed",selected===i);
    hit.onfocus=()=>show(i);
    hit.onblur=()=>tip.hidden=true;
    hit.onclick=e=>{
      choose(held[i]);
      if(e.detail===0) el.querySelectorAll("button")[i].focus({preventScroll:true});
    };
    el.append(hit);
  });
}
function drawTrend() {
  const speed=metric==="U";
  plot($("plot"),held.map(r=>({
    id:r.run, values:speed?[predictions[r.run].pinn.U_mps,r.reported_mps]:[predictions[r.run].pinn.f_Hz,r.reported_Hz]
  })),["PINN","Measured"],speed?"m/s":"Hz",true);
}
function drawTraining() {
  const history=m=>STUDY.history.filter(row=>row.model===m+"_"+$("seed").value);
  const average=row=>(row.val_speed_pct+row.val_frequency_pct)/2;
  const labels=history("labels");
  plot($("training"),history("pinn").map((r,i)=>({
    id:r.step,values:[average(r),average(labels[i])]
  })),["PINN","Label-only"],"%",false);
}
$("seed").onchange=drawTraining;
new ResizeObserver(drawTrend).observe($("plot"));
new ResizeObserver(drawTraining).observe($("training"));

function table(headers,rows) {
  return `<div class="scroll"><table><thead><tr>${headers.map(s=>"<th>"+s+"</th>").join("")}</tr></thead>
    <tbody>${rows.map(row=>"<tr>"+row.map(s=>"<td>"+s+"</td>").join("")+"</tr>").join("")}</tbody></table></div>`;
}
const series=m=>`<span class="series" style="--key:${colors[m]}">${methods[m]}</span>`;
function renderExplorer() {
  const r=current, models=predictions[r.run], p=models.pinn;
  const rows=Object.keys(methods).map(m=>{
    const v=models[m];
    return [series(m), v.U_mps==null?"Divergence":fmt(v.U_mps),percent(v.U_ape_pct),
      fmt(v.f_Hz),percent(v.f_ape_pct),fmt(v.k,4)];
  });
  rows.unshift(["Measured",fmt(r.reported_mps),"—",fmt(r.reported_Hz),"—",
    fmt(Math.PI*r.reported_Hz*wing.chord_m/r.reported_mps,4)]);
  $("runDetails").innerHTML=`
    <div class="panel-head"><h2><i>${icon("activity")}</i>Run ${r.run} · ${weight(r)}</h2>
    <a class="link" href="#overview">View wing<i>${icon("rightArrow")}</i></a></div>
    <p>${r.station_m==null?"No attachment":fmt(r.payload_kg,3)+" kg at "+fmt(r.station_m,4)+" m"} · Fluid density ${fmt(r.rho_kg_m3,3)} kg/m³
    · Solver ${r.solver_status} at ${fmt(r.crossing_mps)} m/s</p>
    ${table(["Method","Speed (m/s)","Speed error","Frequency (Hz)","Frequency error","Reduced frequency k"],rows)}
    <p>PINN standard deviation across seeds · ${fmt(p.U_sd_mps)} m/s and ${fmt(p.f_sd_Hz)} Hz. This measures training variability alone.</p>`;
  records();
}
function records() {
  const split=$("filter").value, query=$("search").value.trim();
  const filtered=cases.filter(r=>String(r.run).includes(query) && (split==="all" || r.split===split ||
    (split==="excluded" && !["train","test","validation"].includes(r.split))));
  $("recordCount").textContent=filtered.length+" of "+cases.length+" records. Select a held-out ID for predictions. A reported zero frequency codes divergence.";
  $("records").innerHTML=filtered.map(r=>`
    <tr class="${r===current?"active":""}"><td>${r.split==="test"?`<button class="link" data-run="${r.run}">Run ${r.run}</button>`:"Run "+r.run}</td>
    <td>${splitNames[r.split]}</td><td>${r.weight==="none"?"Bare wing":r.weight}</td>
    <td>${fmt(r.station_m,4)}</td><td>${fmt(r.rho_kg_m3,3)}</td>
    <td>${fmt(r.reported_mps)}</td><td>${fmt(r.reported_Hz)}</td><td>${r.solver_status||"—"}</td></tr>`).join("");
}
$("records").onclick=e=>{
  if(e.target.dataset.run) {choose(testById(e.target.dataset.run));window.scrollTo(0,0);$("run").focus({preventScroll:true})}
};
$("search").oninput=records;
$("filter").onchange=records;

function scores() {
  const stat=$("score").value, units=stat==="mae"?["m/s","Hz"]:["%","%"];
  $("scores").innerHTML=table(["Method","Coverage","Speed ("+units[0]+")","Frequency ("+units[1]+")","Worst speed run","Worst frequency run"],
    Object.keys(methods).map(m=>{
      const score=metrics.test[m];
      const worst=s=>`<button class="link" data-run="${s.worst.run}">Run ${s.worst.run}</button>`;
      return [series(m),score.valid+" / "+score.total,fmt(score.U[stat]),fmt(score.f[stat]),worst(score.U),worst(score.f)];
    }));
}
$("score").onchange=scores;
$("scores").onclick=e=>{
  if(e.target.dataset.run){choose(testById(e.target.dataset.run));location.hash="runs"}
};
function checks(id,rows) {
  $(id).innerHTML=rows.map(([k,v])=>`<div class="check">${k}<b>${v}</b></div>`).join("");
}
const diagnostics=metrics.test.pinn;
checks("checks",[
  ["Median normalized residual",fmt(diagnostics.residual_norm.median_abs,4)],
  ["Solver flutter crossings within ±5%",diagnostics.brackets+" / "+diagnostics.total],
  ["Mean absolute phase error",fmt(diagnostics.phase_error_deg.mean_abs,1)+"°"],
  ["Modes compared",diagnostics.phase_error_deg.count],
  ["Coarse / fine sweep disagreements",metrics.sweep_disagreements.length]
]);
checks("dimensions",[
  ["Span",fmt(wing.span_m,4)+" m"],["Chord",fmt(wing.chord_m,4)+" m"],
  ["Bare mass",fmt(wing.mass_kg,3)+" kg"],["Torsional rigidity",fmt(wing.GJ_Nm2)+" N·m²"]
]);
$("split").innerHTML=["train","validation","test"].map((key,i)=>
  `<div style="flex:${metrics.counts[key]};--key:${Object.values(colors)[i]}">${metrics.counts[key]} ${splitNames[key].toLowerCase()}</div>`).join("");

$("export").onclick=()=>{
  const rows=[["run","weight","station_m","rho_kg_m3","observed_U_mps","observed_f_Hz",
    "method","U_mps","f_Hz","U_ape_pct","f_ape_pct","solver_status"]];
  for(const r of held) for(const m of Object.keys(methods)) {
    const p=predictions[r.run][m];
    rows.push([r.run,r.weight,r.station_m,r.rho_kg_m3,r.reported_mps,r.reported_Hz,
      m,p.U_mps,p.f_Hz,p.U_ape_pct,p.f_ape_pct,r.solver_status]);
  }
  const csv=rows.map(row=>row.join(",")).join("\r\n")+"\r\n";
  const link=document.createElement("a");
  link.href=URL.createObjectURL(new Blob([csv],{type:"text/csv;charset=utf-8"}));
  link.download="tn1594-held-out-predictions.csv";
  link.click();
  setTimeout(()=>URL.revokeObjectURL(link.href),1000);
};

const steps=[
  [30,"U","The PINN learned from 25 runs. Here it predicts flutter speed within 1% of the tunnel measurement."],
  [55,"f","Moving to weight 7e changes the station and mass. The frequency prediction is within 1%."],
  [60,"U","The bare wing was absent from training. This run has the largest PINN speed error."],
  [75,"U","The solver predicts divergence here. The tunnel recorded flutter, which the PINN assumes for every prediction."],
  [95,"f","This is the largest PINN frequency error. Across all 17 runs, IDW has the lowest frequency error."],
  [30,"U","The PINN has the lowest average speed error. No method meets the 2% goal for both speed and frequency."]
];
let tourStep=-1, paused=false, remaining, lastTime, timer;
const duration=10000;
function stopTour() {
  if(tourStep<0) return;
  clearInterval(timer);
  tourStep=-1;
  $("tour").hidden=true;
  setMotion(false);
}
function advanceTour() {
  if(++tourStep>=steps.length) {stopTour();return}
  const [id,key,text]=steps[tourStep];
  remaining=duration;
  lastTime=performance.now();
  $("step").textContent="Demo "+(tourStep+1)+" / "+steps.length+" · Run "+id;
  $("caption").textContent=text;
  $("progress").style.width="0%";
  $("advance").innerHTML=(tourStep===steps.length-1?"Finish":"Next")+"<i>"+icon("right")+"</i>";
  current=testById(id);
  setMetric(key);
  renderRun();
}
function pauseTour(value) {
  paused=value;
  lastTime=performance.now();
  $("pauseDemo").textContent=paused?"Resume":"Pause";
  setMotion(!paused && !matchMedia("(prefers-reduced-motion: reduce)").matches);
}
$("demo").onclick=()=>{
  $("tour").hidden=false;
  viewer.reset();
  advanceTour();
  pauseTour(false);
  $("pauseDemo").focus({preventScroll:true});
  timer=setInterval(()=>{
    const now=performance.now();
    if(!paused && !document.hidden) {
      remaining-=now-lastTime;
      $("progress").style.width=100*(1-remaining/duration)+"%";
      if(remaining<=0) advanceTour();
    }
    lastTime=now;
  },80);
};
$("advance").onclick=advanceTour;
$("end").onclick=stopTour;
$("pauseDemo").onclick=()=>pauseTour(!paused);
document.addEventListener("visibilitychange",()=>{lastTime=performance.now()});

function route() {
  stopTour();
  expand(false);
  setMotion(false);
  const hash=location.hash.slice(1);
  page=Object.hasOwn(pages,hash)?hash:"overview";
  for(const key in pages) $(key).hidden=page!==key;
  for(const a of document.querySelectorAll("nav a")) {
    if(a.hash==="#"+page) a.setAttribute("aria-current","page");
    else a.removeAttribute("aria-current");
  }
  [$("title").textContent,$("subtitle").textContent]=pages[page];
  $("demo").hidden=page!=="overview";
  document.querySelector(".run-controls").hidden=page!=="overview" && page!=="runs";
  if(page==="performance") {scores();drawTraining()}
  renderRun();
  window.scrollTo(0,0);
}
window.addEventListener("hashchange",route);
for(const link of document.querySelectorAll('a[href^="#"]')) {
  link.addEventListener("click",e=>{
    if(link.hash===location.hash) {
      e.preventDefault();
      route();
    }
  });
}
setMetric("U");
route();
