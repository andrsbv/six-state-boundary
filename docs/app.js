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
  const colors = {negative:"#aa3719",positive:"#244f9a",boundary:"#172937"};
  const rule = (a,b,c,d,color="#bccad2",extra="") =>
    '<line x1="'+a+'" y1="'+b+'" x2="'+c+'" y2="'+d+'" stroke="'+color+'" '+extra+'/>';
  const label = (a,b,t,align="middle") =>
    '<text x="'+a+'" y="'+b+'" text-anchor="'+align+'">'+t+'</text>';
  const text = (id, value) => { $(id).textContent = value; };
  const base = [1/3,1/3,1/3], vertices = [[90,336],[270,24],[450,336]];
  let detailed=false;
  let m=.28, w=base.slice(), zoom=true, seed=8, run, q, mapZoom;
  const translations = Array.from(document.querySelectorAll("[data-es]"),item=>[item,item.textContent]);
  const validSeed = n => Number.isSafeInteger(n) && n>=0 && n<=4294967295;
  if (params.has("m") && params.has("w")) {
    const v = Number(params.get("m")), a = params.get("w").split(",").map(Number);
    if (v>=0 && v<=.5 && a.length===3 && a.every(t=>Number.isFinite(t)&&t>=0&&t<=1) &&
        Math.abs(a[0]+a[1]+a[2]-1)<1e-10) {
      m=v; w=a; zoom=params.get("zoom")!=="0";
    }
  }
  if(params.has("seed") && validSeed(Number(params.get("seed")))) seed=Number(params.get("seed"));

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
      land='<polygon points="'+tri(1)+'" fill="#d5e4fa" stroke="#234f93" stroke-width="1.6"/>';
      if (s.min<=S.EPS && s.radius>1e-10) {
        land+='<polygon points="'+tri(s.radius)+'" fill="url(#hatch)" stroke="#b13f21" stroke-width="2"/>';
      }
      if (s.min>=-S.EPS && Math.abs(s.min)<S.EPS) {
        const [x,y]=point(base);
        land+='<circle cx="'+x+'" cy="'+y+'" r="4" fill="#a0371c"/>';
      }
      const step=mapZoom>1?36:9;
      for(let i=0;i<3;i++){
        for(let k=1;k<step;k++){
          const a=[0,0,0],b=[0,0,0];
          a[i]=b[i]=k/step;
          a[(i+1)%3]=b[(i+2)%3]=1-k/step;
          const [x1,y1]=point(a),[x2,y2]=point(b);
          grid+=rule(x1,y1,x2,y2,"#355880",'opacity="'+(k%3===0?.31:.13)+'"');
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
    marker=rule(x-19,y,x+19,y,"#142431")+rule(x,y-19,x,y+19,"#142431")+
      '<circle cx="'+x+'" cy="'+y+'" r="9" stroke="#102537" stroke-width="1.7" fill="#fff"/>'+
      '<circle cx="'+x+'" cy="'+y+'" r="5" fill="'+colors[side(d)]+'"/>';
    if(only)grid+=label(270,180,tr("One channel","Un solo canal"));
    $("land").innerHTML=land; $("guide").innerHTML=grid; $("pin").innerHTML=marker;
    const help = only ? tr("Only the symmetric channel is physical here.","Aquí solo el canal simétrico es físico.") :
      tr("Drag the marker or use the arrow keys. Moving toward a letter reduces that basis error. The mean stays fixed.",
         "Arrastra el punto o usa las flechas. Acercarte a una letra reduce el error de esa base. La media se mantiene.");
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
    text("sampleRates",percent(q)); $("link").hidden=true;
    text("share",tr("Copy link","Copiar enlace"));
    map(s,d);
    if(reset) run=S.experiment(q,seed);
    sample();
  }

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
    chart+=rule(84,y(truth),525,y(truth),"#a63718",'stroke-dasharray="5,4" stroke-width="1.7"');
    for(let i=0;i<11;i++){
      const x=105+40*i;
      chart+=label(x,262,String(i+1));
      const r=run.rows[i];
      if(!r || r.low===null) continue;
      const c=i===run.rows.length-1?"#142d56":"#577db7";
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
    const target=new URL(location.href);
    target.hash="";
    target.search=new URLSearchParams({m,w:w.join(","),zoom:zoom?1:0,seed,lang:es?"es":"en"});
    try{
      await navigator.clipboard.writeText(target.href);
      text("share",tr("Link copied","Enlace copiado"));
    }catch{
      $("link").value=target.href;$("link").hidden=false;$("link").select();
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

  function translate(){
    document.documentElement.lang=es?"es":"en";
    for(const [node,en] of translations)node.textContent=es?node.dataset.es:en;
    text("lang",es?"EN":"ES");
    $("lang").setAttribute("aria-label",tr("Cambiar a español","Switch to English"));
    results();
  }
  $("lang").onclick=()=>{es=!es;translate();render(false)};
  translate();
  render();
})();
