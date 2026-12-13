/* The figure shows stored intervals. Python performs all statistical inference. */
(() => {
  "use strict";
  const $ = id => document.getElementById(id);
  const pairs = ["XY","XZ","YX","YZ","ZX","ZY"];
  const url = new URL(location.href);
  const read = (key, options, fallback) => options.includes(url.searchParams.get(key))
    ? url.searchParams.get(key) : fallback;
  const choices = ["1.00","1.10","1.25","1.50","2.00"];
  let es = url.searchParams.get("lang") === "es";
  let source = read("source",["waterloo","toronto"],"waterloo");
  let pair = read("pair",pairs,source === "waterloo" ? "YZ" : "ZX");
  let family = read("family",["9","18"],"9");
  let level = read("k",choices,"1.00");
  const tr = (en,spa) => es ? spa : en;
  const number = (v,d=0) => v.toLocaleString(es?"es-EC":"en-US",
    {minimumFractionDigits:d,maximumFractionDigits:d}).replace("-","−");
  const sign = (v,d=0) => (v>0?"+":"")+number(v,d);
  const mark = x => (50 + Math.log(x)*50/Math.log(2.25))+"%";
  const names = {positive:["Positive","Positivo"],incompatible:["Incompatible","Incompatible"],negative:["Negative","Negativo"],
    incomplete:["Incomplete","Incompleto"],undecided:["Unresolved","Sin resolver"]};
  const cells = ["00","01","10","11"];
  const labels = {X:["D","A"], Y:["R","L"], Z:["H","V"]};
  const translations = [...document.querySelectorAll("[data-es]")].map(el=>[el,el.textContent]);
  const press = (el,on) => el.setAttribute("aria-pressed",String(on));
  for (const name of pairs) {
    const el = document.createElement("button");
    el.id = "row"+name;
    el.innerHTML = "<b>"+name+"</b><span class='plot' aria-hidden='true'><i></i></span>"+
      "<span class='interval'></span><span class='flag'></span>";
    el.onclick = () => { pair=name; draw(); };
    $("rows").append(el);
  }
  for (const n of [0.5,0.75,1,1.5,2]) {
    const tick = document.createElement("span");
    tick.style.left = mark(n);
    tick.dataset.value = String(n);
    $("ticks").append(tick);
  }

  function detail(win,bands,counts) {
    $("pair").textContent = pair + tr(" / Fixed margins"," / Totales fijos");
    $("countPanel").hidden = !win;
    $("events").textContent = "";
    $("counts").replaceChildren();
    if (!win) {
      $("finding").textContent = tr(
        "The accessible text lists RH, RV, LH, LH. The repeated label makes the outcome order ambiguous. This setting stays missing at every K.",
        "La fuente accesible indica RH, RV, LH, LH. La etiqueta repetida deja ambiguo el orden de los resultados. Esta medición sigue ausente para cualquier K.");
      return;
    }
    const [lo,hi,shift] = win;
    const [low,high,minK] = bands;
    const dist = number(Math.abs(shift));
    $("events").textContent = "n = "+number(counts.reduce((a,b)=>a+b,0));
    $("finding").textContent = (shift ? tr(
      "The nearest compatible table is "+dist+" steps away. ",
      "La tabla compatible más cercana está a "+dist+" pasos. ") :
      tr("The observed table fits. ","La tabla observada es compatible. "))+
      tr("Interval ","Intervalo ")+number(low,6)+" – "+number(high,6)+
      tr(". Minimum K for this pair ",". K mínimo para este par ")+number(minK,6)+".";
    labels.X = source==="waterloo" ? ["+","−"] : ["D","A"];
    counts.forEach((n,i)=>{
      const row = document.createElement("tr");
      const change = i===0 || i===3 ? shift : -shift;
      const bits = cells[i];
      const name = labels[pair[0]][bits[0]]+labels[pair[1]][bits[1]];
      for (const v of [bits+" "+name,number(n),sign(change||0),number(n+change)]) {
        const cell = document.createElement(row.cells.length ? "td" : "th");
        if (!row.cells.length) cell.scope="row";
        cell.textContent = v;
        row.append(cell);
      }
      $("counts").append(row);
    });
    $("window").textContent = tr("Compatible first count ","Rango compatible de la primera celda ")+
      number(lo)+" – "+number(hi)+".";
  }

  function draw() {
    const isW = source==="waterloo", k=Number(level);
    const data = BASIS[source], {bands,cases} = data[family];
    const {joint,windows,margin} = cases[level];
    const lines = data.csv.trim().split("\n").slice(1).map(line=>line.split(","));
    const counts = Object.fromEntries(lines.map(([key,...c])=>[key,c.map(Number)]));
    const conflicts = pairs.filter(p=>windows[p]?.[2]);
    const total = Object.keys(bands).length;
    document.documentElement.lang=es?"es":"en";
    document.title=tr("The other six settings","Las otras seis mediciones")+" · Six-State Boundary";
    for (const [el,en] of translations) el.textContent=tr(en,el.dataset.es);
    $("lang").textContent=tr("ES","EN");
    $("lang").setAttribute("aria-label",tr("Cambiar a español","Switch to English"));
    $("audit").href="coincidences.html"+tr("","?lang=es");
    $("home").href=$("atlas").href="index.html"+tr("","?lang=es");
    for (const el of document.querySelectorAll("[data-source]")) press(el,el.dataset.source===source);
    for (const el of document.querySelectorAll("[data-family]")) press(el,el.dataset.family===family);
    for (const el of document.querySelectorAll("[data-k]")) {
      const n=Number(el.dataset.k);
      el.textContent=number(n,n%1?2:0);
      press(el,n===k);
    }
    $("verdict").textContent=tr(...names[joint]);
    $("joint").dataset.state=joint;
    $("reason").textContent=conflicts.length ?
      tr("Conflict at ","Conflicto en ")+conflicts.join(", ")+". " :
      tr("No observed conflict. ","Sin conflictos observados. ");
    if (total < 6) $("reason").textContent+=tr("YZ is missing.","Falta YZ.");
    $("margin").textContent=tr("Matched only","Solo coincidentes")+"    D ∈ ["+
      sign(margin[0],5)+", "+sign(margin[1],5)+"]";
    $("summary").textContent=conflicts.length+" / "+total+tr(" in conflict"," en conflicto");
    $("allowed").classList.toggle("point",k===1);
    $("allowed").textContent=k===1?tr("Allowed 1","Permitido 1"):
      tr("Allowed ","Permitido ")+number(1/k,3)+" – "+number(k,3);
    for (const el of $("ticks").children) {
      el.textContent=el.dataset.value.replace(".",tr(".",","));
    }
    $("rows").style.setProperty("--left",mark(1/k));
    $("rows").style.setProperty("--right",mark(k));
    $("rows").setAttribute("aria-label",tr("Control settings","Controles"));
    for (const key of pairs) {
      const el=$("row"+key), conflict=conflicts.includes(key), present=!!bands[key];
      press(el,pair===key);
      el.className=present?(conflict?"out":"in"):"absent";
      const bar=el.querySelector("i");
      bar.hidden=!present;
      if (present) {
        bar.style.left=mark(bands[key][0]);
        bar.style.right="calc(100% - "+mark(bands[key][1])+")";
      }
      el.querySelector(".interval").textContent=present?
        bands[key].slice(0,2).map(v=>number(v,4)).join(" – "):"—";
      el.querySelector(".flag").textContent=!present?tr("Missing","Ausente"):
        conflict?tr("Conflict","Conflicto"):tr("Fits","Encaja");
    }
    // At full scale the Waterloo YZ lower endpoint is under one pixel from 1.
    // Use a separate linear axis for the two limits, keeping the main plot fixed.
    $("magnifier").hidden=!(isW && pair==="YZ" && k===1);
    if (!$("magnifier").hidden) {
      for (const [size,id] of [["9","nine"],["18","eighteen"]]) {
        const val=data[size].bands.YZ[0];
        $(id).classList.toggle("chosen",size===family);
        $(id).textContent=size+" · "+number(val,6);
        $(id).style[size==="9"?"left":"right"]=(50+Math.abs(val-1)*5000)+"%";
      }
    }
    $("sensitivity").textContent=(family==="9"?
      tr("Planned analysis. The budget covers all nine pairs in this source.",
         "Análisis previsto. El riesgo se reparte entre nueve pares de esta fuente."):
      tr("Post hoc check. Reserving 18 positions across both sources widens the intervals.",
         "Análisis posterior. Al reservar 18 posiciones para ambas fuentes se amplían los intervalos."))+
      (isW?tr(" At K = 1, only the nine-comparison interval for YZ excludes one.",
              " Con K = 1, solo el intervalo para nueve comparaciones excluye el valor 1 en YZ."):
       tr(" The repeated LH label keeps YZ out of the analysis.",
          " La etiqueta LH repetida deja YZ fuera del análisis."));
    detail(windows[pair],bands[pair],counts[pair]);
    $("paper").href=isW?"https://arxiv.org/pdf/1005.1258#page=9":
      "https://central.bac-lac.gc.ca/.item?app=Library&id=TC-OTU-24293&oclc_number=1032959836&op=pdf#page=50";
    $("paper").textContent=isW?tr("Lavoie et al. · Table III","Lavoie et al. · Tabla III"):
      tr("Adamson · Table 2.1","Adamson · Tabla 2.1");
    $("cmd").textContent="python -m sixstate crosscheck examples/"+source+".csv --frame "+
      (isW?"phi-":"phi+")+" --k "+level+" --family "+family;
    url.search = new URLSearchParams({lang:es?"es":"en",source,k:level,family,pair});
    $("share").href=url.href;
    if (location.protocol!=="file:") history.replaceState(null,"",url.href);
  }

  $("save").onclick=()=>{
    const a=document.createElement("a");
    a.href=URL.createObjectURL(new Blob([BASIS[source].csv],{type:"text/csv"}));
    a.download=source+".csv";
    a.click();
    setTimeout(()=>URL.revokeObjectURL(a.href),1500);
  };
  $("lang").onclick=()=>{es=!es;draw();};
  for (const el of document.querySelectorAll("[data-source]")) el.onclick=()=>{
    if (source===el.dataset.source) return;
    source=el.dataset.source; pair=source==="waterloo"?"YZ":"ZX"; draw();
  };
  for (const el of document.querySelectorAll("[data-k]")) el.onclick=()=>{level=el.dataset.k;draw();};
  for (const el of document.querySelectorAll("[data-family]")) el.onclick=()=>{family=el.dataset.family;draw();};
  draw();
})();
