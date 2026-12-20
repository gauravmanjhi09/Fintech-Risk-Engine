// Uses `money` and `postJSON` from attribution.js, which loads before this file.
const VW_NAMES = {
  trades: "New trades",
  price_moves: "Price moves (position size)",
  volatility: "Volatility",
  correlation: "Correlation",
};

window.runVarWalk = async function () {
  const conf = Number($("confSel").value),
    days = Number($("vwDays").value);
  document
    .querySelectorAll("input[data-t]")
    .forEach((i) => (positions[i.dataset.t] = Number(i.value)));
  try {
    const d = await postJSON("/api/varwalk", {
      positions,
      confidence: conf,
      days_back: days,
    });
    const keys = Object.keys(VW_NAMES).filter(
      (k) => k !== "trades" || Math.abs(d.effects.trades) > 0.5,
    );

    const labels = [`VaR ${d.start_date}`],
      bases = [0],
      heights = [d.var_start];
    const colors = ["#7A7A7A"],
      texts = [money(d.var_start)],
      levels = [d.var_start];
    let level = d.var_start;
    keys.forEach((k) => {
      const e = d.effects[k],
        next = level + e;
      labels.push(VW_NAMES[k]);
      bases.push(Math.min(level, next));
      heights.push(Math.abs(e));
      colors.push(e > 0 ? "#FF2DA8" : "#D4FF3F");
      texts.push((e >= 0 ? "+ " : "- ") + money(Math.abs(e)));
      level = next;
      levels.push(level);
    });
    labels.push(`VaR ${d.end_date}`);
    bases.push(0);
    heights.push(d.var_end);
    colors.push("#F4F4F0");
    texts.push(money(d.var_end));
    levels.push(d.var_end);

    const lo = Math.min(...levels),
      hi = Math.max(...levels),
      pad = Math.max(hi - lo, hi * 0.02);
    Plotly.react(
      "vwChart",
      [
        {
          type: "bar",
          x: labels,
          y: heights,
          base: bases,
          marker: { color: colors },
          text: texts,
          textposition: "outside",
          cliponaxis: false,
          hoverinfo: "skip",
          textfont: { color: "#F4F4F0", size: 11 },
        },
      ],
      {
        paper_bgcolor: "rgba(0,0,0,0)",
        plot_bgcolor: "rgba(0,0,0,0)",
        height: 340,
        margin: { l: 70, r: 10, t: 24, b: 56 },
        showlegend: false,
        font: { family: "JetBrains Mono", color: "#A3A3A3", size: 11 },
        xaxis: { gridcolor: "#242424" },
        yaxis: {
          gridcolor: "#242424",
          tickformat: ",",
          range: [Math.max(0, lo - pad * 1.5), hi + pad * 0.6],
        },
      },
      { displayModeBar: false, responsive: true },
    );

    const total = keys.reduce((s, k) => s + Math.abs(d.effects[k]), 0) || 1;
    const top = keys.reduce((a, b) =>
      Math.abs(d.effects[b]) > Math.abs(d.effects[a]) ? b : a,
    );
    const pct = (d.delta / d.var_start) * 100;
    $("vwLabel").textContent =
      `VAR WALK · ${Math.round(conf * 100)}% PARAMETRIC VAR · 250-DAY COVARIANCE`;
    $("vwTop").innerHTML =
      `VaR ${d.delta >= 0 ? "rose" : "fell"} by <b>${money(Math.abs(d.delta))}</b>
      (${pct >= 0 ? "+" : ""}${pct.toFixed(1)}%) since ${d.start_date}. Biggest driver:
      <b>${VW_NAMES[top].toLowerCase()}</b> (${((Math.abs(d.effects[top]) / total) * 100).toFixed(0)}% of the movement).`;

    $("vwList").innerHTML =
      keys
        .map((k) => {
          const e = d.effects[k];
          return `<div class="vw-row"><span>${VW_NAMES[k]}</span>
        <span class="${e > 0 ? "up" : "down"}">${e >= 0 ? "+" : "-"}${money(Math.abs(e))}</span></div>`;
        })
        .join("") +
      `<div class="vw-row"><b>Total change</b><b>${d.delta >= 0 ? "+" : "-"}${money(Math.abs(d.delta))}</b></div>`;
  } catch (e) {
    console.error(e);
    $("vwTop").textContent = "Could not compute the VaR walk: " + e.message;
  }
};

$("vwDays").onchange = window.runVarWalk;
