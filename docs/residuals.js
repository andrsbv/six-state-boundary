// Offline, floating-point companion to sixstate/residuals.py.
// Browser tests compare each setting deletion with the exact Python report.
(() => {
  "use strict";
  const {sources, settings} = OPTICAL_COUNTS;
  const $ = id => document.getElementById(id);
  const sum = xs => xs.reduce((a,b) => a+b, 0);
  const names = Object.keys(sources);
  const keys = ["total","first","second","parity"];
  const modes = ["shared","local"];
  const initial = new URLSearchParams(location.search);
  const labels = [...document.querySelectorAll("[data-es]")].map(el => [el, el.textContent]);
  const bars = [...document.querySelectorAll("#bars button")];
  let es = initial.get("lang") === "es";
  let selected = names.includes(initial.get("source")) ? initial.get("source") : "toronto";
  let reference = initial.get("reference") === "local" ? "local" : "shared";
  let omit = initial.get("omit") || "";
  const tr = (en,spa) => es ? spa : en;
  const lab = name => name[0].toUpperCase()+name.slice(1);
  const fmt = (x,n=2) => x.toLocaleString(es?"es-EC":"en-US", {
    maximumFractionDigits:n, minimumFractionDigits:n
  });
  const percent = x => fmt(x*100,1)+"%";
  const terms = () => [
    tr("Total count","Conteo total"), tr("Station A","Estación A"),
    tr("Station B","Estación B"), tr("Parity","Paridad")
  ];
  function element(tag,text,cls) {
    const el = document.createElement(tag);
    if (text !== undefined) el.textContent = text;
    if (cls) el.className = cls;
    return el;
  }
  function measure(name, excluded) {
    const table = sources[name];
    const active = settings.filter(k => table[k] && k !== excluded);
    const mean = sum(active.map(k => sum(table[k]))) / active.length;
    const rows = {};
    const parts = [0,0,0,0];
    for (const k of active) {
      const counts = table[k];
      const [a,b,c,d] = counts;
      const n = sum(counts);
      const mu = reference === "shared" ? mean : n;
      const values = [n-mu, a+b-c-d, a-b+c-d, a-b-c+d];
      const terms = values.map(v => v*v/(2*mu));
      terms.forEach((x,i) => parts[i] += x);
      rows[k] = {counts, n, mu, values, terms, score:sum(terms), centered:4*(a*d-b*c)};
    }
    // The bundled tables all have positive scores with a unique largest term.
    const score = sum(parts);
    return {rows, mean, parts, score, shares:parts.map(v => v/score), top:parts.indexOf(Math.max(...parts))};
  }
  function drawBar(btn,name,report) {
    const current = name === selected;
    const desc = lab(name)+(current && omit ? " − "+omit : "");
    btn.setAttribute("aria-pressed",String(current));
    btn.setAttribute("aria-label",desc+", "+terms().map((v,i) => v+" "+percent(report.shares[i])).join(", "));
    const strip = element("span",undefined,"strip");
    report.shares.forEach((v,i) => {
      const bar = element("span",i===report.top ? percent(v) : "",keys[i]);
      bar.style.width = (100*v)+"%";
      strip.append(bar);
    });
    btn.replaceChildren(element("b",desc),strip);
  }
  function drawReport(report) {
    const {parts,shares,top,rows,mean} = report;
    const titles = terms();
    $("focus").textContent = lab(selected)+(omit ? " − "+omit : "");
    $("parts").replaceChildren(...parts.map((part,i) => {
      const line = element("div");
      line.append(element("i","",keys[i]),element("span",titles[i]),
                  element("span",fmt(part)),element("b",percent(shares[i])));
      return line;
    }));
    const before = measure(selected,"");
    const finding = before.top !== top
      ? tr("Largest term with ","Mayor aporte con ")+omit+" · "+titles[before.top]+
        tr(". Without ",". Sin ")+omit+" · "+titles[top]+"."
      : (omit ? tr("Still largest","Sigue en primer lugar") : tr("Largest term","Mayor aporte"))+
        " · "+titles[top]+" ("+percent(shares[top])+").";
    $("finding").textContent = finding;
    $("settingsTitle").textContent = lab(selected)+" · "+Object.keys(rows).length+tr(" axis pairs"," pares de ejes");
    $("score").textContent = tr("Total score","Puntaje total")+"  "+fmt(report.score);
    $("method").textContent = reference==="shared"
      ? "μ = "+fmt(mean)+tr(" counts per pair, averaged over the included rows."," conteos por par, promedio de las filas incluidas.")
      : tr("μ = N in each row. This removes the total term and changes each row’s weight.",
           "μ = N en cada fila. Así se anula el término de conteo total y se modifica el peso de cada fila.");
    $("data").replaceChildren(...settings.map(k => {
      const row = element("tr");
      const label = element("th",k);
      label.scope = "row";
      row.append(label);
      if (rows[k]) {
        const {counts,values,score} = rows[k];
        counts.forEach(n => row.append(element("td",fmt(n,0))));
        values.forEach((n,i) => row.append(element("td",fmt(n,i===0 ? 2 : 0))));
        row.append(element("td",fmt(score)));
      } else {
        const note = element("td", k === omit ? tr("Omitted","Excluido") : tr("Missing","Sin datos"),"skip");
        note.colSpan = 9;
        row.append(note);
      }
      return row;
    }));
  }
  function render() {
    document.documentElement.lang = es ? "es" : "en";
    document.title = tr("Off-axis counts","Conteos en ejes distintos")+" · Six-State Boundary";
    labels.forEach(([el,en]) => el.textContent = es ? el.dataset.es : en);
    $("lang").textContent = es ? "EN" : "ES";
    $("lang").setAttribute("aria-label",tr("Español","English"));
    modes.forEach(m => $(m).setAttribute("aria-pressed",String(reference===m)));
    const observed = settings.filter(k => sources[selected][k]);
    if (!observed.includes(omit)) omit = "";
    $("omit").replaceChildren(new Option(tr("Keep all","Incluir todos"),""),
      ...observed.map(k => new Option(k,k)));
    $("omit").value = omit;
    $("example").textContent = selected==="toronto" && omit==="ZY"
      ? tr("Restore ZY","Restaurar ZY") : tr("Try Toronto without ZY","Probar Toronto sin ZY");
    bars.forEach(btn => {
      const name = btn.dataset.source;
      const result = measure(name, name===selected ? omit : "");
      drawBar(btn,name,result);
      if (name===selected) drawReport(result);
    });
    const lang = document.documentElement.lang;
    const query = new URLSearchParams({lang,source:selected,reference});
    if (omit) query.set("omit",omit);
    $("link").href = "residuals.html?"+query;
    $("pooling").href = "pooling.html?"+query;
    $("detectors").href = "detectors.html?lang="+lang+(selected==="toronto"?"":"&source="+selected);
    updateExport();
  }
  function updateExport() {
    const {rows} = measure(selected,omit);
    const fields = ["source","reference","setting","status","n00","n01","n10","n11",
      "n","mu","n_minus_mu","a","b","c","n_c_minus_a_b",...keys,"score"];
    const records = settings.map(k => {
      const row = rows[k];
      const state = row ? "included" : k===omit ? "omitted" : "missing";
      const values = row ? [...row.counts,row.n,row.mu,...row.values,row.centered,...row.terms,row.score]
        : [...(sources[selected][k] || Array(4).fill("")),...Array(fields.length-8).fill("")];
      return [selected,reference,k,state,...values];
    });
    const csv = [fields,...records].map(row => row.join(",")).join("\r\n")+"\r\n";
    const a = $("export");
    a.href = "data:text/csv;charset=utf-8,"+encodeURIComponent(csv);
    a.download = [selected,reference,omit || "all"].join("-")+".csv";
  }
  bars.forEach(btn => btn.onclick = () => {
    if (btn.dataset.source !== selected) omit = "";
    selected = btn.dataset.source;
    render();
  });
  modes.forEach(m => $(m).onclick = () => { reference = m; render(); });
  $("omit").onchange = e => { omit = e.target.value; render(); };
  $("lang").onclick = () => { es = !es; render(); };
  $("example").onclick = () => {
    omit = selected==="toronto" && omit==="ZY" ? "" : "ZY";
    selected = "toronto";
    render();
  };
  render();
})();
