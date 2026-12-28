// Use the same off-axis observations as the residuals page. All work stays local.
(() => {
  "use strict";
  const {settings, sources} = OPTICAL_COUNTS;
  const $ = id => document.getElementById(id);
  const sum = xs => xs.reduce((a, b) => a + b, 0);
  const labels = [...document.querySelectorAll("[data-es]")].map(e => [e, e.textContent]);
  const initial = new URLSearchParams(location.search);
  const codes = Array.from({length:64}, (_, i) => i.toString(2).padStart(6, "0"));
  let es = initial.get("lang") === "es";
  let source = Object.keys(sources).includes(initial.get("source")) ? initial.get("source") : "illinois";
  let code = codes.includes(initial.get("code")) ? initial.get("code") : codes[0];
  let omit = initial.get("omit") || "";
  let variants;
  const tr = (en, sp) => es ? sp : en;
  const fmt = (value, digits=0) => value.toLocaleString(es ? "es-EC" : "en-US", {
    maximumFractionDigits:digits, minimumFractionDigits:digits
  });
  const micro = value => fmt(value * 1e6, 4);

  function information(cells) {
    const [a,b,c,d] = cells;
    const n = sum(cells);
    const rows = [a+b,c+d], cols = [a+c,b+d];
    return sum(cells.map((x,i) => x ? x/n * Math.log2(n*x/(rows[i>>1]*cols[i%2])) : 0));
  }

  function relabel(pair, mask) {
    const a = Number(mask["XYZ".indexOf(pair[0])]);
    const b = Number(mask[3+"XYZ".indexOf(pair[1])]);
    const cells = sources[source][pair];
    return cells.map((_,i) => cells[i ^ (2*a+b)]);
  }

  function row(name, cells, changed=false) {
    const line = document.createElement("tr");
    const title = document.createElement("th");
    title.scope = "row";
    title.textContent = name;
    line.append(title);
    if (!cells) {
      const cell = line.insertCell();
      cell.className = "skip";
      cell.colSpan = 5;
      cell.textContent = name === omit ? tr("Omitted","Omitido") : tr("Missing","Sin datos");
      return line;
    }
    line.classList.toggle("changed", changed);
    for (const x of cells) line.insertCell().textContent = String(x);
    const [a,b,c,d] = cells;
    const balance = (a-b-c+d)/sum(cells);
    const track = document.createElement("span");
    track.className = "spark";
    const bar = document.createElement("i");
    // All displayed rows, including the pooled row, are inside ±20%.
    bar.style.width = Math.abs(balance)*250+"%";
    bar.style.left = 50+Math.min(balance,0)*250+"%";
    if (balance < 0) bar.className = "minus";
    track.append(bar);
    const text = document.createElement("b");
    text.textContent = (balance>0?"+":"")+fmt(100*balance,2)+"%";
    line.insertCell().append(track, text);
    return line;
  }

  function render() {
    const lang = es ? "es" : "en";
    document.documentElement.lang = lang;
    document.title = tr("Pooling optical counts","Combinar conteos ópticos")+" · Six-State Boundary";
    for (const [el,en] of labels) el.textContent = es ? el.dataset.es : en;
    $("lang").textContent = es ? "EN" : "ES";
    $("lang").setAttribute("aria-label",tr("Español","English"));
    const table = sources[source];
    const present = settings.filter(k => table[k]);
    if (!present.includes(omit)) omit = "";
    const active = present.filter(k => k !== omit);
    const n = sum(active.map(k => sum(table[k])));
    const conditional = sum(active.map(k => sum(table[k])*information(table[k])))/n;
    variants = codes.map(mask => {
      const cells = active.map(k => relabel(k,mask));
      const combined = [0,1,2,3].map(i => sum(cells.map(r => r[i])));
      return {mask,combined,mi:information(combined)};
    });
    const current = variants.find(v => v.mask === code);
    const values = variants.map(v => v.mi);
    const max = Math.max(...values), min = Math.min(...values);
    const scale = Math.max(conditional, max);
    $("scope").textContent = active.length+tr(" pairs · "," pares · ")+fmt(n)+tr(" counts"," conteos");
    $("omit").replaceChildren(new Option(tr("None","Ninguno"),""), ...present.map(k => new Option(k,k)));
    $("omit").value = omit;
    for (const b of document.querySelectorAll("[data-source]"))
      b.setAttribute("aria-pressed",String(b.dataset.source === source));
    for (const b of document.querySelectorAll("[data-bit]"))
      b.setAttribute("aria-pressed",String(code[b.dataset.bit] === "1"));
    $("within").textContent = micro(conditional);
    $("mixed").textContent = micro(current.mi);
    $("kept").style.width = 100*conditional/scale+"%";
    $("merged").style.width = 100*current.mi/scale+"%";
    $("compare").textContent = tr("Pooled range across 64 codes","Rango de las 64 variantes")+
      " · "+micro(min)+" – "+micro(max);
    $("rows").replaceChildren(...settings.map(k => {
      const cells = active.includes(k) ? relabel(k,code) : null;
      return row(k,cells,cells && cells.some((x,i) => x !== table[k][i]));
    }));
    $("combined").replaceChildren(row(tr("All","Suma"),current.combined));
    $("caution").textContent = {
      illinois:tr("The Illinois counts include experimental corrections.","Los conteos de Illinois incluyen correcciones experimentales."),
      toronto:tr("Toronto uses a transcription with no usable YZ row.","La transcripción de Toronto carece de una fila YZ utilizable."),
      waterloo:tr("Waterloo uses the B and D outcomes of Table III.","Waterloo usa los resultados B y D de la tabla III.")
    }[source];
    const query = new URLSearchParams({lang,source});
    $("weights").href = "weights.html?"+query;
    if (omit) query.set("omit",omit);
    $("back").href = "residuals.html?"+query;
    query.set("code",code);
    $("link").href = "pooling.html?"+query;
    const csv = ["source,omit,code_AX_AY_AZ_BX_BY_BZ,n00,n01,n10,n11,conditional_bits,pooled_bits",
      ...variants.map(v => [source,omit,v.mask,...v.combined,conditional.toFixed(15),v.mi.toFixed(15)].join(","))];
    $("export").href = "data:text/csv;charset=utf-8,"+encodeURIComponent(csv.join("\n")+"\n");
    $("export").download = source+"-pooling"+(omit ? "-without-"+omit : "")+".csv";
  }
  function extreme(fn) {
    const value = fn(...variants.map(v => v.mi));
    // Give ties from whole-station permutations to the simplest switch pattern.
    code = variants.filter(v => Math.abs(v.mi - value) < 1e-15)
      .sort((a,b) => a.mask.split("1").length - b.mask.split("1").length)[0].mask;
    render();
  }
  for (const b of document.querySelectorAll("[data-source]")) b.onclick = () => {
    source = b.dataset.source;
    omit = "";
    render();
  };
  for (const b of document.querySelectorAll("[data-bit]")) b.onclick = () => {
    const i = Number(b.dataset.bit);
    code = code.slice(0,i)+(code[i] === "0" ? "1" : "0")+code.slice(i+1);
    render();
  };
  $("omit").onchange = e => { omit = e.target.value; render(); };
  $("lang").onclick = () => { es = !es; render(); };
  $("example").onclick = () => { source = "illinois"; code = "010000"; omit = ""; render(); };
  $("original").onclick = () => { code = codes[0]; render(); };
  $("low").onclick = () => extreme(Math.min);
  $("high").onclick = () => extreme(Math.max);
  render();
})();
