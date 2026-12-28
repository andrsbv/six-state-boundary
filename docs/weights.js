// Each setting keeps its own outcome probabilities. No individual event moves.
(() => {
  "use strict";
  const {sources, settings} = OPTICAL_COUNTS;
  const $ = id => document.getElementById(id);
  const sum = cells => cells.reduce((x, y) => x + y, 0);
  const args = new URLSearchParams(location.search);
  const labels = [...document.querySelectorAll("[data-es]")].map(e => [e, e.textContent]);
  let es = args.get("lang") === "es";
  const tr = (en, sp) => es ? sp : en;
  const fmt = (x, digits=0) => x.toLocaleString(es ? "es-EC" : "en-US", {
    maximumFractionDigits:digits, minimumFractionDigits:digits
  });
  const pct = (k, digits) => fmt(100*k/total, digits) + "%";
  let source, pairs, total, paths, selected, units;

  // A quadratic with the starting sign at both ends can still cross twice.
  // In that case only a convex signed curve can go below zero in the middle.
  function firstOpposite(det, limit) {
    const initial = det(0);
    if (initial === 0n) return null;
    const signed = initial < 0n ? k => -det(k) : det;
    let lo = 0, hi = limit;
    if (signed(hi) >= 0n) {
      // Find the discrete minimum if convex. Otherwise no step can reverse.
      while (lo < hi) {
        const mid = Math.floor((lo + hi)/2);
        if (signed(mid) <= signed(mid+1)) hi = mid;
        else lo = mid+1;
      }
      if (signed(hi) >= 0n) return null;
      lo = 0;
    }
    // Opposite signs bracket one crossing. A zero still belongs on the left.
    while (lo+1 < hi) {
      const mid = Math.floor((lo + hi)/2);
      if (signed(mid) < 0n) hi = mid;
      else lo = mid;
    }
    return hi;
  }

  function transfer(give, take, pooled) {
    const x = sources[source][give], y = sources[source][take];
    const limit = sum(x), n = BigInt(limit), m = BigInt(sum(y));
    const start = pooled.map(v => BigInt(v)*n*m);
    const delta = x.map((v,i) => n*BigInt(y[i]) - m*BigInt(v));
    const det = k => {
      const [a,b,c,d] = start.map((v,i) => v + BigInt(k)*delta[i]);
      return a*d - b*c;
    };
    const squared = (BigInt(total)*n*m)**2n;
    return {give, take, limit, det, squared, first:firstOpposite(det, limit)};
  }

  function show(k) {
    const {give, take, limit, det, squared, first} = selected;
    units = k;
    $("weight").max = limit;
    $("weight").value = k;
    $("units").textContent = fmt(k);
    $("fraction").textContent = pct(k, 4);
    $("less").disabled = k === 0;
    $("more").disabled = k === limit;
    $("before").hidden = first === null;
    $("flip").textContent = first === null ? tr("Full transfer","Transferir todo") : tr("First reversal","Primer cambio");
    $("route").textContent = give + " → " + take;
    const left = sum(sources[source][give])-k, right = sum(sources[source][take])+k;
    $("hint").textContent = tr("New weights","Pesos actuales") + " · " + give + " " + fmt(left) + " · " + take + " " + fmt(right);
    const base = det(0), current = det(k);
    for (const [id, value] of [["base",base],["current",current]]) {
      const ppm = Number(value * 1000000n)/Number(squared);
      $(id).textContent = (value > 0n ? "+" : value < 0n ? "−" : "") + fmt(Math.abs(ppm),5);
      $(id).dataset.sign = value > 0n ? "positive" : value < 0n ? "negative" : "zero";
    }
    $("status").textContent = first === null
      ? tr("No reversal up to ","Sin cambio de signo hasta ") + fmt(limit) + tr(" units."," unidades.")
      : (current*base < 0n ? tr("Opposite sign.","Signo opuesto.") :
        current === 0n ? tr("Zero excess.","Exceso nulo.") : tr("Original sign.","Signo original.")) +
        tr(" First reversal at "," Primer cambio en ") + fmt(first) + tr(" units."," unidades.");
    const query = new URLSearchParams({lang:es ? "es" : "en",source,give,take,k});
    $("link").href = "weights.html?" + query + "#transfer";
  }

  function choose(path, requested) {
    selected = path;
    for (const b of document.querySelectorAll("#paths button"))
      b.setAttribute("aria-pressed",String(b.dataset.route === path.give+path.take));
    const valid = Number.isSafeInteger(requested) && requested >= 0 && requested <= path.limit;
    show(valid ? requested : (path.first ?? 0));
  }

  function render() {
    document.documentElement.lang = es ? "es" : "en";
    document.title = tr("Reweighting optical counts","Pesos de los conteos ópticos") + " · Six-State Boundary";
    for (const [e, en] of labels) e.textContent = es ? e.dataset.es : en;
    $("lang").textContent = es ? "EN" : "ES";
    $("lang").setAttribute("aria-label",tr("Español","English"));
    for (const b of document.querySelectorAll("[data-source]"))
      b.setAttribute("aria-pressed",String(source === b.dataset.source));
    const flips = paths.filter(p => p.first !== null);
    $("overview").textContent = tr("Total weight ","Peso total ") + fmt(total) + " · " +
      flips.length + tr(" of "," de ") + paths.length + tr(" directions reverse the sign"," direcciones invierten el signo");
    $("caution").textContent = {
      illinois:tr("Illinois includes corrections for detector efficiency and accidentals.","Illinois incluye correcciones por eficiencia y coincidencias accidentales."),
      toronto:tr("Toronto uses an unverified transcription. YZ is missing.","La transcripción de Toronto no se ha verificado. Falta YZ."),
      waterloo:tr("Waterloo uses outcomes B and D from Table III.","Waterloo usa los resultados B y D de la tabla III.")
    }[source];
    $("back").href = "pooling.html?source="+source+(es ? "&lang=es" : "");
    const title = (row, text, scope) => {
      const cell = document.createElement("th");
      cell.textContent = text;
      cell.scope = scope;
      row.append(cell);
    };
    $("columns").replaceChildren();
    const head = $("columns").insertRow();
    title(head, "↓→", "col");
    for (const pair of pairs) title(head, pair, "col");
    $("paths").replaceChildren();
    for (const give of pairs) {
      const row = $("paths").insertRow();
      title(row, give, "row");
      for (const take of pairs) {
        const cell = row.insertCell();
        if (give === take) continue;
        const path = paths.find(p => p.give === give && p.take === take);
        const b = document.createElement("button");
        b.dataset.route = give + take;
        const k = path.first;
        if (k !== null) {
          b.dataset.first = k;
          b.style.setProperty("--tone", 0.1+0.32/(1+40*k/total));
        }
        b.textContent = k === null ? "—" : fmt(100*k/total, 2);
        b.title = give + " → " + take + " · " + (k === null ? tr("No reversal","Sin cambio de signo") :
          fmt(k) + tr(" units"," unidades") + " · " + pct(k,4));
        b.setAttribute("aria-label",b.title);
        b.onclick = () => choose(path);
        cell.append(b);
      }
    }
    choose(selected, units);
  }

  function load(name, give, take, k) {
    source = Object.keys(sources).includes(name) ? name : "illinois";
    const rows = sources[source];
    pairs = settings.filter(p => rows[p]);
    const pooled = [0,1,2,3].map(i => sum(pairs.map(p => rows[p][i])));
    total = sum(pooled);
    paths = pairs.flatMap(a => pairs.filter(b => a !== b).map(b => transfer(a,b,pooled)));
    const path = paths.find(p => p.give === give && p.take === take);
    selected = path || paths.reduce((a,b) => (a.first ?? Infinity) <= (b.first ?? Infinity) ? a : b);
    units = path && /^\d+$/.test(k) ? Number(k) : undefined;
    render();
  }

  for (const b of document.querySelectorAll("[data-source]")) b.onclick = () => load(b.dataset.source);
  $("lang").onclick = () => { es = !es; render(); };
  $("less").onclick = () => show(units-1);
  $("more").onclick = () => show(units+1);
  $("weight").oninput = e => show(Number(e.target.value));
  $("start").onclick = () => show(0);
  $("before").onclick = () => show(selected.first-1);
  $("flip").onclick = () => show(selected.first ?? selected.limit);
  load(args.get("source"), args.get("give"), args.get("take"), args.get("k"));
})();
