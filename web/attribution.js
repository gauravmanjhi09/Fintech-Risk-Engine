const money = (n) =>
  (n < 0 ? "-" : "") + "Rs " + Math.round(Math.abs(n)).toLocaleString("en-IN");
let wiFilled = false;

async function postJSON(url, body) {
  const r = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  const data = await r.json();
  if (!r.ok) throw new Error(data.detail || "Request failed");
  return data;
}

window.runAttribution = async function () {
  const conf = Number($("confSel").value);
  try {
    const d = await postJSON("/api/attribution", {
      positions,
      confidence: conf,
    });

    const top2 = d.rows.slice(0, 2);
    const share = top2.reduce((s, r) => s + r.var_share_pct, 0);
    $("attrLabel").textContent =
      `RISK ATTRIBUTION · ${Math.round(conf * 100)}% PARAMETRIC VAR`;
    $("attrTop").innerHTML =
      d.rows.length > 2
        ? `<b>${share.toFixed(0)}%</b> of the risk comes from ${top2.map((r) => r.ticker.replace(".NS", "")).join(" and ")}`
        : `Risk split across ${d.rows.length} position${d.rows.length > 1 ? "s" : ""}`;

    $("attrBars").innerHTML = d.rows
      .map((r) => {
        const over = r.var_share_pct - r.weight_pct >= 3;
        return `<div class="attr-row">
        <div class="top"><span>${r.ticker.replace(".NS", "")}</span>
          <span>weight ${r.weight_pct.toFixed(1)}% · risk ${r.var_share_pct.toFixed(1)}% · ES share ${r.es_share_pct.toFixed(1)}%</span></div>
        <div class="track"><div class="w" style="width:${Math.max(0, r.weight_pct)}%"></div></div>
        <div class="track"><div class="r ${over ? "over" : ""}" style="width:${Math.max(0, r.var_share_pct)}%"></div></div>
      </div>`;
      })
      .join("");

    if (!wiFilled) {
      $("wiTicker").innerHTML = allTickers
        .map((t) => `<option value="${t}">${t.replace(".NS", "")}</option>`)
        .join("");
      const pick =
        allTickers.find((t) => t === "HINDUNILVR.NS") || allTickers[0];
      $("wiTicker").value = pick;
      wiFilled = true;
    }
  } catch (e) {
    console.error(e);
    $("attrTop").textContent = "Could not compute attribution: " + e.message;
  }
};

$("wiBtn").onclick = async () => {
  const out = $("wiOut");
  document
    .querySelectorAll("input[data-t]")
    .forEach((i) => (positions[i.dataset.t] = Number(i.value)));
  try {
    const r = await postJSON("/api/whatif", {
      positions,
      confidence: Number($("confSel").value),
      ticker: $("wiTicker").value,
      shares: Number($("wiShares").value),
    });
    const cls = r.delta_var > 0 ? "up" : "down",
      sign = r.delta_var > 0 ? "+" : "";
    let html = `<b>VaR</b> ${money(r.before.var)} &rarr; <b>${money(r.after.var)}</b>
      <span class="${cls}">(${sign}${r.delta_var_pct.toFixed(1)}%)</span><br>
      <b>Expected shortfall</b> ${money(r.before.es)} &rarr; <b>${money(r.after.es)}</b>`;
    if (r.standalone_var !== null) {
      html += `<br>On its own this position would carry ${money(r.standalone_var)} of VaR. It adds
        ${money(r.delta_var)}, so combining it with your holdings
        ${r.diversification_benefit >= 0 ? "absorbs" : "adds"} ${money(Math.abs(r.diversification_benefit))}.`;
    }
    out.innerHTML = html;
  } catch (e) {
    out.textContent = e.message;
  }
};
