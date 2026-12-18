const DEFAULTS = {
  "RELIANCE.NS": 1000,
  "HDFCBANK.NS": 1500,
  "TCS.NS": 500,
  "INFY.NS": 1000,
  "SBIN.NS": 2000,
  "ITC.NS": 3000,
};
let positions = { ...DEFAULTS };
let allTickers = [];

const $ = (id) => document.getElementById(id);
const rs = (n) => "Rs " + Math.round(n).toLocaleString("en-IN");
const pct = (a, b) => ((a / b) * 100).toFixed(2) + "% of portfolio";

function countUp(el, to, ms = 1100) {
  const start = performance.now();
  const step = (t) => {
    const k = Math.min(1, (t - start) / ms),
      e = 1 - Math.pow(1 - k, 3);
    el.textContent = rs(to * e);
    if (k < 1) requestAnimationFrame(step);
  };
  requestAnimationFrame(step);
}

function renderEditor() {
  $("editor").innerHTML = Object.entries(positions)
    .map(
      ([t, q]) => `
    <div class="edrow"><span class="t">${t.replace(".NS", "")}</span>
    <input type="number" min="1" step="100" value="${q}" data-t="${t}" aria-label="${t} shares">
    <button class="x" data-rm="${t}" aria-label="Remove ${t}">&times;</button></div>`,
    )
    .join("");
  const free = allTickers.filter((t) => !(t in positions));
  $("addSel").innerHTML = free
    .map((t) => `<option value="${t}">${t.replace(".NS", "")}</option>`)
    .join("");
}

function renderModels(d) {
  const v = d.var_recent,
    max = Math.max(...Object.values(v));
  const names = {
    historical: "Historical",
    parametric: "Parametric",
    monte_carlo: "Monte Carlo (normal)",
    monte_carlo_t: "Monte Carlo (fat-tailed)",
    garch: "GARCH-t",
  };
  $("bars").innerHTML = Object.entries(v)
    .map(
      ([k, x]) => `
    <div class="bar"><div class="top"><span>${names[k]}</span><span class="lime">${Math.round(x).toLocaleString("en-IN")}</span></div>
    <div class="track"><div class="fill" data-w="${(x / max) * 100}"></div></div></div>`,
    )
    .join("");
  requestAnimationFrame(() =>
    document
      .querySelectorAll(".fill[data-w]")
      .forEach((f) => (f.style.width = f.dataset.w + "%")),
  );
  const m = d.model_risk;
  $("spreadLabel").textContent =
    `MODEL DISAGREEMENT · LAST 500 DAYS · SPREAD ${(m.spread * 100).toFixed(1)}%`;
  $("mrisk").innerHTML =
    `<div class="mr ${m.level.toLowerCase()}"><span>MODEL RISK</span><b>${m.level}</b>
    <small>score ${m.score}/100 · furthest from the pack: ${names[m.outlier]}</small></div>`;
  window.__mrisk = m.level; // makes the 3D surface react
}

function renderChart(b) {
  const grid = "#242424";
  Plotly.react(
    "chart",
    [
      {
        x: b.dates,
        y: b.pnl,
        mode: "lines",
        name: "Daily P&L",
        line: { color: "#7A7A7A", width: 1 },
      },
      {
        x: b.dates,
        y: b.neg_var,
        mode: "lines",
        name: "-VaR",
        line: { color: "#D4FF3F", width: 1.6 },
      },
      {
        x: b.breach_dates,
        y: b.breach_pnl,
        mode: "markers",
        name: "Breaches",
        marker: { color: "#FF2DA8", size: 7 },
      },
    ],
    {
      paper_bgcolor: "rgba(0,0,0,0)",
      plot_bgcolor: "rgba(0,0,0,0)",
      height: 320,
      margin: { l: 60, r: 10, t: 10, b: 36 },
      font: { family: "JetBrains Mono", color: "#A3A3A3", size: 11 },
      xaxis: { gridcolor: grid, zeroline: false },
      yaxis: { gridcolor: grid, zeroline: false, tickformat: "," },
      legend: { orientation: "h", y: 1.1 },
      hovermode: "x unified",
    },
    { displayModeBar: false, responsive: true },
  );

  const k = b.kupiec,
    ch = b.christoffersen,
    zoneCls = b.basel_zone === "green" ? "" : "bad";
  $("stats").innerHTML = `
    <div><span>BREACHES</span><b>${k.breaches} <small style="font-size:14px;color:#A3A3A3">/ ${k.expected} expected</small></b></div>
    <div><span>KUPIEC P-VALUE</span><b class="${k.reject_model ? "bad" : ""}">${k.p_value}</b></div>
    <div><span>CHRISTOFFERSEN P-VALUE</span><b class="${ch.reject_independence ? "bad" : ""}">${ch.p_value}</b></div>
    <div><span>BASEL ZONE (LAST 250D)</span><b class="${zoneCls}">${b.basel_zone.toUpperCase()} · ${b.last250}</b></div>`;
}

function renderAlloc(rows) {
  $("alloc").innerHTML = rows
    .map(
      (r) => `
    <div class="alloc"><div class="top"><span>${r.ticker.replace(".NS", "")}</span><span>${r["weight_%"]}%</span></div>
    <div class="track"><div class="fill" style="width:${r["weight_%"]}%"></div></div></div>`,
    )
    .join("");
}

async function run() {
  document
    .querySelectorAll("input[data-t]")
    .forEach((i) => (positions[i.dataset.t] = Number(i.value)));
  const conf = Number($("confSel").value);
  document.querySelector("main").classList.add("loading");
  try {
    const r = await fetch("/api/overview", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ positions, confidence: conf }),
    });
    if (!r.ok) throw new Error((await r.json()).detail || "Request failed");
    const d = await r.json();
    countUp($("value"), d.value);
    countUp($("var"), d.var.historical);
    countUp($("es"), d.expected_shortfall);
    $("varLabel").textContent = `1-DAY VAR ${Math.round(conf * 100)}%`;
    $("varPct").textContent = pct(d.var.historical, d.value);
    $("esPct").textContent = pct(d.expected_shortfall, d.value);
    const s = $("state");
    s.textContent = `REGIME: ${d.state.label}`;
    s.className = "pill " + d.state.label.toLowerCase();
    window.__mood = d.state.label; // drives the 3D scene colour and height
    renderModels(d);
    renderChart(d.backtest);
    renderAlloc(d.positions);
    if (window.runAttribution) window.runAttribution();
    if (window.runVarWalk) window.runVarWalk();
  } catch (e) {
    console.error(e);
    alert("Could not run analysis: " + e.message);
  } finally {
    document.querySelector("main").classList.remove("loading");
  }
}

document.addEventListener("click", (e) => {
  if (e.target.dataset.rm && Object.keys(positions).length > 1) {
    delete positions[e.target.dataset.rm];
    renderEditor();
  }
});
$("addBtn").onclick = () => {
  const t = $("addSel").value;
  if (t) {
    positions[t] = 1000;
    renderEditor();
  }
};
$("runBtn").onclick = run;

document.querySelectorAll(".panel").forEach((p) => {
  p.addEventListener("mousemove", (e) => {
    const r = p.getBoundingClientRect();
    const x = (e.clientX - r.left) / r.width - 0.5,
      y = (e.clientY - r.top) / r.height - 0.5;
    p.style.transform = `perspective(900px) rotateX(${-y * 3}deg) rotateY(${x * 4}deg)`;
  });
  p.addEventListener("mouseleave", () => (p.style.transform = ""));
});

(async () => {
  allTickers = (await (await fetch("/api/tickers")).json()).tickers;
  renderEditor();
  run();
})();
