/* global PARITY_DATA, AxisTest */
"use strict";
(() => {
  const $ = id => document.getElementById(id);
  const many = selector => [...document.querySelectorAll(selector)];
  const strings = many("[data-es]").map(el => [el, el.textContent]);
  const budgets = many("[data-n]");
  const stops = many("[data-stop]");
  const cells = ["pp","pm","mp","mm"].map($);
  const params = new URLSearchParams(location.search);
  const gaps = Object.keys(PARITY_DATA).filter(k => k.startsWith("9000000/")).map(k => +k.split("/")[1]);
  const parameter = (key, fallback, valid) => {
    const input = params.get(key);
    return /^\d+$/.test(input || "") && valid(+input) ? +input : fallback;
  };
  let n = parameter("n",9000000,k => budgets.some(el => +el.dataset.n === k));
  let gap = parameter("gap",81,k => gaps.includes(k));
  let angle = parameter("mdeg",3000,k => k <= 25000);
  let es = params.get("lang") === "es";
  const tr = (en, spanish) => es ? spanish : en;
  const num = (x,d) => x.toFixed(d).replace(".",tr(".",","));
  const deg = q => num(q/1000,3)+"°";
  const entry = g => PARITY_DATA[n+"/"+g];
  const pct = (value,d,round) => {
    const units = 10**(10-d);
    return num(round(value/units)/10**d,d)+tr("%"," %");
  };
  const floor = (v,d=4) => "≥ "+pct(v,d,Math.floor);
  const ceil = (v,d=4) => "≤ "+pct(v,d,Math.ceil);
  const result = a => angle >= a.blind ? "blind" : angle >= a.loss ? "loss" :
    angle <= a.win ? "win" : "open";
  const words = () => ({
    win:tr("Advantage","Ventaja"), open:tr("Unresolved","Sin resolver"),
    loss:tr("XY wins","Gana XY"), blind:tr("Chance","Azar")
  });

  for (const g of gaps) {
    const row = document.createElement("button");
    row.className = "trackRow";
    row.dataset.gap = g;
    row.innerHTML = '<span></span><span class="lane" aria-hidden="true"><i class="win"></i><i class="open"></i><i class="loss"></i><i class="blind"></i></span><span></span>';
    row.firstElementChild.textContent = g;
    row.onclick = () => { gap=g; draw(); };
    $("bands").append(row);
  }

  function plot() {
    $("bands").style.setProperty("--pointer",angle/250+"%");
    for (const row of many("[data-gap]")) {
      const g = +row.dataset.gap, a = entry(g).axis;
      const widths = [a.win, a.loss-a.win, a.blind-a.loss, 25000-a.blind];
      row.querySelectorAll("i").forEach((bar,i) => { bar.style.width=widths[i]/250+"%"; });
      const name = words()[result(a)];
      row.lastElementChild.textContent = name;
      row.setAttribute("aria-pressed",String(g === gap));
      row.setAttribute("aria-label",g+tr(" steps. "," pasos. ")+name);
    }
    for (const button of stops) {
      const a = entry(gap).axis[button.dataset.stop];
      button.querySelector("b").textContent = deg(a);
      button.setAttribute("aria-pressed",String(a === angle));
    }
  }

  function summarize() {
    const d = entry(gap), a = d.axis, state = result(a);
    const precise = (state === "win" && angle > 0 && angle !== 3000 &&
                      (angle > 3000 || a.three_lo <= a.win_lo)) ||
                    (state === "loss" && angle !== 3000 &&
                      (angle < 3000 || a.three_hi >= a.loss_hi));
    const digits = precise ? 6 : 4;
    $("pair").textContent = "A "+d.a+" · B "+d.b+"  /  ±"+deg(angle);
    $("conclusion").textContent = {
      win:tr("Random control leads","Ventaja del control aleatorio"),
      open:tr("Crossing unresolved","Cruce sin resolver"),
      loss:tr("Ideal XY wins","Gana la medición XY ideal"),
      blind:tr("No guaranteed signal","Sin señal garantizada")
    }[state];
    document.body.dataset.result = state;
    // Between calculated points, use set inclusion. Never interpolate an accuracy.
    let range, note;
    if (state === "blind") {
      range = tr("50%","50 %");
      note = tr("Two allowed error patterns produce the same observed distribution. Adding pairs cannot improve this worst case.",
        "Hay patrones de error permitidos que generan la misma distribución para ambas fuentes. Añadir pares no mejora este peor caso.");
    } else if (angle === 3000) {
      range = pct(a.three_lo,4,Math.floor)+" – "+pct(a.three_hi,4,Math.ceil);
      note = tr("Interval for optimal guaranteed accuracy at 3°. The two endpoints come from a concrete rule and an upper bound for any allowed policy.",
        "Intervalo del acierto óptimo garantizado a 3°. Un extremo proviene de una regla concreta y el otro limita cualquier estrategia permitida.");
    } else if (state === "open") {
      range = deg(a.win)+" – "+deg(a.loss);
      note = tr("These witnesses bracket the transition. The available bounds do not rank the strategies here.",
        "Estas marcas acotan la transición. Los límites disponibles no permiten ordenar las estrategias aquí.");
    } else if (state === "win") {
      const fromThree = angle <= 3000 && a.three_lo > a.win_lo;
      range = floor(angle === 0 ? d.labels["0"].pair[0] : fromThree ? a.three_lo : a.win_lo, digits);
      note = angle === 0 ? tr("The calibrated quota rule already clears the separable ceiling.",
        "La regla de cuotas con el eje calibrado ya supera la cota separable.") :
        tr("A lower bound valid for every tolerance up to ","Mínimo garantizado para cualquier tolerancia de hasta ") +
        deg(fromThree ? 3000 : a.win)+".";
    } else {
      const fromThree = angle >= 3000 && a.three_hi < a.loss_hi;
      range = ceil(fromThree ? a.three_hi : a.loss_hi, digits);
      note = tr("An upper bound valid for every tolerance starting at ","Cota superior válida para cualquier tolerancia a partir de ")+
        deg(fromThree ? 3000 : a.loss)+".";
    }
    $("range").textContent = range;
    $("interpret").textContent = note;
    $("xy").textContent = floor(d.xy[0],digits);
    $("cap").textContent = ceil(d.event,digits);
    $("bare").textContent = state === "blind" ? tr("50%","50 %") :
      angle >= a.bare ? ceil(a.bare_hi) : angle === 0 ? range : tr("Unresolved","Sin resolver");
  }

  function replay() {
    const counts = cells.map(el => el.valueAsNumber);
    const valid = cells.every(el => el.validity.valid && Number.isSafeInteger(el.valueAsNumber)) &&
      counts.reduce((s,k) => s+k,0) === n;
    const cmd = "python experiments/axis_drift.py --copies "+n+" --gap "+gap+" --mdeg "+angle;
    $("command").textContent = cmd;
    $("replayCommand").textContent = valid ? cmd+" --counts "+counts.join(" ") : "";
    $("replayCommand").hidden = !valid;
    if (!valid) {
      $("decision").textContent = tr("Enter whole counts totaling ","Ingresa enteros que sumen ")+
        n.toLocaleString(tr("en-US","es-EC"))+".";
      return;
    }
    const test = AxisTest.decide(n,gap,angle,counts);
    if (test.decision === "fair_guess") {
      $("decision").textContent = tr("Fair guess · overlapping sources","Al azar · fuentes indistinguibles");
    } else if (test.decision === "undetermined") {
      $("decision").textContent = tr("Rounding prevents a decision.","El redondeo impide decidir.");
    } else {
      const value = (test.low+test.high)/2;
      const evidence = Math.abs(value) < 1e-6 ? value.toExponential(3).replace(".",tr(".",",")) : num(value,6);
      $("decision").textContent = tr("Choose ","Elige ")+test.decision+" · ln(B/A) ≈ "+evidence;
    }
  }

  function reset() {
    const k = Math.floor((7843*n/1e6 - 1)/2);
    const p = 73*n/200, m = 27*n/200;
    cells.forEach((el,i) => { el.max=n; el.value=[p+k,p-k,m+k,m-k][i]; });
    replay();
  }

  function draw(save=true) {
    const lang = tr("en","es");
    document.documentElement.lang = lang;
    for (const [el,en] of strings) el.textContent = tr(en,el.dataset.es);
    document.title = document.querySelector("h1").textContent+" · Six-State Boundary";
    $("lang").textContent = tr("ES","EN");
    $("lang").setAttribute("aria-label",tr("Cambiar a español","Switch to English"));
    $("home").href = "index.html?lang="+lang;
    $("parity").href = "parity.html?lang="+lang+"&n="+n+"&gap="+gap;
    $("degrees").value = (angle/1000).toFixed(3);
    if (+$("slider").value !== angle) $("slider").value = angle;
    $("slider").setAttribute("aria-label",tr("Angle tolerance","Tolerancia angular"));
    $("slider").setAttribute("aria-valuetext",deg(angle));
    document.querySelector(".figure").setAttribute("aria-label",tr("Calibration","Calibración"));
    for (const button of budgets) button.setAttribute("aria-pressed",String(+button.dataset.n === n));
    plot();
    summarize();
    replay();
    const url = new URL(location.href);
    url.search = new URLSearchParams({lang,n,gap,mdeg:angle});
    $("share").href = url.href;
    if (save && url.protocol !== "file:") history.replaceState(null,"",url.href);
  }

  for (const button of budgets) button.onclick = () => {
    if (n === +button.dataset.n) return;
    n = +button.dataset.n;
    reset();
    draw();
  };
  for (const button of stops) button.onclick = () => {
    angle = entry(gap).axis[button.dataset.stop];
    draw();
  };
  $("lang").onclick = () => { es=!es; draw(); };
  $("slider").oninput = e => { angle=+e.target.value; draw(false); };
  $("slider").onchange = () => draw();
  $("degrees").onchange = e => {
    if (!e.target.validity.valid) { e.target.reportValidity(); return; }
    angle = Math.round(e.target.valueAsNumber*1000);
    draw();
  };
  $("degrees").onkeydown = e => { if (e.key === "Enter") e.target.blur(); };
  cells.forEach(el => { el.oninput=replay; });
  $("reset").onclick = reset;
  $("zero").onclick = () => { angle=0; draw(); };
  $("three").onclick = () => { angle=3000; draw(); };
  reset();
  draw();
})();
