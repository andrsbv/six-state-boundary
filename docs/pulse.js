/* global PULSE */
"use strict";
(() => {
  const $ = id => document.getElementById(id);
  const {rotations, phases, grid, matches, cap, xy} = PULSE;
  const strings = Array.from(document.querySelectorAll("[data-es]"), el => [el, el.textContent]);
  const inputs = ["pp", "pm", "mp", "mm"].map($);
  const params = new URLSearchParams(location.search);
  const index = (values, key, fallback) => {
    const raw = params.get(key);
    return /^\d+$/.test(raw || "") && values.includes(+raw) ? values.indexOf(+raw) : values.indexOf(fallback);
  };
  let col = index(rotations, "d", 3000);
  let row = index(phases, "g", 0);
  let es = params.get("lang") === "es";
  let fair = params.get("coin") === "fair";
  $("level").value = index(matches.map(m => m.phase), "match", 2000);
  const tr = (en, spanish) => es ? spanish : en;
  const fixed = (n, places) => n.toFixed(places).replace(".", tr(".", ","));
  const deg = u => fixed(u/1e6, 6).replace(/0{1,3}$/, "")+"°";
  const label = d => String(d/1000).replace(".", tr(".", ","))+"°";
  const pct = ppm => fixed(ppm/10000, 4)+tr("%"," %");
  // Each endpoint is an integer in units of 10^-12. Round for display only.
  const lower = u => pct(Math.floor(u/1e6));
  const upper = u => pct(Math.ceil(u/1e6));
  const status = r => r.lo > cap ? "win" : r.hi < xy ? "loss" : "open";
  const names = () => ({
    win:tr("Joint advantage","Ventaja conjunta"),
    loss:tr("Ideal XY wins","Gana XY ideal"),
    open:tr("Unresolved","Sin resolver")
  });
  const current = () => grid[row][col];
  const baseCommand = () => "python experiments/pulse.py --rotation-mdeg "+rotations[col]+
    " --phase-udeg "+phases[row];
  const formatChoice = (i,j) => tr("Rotation ","Giro ")+label(rotations[j])+
    tr(" · Axis "," · Eje ")+deg(phases[i]);

  function share() {
    const url = new URL(location.href);
    url.search = new URLSearchParams({lang:es?"es":"en", match:matches[+$("level").value].phase,
      d:rotations[col], g:phases[row], coin:fair?"fair":"balanced"});
    url.hash = "map";
    $("share").href = url.href;
  }

  // Linear axis from 67.5% to 70%. The striped region uses the unrounded references.
  const position = n => (n-675e9)/25e9*100;
  function chart(id, name, r) {
    const parent = $(id);
    parent.dataset.status = status(r);
    parent.querySelector("strong").textContent = name;
    parent.querySelector(".caption span").textContent = lower(r.lo)+" – "+upper(r.hi);
    parent.style.setProperty("--lo", position(r.lo)+"%");
    parent.style.setProperty("--span", (position(r.hi)-position(r.lo))+"%");
  }

  function match() {
    const item = matches[+$("level").value];
    const g = item.phase;
    $("level").setAttribute("aria-valuetext", deg(g));
    $("angle").textContent = deg(g);
    $("maxAngle").textContent = deg(3000);
    const magnitude = item.error[1] === 0 ? "0" :
      "("+item.error[0]+"–"+item.error[1]+")\u00a0×\u00a010⁻¹²";
    $("matchHint").textContent = tr("Both pulses have a maximum infidelity of ",
      "Ambos pulsos tienen una infidelidad máxima de ")+magnitude+".";
    chart("turn", tr("Rotation only","Solo giro")+" · "+deg(2*g), item.rotation);
    chart("tilt", tr("Axis only","Solo eje")+" · "+deg(g), item.tilt);
    $("xy").textContent = tr("Ideal XY ≥ ","XY ideal ≥ ")+lower(xy);
    $("cap").textContent = tr("Separable ≤ ","Separable ≤ ")+upper(cap);
    $("meaning").textContent = {
      win: g === 0 ? tr("With perfect pulses the two intervals coincide. The analyzer can still drift by 3°.",
        "Con pulsos perfectos ambos intervalos coinciden. El analizador aún puede desviarse 3°.") :
        tr("Both errors still allow a joint advantage. The axis error costs more of the available margin.",
          "Con ambos errores por separado se conserva la ventaja. Desviar el eje reduce más el margen."),
      open:tr("The rotation still allows an advantage. For the axis error alone, the bounds leave the comparison open.",
        "El error de giro aún permite una ventaja. Con el error de eje, las cotas dejan la comparación abierta."),
      loss:tr("With rotation error alone the joint strategy wins. With axis error alone even the best allowed policy falls below ideal XY.",
        "Con solo error de giro gana la estrategia conjunta. Con solo error de eje, hasta la mejor política admitida queda por debajo de XY ideal.")
    }[status(item.tilt)];
    share();
  }

  function textCell() {
    const cell = document.createElement("span");
    cell.setAttribute("aria-hidden","true");
    $("matrix").append(cell);
    return cell;
  }
  textCell().textContent = "µ°";
  const columns = rotations.map(textCell);
  const rows = [];
  const buttons = grid.map((line,i) => {
    rows.push(textCell());
    return line.map((r,j) => {
      const button = document.createElement("button");
      button.className = status(r);
      button.textContent = {win:"+",loss:"−",open:"·"}[status(r)];
      button.dataset.cell = rotations[j]+"-"+phases[i];
      button.onclick = () => { row=i; col=j; read(); };
      button.onkeydown = event => {
        const steps = {ArrowRight:[0,1], ArrowLeft:[0,-1], ArrowUp:[-1,0], ArrowDown:[1,0]};
        const step = steps[event.key];
        if (!step) return;
        event.preventDefault();
        const next = buttons[i+step[0]]?.[j+step[1]];
        if (next) { next.click(); next.focus(); }
      };
      $("matrix").append(button);
      return button;
    });
  });

  function decide() {
    const r = current();
    const values = inputs.map(input => input.value.trim());
    const counts = values.map(Number);
    const valid = values.every(s => /^\d{1,7}$/.test(s)) && counts.reduce((x,y) => x+y,0) === 9000000;
    $("replay").hidden = !valid;
    $("replay").textContent = "";
    if (!valid) {
      $("decision").textContent = tr("Enter four whole counts totaling 9,000,000.",
        "Ingresa cuatro conteos enteros que sumen 9 000 000.");
      return;
    }
    const [pp, pm, mp, mm] = counts;
    const score = 27*(pp-pm)+73*(mp-mm);
    const cut = fair ? r.fairCut : r.cut;
    $("decision").textContent = (score >= cut ? "B" : "A")+tr(" · Score "," · Puntaje ")+score+
      tr(" · Choose B at "," · Elige B desde ")+cut+tr(" or above","")+" · p = "+pct(fair ? 500000 : r.ppm);
    $("replay").textContent = baseCommand()+(fair ? " --fair" : "")+" --counts "+counts.join(" ");
  }

  function read() {
    const r = current(), code = status(r);
    columns.forEach((c,j) => c.classList.toggle("active", j === col));
    rows.forEach((c,i) => c.classList.toggle("active", i === row));
    buttons.forEach((line,i) => line.forEach((b,j) => {
      const picked = i === row && j === col;
      b.tabIndex = picked ? 0 : -1;
      b.setAttribute("aria-pressed", String(picked));
    }));
    $("reading").dataset.status = code;
    $("choice").textContent = formatChoice(row,col);
    $("finding").textContent = names()[code];
    $("explain").textContent = {
      win:tr("The adjusted rule guarantees more than the ideal separable ceiling by at least ",
        "La regla ajustada supera la cota separable ideal por al menos ")+
        fixed(Math.floor((r.lo-cap)/1e6)/1e4,4)+tr(" percentage points."," puntos porcentuales."),
      loss:tr("Ideal XY guarantees at least ","XY ideal garantiza al menos ")+
        fixed(Math.floor((xy-r.hi)/1e6)/1e4,4)+
        tr(" percentage points more than any allowed pulse policy."," puntos porcentuales más que cualquier política de pulso admitida."),
      open:tr("The bounds overlap the reference band. A better rule or a tighter ceiling could settle the comparison.",
        "Las cotas se cruzan con la franja de referencia. Una regla mejor o una cota más precisa podría decidir la comparación.")
    }[code];
    $("fair").textContent = "≥ "+lower(r.fair);
    $("balanced").textContent = "≥ "+lower(r.lo);
    $("policy").textContent = "≤ "+upper(r.hi);
    $("probability").textContent = tr("Request a pulse independently with probability ",
      "Solicita un pulso de forma independiente con probabilidad ")+pct(r.ppm)+
      tr(". Choose B from score ",". Elige B desde el puntaje ")+r.cut+".";
    $("special").textContent = rotations[col] === 3000 && phases[row] === 0 ?
      tr("At 50%, even the best threshold on this score guarantees at most ",
        "Al 50 %, hasta el mejor umbral de este puntaje garantiza como máximo ")+upper(PULSE.fairHi)+"." :
      tr("Each pulse is a nominal half turn on the second qubit. The alternative is to leave it untouched.",
        "Cada pulso intenta dar media vuelta al segundo qubit. La otra opción es dejarlo intacto.");
    $("command").textContent = baseCommand();
    $("bias").textContent = tr("Adjusted ","Ajustada al ")+pct(r.ppm);
    $("bias").setAttribute("aria-pressed",String(!fair));
    $("equal").setAttribute("aria-pressed",String(fair));
    decide();
    share();
  }

  function render() {
    const lang = tr("en","es");
    document.documentElement.lang = lang;
    document.title = tr("One pulse, two errors","Un pulso, dos errores")+" · Six-State Boundary";
    strings.forEach(([el, en]) => { el.textContent = tr(en, el.dataset.es); });
    $("lang").textContent = tr("ES","EN");
    $("lang").setAttribute("aria-label",tr("Cambiar a español","Switch to English"));
    $("home").href = "index.html?lang="+lang;
    $("analyzer").href = "axis.html?lang="+lang;
    $("matrix").setAttribute("aria-label",tr("Pulse tolerances","Tolerancias del pulso"));
    const marks = document.querySelectorAll(".scale span");
    marks.forEach((el,i) => { el.textContent = fixed(67.5+i*.5,i%2 ? 0 : 1)+tr("%"," %"); });
    const scale = document.querySelector(".match");
    scale.style.setProperty("--xy",position(xy)+"%");
    scale.style.setProperty("--cap",position(cap)+"%");
    columns.forEach((c,j) => { c.textContent = label(rotations[j]); });
    rows.forEach((c,i) => { c.textContent = phases[i]; });
    buttons.forEach((line,i) => line.forEach((b,j) => {
      b.title = formatChoice(i,j)+" · "+names()[status(grid[i][j])];
      b.setAttribute("aria-label",b.title);
    }));
    match();
    read();
  }

  function example() {
    inputs.forEach((el,i) => { el.value = [3320250,3249750,1250250,1179750][i]; });
  }
  $("reset").onclick = () => { example(); decide(); };
  $("bias").onclick = () => { fair=false; read(); };
  $("equal").onclick = () => { fair=true; read(); };
  $("level").oninput = match;
  $("lang").onclick = () => { es=!es; render(); };
  inputs.forEach(el => { el.oninput = decide; });
  example();
  render();
})();
