/* Compare the published tables, sweep a physical XY correlation or use local counts. */
(() => {
  "use strict";
  const $ = id => document.getElementById(id);
  const pairs=["XY","XZ","YX","YZ","ZX","ZY"];
  const params=new URL(location.href).searchParams;
  const read=(key,options,fallback)=>options.includes(params.get(key))?params.get(key):fallback;
  const validK=s=>/^[0-9]{1,3}([.,][0-9]{1,14})?$/.test(s) && +s.replace(",",".")>=1 && +s.replace(",",".")<=100;
  const initial=params.get("k")||"1";
  let k=validK(initial)?+initial.replace(",","."):1;
  let es=params.get("lang")==="es";
  let source=read("source",["waterloo","toronto","xy"],"waterloo");
  let pair=read("pair",pairs,source==="waterloo"?"YZ":source==="toronto"?"ZX":"XY");
  let family=Number(read("family",["9","18"],"9"));
  let h=/^\d{1,4}$/.test(params.get("h")) && Number(params.get("h"))<=5000?Number(params.get("h")):5000;
  let custom=null, report=null, engine=null, engineKey="", currentKey="", filename="";
  let contrast=read("contrast",["near","wide"],"near");
  let exposure=Number(read("n",XYResolution.sizes.map(String),"1000000"));
  let observed=/^\d{1,7}$/.test(params.get("s"))?Number(params.get("s")):null;
  let design=null;
  const tr=(en,spa)=>es?spa:en;
  const number=(v,d=0)=>v.toLocaleString(es?"es-EC":"en-US",
    {minimumFractionDigits:d,maximumFractionDigits:d}).replace("-","−");
  const sign=(v,d=0)=>(v>0?"+":"")+(d && v && Math.abs(v)<10**(-d)
    ?v.toExponential(3).replace(".",tr(".",",")).replace(/^-/, "−"):number(v,d));
  const value=(n,d=6)=>n===null?"∞":(n>9999 || n>0 && n<10**(1-d))?
    n.toExponential(2).replace(".",tr(".",",")):number(n,d);
  const names={positive:["Positive","Positivo"],incompatible:["Incompatible","Incompatible"],
    negative:["Negative","Negativo"],incomplete:["Incomplete","Incompleto"],
    undecided:["Unresolved","Sin resolver"]};
  const cells=["00","01","10","11"];
  const labels={X:["D","A"],Y:["R","L"],Z:["H","V"]};
  const translations=[...document.querySelectorAll("[data-es]")].map(el=>[el,el.textContent]);
  const press=(el,on)=>el.setAttribute("aria-pressed",String(on));
  const frames={"phi+":"Φ+","phi-":"Φ−","psi+":"Ψ+","psi-":"Ψ−"};
  const breaks=new Map();
  const bounds=()=> {
    if (!breaks.has(family)) breaks.set(family,Conditional.breaks(family));
    return breaks.get(family);
  };
  const kText=()=>Number.isInteger(k*100)?k.toFixed(2):String(k);
  const synthetic=()=>source==="xy";
  const local=()=>source==="local";
  const publicTable=()=>!local() && !synthetic();
  const frame=()=>local()?custom.frame:source==="waterloo"?"phi-":"phi+";

  let marginalReport, marginalSelection=0;
  const mSide=row=>(row.station==="first"?tr("First","Primero"):tr("Second","Segundo"))+" "+row.axis;
  function drawMarginals() {
    const items=marginalReport.contrasts;
    for(const button of document.querySelectorAll("[data-mtable]")){
      button.hidden=!publicTable();
      press(button,button.dataset.mtable===source);
      button.onclick=()=>{
        select(button.dataset.mtable);
        $("marginals").scrollIntoView({block:"start"});
      };
    }
    $("mCurrent").textContent=publicTable()?tr("Published counts","Conteos publicados"):
      local()?tr("Local counts","Conteos locales"):tr("Synthetic XY example","Ejemplo XY simulado");
    const flagged=items.filter(x=>x.status==="different").length;
    const measured=items.filter(x=>["contains_one","different"].includes(x.status)).length;
    const missing=items.filter(x=>x.status==="missing").length;
    const empty=items.length-measured-missing;
    const scale=Math.max(1,Math.ceil(Math.max(...items.map(x=>Math.abs(x.delta_pp||0)))*2)/2);
    $("mUnit").textContent="±"+number(scale,scale%1?1:0)+" pp";
    $("mSummary").textContent=tr(
      flagged+" of "+measured+" informative contrasts exclude equal odds. "+missing+" missing. "+empty+" without variation.",
      flagged+" de "+measured+" intervalos informativos excluyen 1. "+missing+" sin datos. "+empty+" sin variación.");
    const names={
      different:tr("Excludes one","Excluye 1"),
      contains_one:tr("Includes one","Incluye 1"),
      missing:tr("Missing","Sin datos"),
      uninformative:tr("No variation","Sin variación")
    };
    const buttons=items.map((row,i)=>{
      const b=document.createElement("button"), name=document.createElement("span");
      name.textContent=mSide(row);
      b.dataset.status=row.status;
      b.setAttribute("aria-pressed",String(i===marginalSelection));
      const space=document.createElement("span"), bar=document.createElement("i");
      space.className="mScale";
      if(row.delta_pp!==null) {
        bar.style.width=(50*Math.abs(row.delta_pp)/scale)+"%";
        bar.style.left=(50+50*Math.min(0,row.delta_pp)/scale)+"%";
        space.append(bar);
      }
      const value=document.createElement("b");
      value.textContent=row.delta_pp===null?names.missing:sign(row.delta_pp,3);
      b.setAttribute("aria-label",name.textContent+", "+row.settings.join(", ")+", "+
        value.textContent+(row.delta_pp===null?"":" pp, "+names[row.status]));
      b.append(name,space,value);
      b.onclick=()=>{
        marginalSelection=i;
        buttons.forEach((el,j)=>el.setAttribute("aria-pressed",String(i===j)));
        showContrast();
      };
      return b;
    });
    $("mRows").replaceChildren(...buttons);
    function showContrast(){
      const row=items[marginalSelection];
      $("mPair").textContent=mSide(row)+"   "+row.settings.join(" / ");
      $("mCounts").replaceChildren();
      row.counts.forEach((v,j)=>{
        const line=document.createElement("div");
        const label=document.createElement("strong"), counts=document.createElement("span");
        label.textContent=row.settings[j];
        counts.textContent=v?number(v[0])+" / "+number(v[0]+v[1])+"  ("+number(100*v[0]/(v[0]+v[1]),3)+"%)":names.missing;
        line.append(label,counts);
        $("mCounts").append(line);
      });
      const format=v=>v===null?"∞":Math.abs(v-1)<.000005&&v!==1?
        (v<1?"< 1":"> 1"):value(v,5);
      $("mOdds").textContent=row.odds?tr("Odds ratio interval ","Intervalo de la razón de productos cruzados ")+
        "["+row.odds.map(format).join(tr(", "," a "))+"]":"";
      $("mExplanation").textContent={
        different:tr("The interval excludes equal odds. The difference is the first share minus the second.",
          "El intervalo excluye 1. La diferencia se obtiene al restar la segunda proporción de la primera."),
        contains_one:tr("Equal odds remain compatible with the data. This does not establish equality.",
          "Los datos permiten que las proporciones sean iguales. Esto no demuestra igualdad."),
        missing:tr("Both settings are required. No counts were imputed.",
          "Se requieren las dos configuraciones. No se imputaron conteos."),
        uninformative:tr("Both settings recorded only one outcome. The conditional interval is uninformative.",
          "Ambas configuraciones registraron un único resultado. El intervalo no es informativo.")
      }[row.status];
    }
    showContrast();
  }

  function calculate() {
    const key=[source,family,synthetic()?h:0].join("/");
    if (!engine || key!==engineKey) {
      const data=local()?custom.table:synthetic()?Conditional.synthetic(h):Conditional.parse(BASIS[source].csv);
      engine=Conditional.prepare(data,frame(),family);
      marginalReport=Conditional.marginals(data);
      marginalSelection=marginalReport.contrasts.reduce((best,row,i,all)=>
        Math.abs(row.delta_pp??0)>Math.abs(all[best].delta_pp??0)?i:best,0);
      engineKey=key;
      currentKey="";
    }
    if (currentKey!==key+"/"+k) {
      report=engine.report(k);
      currentKey=key+"/"+k;
    }
    filename=local()?"crosscheck":synthetic()?"xy-"+h:source;
  }

  for (const name of pairs) {
    const el=document.createElement("button");
    el.id="row"+name;
    el.innerHTML="<b>"+name+"</b><span class='plot' aria-hidden='true'><i></i></span>"+
      "<span class='interval'></span><span class='flag'></span>";
    el.onclick=()=>{pair=name;draw();};
    $("rows").append(el);
  }

  function controls() {
    // Keep the published scale whenever it fits. Expand symmetrically on log
    // odds for local data. Zero and infinity get visible open-end arrows.
    let extreme=2.25;
    for (const p of pairs) {
      const r=report.settings[p];
      if (!r) continue;
      const [lo,hi]=r.odds;
      extreme=Math.max(extreme,lo>0?1/lo:0,hi||0,lo,hi?1/hi:0);
    }
    extreme=Math.max(extreme,k);
    const power=Math.max(1,Math.ceil(Math.log10(extreme)));
    const scale=extreme<=2.25?2.25:Math.max(extreme*1.12,10**power);
    const mark=x=>x===null?"100%":x===0?"0%":(50+50*Math.log(x)/Math.log(scale))+"%";
    const ticks=scale===2.25?[.5,.75,1,1.5,2]:[10**(-power),1,10**power];
    $("ticks").replaceChildren();
    for (const n of ticks) {
      const tick=document.createElement("span");
      tick.style.left=mark(n);
      tick.textContent=scale>1000 && n!==1?n.toExponential(0):String(+n.toPrecision(5)).replace(".",tr(".",","));
      $("ticks").append(tick);
    }
    $("rows").style.setProperty("--left",mark(1/k));
    $("rows").style.setProperty("--right",mark(k));
    $("rows").setAttribute("aria-label",tr("Control settings","Controles"));
    $("allowed").classList.toggle("point",k===1);
    const decimals=Math.max(4,(String(k).split(".")[1]||"").length);
    $("allowed").textContent=k===1?tr("Allowed 1","Permitido 1"):
      tr("Allowed ","Permitido ")+number(1/k,decimals)+" – "+number(k,decimals);
    for (const key of pairs) {
      const el=$("row"+key), row=report.settings[key], conflict=report.conflicts.includes(key);
      press(el,pair===key);
      el.className=!row?.informative?"absent":conflict?"out":"in";
      const bar=el.querySelector("i");
      bar.hidden=!row?.informative;
      if (row?.informative) {
        const [low,high]=row.odds;
        bar.style.left=mark(low);
        bar.style.right="calc(100% - "+mark(high)+")";
        bar.className=low===0?"leftOpen":high===null?"rightOpen":"";
      }
      const digits=row && Math.abs(row.min_k-k)<1e-4 && row.min_k>1 ? 6 : 4;
      el.querySelector(".interval").textContent=row?row.odds.map(v=>value(v,digits)).join(" – "):"—";
      el.querySelector(".flag").textContent=!row?tr("Missing","Ausente"):
        !row.informative?tr("No variation","Sin variación"):conflict?tr("Conflict","Conflicto"):tr("Fits","Encaja");
    }
  }

  function detail(row) {
    $("pair").textContent=pair+tr(" / Fixed margins"," / Totales fijos");
    $("countPanel").hidden=!row;
    $("events").textContent="";
    $("counts").replaceChildren();
    if (!row) {
      $("finding").textContent=source==="toronto"?tr(
        "The accessible text lists RH, RV, LH, LH. The repeated label makes the outcome order ambiguous. This setting stays missing at every K.",
        "La fuente accesible indica RH, RV, LH, LH. La etiqueta repetida deja ambiguo el orden de los resultados. Esta medición sigue ausente para cualquier K."):
        tr("No counts for this pair in the input. The joint check requires all six controls.",
           "No se incluyeron conteos para este par. El análisis conjunto requiere los seis controles.");
      return;
    }
    const {range_n00:[lo,hi],shift_n00:shift,nearest_counts:nearest}=row.fixed_margins;
    const dist=number(Math.abs(shift));
    $("events").textContent="n = "+number(row.counts.reduce((a,b)=>a+b,0));
    $("finding").textContent=!row.informative?tr(
      "The margins fix all four cells. No odds ratio can be ruled out.",
      "Los totales fijan las cuatro celdas. No se puede descartar ninguna razón de productos cruzados."):
      (shift?tr("The nearest compatible table is "+dist+(dist==="1"?" step":" steps")+" away. ",
        "La tabla compatible más cercana está a "+dist+(dist==="1"?" paso. ":" pasos. ")):
        tr("The observed table fits. ","La tabla observada es compatible. "))+
      tr("Interval ","Intervalo ")+row.odds.map(v=>value(v)).join(" – ")+
      tr(". Minimum K for this pair ",". K mínimo para este par ")+value(row.min_k)+".";
    labels.X=source==="waterloo"?["+","−"]:["D","A"];
    row.counts.forEach((n,i)=>{
      const line=document.createElement("tr"), bits=cells[i];
      const name=publicTable()?" "+labels[pair[0]][bits[0]]+labels[pair[1]][bits[1]]:"";
      for (const v of [bits+name,number(n),sign(nearest[i]-n),number(nearest[i])]) {
        const cell=document.createElement(line.cells.length?"td":"th");
        if (!line.cells.length) cell.scope="row";
        cell.textContent=v;
        line.append(cell);
      }
      $("counts").append(line);
    });
    $("window").textContent=tr("Compatible first count ","Rango compatible de la primera celda ")+
      number(lo)+" – "+number(hi)+".";
  }

  function verdict() {
    const {decision,matched,missing,uninformative,conflicts}=report;
    $("verdict").textContent=tr(...names[decision]);
    $("joint").dataset.state=decision;
    const reasons=[];
    if (!matched.box) reasons.push(tr("No physical matched fit.","Sin ajuste físico en las bases coincidentes."));
    if (conflicts.length) reasons.push(tr("Conflict at ","Conflicto en ")+conflicts.join(", ")+".");
    if (missing.length) reasons.push(tr("Missing ","Sin datos en ")+missing.join(", ")+".");
    if (uninformative.length) reasons.push(tr("No variation at ","Sin variación en ")+uninformative.join(", ")+".");
    $("reason").textContent=reasons.join(" ")||tr("No observed conflict.","Sin conflictos observados.");
    $("margin").textContent=tr("Matched only","Solo coincidentes")+"    D ∈ "+
      (matched.margin?"["+matched.margin.map(v=>sign(v,5)).join(", ")+"]":"∅");
    const total=pairs.filter(key=>report.settings[key]?.informative).length;
    $("summary").textContent=total?conflicts.length+" / "+total+tr(" in conflict"," en conflicto"):
      tr("No usable controls","Sin controles informativos");
    const s=report.sensitivity, fit=s.first_joint_fit, loss=s.first_undecided_matched;
    const canSign=["positive","negative"].includes(s.at_joint_fit);
    $("fit").textContent=fit!==null?number(fit,8):s.at_joint_fit==="incomplete"?"—":"> 100";
    $("loss").textContent=loss!==null?number(loss,8):s.first_physical_match===null?"—":"> 100";
    $("answer").textContent=canSign?
      tr("A "+names[s.at_joint_fit][0].toLowerCase()+" sign is possible at the first joint fit.",
         "El primer ajuste conjunto admite un signo "+names[s.at_joint_fit][1].toLowerCase()+"."):
      s.at_joint_fit==="incomplete"?tr("Missing or fixed cells prevent a complete check at any K.",
        "Faltan mediciones o hay celdas sin variación. Ningún K completa la comprobación."):
      s.at_joint_fit==="outside_search"?tr("No joint fit in the search range.",
        "No hay ajuste conjunto en el rango de búsqueda."):
      tr("Every joint fit leaves the sign unresolved. By the time the model fits, the matched interval reaches the zero guard.",
         "Ningún ajuste conjunto resuelve el signo. Cuando el modelo encaja, el intervalo del margen ya alcanza la zona de tolerancia de cero.");
    $("ruler").hidden=!synthetic();
    if (synthetic()) {
      // Both adjacent steps use the same inset around the loss threshold.
      const zoom=Math.abs(loss-fit)<.00004;
      const mid=zoom ? Math.round(loss*1e5)/1e5 : 1.05, radius=zoom ? .00005 : .05;
      const position=x=>Math.max(0,Math.min(100,50+50*(x-mid)/radius));
      $("until").style.width=position(loss)+"%";
      $("from").style.left=position(fit)+"%";
      $("axisMin").textContent=number(mid-radius,zoom?5:2);
      $("axisMid").textContent=number(mid,zoom?5:2);
      $("axisMax").textContent=number(mid+radius,zoom?5:2);
      $("overlap").textContent=(zoom?tr("Magnified view. ","Vista ampliada. "):"")+
        (loss>fit?tr("Overlap in K","Solapamiento en K"):tr("Gap in K","Separación en K"))+
        " ≈ "+number(Math.abs(loss-fit),8)+".";
    }
  }

  const percent=p=>p>.999999 ? tr(">99.9999%",">99,9999 %") :
    number(100*p,4)+tr("%"," %");

  function samplePoint(s) {
    const {cutoff,lower,upper,posterior}=design;
    observed=Math.min(upper,Math.max(lower,s));
    $("agreements").value=observed;
    $("observedS").textContent=number(observed);
    $("pointCommand").textContent="python experiments/detection.py --pair "+design.a+" "+design.b+
      " --events "+design.n+" --agreements "+observed;
    $("minusOne").disabled=observed===lower;
    $("plusOne").disabled=observed===upper;
    const x=600*(observed-lower)/(upper-lower);
    for (const attr of ["x1","x2"]) $("cursorLine").setAttribute(attr,x);
    const p=posterior(observed), winner=observed>=cutoff?"B":"A";
    const prob=Math.max(p,1-p);
    const chance=prob>.999999?tr("above 99.9999%","superior al 99,9999 %"):
      tr("about ","aproximadamente del ")+percent(prob);
    $("inference").textContent=tr("At this count, choose "+winner+". Its probability given the data is "+chance+".",
      "Con este conteo, elige "+winner+". Su probabilidad con estos datos es "+chance+".");
  }

  function samplingFigure() {
    $("resolution").hidden=!synthetic();
    if (!synthetic()) return;
    $("contrast").value=contrast;
    $("exposure").value=exposure;
    if (!design || design.n!==exposure || design.a!==XYResolution.pairs[contrast][0]) {
      design=XYResolution.compare(exposure,contrast);
      const {A,B,lower,upper,cutoff}=design;
      if (observed===null || observed<lower || observed>upper) observed=cutoff;
      $("agreements").min=lower;
      $("agreements").max=upper;
      const peak=Math.max(A.peak,B.peak);
      for (const [key,curve] of [["A",A],["B",B]]) {
        const points=[];
        const stride=Math.max(1,Math.ceil((upper-lower)/1200));
        for (let i=lower;i<=upper;i+=stride) {
          const x=600*(i-lower)/(upper-lower), y=155-146*curve.at(i)/peak;
          points.push(x.toFixed(3)+","+y.toFixed(3));
        }
        const line="M"+points.join(" L");
        $("trace"+key).setAttribute("d",line);
        $("area"+key).setAttribute("d",line+" L600,155 L0,155 Z");
      }
      const x=600*(cutoff-lower)/(upper-lower);
      for (const attr of ["x1","x2"]) $("cutLine").setAttribute(attr,x);
    }
    const {A,B,a,b,n,cutoff,accuracy,lower,upper}=design;
    $("labelA").textContent="A · h "+number(a);
    $("labelB").textContent="B · h "+number(b);
    $("xLow").textContent=number(lower);
    $("xHigh").textContent=number(upper);
    $("accuracy").textContent=percent(accuracy);
    const total=number(9*n), gap=number(B.mean-A.mean,n<1000000 && contrast==="near"?2:0);
    const sd=number(A.sd,1);
    $("distance").textContent=tr("Across "+total+" copies, the expected XY counts differ by "+gap+
      ". The standard deviation under A is "+sd+". Random guessing gives 50%.",
      "Con "+total+" copias, la diferencia esperada en coincidencias XY es de "+gap+
      ". La desviación estándar para A es "+sd+". Al azar acertarías el 50 %.");
    $("curveKey").textContent=tr("Height shows probability on a common scale. The dotted cutoff is "+number(cutoff)+
      ". Move the marker to try another count.", "La altura muestra la probabilidad en una escala común. El umbral punteado está en "+
      number(cutoff)+". Mueve el marcador para probar otro conteo.");
    $("curveDesc").textContent=$("distance").textContent+" "+$("curveKey").textContent;
    samplePoint(observed);
  }

  function study() {
    samplingFigure();
    $("experiment").hidden=!synthetic();
    if (synthetic()) {
      const [a,b]=bounds();
      $("h").value=h;
      $("hLabel").textContent=tr("XY steps","Pasos XY")+"   h = "+number(h);
      $("rho").textContent="⟨XY⟩ = "+number(h/250000,6);
      const first=report.settings.XY.fixed_margins.range_n00[1]-250000+1;
      const current=String(k).replace(".",tr(".",","));
      const line=first>5000?tr("No conflict on this slider at K = "+current+". ",
        "Con K = "+current+" no hay conflicto en este recorrido. "):
        tr("At K = "+current+" the first conflict occurs at step "+number(first)+". ",
           "Con K = "+current+" el primer conflicto aparece en el paso "+number(first)+". ");
      $("xyNote").textContent=line+tr("From "+number(b)+" onward, every compatible K leaves the sign unresolved.",
        "Desde el paso "+number(b)+", ningún K compatible resuelve el signo.");
      if ($("stops").dataset.family!==String(family)) {
        $("stops").dataset.family=family;
        $("stops").replaceChildren();
        for (const v of [0,a-1,a,b-1,b,5000]) {
          const el=document.createElement("button");
          el.dataset.step=v;
          el.onclick=()=>{h=v;pair="XY";draw();};
          $("stops").append(el);
        }
      }
      for (const el of $("stops").children) {
        el.textContent=number(+el.dataset.step);
        press(el,h===+el.dataset.step);
      }
    }
    $("magnifier").hidden=!(source==="waterloo" && pair==="YZ" && k===1);
    if (!$("magnifier").hidden) {
      for (const [size,id] of [[9,"nine"],[18,"eighteen"]]) {
        const val=BASIS.waterloo[size].bands.YZ[0];
        $(id).classList.toggle("chosen",size===family);
        $(id).textContent=size+" · "+number(val,6);
        $(id).style[size===9?"left":"right"]=(50+Math.abs(val-1)*5000)+"%";
      }
    }
    const baseline=family===9?tr("Nine comparisons share the 1% budget.","Nueve comparaciones comparten el riesgo del 1 %."):
      tr("Eighteen positions share the 1% budget. Intervals widen.","Al reservar 18 posiciones para el 1 %, los intervalos se amplían.");
    $("sensitivity").textContent=baseline+(publicTable() && family===18?
      tr(" This two-source check was added after seeing the results."," Esta comparación entre fuentes se añadió después de observar los resultados."):"")+
      (source==="waterloo"?tr(" At K = 1, only the nine-comparison interval for YZ excludes one.",
        " Con K = 1, solo el intervalo para nueve comparaciones excluye el valor 1 en YZ."):
        source==="toronto"?tr(" The repeated LH label excludes YZ.",
        " La etiqueta LH repetida deja YZ fuera del análisis."):"");
  }

  function links() {
    const isW=source==="waterloo";
    $("paper").hidden=local();
    $("pdf").hidden=!publicTable();
    $("paper").href=synthetic()?"https://github.com/andrsbv/six-state-boundary/blob/main/docs/hidden-xy.md":
      isW?"https://arxiv.org/pdf/1005.1258#page=9":
      "https://central.bac-lac.gc.ca/.item?app=Library&id=TC-OTU-24293&oclc_number=1032959836&op=pdf#page=50";
    $("paper").textContent=synthetic()?tr("State and gain ambiguity","Estado y respuesta de los detectores"):
      isW?tr("Lavoie et al. · Table III","Lavoie et al. · Tabla III"):tr("Adamson · Table 2.1","Adamson · Tabla 2.1");
    const options=" --frame "+frame()+" --k "+kText()+" --family "+family;
    const path=publicTable()?"examples/"+filename+".csv":filename+".csv";
    $("cmd").textContent="python -m sixstate crosscheck "+path+options;
    $("replay").textContent="python -m sixstate verify-crosscheck "+filename+".json --input "+filename+".csv"+options;
    $("share").hidden=local();
    const url=new URL(location.href);
    url.search=new URLSearchParams(local()?{lang:es?"es":"en",source:"local"}:
      {lang:es?"es":"en",source,k:kText(),family,pair,...(synthetic()?{h}:{})});
    if (synthetic()) {
      url.searchParams.set("n",exposure);
      url.searchParams.set("contrast",contrast);
      url.searchParams.set("s",observed);
    } else if (url.hash==="#resolution") url.hash="";
    $("share").href=url.href;
    if (location.protocol!=="file:" && location.href!==url.href) history.replaceState(null,"",url.href);
  }

  function draw() {
    calculate();
    document.documentElement.lang=es?"es":"en";
    $("detectorLink").href="detectors.html"+(es?"?lang=es":"");
    document.title=tr("The other six settings","Las otras seis mediciones")+" · Six-State Boundary";
    for (const [el,en] of translations) el.textContent=tr(en,el.dataset.es);
    $("lang").textContent=tr("ES","EN");
    $("lang").setAttribute("aria-label",tr("Cambiar a español","Switch to English"));
    $("parity").href="parity.html?gap=1"+tr("","&lang=es");
    $("audit").href="coincidences.html"+tr("","?lang=es");
    $("home").href="index.html"+tr("","?lang=es");
    $("atlas").href="atlas.html"+tr("","?lang=es");
    for (const el of document.querySelectorAll("[data-source]")) press(el,el.dataset.source===source);
    for (const el of document.querySelectorAll("[data-family]")) press(el,+el.dataset.family===family);
    for (const el of document.querySelectorAll("[data-k]")) {
      const n=+el.dataset.k;
      el.textContent=number(n,n%1?2:0);
      press(el,n===k);
    }
    $("fine").value=String(k).replace(".",tr(".",","));
    $("fine").title=tr("Enter a decimal from 1 to 100","Escribe un decimal de 1 a 100");
    $("fine").setAttribute("aria-label",tr("Custom K from 1 to 100","K personalizado entre 1 y 100"));
    press($("local"),local());
    $("own").hidden=!local();
    $("ownLabel").textContent=local()?tr("Local counts","Conteos locales")+" · "+frames[frame()]+" · "+
      Object.keys(report.settings).length+" / 9":"";
    $("report").disabled=false;
    controls();
    verdict();
    detail(report.settings[pair]);
    study();
    drawMarginals();
    links();
  }

  function save(text,ext,type) {
    const a=document.createElement("a");
    a.href=URL.createObjectURL(new Blob([text],{type}));
    a.download=filename+"."+ext;
    a.click();
    setTimeout(()=>URL.revokeObjectURL(a.href),1500);
  }
  $("contrast").onchange=()=>{
    contrast=$("contrast").value;
    observed=null;
    samplingFigure();
    links();
  };
  $("exposure").onchange=()=>{
    exposure=+$("exposure").value;
    observed=null;
    samplingFigure();
    links();
  };
  function moveSample(s) {
    samplePoint(s);
    links();
  }
  // Defer history changes until a drag ends.
  $("agreements").oninput=()=>samplePoint(+$("agreements").value);
  $("agreements").onchange=links;
  $("atCut").onclick=()=>moveSample(design.cutoff);
  $("minusOne").onclick=()=>moveSample(observed-1);
  $("plusOne").onclick=()=>moveSample(observed+1);
  $("save").onclick=()=>save(Conditional.csv(Object.fromEntries(
    Object.entries(report.settings).map(([key,row])=>[key,row.counts]))),"csv","text/csv");
  $("mExport").onclick=()=>save(JSON.stringify(marginalReport,null,2)+"\n","marginals.json","application/json");
  $("report").onclick=()=>save(JSON.stringify(report,null,2)+"\n","json","application/json");
  $("lang").onclick=()=>{es=!es;draw();};
  function select(next) {
    custom=null;
    source=next;
    pair=source==="waterloo"?"YZ":source==="toronto"?"ZX":"XY";
    draw();
  }
  for (const el of document.querySelectorAll("[data-source]")) el.onclick=()=>select(el.dataset.source);
  for (const el of document.querySelectorAll("[data-k]")) el.onclick=()=>{
    k=+el.dataset.k;
    $("kHint").hidden=true;
    draw();
  };
  for (const el of document.querySelectorAll("[data-family]")) el.onclick=()=>{family=+el.dataset.family;draw();};
  $("fine").onchange=()=>{
    const s=$("fine").value.trim();
    $("kHint").hidden=validK(s);
    if (validK(s)) k=Number(s.replace(",","."));
    else $("kHint").textContent=tr("Use a decimal from 1 to 100. The previous K was restored.",
      "Usa un decimal entre 1 y 100. Se restauró el K anterior.");
    draw();
  };
  $("fine").onkeydown=e=>{if (e.key==="Enter") e.target.blur();};
  $("h").oninput=e=>{h=Number(e.target.value);pair="XY";draw();};
  $("forget").onclick=()=>select("waterloo");

  const problem=code=>{
    const errors={
      size:["Maximum file size is 4 KiB.","El tamaño máximo es 4 KiB."],
      header:["Expected setting,n00,n01,n10,n11","Encabezado esperado setting,n00,n01,n10,n11"],
      frame:["Choose the reference frame.","Elige la referencia."],
      pair:["Use two axes from X, Y and Z per row.","Usa un par de ejes X, Y o Z por fila."],
      missing:["Include XX, YY and ZZ.","Incluye XX, YY y ZZ."],
      counts:["Use four nonnegative integers totaling 1 to 10,000,000 per row.",
        "Usa cuatro enteros no negativos con un total por fila entre 1 y 10.000.000."],
      duplicate:["A setting appears more than once.","Hay una medición duplicada."]
    };
    $("problem").textContent=tr(...(errors[code]||["Could not read the CSV.","No se pudo leer el CSV."]));
  };
  let request=0;
  function openLocal() {
    $("paste").value=custom?Conditional.csv(custom.table):"";
    $("frame").value=custom?.frame||"";
    $("problem").textContent="";
    $("assumptions").textContent=tr("Current settings","Ajustes actuales")+" · K = "+
      String(k).replace(".",tr(".",","))+" · "+family+tr(" comparisons"," comparaciones");
    $("importer").showModal();
  }
  function clearForm() {
    request++;
    $("paste").value=$("file").value=$("frame").value=$("problem").textContent="";
    $("apply").disabled=false;
  }
  $("local").onclick=openLocal;
  $("cancel").onclick=()=>$("importer").close();
  $("importer").onclose=clearForm;
  $("pick").onclick=()=>$("file").click();
  $("file").onchange=async e=>{
    const file=e.target.files[0];
    if (!file) return;
    const id=++request;
    $("file").value=$("paste").value=$("problem").textContent="";
    $("apply").disabled=true;
    try {
      if (file.size>4096) return problem("size");
      const text=await file.text();
      if (id===request) $("paste").value=text;
    } catch {
      if (id===request) problem("read");
    } finally {
      if (id===request) $("apply").disabled=false;
    }
  };
  $("paste").oninput=()=>{request++;$("apply").disabled=false;$("problem").textContent="";};
  $("template").onclick=()=>{
    request++;
    $("apply").disabled=false;
    $("paste").value=Conditional.csv(Conditional.synthetic(0));
    $("frame").value="phi+";
    $("problem").textContent="";
  };
  $("apply").onclick=()=>{
    let table;
    const choice=$("frame").value;
    if (!choice) return problem("frame");
    try {
      if (new Blob([$("paste").value]).size>4096) throw Error("size");
      table=Conditional.parse($("paste").value);
    } catch (error) {
      return problem(error.message);
    }
    custom={table,frame:choice};
    engine=null;
    source="local";
    pair=pairs.find(p=>table[p])||"XY";
    calculate();
    pair=report.conflicts[0]||pair;
    $("importer").close();
    draw();
  };
  draw();
  if (synthetic() && location.hash==="#resolution") $("resolution").scrollIntoView();
  if (params.get("source")==="local") openLocal();
})();
