/* One fixed aggregate table. Never persist counts or put them in the URL. */
(() => {
  "use strict";
  const $ = id=>document.getElementById(id);
  const sample = [[1935,4188,4277,2098],[4310,2283,2204,4230],[4547,1736,2274,4626]];
  const labels = ["00","01","10","11"];
  const examples = [1,1.17,1.185,1.20];
  const html = [...document.querySelectorAll("[data-es]")].map(el=>[el,el.textContent]);
  let es = new URL(location.href).searchParams.get("lang")==="es";
  let selected = 2, current, analysis, table, maxGamma=1.25;
  const tr = (en,sp)=>es?sp:en;
  const number = (v,n=0)=>v.toLocaleString(es?"es-EC":"en-US",
    {minimumFractionDigits:n,maximumFractionDigits:n,useGrouping:n===0});
  const tabs = [], inputs = [];
  function el(tag,name,text) {
    const e=document.createElement(tag);
    if(name) e.className=name;
    if(text!==undefined) e.textContent=text;
    return e;
  }
  function build(){
    for(const [i,basis] of [..."XYZ"].entries()){
      const row=el("tr"), head=el("th"), tab=el("button","",basis);
      head.scope="row";
      tab.onclick=()=>{selected=i; showSplit();};
      head.append(tab);
      row.append(head);
      tabs.push(tab);
      inputs.push(labels.map((label,j)=>{
        const cell=el("td"), x=el("input");
        x.inputMode="numeric";
        x.autocomplete="off";
        x.setAttribute("aria-label",basis+" "+label);
        x.oninput=()=>{selected=i; calculate();};
        x.onfocus=()=>{selected=i; showSplit(); x.select();};
        cell.append(x);
        row.append(cell);
        return x;
      }));
      $("counts").append(row);
    }
    for(const value of examples){
      const preset=el("button");
      preset.onclick=()=>setGamma(value,true);
      $("steps").append(preset);
    }
  }

  function setGamma(v,resize=false) {
    if(resize) maxGamma=v<=1.25 ? 1.25 : Math.min(100,Math.ceil(v*2)/2);
    $("gamma").value=v.toFixed(3);
    refresh();
  }
  function load(values){
    values.forEach((row,i)=>row.forEach((x,j)=>inputs[i][j].value=x));
    selected=2;
    calculate();
  }
  function original() {
    return $("frame").value==="phi-" && JSON.stringify(table)===JSON.stringify(sample);
  }
  function showSplit() {
    tabs.forEach((b,i)=>b.setAttribute("aria-pressed",i===selected));
    if(!analysis) return;
    const axis=analysis.series[0].axes[selected], group=axis.error;
    const total=axis.errors, share=total ? group.counts[0]/total : 0;
    $("axisTitle").textContent="XYZ"[selected]+tr(" errors"," · errores");
    $("balance").textContent=number(total)+" / "+number(axis.total);
    document.querySelector(".bar i").style.width=100*share+"%";
    document.querySelector(".bar").classList.toggle("empty",!total);
    [...$("shares").children].forEach((node,i)=>{
      node.textContent=labels[group.pair[i]]+"  ·  "+number(group.counts[i]);
    });
    const name=labels[group.pair[0]];
    const [lo,hi]=group.bounds.map(x=>number(100*x,2)+"%");
    const fact=group.need>1
      ? tr("For this split, the minimum Γ is about ","Para este reparto, el mínimo de Γ es aproximadamente ")+number(group.need,5)+"."
      : tr("This split allows equal response.","Esta división admite respuestas iguales.");
    $("diagnosis").textContent=total ?
      tr("The KL interval for the share of "+name+" among errors is ",
         "El intervalo KL para la proporción de "+name+" entre los errores es ")+lo+" – "+hi+". "+fact :
      tr("No errors observed. The split is unconstrained.","Sin errores observados. El reparto queda sin restringir.");
  }

  function conditions() {
    return {
      incompatible:tr("Incompatible","Incompatible"),undecided:tr("Undecided","Sin conclusión"),
      negative:"D < 0", positive:"D > 0"
    };
  }
  function display(g) {
    const chart=[...document.querySelectorAll(".lane")];
    const area=$("results"), heads=[...area.firstElementChild.children];
    area.replaceChildren(area.firstElementChild);
    const pct=x=>100*(Math.min(x??maxGamma,maxGamma)-1)/(maxGamma-1);
    $("hair").style.left=pct(g)+"%";
    $("slide").max=maxGamma;
    $("slide").value=g;
    const scale=maxGamma===1.25 ? [1,1.05,1.10,1.15,1.20,1.25] : [1,(1+maxGamma)/2,maxGamma];
    $("scale").replaceChildren(...scale.map(v=>{
      const tick=el("span","",number(v,2));
      tick.style.left=pct(v)+"%";
      return tick;
    }));
    [...$("steps").children].forEach((button,i)=>{
      button.textContent=number(examples[i],3);
      button.setAttribute("aria-pressed",examples[i]===g);
    });
    // Match visual row order across the plot, table and keyboard traversal.
    const sequence=[0,2,1,3].map(i=>analysis.series[i]);
    for(const [i,s] of sequence.entries()){
      const result=current.methods[s.method][s.key], start=pct(s.start), zero=pct(s.zero);
      const lane=chart[i];
      lane.replaceChildren();
      for(const [style,width] of [["incompatible",start],[s.sign,zero-start],["undecided",100-zero]]){
        if(width<=0) continue;
        const segment=el("i",style);
        segment.style.width=width+"%";
        lane.append(segment);
      }
      const format=x=>x===null?"> 100":number(x,5);
      const row=el("div");
      row.setAttribute("role","row");
      const state=conditions()[result.decision];
      const range=result.margin ? result.margin.map(x=>x!==0&&Math.abs(x)<.000005 ?
        x.toExponential(2) : number(x,5)).join(" … ") :
        result.reason==="split" ? tr("Cell imbalance","Asimetría de celdas") : tr("No physical fit","Sin canal físico");
      const cells=[s.key==="balanced"?tr("Balanced","Simétrico"):tr("Pooled","Agrupado"),
        s.method.toUpperCase(),format(s.start),format(s.zero),range,state];
      cells.forEach((value,j)=>{
        const item=el("span","",value);
        item.setAttribute("role","cell");
        item.dataset.label=heads[j].textContent;
        if(j===5) item.dataset.decision=result.decision;
        row.append(item);
      });
      area.append(row);
    }
    const a=current.methods.kl.balanced.decision,b=current.methods.cp.balanced.decision;
    const summary=a!==b?tr("The methods disagree.","Los métodos discrepan.") :
      a==="incompatible"?tr("Neither method finds a fit.","Ningún método encuentra un ajuste.") :
      a==="undecided"?tr("The sign is unresolved.","El signo queda sin resolver.") :
      tr("Both methods give ","Ambos métodos dan ")+conditions()[a]+".";
    $("headline").textContent=summary;
    const sentence=(name,code)=>name+({
      incompatible:tr(" finds no compatible channel."," no encuentra un canal compatible."),
      undecided:tr(" cannot resolve the sign."," deja el signo sin resolver."),
      negative:tr(" gives a negative margin."," da un margen negativo."),
      positive:tr(" gives a positive margin."," da un margen positivo.")
    })[code];
    const comment=original()?tr("The two negative ranges do not overlap.",
      "Los dos tramos negativos no se superponen."):tr("Check all four intervals below.","Revisa los cuatro intervalos abajo.");
    $("why").textContent=tr("Balanced model at Γ = ","Modelo simétrico con Γ = ")+
      g.toLocaleString(es?"es-EC":"en-US",{minimumFractionDigits:3,maximumFractionDigits:12})+
      ". "+sentence("KL",a)+" "+sentence("CP",b)+" "+comment;
  }

  function refresh(){
    const g=$("gamma").valueAsNumber;
    const ok=Number.isFinite(g)&&g>=1&&g<=100;
    const ready=Boolean(ok&&analysis);
    $("gamma").setAttribute("aria-invalid",!ok);
    $("save").disabled=!ready;
    $("csv").disabled=!analysis;
    $("plot").hidden=$("results").hidden=!ready;
    $("problem").hidden=ready;
    $("problem").textContent=!analysis ?
      tr("Enter four whole counts per basis. Row totals must be 1 to 10,000,000.",
         "Ingresa cuatro conteos enteros por base. Cada fila debe sumar entre 1 y 10.000.000.") :
      tr("Enter a response bound from 1 to 100.","Ingresa un límite de respuesta entre 1 y 100.");
    current=ready?analysis.report(g):null;
    if(!ready)return;
    if(g>maxGamma) maxGamma=Math.ceil(2*g)/2;
    display(g);
  }

  function calculate(){
    table=inputs.map(row=>row.map(x=>{
      const ok=/^[0-9]{1,8}$/.test(x.value);
      x.setAttribute("aria-invalid",!ok);
      return ok ? Number(x.value) : NaN;
    }));
    $("local").hidden=original();
    $("paper").hidden=$("sourceNote").hidden=!original();
    try {analysis=Optics.prepare(table,$("frame").value);}
    catch (err) {if(err.message!=="counts") throw err; analysis=null;}
    $("split").hidden=!analysis;
    $("total").textContent=analysis ? number(table.flat().reduce((a,b)=>a+b,0))+
      tr(" events"," eventos") : "—";
    inputs.forEach((row,i)=>row.forEach((x,j)=>{
      x.classList.toggle("error",Boolean(analysis&&analysis.series[0].axes[i].error.pair.includes(j)));
      x.classList.toggle("long",x.value.length>5);
    }));
    showSplit();
    refresh();
  }

  function translate() {
    for(const [node,en] of html)node.textContent=es?node.dataset.es:en;
    $("controls").href=es?"crossbasis.html?lang=es":"crossbasis.html";
    document.documentElement.lang=es?"es":"en";
    document.title=tr("Coincidence audit","Análisis de coincidencias")+" · Six-State Boundary";
    $("lang").textContent=tr("ES","EN");
    $("lang").setAttribute("aria-label",tr("Cambiar a español","Switch to English"));
    $("home").href=es?"index.html?lang=es":"index.html";
    $("atlas").href=es?"atlas.html?lang=es":"atlas.html";
    calculate();
  }
  function download(filename,type,data){
    const a=el("a");
    a.href=URL.createObjectURL(new Blob([data],{type}));
    a.download=filename;
    a.click();
    setTimeout(()=>URL.revokeObjectURL(a.href),3000);
  }
  function parse(text){
    const rows=text.replace(/^\uFEFF/,"").replace(/\r\n/g,"\n").replace(/\n$/,"").split("\n");
    if(rows.shift()!=="basis,n00,n01,n10,n11"||rows.length!==3)throw Error("csv");
    const out=[];
    for(const row of rows){
      if(!/^[XYZ](,[0-9]{1,8}){4}$/.test(row))throw Error("csv");
      const i="XYZ".indexOf(row[0]);
      if(out[i])throw Error("duplicate");
      out[i]=row.split(",").slice(1).map(Number);
      const n=out[i].reduce((a,b)=>a+b,0);
      if(!n||n>10000000)throw Error("total");
    }
    return out;
  }
  $("import").onclick=()=>$("file").click();
  $("file").onchange=async()=>{
    const file=$("file").files[0];
    if(!file)return;
    $("file").value="";
    try {
      if(file.size>4096)throw Error("size");
      load(parse(await file.text()));
    } catch {
      $("problem").hidden=false;
      $("problem").textContent=tr("File rejected. Existing table unchanged. Use an unquoted CSV with this header and X, Y, Z rows. ",
        "Archivo rechazado. Se conserva la tabla anterior. Usa CSV sin comillas con esta cabecera y filas X, Y, Z. ")+"basis,n00,n01,n10,n11";
    }
  };
  $("csv").onclick=()=>download("counts.csv","text/csv","basis,n00,n01,n10,n11\n"+
    table.map((row,i)=>["XYZ"[i],...row].join(",")).join("\n")+"\n");
  $("save").onclick=()=>{if(current)download("comparison.json","application/json",JSON.stringify(current,null,2)+"\n");};
  $("slide").oninput=()=>setGamma($("slide").valueAsNumber);
  $("gamma").oninput=refresh;
  $("field").onclick=e=>{
    const box=$("field").getBoundingClientRect();
    setGamma(Math.min(maxGamma,Math.max(1,1+(maxGamma-1)*(e.clientX-box.left)/box.width)));
  };
  $("frame").onchange=calculate;
  $("lang").onclick=()=>{es=!es;translate();};
  $("restore").onclick=()=>{
    $("frame").value="phi-";
    load(sample);
    setGamma(1.17,true);
  };
  build();
  load(sample);
  translate();
})();
