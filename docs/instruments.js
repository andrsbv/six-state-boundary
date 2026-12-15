// Assemble the six local instruments without sending experiment state between pages.
(() => {
  "use strict";
  const studies = [
    ["atlas", "Atlas", "Atlas", "M2 21 13 3l11 18H2Zm6-4h10l-5-8-5 8Zm5 0v4"],
    ["coincidences", "Pair counts", "Conteos", "M2 8h5V3h2v5h15M2 21h5v-5h2v5h8v-5h2v5h5M8 10v4"],
    ["crossbasis", "Cross-basis", "Cruces", "M3 3h20v20H3zm0 7h20M3 16h20M10 3v20M16 3v20M4 4l5 5m2 2 4 4m2 2 5 5"],
    ["parity", "Parities", "Paridades", "M2 8h5l5 10h12M2 18h5L12 8h12M17 5l3 3-3 3m0 4 3 3-3 3"],
    ["axis", "Axis drift", "Desvío", "M3 22h20M13 22V2M13 22l9-17M13 10a12 12 0 0 1 5.6 1.4M4 20a9 9 0 0 1 6-7"],
    ["pulse", "Pulse", "Pulso", "M1 18h5V5h5v13h4V9h5v9h5M6 22h14"]
  ];
  const header = document.querySelector("header");
  const panel = document.createElement("nav");
  panel.className = "instruments";
  const page = location.pathname.split("/").pop() || "index.html";
  const links = studies.map(([name, en, es, path]) => {
    const slot = document.createElement("div");
    const file = name + ".html";
    // Keep existing shortcuts with study-specific parameters and language handlers.
    const previous = header.querySelector('nav a[href^="'+file+'"]');
    const a = previous || document.createElement("a");
    if (page === file) a.setAttribute("aria-current","page");
    slot.innerHTML = '<svg viewBox="0 0 26 26" aria-hidden="true"><path d="'+path+'"/></svg>';
    slot.append(a);
    panel.append(slot);
    return spanish => {
      if (!previous) a.href = file + (spanish ? "?lang=es" : "");
      a.textContent = spanish ? es : en;
    };
  });
  function label() {
    const spanish = document.documentElement.lang === "es";
    const home = document.getElementById("home");
    if (home) {
      home.href = "index.html" + (spanish ? "?lang=es" : "");
      home.title = spanish ? "Mesa óptica" : "Optical bench";
    }
    panel.setAttribute("aria-label", spanish ? "Experimentos" : "Experiments");
    links.forEach(render => render(spanish));
  }
  header.after(panel);
  label();
  new MutationObserver(label).observe(document.documentElement, {attributes:true,attributeFilter:["lang"]});
})();
