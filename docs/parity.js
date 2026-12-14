/* global PARITY_DATA */
"use strict";
(() => {
  const $ = id => document.getElementById(id);
  const translations = [...document.querySelectorAll("[data-es]")].map(el => [el, el.textContent]);
  const params = new URLSearchParams(location.search);
  const state = {};
  const options = {n:"9000000", gap:"81", bound:"event", flip:"0"};
  const buttons = {};
  let es = params.get("lang") === "es";
  const tr = (en, spanish) => es ? spanish : en;
  const num = (x, d) => x.toFixed(d).replace(".", tr(".", ","));
  const pct = (x, d = 4) => num(x / 1e10, d) + tr("%", " %");
  const integer = x => x.toLocaleString(tr("en-US", "es-EC"));
  const current = () => PARITY_DATA[state.n + "/" + state.gap];
  const selected = () => current().labels[state.flip];

  for (const rate of Object.keys(PARITY_DATA["9000000/81"].labels)) {
    const row = document.createElement("button");
    row.dataset.flip = rate;
    row.className = "strip";
    row.innerHTML = '<span></span><span class="track" aria-hidden="true"><i></i><b></b></span><span></span>';
    $("marks").append(row);
  }
  for (const [key, fallback] of Object.entries(options)) {
    const group = buttons[key] = [...document.querySelectorAll("[data-" + key + "]")];
    const query = params.get(key);
    state[key] = group.some(el => el.dataset[key] === query) ? query : fallback;
    for (const button of group) button.onclick = () => {
      const next = button.dataset[key];
      if (state[key] === next) return;
      state[key] = next;
      draw(key !== "bound", key === "n" || key === "gap");
    };
  }

  function plot(d, ceiling) {
    // Same horizontal scale for both bounds and all four rows at this (N, gap).
    const values = Object.values(d.labels).map(x => x.pair[0]);
    const min = Math.min(d.xy[0], ...values), max = Math.max(d.score, ...values);
    const pad = (max - min) * 0.11;
    const left = min - pad, right = Math.min(1e12, max + pad);
    const position = x => (x - left) * 100 / (right - left) + "%";
    const marks = $("marks");
    marks.style.setProperty("--ref", position(d.xy[0]));
    marks.style.setProperty("--cap", position(ceiling));
    for (const row of buttons.flip) {
      const f = row.dataset.flip, pair = d.labels[f].pair[0];
      const noise = f + tr("%", " %");
      row.style.setProperty("--point", position(pair));
      row.firstElementChild.textContent = noise;
      row.lastElementChild.textContent = pct(pair);
      row.setAttribute("aria-label", tr("ZZ flips ", "Error en ZZ ") + noise +
        tr(", joint success ", ", acierto conjunto ") + pct(pair));
    }
    const digits = right - left < 1e9 ? 4 : 2;
    $("scale").replaceChildren(...[left, (left + right) / 2, right].map(x => {
      const label = document.createElement("span");
      label.textContent = pct(x, digits);
      return label;
    }));
  }

  function compare(d, cap) {
    // Only integer endpoints decide a comparison. Round the displayed bound up
    // and the guaranteed gain down, both to 0.0001 percentage points.
    const [lo, hi] = selected().pair;
    const jointWins = lo > cap, xyWins = hi < d.xy[0];
    const advantage = jointWins ? lo - cap : d.xy[0] - hi;
    const noise = state.flip + tr("%", " %");
    $("states").textContent = "A · " + d.a + "    B · " + d.b;
    $("selection").textContent = tr("XY + ZZ at ", "XY + ZZ al ") + noise;
    $("achieved").textContent = pct(lo);
    $("upper").textContent = "≤ " + pct(Math.ceil(cap / 1e6) * 1e6);
    $("xy").textContent = pct(d.xy[0]);
    $("lead").textContent = jointWins || xyWins ?
      "≥ " + num(Math.floor(advantage / 1e6) / 1e4, 4) + " pp" : tr("Open", "Sin resolver");
    if (jointWins) {
      $("result").textContent = tr("Joint measurement leads", "Ventaja de la medición conjunta");
      $("reason").textContent = tr(
        "Minimum lead in percentage points over any adaptive separable strategy in this model.",
        "Ventaja mínima en puntos porcentuales sobre cualquier estrategia separable adaptativa del modelo.");
    } else if (xyWins) {
      $("result").textContent = tr("XY alone leads", "Ventaja de medir solo XY");
      $("reason").textContent = tr(
        "Minimum lead in percentage points over this joint rule. With a random ZZ label, the quotas discard useful XY observations.",
        "Ventaja mínima en puntos porcentuales sobre esta regla conjunta. Con ZZ al azar, las cuotas descartan observaciones útiles de XY.");
    } else {
      $("result").textContent = tr("Inconclusive bound", "Cota inconclusa");
      $("reason").textContent = tr(
        "The joint rule beats XY alone but lies below this ceiling. Switch to the sharper bound to test the full class.",
        "La regla conjunta supera a XY por sí sola y queda por debajo de esta cota. Prueba la cota afinada para comparar con toda la clase.");
    }
    $("explain").textContent = (state.bound === "event" ?
      tr("The sharper bound tracks the final decision. ", "La cota afinada sigue la decisión final. ") :
      tr("The original bound uses the full record. ", "La cota inicial usa todo el registro. ")) +
      tr("Switching bounds moves only the dashed line. One step changes the XY correlation by 0.000004.",
         "Cambiar de cota solo mueve la línea discontinua. Un paso cambia la correlación XY en 0,000004.");
    const [u, v] = selected().rule;
    const factor = num(v / u, 2);
    $("contrast").textContent = u === v ?
      tr("At 50% flips, the recorded label is independent of XY. The two groups now carry equal weight.",
         "Con un 50 % de error, la etiqueta es independiente de XY. Los dos grupos ahora tienen el mismo peso.") :
      tr("ZZ alone has the same distribution for A and B. In the ZZ− group, the change in the probability of XY+ is " +
         factor + " times as large as in ZZ+. The rule gives this group more weight.",
         "ZZ tiene la misma distribución para A y B. En el grupo ZZ−, el cambio en la probabilidad de XY+ es " +
         factor + " veces el del grupo ZZ+. La regla da más peso a ese grupo.");
  }

  function decide() {
    const [u, v, k] = selected().rule;
    const inputs = [$("plus"), $("minus")];
    const [x, y] = inputs.map(el => el.valueAsNumber);
    const valid = inputs.every(el => el.validity.valid && Number.isSafeInteger(el.valueAsNumber));
    $("before").disabled = !valid || y === 0;
    $("command").textContent = "python experiments/parity.py --copies " + state.n +
      " --gap " + state.gap + " --flip " + state.flip + (valid ? " --counts " + x + " " + y : "");
    if (!valid) {
      $("choice").textContent = tr("Enter whole counts from 0 to each quota.",
        "Ingresa conteos enteros entre 0 y cada cuota.");
      return;
    }
    const score = u * x + v * y;
    $("choice").textContent = u + " S+ + " + v + " S− = " + integer(score) +
      (score >= k ? " ≥ " : " < ") + integer(k) + (score >= k ? " → B" : " → A");
  }

  function reset() {
    const [q] = selected().quota;
    const [u, v, k] = selected().rule;
    // Near the midpoint expectation in the positive group. Then solve for S−.
    const t = (v - u) / (v + u);
    const x = Math.round(q * (1 + (current().a + current().b) / (500000 * (1 + t))) / 2);
    $("plus").value = x;
    $("minus").value = Math.ceil((k - u * x) / v);
    decide();
  }

  const cells = ["pp", "pm", "mp", "mm"].map($);
  function fixedDecision() {
    const counts = cells.map(el => el.valueAsNumber);
    const valid = cells.every(el => el.validity.valid && Number.isSafeInteger(el.valueAsNumber)) &&
      counts.reduce((a,b) => a+b, 0) === Number(state.n);
    $("move").disabled = !valid || counts[2] === 0;
    $("fixedCommand").textContent = "python experiments/robust_parity.py --copies " + state.n +
      " --gap " + state.gap + (valid ? " --counts " + counts.join(" ") : "");
    if (!valid) {
      $("fixedDecision").textContent = tr("Use nonnegative whole counts totaling ",
        "Usa enteros no negativos que sumen ") + integer(Number(state.n)) + ".";
      return;
    }
    const [pp, pm, mp, mm] = counts;
    const score = 77*(pp-pm) + 123*(mp-mm);
    const k = current().fixed.cutoff;
    $("fixedDecision").textContent = "77 × " + integer(pp-pm) + " + 123 × " + integer(mp-mm) +
      " = " + integer(score) + (score >= k ? " ≥ " : " < ") + integer(k) +
      (score >= k ? " → B" : " → A");
  }

  function resetFixed() {
    // Match both group differences and preserve parity of their totals.
    const n = Number(state.n), delta = current().fixed.cutoff / 200;
    const q = 615*n/1000 + delta % 2;
    const counts = [(q+delta)/2, (q-delta)/2, (n-q+delta)/2, (n-q-delta)/2];
    cells.forEach((el, i) => { el.max = n; el.value = counts[i]; });
    fixedDecision();
  }

  function fixedView(d, resetCounts) {
    const {lower, failure, rate} = d.fixed;
    const up = x => pct(Math.ceil(x / 1e6)*1e6);
    $("designLink").textContent = (Number(state.n)/1e6) + " M · " + state.gap +
      tr(" steps · Change ↑", " pasos · Cambiar ↑");
    $("floor").textContent = "≥ " + pct(Math.floor(lower/1e6)*1e6);
    $("failure").textContent = "≤ " + up(failure);
    $("budgetResult").textContent = tr("The average success floor ", "El mínimo garantizado de acierto medio ") +
      (lower > d.event ?
        tr("exceeds the separable ceiling of ", "supera la cota separable de ") :
        tr("does not settle the comparison with the separable ceiling of ",
           "no permite concluir si se supera la cota separable de ")) + up(d.event) + ".";
    $("burstExample").hidden = state.n !== "9000000" || state.gap !== "81";
    $("mechanism").textContent = tr(
      "Flip ZZ with probability ½ only when both ideal signs are positive. The expected flip fraction is at most ",
      "Invierte ZZ con probabilidad ½ solo cuando ambos signos ideales son positivos. La fracción esperada de errores es como máximo ") +
      up(rate) + tr(". The same rule now almost always chooses B.", ". La misma regla ahora casi siempre elige B.");
    if (resetCounts) resetFixed();
    else fixedDecision();
  }

  cells.forEach(el => { el.oninput = fixedDecision; });
  $("move").onclick = () => {
    $("mp").stepDown();
    $("mm").stepUp();
    fixedDecision();
  };
  $("restore").onclick = resetFixed;

  function draw(resetExample, resetCounts = false) {
    const d = current(), cap = d[state.bound];
    const lang = tr("en", "es");
    document.documentElement.lang = lang;
    for (const [el, en] of translations) el.textContent = tr(en, el.dataset.es);
    document.title = document.querySelector("h1").textContent + " · Six-State Boundary";
    $("lang").textContent = tr("ES", "EN");
    $("lang").setAttribute("aria-label", tr("Cambiar a español", "Switch to English"));
    $("home").href = "index.html?lang=" + lang;
    $("axisStudy").href = "axis.html?lang=" + lang + "&n=" + state.n + "&gap=" + state.gap;
    $("previous").href = "crossbasis.html?lang=" + lang + "&source=xy&h=3921&k=1.05095#resolution";
    for (const [key, group] of Object.entries(buttons)) {
      for (const el of group) el.setAttribute("aria-pressed", String(state[key] === el.dataset[key]));
    }
    plot(d, cap);
    compare(d, cap);
    fixedView(d, resetCounts);
    ["plus", "minus"].forEach((id, i) => {
      const max = selected().quota[i];
      $(id).max = max;
      $(id + "Label").textContent = (i ? "S−" : "S+") + " / " + integer(max);
    });
    if (resetExample) reset();
    else decide();
    const url = new URL(location.href);
    url.search = new URLSearchParams({lang, ...state});
    const fixedURL = new URL(url);
    fixedURL.hash = "bursts";
    $("fixedLink").href = fixedURL.href;
    const mainURL = new URL(url);
    mainURL.hash = "";
    $("share").href = mainURL.href;
    if (url.protocol !== "file:") history.replaceState(null, "", url.href);
  }

  $("plus").oninput = $("minus").oninput = decide;
  $("before").onclick = () => { $("minus").stepDown(); decide(); };
  $("cut").onclick = reset;
  $("lang").onclick = () => { es = !es; draw(false); };
  draw(true, true);
})();
