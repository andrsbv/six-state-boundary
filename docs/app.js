/* The atlas runs from local files. All data and arithmetic stay in this tab. */
(() => {
  "use strict";
  const $ = id => document.getElementById(id);
  const S = SixState, xs = ["X","Y","Z"];
  const url = new URL(location.href), params = url.searchParams;
  let es = params.get("lang") === "es";
  const tr = (en,sp) => es ? sp : en;
  const f = (v,n=2) => v.toLocaleString(es ? "es-EC" : "en-US", {
    minimumFractionDigits:n, maximumFractionDigits:n, useGrouping:n === 0
  });
  const signed = (v,n=4) => Math.abs(v) < S.EPS ? f(0,n) :
    (v < 0 ? "−" : "+") + (Math.abs(v)<.5*10**(-n) ? Math.abs(v).toExponential(2) : f(Math.abs(v),n));
  const percent = q => q.map(v=>f(v*100)).join(" / ")+"%";
  const clamp = (x,a,b) => Math.min(b,Math.max(a,x));
  const side = z => Math.abs(z) <= S.EPS ? "boundary" : z > 0 ? "positive" : "negative";
  const colors = {negative:"#b21b3c",positive:"#155267",boundary:"#172937"};
  const rule = (a,b,c,d,color="#bccad2",extra="") =>
    '<line x1="'+a+'" y1="'+b+'" x2="'+c+'" y2="'+d+'" stroke="'+color+'" '+extra+'/>';
  const label = (a,b,t,align="middle") =>
    '<text x="'+a+'" y="'+b+'" text-anchor="'+align+'">'+t+'</text>';
  const text = (id, value) => { $(id).textContent = value; };
  const base = [1/3,1/3,1/3], vertices = [[90,336],[270,24],[450,336]];
  let detailed=false;
  $("method").value=params.get("method")==="projected"?"projected":"mixture";
  $("method").onchange=()=>render();
  let m=.28, w=base.slice(), zoom=true, seed=8, run, q, mapZoom;
  const translations = Array.from(document.querySelectorAll("[data-es]"),item=>[item,item.textContent]);
  const validSeed = n => Number.isSafeInteger(n) && n>=0 && n<=4294967295;
  if (params.has("m") && params.has("w")) {
    const v = Number(params.get("m")), a = params.get("w").split(",").map(Number);
    if (v>=0 && v<=.5 && a.length===3 && a.every(t=>Number.isFinite(t)&&t>=0&&t<=1) &&
        Math.abs(a[0]+a[1]+a[2]-1)<1e-10) {
      m=v; w=a.map(x=>x/(a[0]+a[1]+a[2])); zoom=params.get("zoom")!=="0";
    }
  }
  if(params.has("seed") && validSeed(Number(params.get("seed")))) seed=Number(params.get("seed"));

  // A reference is a point on a specific mean-error slice. Its position
  // on a different slice would be misleading, so only show deltas there.
  // A pin is just the three error probabilities. Derive weights locally and
  // reject unphysical triples without changing the independently parsed channel.
  function readPin(raw) {
    if (!raw || raw.length>120) return null;
    const parts=raw.split(",");
    if(parts.length!==3 || !parts.every(t=>/^(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?$/i.test(t))) return null;
    const rates=parts.map(Number);
    if (rates.some(t=>!Number.isFinite(t) || t<0 || t>.5)) return null;
    const m=rates.reduce((a,b)=>a+b,0)/3;
    try {
      const w=S.weights(rates);
      if(w.some(t=>t < -S.EPS || t > 1+S.EPS)) return null;
      return {m,w:w.map(t=>clamp(t,0,1)),zoom:params.get("pinZoom")!=="0",rates};
    } catch { return null; }
  }
  let reference = readPin(params.get("pin"));
  function permalink() {
    const target=new URL(location.href);
    target.hash="";
    target.search=new URLSearchParams({m,w:w.join(","),zoom:zoom?1:0,seed,method:$("method").value,lang:es?"es":"en"});
    if(reference) {
      target.searchParams.set("pin",reference.rates.join(","));
      if(!reference.zoom) target.searchParams.set("pinZoom","0");
    }
    return target.href;
  }
  const snapshot = () => ({m, w:w.slice(), zoom, rates:q.slice()});
  $("hold").onclick = () => { reference=snapshot(); comparison(); };
  $("forget").onclick = () => {
    reference=null;
    comparison();
    $("hold").focus();
  };
  $("exchange").onclick = () => {
    if (!reference) return;
    const saved=reference;
    reference=snapshot();
    setChannel(saved.m, saved.w, saved.zoom);
  };

  function comparison() {
    const saved=reference;
    $("ghost").replaceChildren();
    $("memoryHint").hidden=!!saved;
    $("link").hidden=true;
    $("pairLink").hidden=!saved;
    if (saved) $("pairLink").href=permalink();
    else $("pairLink").removeAttribute("href");
    text("share", saved ? tr("Copy comparison","Copiar comparación") : tr("Copy link","Copiar enlace"));
    for(const id of ["exchange","forget","deltas"]) $(id).hidden=!saved;
    text("hold",saved ? tr("Replace pin","Volver a fijar") : tr("Pin channel","Fijar referencia"));
    if(!saved) { text("deltas",""); return; }
    const change=q.map((v,i)=>xs[i]+" "+signed(100*(v-saved.rates[i]),2));
    const delta=S.margin(q)-S.margin(saved.rates);
    let note="";
    if(Math.abs(saved.m-m)>1e-12) {
      note=tr("Different mean. Marker hidden.","Media distinta. Referencia fuera del mapa.");
    } else if(S.slice(m).size>S.EPS) {
      const [x,y]=point(saved.w), [a,b]=point(w);
      if(x>=0 && y>=0 && x<=540 && y<=360) {
        $("ghost").innerHTML=rule(x,y,a,b,"#fff",'stroke-width="2" stroke-dasharray="5 4"')+
          '<rect x="'+(x-6)+'" y="'+(y-6)+'" width="12" height="12" fill="#152543" stroke="#fff" stroke-width="2"/>';
      } else note=tr("Use the full map to see the pin.","Usa el mapa completo para ver la referencia.");
    }
    text("deltas",tr("Current minus pin","Actual menos referencia")+" · ΔD "+signed(delta,5)+
      " · "+change.join(" / ")+" pp. "+note);
  }

  function point(weights) {
    const xy = [0,1].map(i=>weights.reduce((a,v,j)=>a+v*vertices[j][i],0));
    return [270+(xy[0]-270)*mapZoom,(mapZoom>1?180:232)+(xy[1]-232)*mapZoom];
  }

  function project(x,y) {
    // Convert from viewBox space to barycentric coordinates, then clip to
    // the simplex along the ray from the centroid.
    const dy=(y-(mapZoom>1?180:232))/mapZoom, dx=(x-270)/mapZoom;
    const v=[dy/624-dx/360, -dy/312, dy/624+dx/360];
    const k=1/Math.max(1,...v.map(t=>-3*t));
    return v.map(t=>Math.max(0,1/3+t*k));
  }

  function map(s,d) {
    mapZoom=zoom && s.size>S.EPS ? 4.2 : 1;
    // A chosen point must remain visible when returning to the magnified view.
    const [tx,ty]=point(w);
    if(tx<0 || tx>540 || ty<0 || ty>360) {mapZoom=1;zoom=false}
    $("zoom").disabled=s.size<S.EPS;
    $("zoom").setAttribute("aria-pressed",String(mapZoom>1));
    text("zoom",mapZoom>1 ? tr("Full map","Ver todo") : tr("Zoom to center","Ampliar centro"));
    text("mapTitle",tr("Physical channels at ","Canales físicos al ")+f(m*100)+"%");
    const tri = r => xs.map((_,i)=>point(base.map((v,j)=>v+r*((j===i?1:0)-v))).join(",")).join(" ");
    const only=s.size<S.EPS;
    let land="",grid="",marker="";
    if (!only) {
      land='<polygon points="'+tri(1)+'" fill="#285467" stroke="#cbe2e8" stroke-width="1.6"/>';
      if (s.min<=S.EPS && s.radius>1e-10) {
        land+='<polygon points="'+tri(s.radius)+'" fill="url(#hatch)" stroke="#ffc5d0" stroke-width="2"/>';
      }
      if (s.min>=-S.EPS && Math.abs(s.min)<S.EPS) {
        const [x,y]=point(base);
        land+='<circle cx="'+x+'" cy="'+y+'" r="4" fill="#bd1638"/>';
      }
      const step=mapZoom>1?36:9;
      for(let i=0;i<3;i++){
        for(let k=1;k<step;k++){
          const a=[0,0,0],b=[0,0,0];
          a[i]=b[i]=k/step;
          a[(i+1)%3]=b[(i+2)%3]=1-k/step;
          const [x1,y1]=point(a),[x2,y2]=point(b);
          grid+=rule(x1,y1,x2,y2,"#cbdefc",'opacity="'+(k%3===0?.31:.13)+'"');
        }
      }
      if (mapZoom===1) {
        grid+=label(79,316,"X","end")+label(270,18,"Y")+label(460,316,"Z","start");
      } else {
        grid+=label(16,26,"4.2×","start")+label(524,26,"Y ↑","end")+
          label(16,341,"X ↙","start")+label(524,341,"Z ↘","end");
      }
      if (s.root!==null && s.radius>0 && s.radius<.4 && mapZoom>1) {
        const v=point([1/3-s.radius/3,1/3+2*s.radius/3,1/3-s.radius/3]);
        if(v[1]>42)grid+=label(270,v[1]-10,"D = 0");
      }
    }
    const [x,y]=point(only?base:w);
    // The three continuous axes through the selection give its barycentric reading.
    if(!only) for(const [dx,dy] of [[800,0],[400,693.333],[400,-693.333]])
      grid+=rule(x-dx,y-dy,x+dx,y+dy,"#ffe5ed",'opacity=".65" stroke-dasharray="4,4"');
    marker=rule(x-19,y,x+19,y,"#fafcfd")+rule(x,y-19,x,y+19,"#fafcfd")+
      '<circle cx="'+x+'" cy="'+y+'" r="9" stroke="#102537" stroke-width="1.7" fill="#fff"/>'+
      '<circle cx="'+x+'" cy="'+y+'" r="5" fill="'+colors[side(d)]+'"/>';
    if(only)grid+=label(270,180,tr("One channel","Un solo canal"));
    $("land").innerHTML=land; $("guide").innerHTML=grid; $("pin").innerHTML=marker;
    const help = only ? tr("Only the symmetric channel is physical here.","Aquí solo el canal simétrico es físico.") :
      tr("Drag the marker or use the arrow keys. Moving toward a letter reduces that basis error. The mean stays fixed.",
         "Arrastra el punto o usa las flechas. Acercarte a una letra reduce el error de esa base. La media se mantiene.");
    comparison();
    text("maphelp",help); text("mapDesc",help+" "+percent(q));
  }

  function render(reset=true) {
    const s=S.slice(m);
    q=S.rates(m,w);
    const d=S.margin(q), which=side(d);
    $("mean").value=Math.round(m*10000);
    text("value",f(m*100,Math.abs(m-S.threshold)<1e-12?4:2)+"%");
    $("mean").setAttribute("aria-valuetext",$("value").textContent);
    for (const [id,triple] of [["A",[.28,.28,.28]],["B",[.23,.28,.33]]]) {
      $(id).setAttribute("aria-pressed",String(q.every((v,i)=>Math.abs(v-triple[i])<1e-10)));
    }
    $("edge").setAttribute("aria-pressed",String(which==="boundary"));
    $("rates").innerHTML=q.map((v,i)=>'<div class="bar"><b>'+xs[i]+'</b><div class="track" style="--avg:'+
      200*m+'%"><i style="width:'+200*v+'%"></i></div><span>'+f(100*v)+'%</span></div>').join("");
    text("range",signed(s.min)+" … "+signed(s.max));
    text("fidelity",f(s.fidelity,4)); text("margin",signed(d,5));
    $("margin").parentNode.parentNode.dataset.side=which;
    text("conclusion",{
      positive:tr("Positive asymptotic rate possible","Tasa asintótica positiva posible"),
      negative:tr("Positive asymptotic rate excluded","Tasa asintótica positiva excluida"),
      boundary:tr("At the numerical boundary","En la frontera numérica")
    }[which]);
    text("meaning",s.root===null ?
      (s.min>0 ? tr("Every physical channel at this mean has positive margin.","Todo canal físico con esta media tiene margen positivo.") :
        tr("Every physical channel at this mean has negative margin.","Todo canal físico con esta media tiene margen negativo.")) :
      tr("At this mean D turns positive when the largest basis error exceeds ","Para esta media D se vuelve positivo si el mayor error supera el ")+f(100*s.root,4)+"%.");
    text("sampleRates",percent(q));
    map(s,d);
    sensitivity();
    if(reset) run=S.experiment(q,seed,$("method").value);
    text("cmd","python -m sixstate replay six-state.csv --method "+$("method").value);
    sample();
  }

  function sensitivity(){
    const answers=S.sensitivity(q);
    const locked=$("fixed").getAttribute("aria-pressed")==="true";
    const path=locked?answers.fixed:answers.free;
    const units=x=>f(x*100,5)+" pp";
    text("freeR",units(answers.free.radius));
    text("fixedR",answers.fixed?units(answers.fixed.radius):tr("Unreachable","Inalcanzable"));
    const part=path?.radius?Number($("travel").value)/100:0;
    const target=path?path.rates:q;
    const current=q.map((x,i)=>x+(target[i]-x)*part);
    const length=path?.radius||0;
    $("travel").disabled=!length;
    $("adopt").disabled=!length||!part;
    text("progress",length?f(100*part,0)+"%":"—");
    text("pathMean",f(current.reduce((s,v)=>s+v)*100/3,5)+"%");
    const d=S.margin(current);
    text("pathMargin",signed(d,7));
    $("pathMargin").dataset.side=side(d);
    text("pathRadius",path?units(part*length):"—");
    text("pathNote",!path ?
      tr("No channel at this mean has zero margin. Unlock the mean to reach it.",
         "Ningún canal con esta media tiene margen cero. Prueba con la media libre.") :
      !length ? tr("The selected channel is already on the numerical boundary.",
                   "El canal seleccionado ya está en la frontera numérica.") :
      tr("Move the slider to preview the rates. Applying them to the map restarts the simulated sample.",
         "Mueve el control para explorar las tasas. Al aplicarlas al mapa se reinicia la muestra simulada."));
    const center=214;
    let svg=label(center,22,"0 pp")+label(525,22,tr("Rates","Tasas"),"end");
    svg+=rule(center,34,center,183,"#779c94",'stroke-dasharray="3 3"');
    for(const [i,v] of current.entries()){
      const y=60+52*i, end=center+(target[i]-q[i])*154/(length||1);
      const x=center+(end-center)*part, color=end>=center?"#235667":"#b21b3c";
      svg+=label(16,y+5,xs[i],"start")+rule(52,y,376,y,"#c5d4ce")+
        rule(center,y,x,y,color,'stroke-width="4"')+
        rule(end,y-12,end,y+12,color,'stroke-width="2"')+
        '<circle cx="'+x+'" cy="'+y+'" r="6" fill="'+color+'" stroke="white" stroke-width="1.5"/>'+
        label(525,y+5,f(v*100,5)+"%","end");
      svg+=label(center,y+21,signed((v-q[i])*100,5)+" pp");
    }
    $("offsets").innerHTML=svg;
    $("offsets").setAttribute("aria-label","X / Y / Z "+current.map(v=>f(v*100,5)+"%").join(" / "));
    $("adopt").onclick=()=>{
      setChannel(current.reduce((s,v)=>s+v)/3,S.weights(current),false);
      $("map").focus({preventScroll:true});
      $("atlas").scrollIntoView();
    };
  }
  for(const key of ["free","fixed"]){
    $(key).onclick=()=>{
      for(const option of ["free","fixed"])$(option).setAttribute("aria-pressed",String(option===key));
      sensitivity();
    };
  }
  $("travel").oninput=sensitivity;

  function sample() {
    const last=run.rows.at(-1), truth=S.margin(q);
    const lastMean=S.margin(last.counts.map(x=>x/last.n));
    const same=last.decision==="undecided";
    text("counts",last.counts.map(v=>f(v,0)).join(" / "));
    text("pairs",f(3*last.n,0)+tr(" pairs"," pares"));
    text("stage",tr("Look ","Lote ")+run.rows.length+" / 11");
    text("estimate",signed(lastMean,5));
    text("interval",last.low===null ? "—" : "["+signed(last.low,5)+tr(", "," … ")+signed(last.high,5)+"]");
    $("decision").dataset.side=last.decision;
    text("decision",same ? (run.done()?tr("Budget exhausted. Undecided.","Presupuesto agotado. Sin decisión."):
      tr("Zero is still inside. Keep measuring.","El cero sigue dentro. Sigue midiendo.")) :
      ({positive:tr("Stop. Positive margin.","Fin. Margen positivo."),
        negative:tr("Stop. Negative margin.","Fin. Margen negativo."),
        incompatible:tr("Stop. Check the model assumptions.","Fin. Revisa los supuestos del modelo.")})[last.decision]);
    $("step").disabled=$("finish").disabled=run.done();
    $("seed").value=seed;
    const visible=run.rows.filter(a=>a.low!==null);
    const ymax=Math.max(.000001,Math.abs(truth),...visible.flatMap(a=>[Math.abs(a.low),Math.abs(a.high)]))*1.08;
    const y=v=>129-107*v/ymax;
    let chart="";
    for(const t of [ymax,0,-ymax]){
      chart+=rule(84,y(t),525,y(t),t?"#c8cfce":"#172937")+
        label(76,y(t)+5,signed(t,3),"end");
    }
    chart+=rule(84,y(truth),525,y(truth),"#b11a39",'stroke-dasharray="5,4" stroke-width="1.7"');
    for(let i=0;i<11;i++){
      const x=105+40*i;
      chart+=label(x,262,String(i+1));
      const r=run.rows[i];
      if(!r || r.low===null) continue;
      const c=i===run.rows.length-1?"#122732":"#587380";
      chart+=rule(x,y(r.low),x,y(r.high),c,'stroke-width="3"');
      for(const value of [r.low,r.high])chart+=rule(x-9,y(value),x+9,y(value),c,'stroke-width="2.5"');
    }
    const focus=detailed && last.low!==null;
    $("detail").disabled=last.low===null;
    $("detail").setAttribute("aria-pressed",String(focus));
    text("detail",focus ? tr("Show all batches","Ver todos los lotes") :
      tr("Inspect latest interval","Ampliar último intervalo"));
    text("caption",focus ?
      tr("The tinted segment spans the latest 99% interval. A gap from zero allows a strict decision.",
         "El segmento coloreado abarca el último intervalo del 99 %. Al quedar separado del cero, se puede decidir.") :
      tr("Each column doubles the sample. The dashed line marks the true margin. The scale follows the data.",
         "Cada columna duplica la muestra. La línea punteada indica el margen verdadero. La escala se ajusta a los datos."));
    if(focus) {
      const left=Math.min(0,last.low), right=Math.max(0,last.high);
      const X=v=>85+370*(v-left)/(right-left);
      const tint=colors[last.decision] || colors.boundary;
      chart=rule(32,132,508,132,"#87989d")+
        rule(X(0),101,X(0),163,"#102536",'stroke-dasharray="4,3" stroke-width="2"')+
        label(X(0),55,tr("Zero","Cero"))+
        rule(X(last.low),132,X(last.high),132,tint,'stroke-width="13"')+
        rule(X(last.low),103,X(last.low),158,tint,'stroke-width="3"')+
        rule(X(last.high),103,X(last.high),158,tint,'stroke-width="3"')+
        label(X(last.low),92,signed(last.low,6))+
        label(X(last.high),185,signed(last.high,6))+
        label(270,244,tr("Width  ","Amplitud  ")+f(last.high-last.low,6));
    }
    $("history").innerHTML=chart;
    $("history").setAttribute("aria-label",tr("Current interval ","Intervalo actual ")+$("interval").textContent);
  }

  function setChannel(v,a,z=true){m=v;w=a;zoom=z;render()}
  $("A").onclick=()=>setChannel(.28,base.slice());
  $("B").onclick=()=>setChannel(.28,S.weights([.23,.28,.33]));
  $("edge").onclick=()=>{
    const t=S.slice(.28).root;
    setChannel(.28,S.weights([.56-t,.28,t]));
  };
  $("symmetric").onclick=()=>setChannel(S.threshold,base.slice());
  $("zoom").onclick=()=>{
    if(!zoom){
      mapZoom=4.2;
      const [x,y]=point(w);
      if (x<13 || x>527 || y<13 || y>347) {
        // Zooming is a view operation. Never replace the selected rates.
        text("maphelp",tr("Select a point nearer the center to zoom.","Elige un punto más cerca del centro para ampliar."));
        mapZoom=1;
        return;
      }
    }
    zoom=!zoom; map(S.slice(m),S.margin(q));
  };
  $("mean").oninput=e=>{m=Number(e.target.value)/10000;render()};
  const mapEl=$("map");
  function move(e){
    if(S.slice(m).size<S.EPS) return;
    const position=mapEl.createSVGPoint();
    position.x=e.clientX;position.y=e.clientY;
    const p=position.matrixTransform(mapEl.getScreenCTM().inverse());
    w=project(clamp(p.x,12,528),clamp(p.y,12,348));render();
  }
  mapEl.onpointerdown=e=>{if(e.button!==0)return;mapEl.setPointerCapture(e.pointerId);move(e)};
  mapEl.onpointermove=e=>{if(mapEl.hasPointerCapture(e.pointerId))move(e)};
  mapEl.onkeydown=e=>{
    const delta={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[e.key];
    if(!delta)return;
    e.preventDefault();
    const p=point(w), k=e.shiftKey?12:2;
    w=project(p[0]+k*delta[0],p[1]+k*delta[1]);render();
  };
  $("detail").onclick=()=>{detailed=!detailed;sample()};
  $("seed").onchange=()=>{
    const v=$("seed").valueAsNumber;
    if(validSeed(v))seed=v;
    render();
  };
  $("new").onclick=()=>{seed=(seed+1)>>>0;render()};
  $("again").onclick=()=>render();
  $("step").onclick=()=>{run.advance();sample()};
  $("finish").onclick=()=>{while(!run.done())run.advance();sample()};
  $("csv").onclick=()=>{
    const a=document.createElement("a");
    a.href=URL.createObjectURL(new Blob([run.csv()],{type:"text/csv"}));
    a.download="six-state.csv";document.body.appendChild(a);a.click();a.remove();
    setTimeout(()=>URL.revokeObjectURL(a.href),2000);
  };
  $("share").onclick=async()=>{
    const target=permalink();
    try{
      await navigator.clipboard.writeText(target);
      if (target===permalink()) text("share",tr("Link copied","Enlace copiado"));
    }catch{
      if (target!==permalink()) return;
      $("link").value=target;$("link").hidden=false;$("link").select();
    }
  };

  // Family means are re-derived from both checked-in CSV files by scripts/results.py.
  function results(){
    const data=[["26.8 / 28.1 / 28.9", 0.00407, 0.0], ["25.1 / 27.5 / 30.5", 3.82118, 3.61488], ["23.2 / 32.1 / 32.1", 1.13207, 0.38016], ["25.2 / 25.2 / 32.6", 5.35815, 5.8336], ["27 / 27 / 27", -2.62184, -2.54986], ["28.8 / 29.2 / 29.9", 1.2165, 0.90903], ["20.6 / 23.5 / 35.2", 6.33129, 5.93202]];
    let t="<table><thead><tr><th>X / Y / Z (%)</th><th class='impact'>"+
      tr("Saving","Ahorro")+"</th><th>"+tr("Run 1","Serie 1")+"</th><th>"+
      tr("Run 2","Serie 2")+"</th></tr></thead><tbody>";
    for(const [name,a,b] of data){
      const left=33+Math.min(0,a*9);
      t+="<tr><td>"+(es?name.replaceAll(".",","):name)+'</td><td class="impact"><i style="left:'+left+
        "%;width:"+Math.abs(a)*9+"%;background:"+colors[side(a)]+'"></i></td><td>'+
        signed(a,a && Math.abs(a)<.01?3:2)+"%</td><td>"+signed(b,b && Math.abs(b)<.01?3:2)+"%</td></tr>";
    }
    $("resultsTable").innerHTML=t+"</tbody></table>";
  }

  // [X,Y,Z,D,run1,run2]. Each run stores savings, mean pairs, unresolved trials and discordant batch counts.
  const grid=[[0.28180194846605,0.29393398282202,0.3,-0.03,[25.424528,62109,46318,0,0,[[0,0],[2,0],[53,0],[746,0],[959,0],[1,0],[0,0],[0,0],[0,0],[0,0]]],[25.350127,62338,46535,0,0,[[0,0],[2,0],[49,0],[706,0],[977,0],[3,0],[0,0],[0,0],[0,0],[0,0]]]],[0.2662710680807,0.28875702269357,0.3,-0.012,[28.681214,394184,281127,0,0,[[0,0],[0,0],[0,0],[1,0],[19,0],[282,0],[1408,0],[429,0],[0,0],[0,0]]],[28.457391,393434,281473,0,0,[[0,0],[0,0],[0,0],[0,0],[20,0],[253,0],[1401,0],[428,0],[0,0],[0,0]]]],[0.26125230628091,0.28708410209364,0.3,-0.006,[30.369202,1589578,1106836,0,0,[[0,0],[0,0],[0,0],[0,0],[0,0],[1,0],[32,0],[299,0],[1527,0],[445,0]]],[30.113469,1590469,1111523,0,0,[[0,0],[0,0],[0,0],[0,0],[0,0],[3,0],[24,0],[282,0],[1461,0],[473,0]]]],[0.25835874078209,0.2861195802607,0.3,-0.0025,[1.273827,3069000,3029906,3959,3108,[[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[1,0],[8,0],[100,0]]],[1.468521,3067500,3022453,3911,3047,[[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[1,0],[4,0],[10,0],[114,0]]]],[0.25630682287831,0.2854356076261,0.3,0.0,[0.0,3072000,3072000,4096,4096,[[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0]]],[0.0,3072000,3072000,4096,4096,[[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0]]]],[0.25426708285152,0.28475569428384,0.3,0.0025,[1.078324,3069000,3035906,3926,3216,[[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[1,0],[10,0],[83,0]]],[0.729548,3071250,3048844,3960,3246,[[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[1,0],[3,0],[58,0]]]],[0.25143149884133,0.28381049961378,0.3,0.006,[24.691611,1599797,1204781,0,0,[[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[7,0],[154,0],[1190,0],[419,0]]],[26.509221,1598766,1174945,0,0,[[0,0],[0,0],[0,0],[0,0],[0,0],[1,0],[19,0],[185,0],[1225,0],[469,0]]]],[0.24662343031831,0.2822078101061,0.3,0.012,[19.936283,400945,321012,0,0,[[0,0],[0,0],[0,0],[0,0],[1,0],[76,0],[827,0],[420,0],[0,0],[0,0]]],[21.088494,409324,323004,0,0,[[0,0],[0,0],[0,0],[0,0],[0,0],[61,0],[947,0],[430,0],[1,0],[0,0]]]],[0.23257653858252,0.27752551286084,0.3,0.03,[5.869035,67289,63340,0,0,[[0,0],[0,0],[0,6],[0,47],[348,0],[7,0],[0,0],[0,0],[0,0],[0,0]]],[5.907626,67507,63519,0,0,[[0,1],[0,1],[0,8],[0,51],[353,1],[8,0],[0,0],[0,0],[0,0],[0,0]]]],[0.24931888472427,0.30977296157476,0.34,-0.03,[21.165897,60308,47543,0,0,[[0,0],[0,0],[47,0],[589,0],[781,0],[1,0],[0,0],[0,0],[0,0],[0,0]]],[22.042335,60621,47259,0,0,[[0,0],[2,0],[44,0],[612,0],[819,0],[2,0],[0,0],[0,0],[0,0],[0,0]]]],[0.23434844134591,0.30478281378197,0.34,-0.012,[24.953537,378328,283922,0,0,[[0,0],[0,0],[0,0],[0,0],[20,0],[252,0],[1213,0],[335,0],[0,0],[0,0]]],[25.220611,379805,284016,0,0,[[0,0],[0,0],[0,0],[0,0],[14,0],[252,0],[1198,0],[358,0],[0,0],[0,0]]]],[0.22950035663356,0.30316678554452,0.34,-0.006,[26.258765,1551000,1143727,0,0,[[0,0],[0,0],[0,0],[0,0],[0,0],[3,0],[29,0],[261,0],[1260,0],[387,0]]],[25.986862,1541344,1140797,0,0,[[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[13,0],[258,0],[1292,0],[356,0]]]],[0.22670302860058,0.30223434286686,0.34,-0.0025,[1.037021,3069188,3037359,3883,3171,[[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[1,0],[1,0],[7,0],[81,0]]],[0.779435,3067125,3043219,3896,3213,[[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[1,0],[9,0],[59,0]]]],[0.22471842153019,0.30157280717673,0.34,0.0,[0.0,3072000,3072000,4096,4096,[[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0]]],[0.0,3072000,3072000,4096,4096,[[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0]]]],[0.22274483908556,0.30091494636185,0.34,0.0025,[0.641339,3069750,3050062,3900,3318,[[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[3,0],[51,0]]],[0.739428,3068250,3045562,3876,3279,[[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[3,0],[59,0]]]],[0.22,0.3,0.34,0.006,[21.662244,1554656,1217883,0,0,[[0,0],[0,0],[0,0],[0,0],[0,0],[1,0],[8,0],[140,0],[1000,0],[362,0]]],[20.999333,1546031,1221375,0,0,[[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[6,0],[128,0],[994,0],[336,0]]]],[0.2153426265657,0.29844754218857,0.34,0.012,[15.316695,390199,330434,0,0,[[0,0],[0,0],[0,0],[0,0],[0,0],[52,0],[631,0],[307,0],[1,0],[0,0]]],[15.899133,393152,330645,0,0,[[0,0],[0,0],[0,0],[0,0],[0,0],[65,0],[639,0],[331,0],[0,0],[0,0]]]],[0.20171439361245,0.29390479787082,0.34,0.03,[0.532741,65991,65640,0,0,[[0,0],[0,0],[0,8],[0,126],[69,2],[14,0],[0,0],[0,0],[0,0],[0,0]]],[0.015688,65363,65353,0,0,[[0,0],[0,1],[0,14],[0,133],[63,0],[4,0],[0,0],[0,0],[0,0],[0,0]]]],[0.20630682287831,0.3354356076261,0.4,-0.03,[13.148027,55862,48517,0,0,[[0,0],[0,0],[23,0],[342,0],[450,0],[0,0],[0,0],[0,0],[0,0],[0,0]]],[13.068808,55819,48524,0,0,[[0,0],[0,0],[22,0],[336,0],[447,0],[1,0],[0,0],[0,0],[0,0],[0,0]]]],[0.1918799084106,0.33062663613687,0.4,-0.012,[15.601656,348258,293924,0,0,[[0,0],[0,0],[0,0],[3,0],[13,0],[161,0],[733,0],[171,0],[0,0],[0,0]]],[15.293114,350227,296666,0,0,[[0,0],[0,0],[0,0],[1,0],[10,0],[138,0],[757,0],[157,0],[0,0],[0,0]]]],[0.18719840132657,0.32906613377552,0.4,-0.006,[16.359397,1402219,1172824,0,0,[[0,0],[0,0],[0,0],[0,0],[1,0],[1,0],[13,0],[168,0],[770,0],[183,0]]],[16.368227,1410984,1180031,0,0,[[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[13,0],[171,0],[795,0],[174,0]]]],[0.18449521206966,0.32816507068989,0.4,-0.0025,[0.633531,3063188,3043781,3780,3349,[[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[1,0],[3,0],[50,0]]],[0.676006,3064875,3044156,3762,3301,[[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[1,0],[6,0],[52,0]]]],[0.18257653858252,0.32752551286084,0.4,0.0,[0.0,3072000,3072000,4096,4096,[[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0]]],[0.0,3072000,3072000,4096,4096,[[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0]]]],[0.18066783243265,0.32688927747755,0.4,0.0025,[0.42837,3063938,3050812,3744,3373,[[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[4,0],[33,0]]],[0.318237,3063750,3054000,3785,3434,[[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[26,0]]]],[0.17801209697088,0.32600403232363,0.4,0.006,[10.725955,1413117,1261547,0,0,[[0,0],[0,0],[0,0],[0,0],[0,0],[0,1],[0,0],[65,0],[476,0],[150,0]]],[11.151008,1422938,1264266,0,0,[[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[1,0],[60,0],[500,0],[158,0]]]],[0.17350298805967,0.32450099601989,0.4,0.012,[4.923415,356912,339340,0,0,[[0,0],[0,0],[0,0],[0,1],[0,0],[0,10],[175,1],[103,0],[0,0],[0,0]]],[5.205344,355254,336762,0,0,[[0,0],[0,0],[0,0],[0,0],[0,2],[0,14],[177,1],[113,0],[0,0],[0,0]]]],[0.160288568297,0.32009618943233,0.4,0.03,[-12.837277,58252,65730,0,0,[[0,0],[0,1],[0,30],[0,343],[0,457],[0,1],[0,0],[0,0],[0,0],[0,0]]],[-14.040346,58165,66331,0,0,[[0,0],[0,5],[0,25],[0,338],[0,519],[0,1],[0,0],[0,0],[0,0],[0,0]]]],[0.16950035663356,0.36316678554452,0.46,-0.03,[-1.466844,48334,49043,0,0,[[0,0],[0,4],[0,28],[0,104],[4,5],[0,0],[0,0],[0,0],[0,0],[0,0]]],[-1.34592,48105,48753,0,0,[[0,0],[0,4],[0,29],[0,89],[8,11],[0,0],[0,0],[0,0],[0,0],[0,0]]]],[0.1553426265657,0.35844754218857,0.46,-0.012,[1.609596,302871,297996,0,0,[[0,0],[0,0],[0,0],[0,0],[0,0],[5,1],[64,0],[19,0],[0,0],[0,0]]],[1.756801,306510,301125,0,0,[[0,0],[0,0],[0,0],[0,1],[0,0],[4,0],[73,0],[20,0],[0,0],[0,0]]]],[0.15074399124726,0.35691466374909,0.46,-0.006,[2.336024,1224035,1195441,0,0,[[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[21,0],[118,0],[12,0]]],[2.878406,1237664,1202039,0,0,[[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[2,0],[33,0],[127,0],[23,0]]]],[0.14808771195348,0.35602923731783,0.46,-0.0025,[0.14742,3052500,3048000,3470,3379,[[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[12,0]]],[0.134858,3058781,3054656,3483,3393,[[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[11,0]]]],[0.14620192616869,0.35540064205623,0.46,0.0,[0.0,3072000,3072000,4096,4096,[[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0]]],[0.0,3072000,3072000,4096,4096,[[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0]]]],[0.14432560640895,0.35477520213632,0.46,0.0025,[-0.073678,3053812,3056062,3444,3447,[[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,6]]],[-0.049113,3054188,3055688,3480,3482,[[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,4]]]],[0.14171439361245,0.35390479787082,0.46,0.006,[-4.023273,1232672,1282266,0,0,[[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,6],[0,72],[0,197],[0,15]]],[-4.253799,1213805,1265438,0,0,[[0,0],[0,0],[0,0],[0,0],[0,0],[0,1],[0,11],[0,75],[0,209],[0,13]]]],[0.13727947533481,0.35242649177827,0.46,0.012,[-10.992976,305309,338871,0,0,[[0,0],[0,0],[0,0],[0,0],[0,12],[0,158],[0,522],[0,56],[0,0],[0,0]]],[-11.657208,309727,345832,0,0,[[0,0],[0,0],[0,0],[0,2],[0,18],[0,149],[0,561],[0,65],[0,0],[0,0]]]],[0.12427282125181,0.34809094041727,0.46,0.03,[-36.435676,49263,67213,0,0,[[0,1],[0,5],[0,90],[0,787],[0,1107],[0,4],[0,0],[0,0],[0,0],[0,0]]],[-34.772593,49600,66847,0,0,[[0,2],[0,5],[0,68],[0,766],[0,1069],[0,1],[0,0],[0,0],[0,0],[0,0]]]]];
  const worst=grid.reduce((i,row,j)=>row[4][0]<grid[i][4][0]?j:i,0);
  let selected=worst;
  function inspect(i){
    selected=i;
    batches();
    const [x,y,z,d,a,b]=grid[i];
    const line=(l,r)=>'<div class="measure"><span>'+l+'</span><span>'+r+'</span></div>';
    const pair=(u,v)=>f(u,0)+" / "+f(v,0);
    $("grid").querySelectorAll("button").forEach((el,k)=>{
      el.setAttribute("aria-pressed",String(i===k));
      el.tabIndex=i===k?0:-1;
    });
    $("cell").innerHTML='<div class="topline"><span>X / Y / Z</span><span>'+percent([x,y,z])+'</span></div>'+
      '<div class="verdict" data-side="'+side(a[0])+'"><div><small>D = '+signed(d,4)+
      '</small><strong>'+signed(a[0],2)+'%</strong></div><p>'+tr("Savings on replication","Ahorro en la réplica")+
      '<br>'+signed(b[0],2)+'%</p></div>'+
      line(tr("Mean pairs","Pares medios"),tr("Run 1 / Run 2","Serie 1 / Serie 2"))+
      line("Clopper–Pearson",pair(a[1],b[1]))+line(tr("Projection","Proyección"),pair(a[2],b[2]))+
      line(tr("Undecided · CP","Sin decidir · CP"),pair(a[3],b[3]))+
      line(tr("Undecided · projection","Sin decidir · proy."),pair(a[4],b[4]));
  }
  // Both methods always consume the first 3,000 pairs. Each later batch is
  // charged only to the arms that were still active after the previous look.
  function batches(){
    const steps=grid[selected][4+Number($("series").value)][5];
    const extra=steps.map(([a,b],j)=>(b-a)*3000*2**j/4096);
    const peak=Math.max(...extra.map(Math.abs));
    const blocks=$("blocks");
    blocks.replaceChildren();
    function explain(j){
      const [a,b]=steps[j], n=3000*2**j;
      const line=(l,r)=>'<div class="measure"><span>'+l+'</span><span>'+r+'</span></div>';
      blocks.querySelectorAll("button").forEach((e,k)=>e.setAttribute("aria-pressed",String(j===k)));
      $("account").innerHTML=line(tr("Pairs before batch ","Pares antes del lote ")+(j+2),f(n,0))+
        line(tr("Only CP continued","Solo siguió CP"),f(a,0))+
        line(tr("Only projection continued","Solo siguió proyección"),f(b,0))+
        '<div class="measure" data-side="'+side(-extra[j])+'"><span>'+
          tr("Mean extra pairs","Pares extra en promedio")+'</span><span>'+signed(extra[j],2)+'</span></div>'+
        '<p class="math">('+f(b,0)+' − '+f(a,0)+') × '+f(n,0)+' / '+f(4096,0)+'</p>';
    }
    extra.forEach((v,j)=>{
      const button=document.createElement("button"), bar=document.createElement("i");
      button.title=tr("Batch ","Lote ")+(j+2)+" · "+signed(v,2)+tr(" extra pairs"," pares extra");
      button.setAttribute("aria-label",button.title);
      bar.style.height=(peak?Math.abs(v)/peak*40:0)+"%";
      bar.className=v>0?"extra":"saved";
      button.append(bar,document.createTextNode(String(j+2)));
      button.onclick=()=>explain(j);
      blocks.append(button);
    });
    explain(extra.map(Math.abs).indexOf(peak));
  }
  $("series").onchange=batches;

  function study(){
    const el=$("grid");
    el.innerHTML="<b>Z</b>"+grid.slice(0,9).map(r=>"<b>"+f(r[3]*1000,Math.abs(r[3])===.0025?1:0)+"</b>").join("");
    grid.forEach(([x,y,z,d,a],i)=>{
      if(i%9===0){
        const b=document.createElement("b");b.textContent=f(100*z,0)+"%";el.append(b);
      }
      const button=document.createElement("button"), value=a[0];
      // Retain the sign of small effects without displaying signed zero.
      const small=Math.abs(value)<1 && value!==0;
      button.textContent=small?f(value,1):(value>0?"+":"")+f(Math.round(value),0);
      button.title="Z = "+f(z*100,0)+"%, D = "+signed(d,4)+" · "+signed(value,2)+"%";
      button.setAttribute("aria-label",button.title);
      if(value!==0){
        // Two fixed hue ramps. Choose black or white from the tile luminance.
        const tint=value<0?[151,50,15]:[0,91,82], amount=Math.min(1,Math.abs(value)/31);
        const rgb=tint.map(c=>Math.round(242+(c-242)*(.11+.89*amount)));
        const [r,g,b]=rgb.map(c=>c/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4);
        button.style.background="rgb("+rgb.join(",")+")";
        button.style.color=.2126*r+.7152*g+.0722*b < .179?"white":"black";
      }
      button.onclick=()=>inspect(i);
      button.onkeydown=e=>{
        const delta={ArrowLeft:-1,ArrowRight:1,ArrowDown:9,ArrowUp:-9}[e.key];
        if(!delta)return;
        e.preventDefault();
        const j=clamp(i+delta,0,35);
        inspect(j);el.querySelectorAll("button")[j].focus();
      };
      el.append(button);
    });
    inspect(selected);
  }
  $("worst").onclick=()=>inspect(worst);
  $("load").onclick=()=>{
    const rates=grid[selected].slice(0,3);
    $("method").value="projected";
    setChannel(rates.reduce((a,b)=>a+b)/3,S.weights(rates),false);
    $("map").focus({preventScroll:true});
    $("atlas").scrollIntoView();
  };

  function translate(){
    $("pulses").href=es?"pulse.html?lang=es":"pulse.html";
    $("rotation").href=es?"axis.html?lang=es":"axis.html";
    $("controls").href=es?"crossbasis.html?lang=es":"crossbasis.html";
    document.documentElement.lang=es?"es":"en";
    for(const [node,en] of translations)node.textContent=es?node.dataset.es:en;
    text("lang",es?"EN":"ES");
    $("lang").setAttribute("aria-label",tr("Cambiar a español","Switch to English"));
    $("audit").href=es?"coincidences.html?lang=es":"coincidences.html";
    results();study();
  }
  $("lang").onclick=()=>{es=!es;translate();render(false)};
  translate();
  render();
})();
