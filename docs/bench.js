/* Legacy atlas links can still be opened from the site root or index.html. */
(() => {
  "use strict";
  const params=new URLSearchParams(location.search);
  if (["m","w","pin","pinZoom","seed","method","zoom"].some(key=>params.has(key)) ||
      /^#(atlas|sensitivity|study|sample|paired|results|limits|comparison|simulation)$/.test(location.hash)) {
    location.replace("atlas.html"+location.search+location.hash);
    return;
  }
  const es=params.get("lang")==="es";
  const locale=es?"es":"en";
  const tr=(english,spanish)=>es?spanish:english;
  const M=BenchModel;
  const {end}=M;
  const {mean:initialMean,shift:initialShift}=M.fromQuery(params);
  let mean=initialMean, path=M.path(mean);
  const $ = id => document.getElementById(id);
  const wheel=$("wheel");
  const svgNS="http://www.w3.org/2000/svg";
  const n=(v,k)=>v.toFixed(k).replace(".",es?",":".");
  const pct=es?" %":"%";
  const phase=pp=>-126+252*pp/end;
  const scale=3260;
  const approx=x=>Math.abs(x*100-Math.round(x*100))>1e-8;
  const format=(v,digits=5)=>approx(v)?"≈"+n(v,digits):n(v,2);
  function margin(v) {
    if(v===0)return n(0,5);
    const f=Math.abs(v);
    return (v<0?"−":"+")+(f<.000005 ? f.toExponential(2).replace(".",es?",":".") : n(f,5));
  }
  if(es){
    document.documentElement.lang="es";
    document.title="Six-State Boundary | Mesa óptica";
    for(const el of document.querySelectorAll("[data-es]"))el.textContent=el.dataset.es;
    $("lang").lang="en";
    $("lang").textContent="EN";
    for(const [id,label] of Object.entries({lang:"Switch to English",channels:"Canal",
      rates:"Error por base",scope:"Visor del canal",less:"Retroceder a la centésima anterior",
      more:"Avanzar a la siguiente centésima",wheel:"Error transferido de X a Z, en puntos porcentuales"}))
      $(id).setAttribute("aria-label",label);
  }
  $("atlasLink").href="atlas.html?lang="+locale;
  function svg(group,tag,attrs,text) {
    const el = document.createElementNS(svgNS,tag);
    for (const key in attrs) el.setAttribute(key,attrs[key]);
    if (text !== undefined) el.textContent = text;
    $(group).append(el);
  }

  // Fixed-mean coordinates in the viewport:
  // x = scale (qZ-qX)/2, y = scale sqrt(3) (qY-m)/2.
  // At fixed max(q) = m+u these are the vertices of an equilateral triangle.
  function triangle(u) {
    const h=Math.sqrt(3)*scale*u, b=1.5*scale*u;
    return "M0 "+(-h)+" L"+b+" "+h/2+" H"+(-b)+" Z";
  }
  function engrave() {
    for (let tick=0; tick<=100; tick++) {
      const degrees = phase(tick/20);
      const angle=degrees*Math.PI/180;
      const major=tick%20===0, half=tick%10===0;
      const len=major?23:half?18:tick%2?7:12;
      svg("ticks","path",{transform:"rotate("+degrees+")",d:"M0 -329v"+len,
        "stroke-width":major?3:half?2.3:tick%2?1:1.45});
      if(major) svg("numerals","text",{
        x:286*Math.sin(angle), y: -286*Math.cos(angle)+10, class:"scale",
        "font-size":30, "text-anchor":"middle"
      },tick/20);
    }
    for (let i=1; i<=85; i++) {
      const u = i/1000;
      svg("contours","path",{
        d:triangle(u), stroke:"#CCDEE7",
        opacity:(i%10===0 ? .60 : i%5===0 ? .38 : .20)*(1-u*4),
        "stroke-width":i%10===0?1.8:1
      });
    }
  }

  function setMean(value){
    mean=value;
    path=M.path(mean);
    $("avg").value=String(mean);
    $("avgValue").textContent=format(mean)+pct;
    $("avg").setAttribute("aria-valuetext",format(mean)+pct);
    // The glass crops the full slice. Never draw a false border at the end stop.
    const u=(path.edge??0)/100;
    for (const id of ["zone","etch"]) $(id).setAttribute("d",u>1e-12 ? triangle(u) : "");
    const leader=path.cut!==null && path.cut>0;
    for (const id of ["leader","dock","borderLabel"])$(id).setAttribute("visibility",leader?"visible":"hidden");
    if(leader){
      const y=-Math.sqrt(3)*scale*u/2, x=-scale*u/2;
      $("leader").setAttribute("d","M-155 -84H-108L"+x+" "+y);
      $("dock").setAttribute("cx",x);
      $("dock").setAttribute("cy",y);
    }
    for(const [id,point] of [["rowA",path.a],["rowB",path.b]]){
      const cells=$(id).querySelectorAll("td");
      point.q.forEach((q,i)=>{cells[i].textContent=format(q*100,3);});
      cells[3].textContent=margin(point.D);
    }
    const outside=path.cut===null;
    $("threshold").dataset.inverse=String(outside);
    $("thresholdText").textContent=outside ? tr("Set critical mean","Media crítica") : tr("Find threshold","Hallar el umbral");
    const note=path.edge===null ?
      tr("Every physical channel at this mean has positive D.","A esta media, D es positivo para todo canal físico.") :
      tr("D stays negative up to B. The crossing is at ","D sigue negativo hasta B. El cruce está en ")+format(path.edge)+" pp.";
    $("outside").hidden=!outside;
    $("outside").textContent=outside ? note+" "+tr("Set the critical mean to keep the dial fixed and reach D = 0.",
      "Fija la media crítica para llegar a D = 0 sin mover el aro.") : "";
    $("explain").textContent=outside ? note : tr("At this mean, the threshold is at ",
      "Para esta media, el umbral se alcanza al desplazar ")+format(path.cut)+
      tr(" pp. Only points strictly beyond it have positive D."," pp. Solo los puntos que lo superan tienen D positivo.");
  }
  let current=initialShift, intro=0, report=0;
  const active=$("selected").querySelectorAll("td");
  const language={
    below:tr("The model rules out a positive secret-key rate.","El modelo excluye una tasa positiva de clave secreta."),
    on:tr("At the threshold, a positive key rate is still excluded.","En el umbral aún se excluye una tasa positiva de clave."),
    above:tr("The model permits a positive secret-key rate.","El modelo admite una tasa positiva de clave secreta.")
  };
  const precision=$("precision"), tolerance=$("tolerance");
  if([...tolerance.options].some(option=>option.value===params.get("tol"))){
    tolerance.value=params.get("tol");
    precision.open=true;
  }
  const outcomes={
    positive:tr("D stays positive","D sigue positivo"),
    negative:tr("D stays negative","D sigue negativo"),
    both:tr("Both signs are possible","Ambos signos son posibles"),
    touch:tr("The interval touches zero","El intervalo toca el cero")
  };
  function precisionView(pp,D){
    const {low,high,outcome}=M.bounds(mean,pp,Number(tolerance.value));
    $("rangeVerdict").textContent=outcomes[outcome];
    $("rangeText").textContent=tr("At the selected settings, D is ","Con estos ajustes, D vale ")+margin(D)+
      tr(". It can range from ",". Puede variar entre ")+margin(low.D)+tr(" to "," y ")+margin(high.D)+".";
    for(const [id,p] of [["minD",low],["maxD",high]]){
      const cells=$(id).querySelectorAll("td");
      cells[0].textContent=n(p.mean,5);
      cells[1].textContent=n(p.shift,5);
      cells[2].textContent=margin(p.D);
    }
    // Include zero for context. Preserve the actual width even far from the cut.
    const left=Math.min(0,low.D), right=Math.max(0,high.D);
    const x=v=>12+376*(v-left)/(right-left);
    $("zeroTick").setAttribute("transform","translate("+x(0)+" 0)");
    $("intervalBar").setAttribute("d","M"+x(low.D)+" 39H"+x(high.D));
    $("pointMark").setAttribute("cx",x(D));
    $("precisionLink").href="index.html?"+M.query(mean,pp,locale)+"&tol="+tolerance.value+"#precision";
  }
  function readingLinks(pp) {
    const extra=precision.open ? "&tol="+tolerance.value+"#precision" : "";
    $("share").href="index.html?"+M.query(mean,pp,locale)+extra;
    $("lang").href="index.html?"+M.query(mean,pp,es?"en":"es")+extra;
  }
  function refreshPrecision(){
    readingLinks(current);
    if(precision.open)precisionView(current,M.read(mean,current).D);
  }
  precision.addEventListener("toggle",refreshPrecision);
  tolerance.addEventListener("change",refreshPrecision);
  $("roundExample").onclick=()=>{
    tolerance.value="0.005";
    setMean(28);
    change(1.69);
    $("rangeVerdict").scrollIntoView({block:"nearest"});
  };
  function show(pp,speak=true){
    current=pp;
    const {q,D}=M.read(mean,pp);
    const state=D===0?"on":D>0?"above":"below";
    const result=margin(D);
    const x=scale*pp/100;
    $("cross").setAttribute("transform","translate("+x+" 0)");
    $("dialMark").setAttribute("transform","rotate("+phase(pp)+")");
    for (const id of ["light","line"]) $(id).setAttribute("d","M0 0H"+x);
    $("transfer").textContent=format(pp)+" pp";
    $("transfer").setAttribute("font-size",approx(pp)?28:35);
    $("margin").textContent=result;
    $("less").setAttribute("aria-disabled",String(pp===0));
    $("more").setAttribute("aria-disabled",String(pp===end));
    $("fieldState").textContent=state==="on"?"D = 0":state==="above"?"D > 0":"D < 0";
    $("verdict").textContent=language[state];
    $("channelA").setAttribute("aria-pressed",String(pp===0));
    $("channelB").setAttribute("aria-pressed",String(pp===end));
    $("threshold").setAttribute("aria-pressed",String(state==="on"));
    q.forEach((v,i)=>{
      const display=format(v*100,3);
      $(["qx","qy","qz"][i]).textContent=display+pct;
      active[i].textContent=display;
    });
    active[3].textContent=result;
    $("substitution").textContent="S ≈ "+n(3*mean/100,7)+", t ≈ "+n(q[2],7)+", D "+(D===0?"= ":"≈ ")+result+".";
    $("inverse").textContent=tr("Hold the dial at ","Deja el aro en ")+format(pp)+tr(" pp. The critical mean is ",
      " pp. La media crítica es ")+format(M.criticalMean(pp))+pct+
      tr(". Lower means give positive D. Higher means give negative D.",
         ". Por debajo, D es positivo. Por encima, D es negativo.");
    wheel.setAttribute("aria-valuenow",String(pp));
    const spoken=format(pp)+tr(" percentage points from X to Z. Margin "," puntos porcentuales de X a Z. Margen ")+result+". "+language[state];
    wheel.setAttribute("aria-valuetext",spoken);
    readingLinks(pp);
    if(precision.open)precisionView(pp,D);
    $("compare").href=M.atlas(mean,pp,locale);
    if(speak){
      clearTimeout(report);
      report=setTimeout(()=>{ $("spoken").textContent=format(mean)+pct+". "+spoken; },140);
    }
  }
  function stop(){
    if(intro)cancelAnimationFrame(intro);
    intro=0;
  }
  function change(pp,snap=false){
    stop();
    const bounded=Math.min(end,Math.max(0,pp));
    const onMark=path.cut!==null && Math.abs(bounded-path.cut)<.055;
    show(snap && onMark && bounded!==0 && bounded!==end ? path.cut : Math.round(bounded*100)/100);
  }
  function adjustMean(m){
    stop();
    setMean(m);
    show(current);
  }
  $("avg").addEventListener("input",()=>adjustMean(Math.round($("avg").valueAsNumber*100)/100));
  $("avg").addEventListener("keydown",ev=>{
    const step=ev.shiftKey ? .1 : .01;
    const next={ArrowLeft:mean-step,ArrowDown:mean-step,ArrowRight:mean+step,ArrowUp:mean+step,
      PageUp:mean+.5,PageDown:mean-.5,Home:M.lo,End:M.hi};
    if(!Object.hasOwn(next,ev.key))return;
    ev.preventDefault();
    const v=ev.key.startsWith("Arrow")&&!ev.shiftKey?M.step(mean,Math.sign(next[ev.key]-mean),M.lo,M.hi)
      :Math.round(next[ev.key]*100)/100;
    adjustMean(Math.min(M.hi,Math.max(M.lo,v)));
  });
  $("channelA").onclick=()=>change(0);
  $("channelB").onclick=()=>change(end);
  $("threshold").onclick=()=>{
    stop();
    if(path.cut===null)adjustMean(M.criticalMean(current));
    else show(path.cut);
  };
  $("reset").onclick=()=>{
    tolerance.value="0.005";
    precision.open=false;
    setMean(28);
    change(end);
  };
  $("less").onclick=()=>change(M.step(current,-1));
  $("more").onclick=()=>change(M.step(current,1));
  $("export").onclick=()=>{
    const ticks=Array.from({length:501},(_,i)=>i/100);
    if(path.cut!==null && approx(path.cut))ticks.push(path.cut);
    ticks.sort((a,b)=>a-b);
    const radius=precision.open ? Number(tolerance.value) : null;
    const lines=["mean_percent,shift_pp,qx,qy,qz,margin_D,sign"+
      (radius===null ? "" : ",tolerance_pp,min_D,max_D,range_status")];
    for(const d of ticks){
      const {q,D}=M.read(mean,d);
      const row=[mean,d,...q,D,D===0?"boundary":D<0?"negative":"positive"];
      if(radius!==null){
        const {low,high,outcome}=M.bounds(mean,d,radius);
        row.push(radius,low.D,high.D,outcome);
      }
      lines.push(row.join(","));
    }
    const a=document.createElement("a");
    a.href=URL.createObjectURL(new Blob([lines.join("\r\n")+"\r\n"],{type:"text/csv;charset=utf-8"}));
    a.download="six-state-"+mean+"-percent.csv";
    a.click();
    setTimeout(()=>URL.revokeObjectURL(a.href),2000);
  };
  wheel.addEventListener("keydown", ev=>{
    const minus=ev.shiftKey ? current-.1 : M.step(current,-1);
    const plus=ev.shiftKey ? current+.1 : M.step(current,1);
    const next={ArrowLeft:minus,ArrowDown:minus,ArrowRight:plus,
      ArrowUp:plus,PageUp:current+.5,PageDown:current-.5,Home:0,End:end};
    if(!Object.hasOwn(next,ev.key)) return;
    ev.preventDefault();
    change(next[ev.key]);
  });
  function local(ev) {
    const rect=wheel.getBoundingClientRect();
    return {x:720*(ev.clientX-rect.left)/rect.width-360,
            y:720*(ev.clientY-rect.top)/rect.height-360};
  }
  let pointer=null, onLine=false, lastAngle=0;
  function drag(ev) {
    if(ev.pointerId!==pointer)return;
    const {x,y}=local(ev);
    if(onLine) {
      const p=x*100/scale;
      change(p<.12?0:p>4.88?5:p,true);
    } else {
      if(Math.hypot(x,y)<35)return;
      let angle=Math.atan2(x,-y)*180/Math.PI;
      if (angle-lastAngle>180) angle-=360;
      if (angle-lastAngle< -180) angle+=360;
      lastAngle=Math.max(-126,Math.min(126,angle));
      change((lastAngle+126)*5/252,true);
    }
  }
  wheel.addEventListener("pointerdown",ev=>{
    if(ev.button!==0 || pointer!==null)return;
    const {x,y}=local(ev);
    const radius=Math.hypot(x,y);
    if(radius>359)return;
    onLine=radius<240 && Math.abs(y)<64;
    if(!onLine && radius<190)return;
    const angle=Math.atan2(x,-y)*180/Math.PI;
    if(!onLine && Math.abs(angle)>142)return;
    ev.preventDefault();
    stop();
    wheel.focus({preventScroll:true});
    pointer=ev.pointerId;
    wheel.setPointerCapture(pointer);
    lastAngle=angle;
    drag(ev);
  });
  wheel.addEventListener("pointermove",drag);
  function release(ev){ if(ev.pointerId===pointer)pointer=null; }
  for(const type of ["lostpointercapture","pointerup","pointercancel"])wheel.addEventListener(type,release);

  const method=$("math"), how=$("how");
  function alignLabel(){
    how.setAttribute("aria-expanded",String(method.open));
    how.textContent=method.open?tr("Close math","Cerrar cálculo"):tr("View math","Ver cálculo");
  }
  alignLabel();
  method.addEventListener("toggle",()=>{
    alignLabel();
    if(method.open && method.getBoundingClientRect().top>window.innerHeight*.4)
      method.scrollIntoView({block:"start"});
  });
  how.onclick=()=>{
    method.open=!method.open;
    if(method.open){
      $("rationale").focus({preventScroll:true});
      method.scrollIntoView({block:"start"});
    }
  };
  $("back").onclick=()=>{
    method.open=false;
    wheel.focus({preventScroll:true});
    $("ensayo").scrollIntoView({block:"start"});
  };
  $("tune").onclick=()=>{adjustMean(M.criticalMean(current));$("back").click();};
  const reduce=window.matchMedia("(prefers-reduced-motion: reduce)");
  engrave();
  setMean(mean);
  show(initialShift,false);
  if (!reduce.matches && !params.has("shift") && !params.has("avg")){
    let start;
    function sweep(now){
      if(!start) start=now;
      const t=Math.min(1,(now-start)/1150);
      const eased=t*t*(3-2*t);
      show(Math.round(end*100*eased)/100,false);
      intro=t<1 ? requestAnimationFrame(sweep) : 0;
    }
    show(0,false);
    intro=requestAnimationFrame(sweep);
    reduce.addEventListener("change",()=>{
      if(intro && reduce.matches){stop();show(end,false);}
    });
  }
})();
