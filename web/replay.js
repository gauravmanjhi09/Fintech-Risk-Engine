// Uses `money` and `postJSON` (attribution.js), and `$` and `positions` (app.js).
let RP = null,
  rpK = 0,
  rpTimer = null,
  rpSaved = null;
const LEVEL_CLS = { LOW: "c-calm", MEDIUM: "c-stressed", HIGH: "c-crisis" };
const REG_CLS = { CALM: "c-calm", STRESSED: "c-stressed", CRISIS: "c-crisis" };

function rpEventText(e) {
  if (e.kind === "regime")
    return [`Regime ${e.from} &rarr; ${e.to}`, REG_CLS[e.to]];
  if (e.kind === "disagreement")
    return ["Model disagreement rose to HIGH", "c-crisis"];
  if (e.kind === "breach")
    return [
      `VaR breach: lost ${money(e.loss)} against a forecast of ${money(e.forecast)}`,
      "c-crisis",
    ];
  return e.over
    ? ["VaR went above the desk limit", "c-crisis"]
    : ["VaR back under the desk limit", "c-calm"];
}

function rpOffset(m) {
  if (!m) return "never in this window";
  const o = m.offset_days,
    n = Math.abs(o);
  return o === 0
    ? `${m.date} (on the worst day)`
    : `${m.date} (${n} trading day${n === 1 ? "" : "s"} ${o < 0 ? "before" : "after"} the worst day)`;
}

function rpRender(k) {
  if (!RP) return;
  rpK = k;
  $("rpScrub").value = k;
  const f = RP.frames[k],
    upto = RP.frames.slice(0, k + 1);
  const over = f.limit_breached;

  $("rpStrip").innerHTML = `
    <div><span>DATE</span><b>${f.date}</b><small>day ${k + 1} of ${RP.days}</small></div>
    <div><span>REGIME (CONFIRMED)</span><b class="${REG_CLS[f.regime_confirmed]}">${f.regime_confirmed}</b>
      <small>today's raw label ${f.regime} &middot; crisis prob. ${(f.regime_probs.CRISIS * 100).toFixed(0)}%</small></div>
    <div><span>1-DAY VAR (HIST.)</span><b class="${over ? "c-crisis" : ""}">${money(f.var.historical)}</b>
      <small>desk limit ${money(RP.limit)}${over ? " &middot; ABOVE LIMIT" : ""}</small></div>
    <div><span>MODEL RISK</span><b class="${LEVEL_CLS[f.level]}">${f.level}</b>
      <small>spread ${(f.spread * 100).toFixed(0)}%</small></div>
    <div><span>CUMULATIVE P&amp;L</span><b class="${f.cum_pnl < 0 ? "c-crisis" : "c-calm"}">${money(f.cum_pnl)}</b>
      <small>today ${money(f.pnl)}</small></div>`;

  const dates = upto.map((x) => x.date),
    br = upto.filter((x) => x.breach);
  const lo =
    Math.min(...RP.frames.map((x) => Math.min(x.pnl, -x.var.historical))) * 1.1;
  const hi = Math.max(...RP.frames.map((x) => x.pnl), 0) * 1.15;
  Plotly.react(
    "rpChart",
    [
      {
        type: "bar",
        x: dates,
        y: upto.map((x) => x.pnl),
        name: "Daily P&L",
        marker: { color: "#7A7A7A" },
      },
      {
        type: "scatter",
        mode: "lines",
        x: dates,
        y: upto.map((x) => -x.var.historical),
        name: "-VaR forecast",
        line: { color: "#D4FF3F", width: 2, shape: "hv" },
      },
      {
        type: "scatter",
        mode: "markers",
        x: br.map((x) => x.date),
        y: br.map((x) => x.pnl),
        name: "Breaches",
        marker: { color: "#FF2DA8", size: 9 },
      },
    ],
    {
      paper_bgcolor: "rgba(0,0,0,0)",
      plot_bgcolor: "rgba(0,0,0,0)",
      height: 320,
      margin: { l: 70, r: 10, t: 10, b: 36 },
      font: { family: "JetBrains Mono", color: "#A3A3A3", size: 11 },
      xaxis: {
        gridcolor: "#242424",
        range: [RP.frames[0].date, RP.frames[RP.days - 1].date],
      },
      yaxis: { gridcolor: "#242424", tickformat: ",", range: [lo, hi] },
      legend: { orientation: "h", y: 1.12 },
      hovermode: "x unified",
      bargap: 0.2,
    },
    { displayModeBar: false, responsive: true },
  );

  const evs = RP.events.filter((e) => e.i <= k).reverse();
  $("rpLog").innerHTML = evs.length
    ? evs
        .map((e) => {
          const [txt, cls] = rpEventText(e);
          return `<div class="rp-ev"><i>${e.date}</i><span class="${cls}">${txt}</span></div>`;
        })
        .join("")
    : `<div class="rp-ev"><i>Nothing has happened yet.</i></div>`;

  window.__mood = f.regime_confirmed; // the 3D scene follows the replay
  window.__mrisk = f.level;
}

function rpStop() {
  clearInterval(rpTimer);
  rpTimer = null;
  $("rpPlay").textContent = "PLAY";
}

function rpPlay() {
  if (!RP) return;
  if (rpSaved === null) rpSaved = { mood: window.__mood, mr: window.__mrisk };
  if (rpTimer) return rpStop();
  if (rpK >= RP.days - 1) rpRender(0);
  $("rpPlay").textContent = "PAUSE";
  rpTimer = setInterval(
    () => {
      if (rpK >= RP.days - 1) return rpStop();
      rpRender(rpK + 1);
    },
    Math.round(900 / Number($("rpSpeed").value)),
  );
}

async function rpLoad() {
  rpStop();
  document
    .querySelectorAll("input[data-t]")
    .forEach((i) => (positions[i.dataset.t] = Number(i.value)));
  $("rpNote").textContent =
    "Replaying every day with all five models... this can take up to a minute the first time.";
  $("rpLoad").disabled = true;
  try {
    RP = await postJSON("/api/replay", {
      positions,
      confidence: 0.99,
      scenario: $("rpScenario").value,
    });
    $("rpScrub").max = RP.days - 1;
    const s = RP.summary;
    $("rpSummary").innerHTML = `
      <b>Worst day</b> ${s.worst_day.date}: ${money(s.worst_day.pnl)}<br>
      <b>CRISIS confirmed (3 days in a row)</b> ${rpOffset(s.first_crisis)}<br>
      <b>First one-day CRISIS label</b> ${rpOffset(s.first_crisis_raw)}<br>
      <b>First HIGH disagreement</b> ${rpOffset(s.first_high_disagreement)}<br>
      <b>First limit breach</b> ${rpOffset(s.first_limit_breach)}<br>
      <b>VaR breaches</b> ${s.breaches} &middot; <b>days over limit</b> ${s.limit_breach_days}`;
    $("rpNote").textContent = RP.assumptions.join(" ");
    rpRender(0);
  } catch (e) {
    console.error(e);
    $("rpNote").textContent = "Could not load the replay: " + e.message;
  } finally {
    $("rpLoad").disabled = false;
  }
}

function rpLive() {
  rpStop();
  if (rpSaved) {
    window.__mood = rpSaved.mood;
    window.__mrisk = rpSaved.mr;
    rpSaved = null;
  }
}

(async () => {
  const d = await (await fetch("/api/replay/scenarios")).json();
  $("rpScenario").innerHTML = d.scenarios
    .map(
      (s) =>
        `<option value="${s.id}">${s.name} (${s.start.slice(0, 7)} to ${s.end.slice(0, 7)})</option>`,
    )
    .join("");
})();

$("rpLoad").onclick = rpLoad;
$("rpPlay").onclick = rpPlay;
$("rpLive").onclick = rpLive;
$("rpScrub").oninput = (e) => {
  rpStop();
  rpRender(Number(e.target.value));
};
$("rpSpeed").onchange = () => {
  if (rpTimer) {
    rpStop();
    rpPlay();
  }
};
