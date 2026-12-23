/* Weeks 4–8 screens: analysis, crop advisory, trends, comparison, settings.

   Loaded after app.js and uses its helpers (api, esc, fmt, mountShell, toast,
   setBusy, go). Charts are drawn as inline SVG rather than with a charting
   library, so every screen keeps working from the offline cache with no CDN. */
"use strict";

/* ---------- Shared pieces ---------- */

const SUITABILITY_BADGE = {
  "Highly suitable": "high",
  "Suitable": "high",
  "Moderately suitable": "medium",
  "Marginal": "low",
  "Not suitable": "low",
};

const STATUS_BADGE = { low: "low", medium: "medium", high: "high", optimal: "high" };

/* A model-provenance badge. Every screen that shows a number produced by a
   model or a rule set carries one, so the farmer can see what produced it. */
function provenanceBadge(o) {
  if (!o) return "";
  if (o.is_trained_model === false || o.method === "rule_based" ||
      o.method === "knowledge_based_ranking" || o.method === "knowledge_based_calculation" ||
      o.method === "arithmetic_trend_analysis") {
    return `<span class="badge rule" title="Published thresholds and arithmetic, not a trained model">Rules &amp; arithmetic</span>`;
  }
  if (o.method === "ols_regression_fitted_per_field") {
    return `<span class="badge rule" title="${esc(o.model_description || "")}">Regression fitted to your readings</span>`;
  }
  if (o.trained_on_real_data === false) {
    return `<span class="badge warn" title="Trained on synthetic data generated from published bands">Synthetic-trained model</span>`;
  }
  if (o.trained_on_real_data === true) {
    return `<span class="badge ok">Trained on field data</span>`;
  }
  return "";
}

/* Soil health as a ring. Pure SVG so it renders offline and prints. */
function scoreRing(score, rating) {
  const r = 46, c = 2 * Math.PI * r;
  const pct = Math.max(0, Math.min(100, Number(score) || 0));
  const colour = pct >= 70 ? "var(--moss)" : pct >= 45 ? "var(--ochre)" : "var(--rust)";
  return `
  <svg class="score-ring" viewBox="0 0 120 120" role="img"
       aria-label="Soil health score ${fmt(pct, 1)} out of 100, rated ${esc(rating || "")}">
    <circle cx="60" cy="60" r="${r}" fill="none" stroke="var(--field)" stroke-width="11"/>
    <circle cx="60" cy="60" r="${r}" fill="none" stroke="${colour}" stroke-width="11"
            stroke-linecap="round" stroke-dasharray="${(c * pct / 100).toFixed(2)} ${c.toFixed(2)}"
            transform="rotate(-90 60 60)"/>
    <text x="60" y="56" text-anchor="middle" class="score-num">${fmt(pct, 0)}</text>
    <text x="60" y="76" text-anchor="middle" class="score-cap">${esc(rating || "")}</text>
  </svg>`;
}

/* Horizontal bars for the score components / SHAP contributions. */
function barRow(label, value, max, colour, suffix = "") {
  const w = max ? Math.max(0, Math.min(100, (Math.abs(value) / max) * 100)) : 0;
  return `
  <div class="bar-row">
    <span class="bar-label">${esc(label)}</span>
    <span class="bar-track"><span class="bar-fill" style="width:${w.toFixed(1)}%;background:${colour}"></span></span>
    <span class="bar-value">${fmt(value, 2)}${suffix}</span>
  </div>`;
}

/* A line chart for one measure over time. Returns inline SVG. */
function lineChart(points, { unit = "", colour = "var(--moss)", height = 120 } = {}) {
  const vals = points.map((p) => p.value);
  if (!vals.length) return "";
  const W = 320, H = height, padL = 6, padR = 6, padT = 10, padB = 18;
  let lo = Math.min(...vals), hi = Math.max(...vals);
  if (hi === lo) { hi = lo + (Math.abs(lo) || 1) * 0.1; lo = lo - (Math.abs(lo) || 1) * 0.1; }
  const x = (i) => padL + (points.length === 1 ? (W - padL - padR) / 2
                   : (i * (W - padL - padR)) / (points.length - 1));
  const y = (v) => padT + (H - padT - padB) * (1 - (v - lo) / (hi - lo));
  const path = points.map((p, i) => `${i ? "L" : "M"}${x(i).toFixed(1)},${y(p.value).toFixed(1)}`).join("");
  const area = `${path}L${x(points.length - 1).toFixed(1)},${H - padB}L${x(0).toFixed(1)},${H - padB}Z`;
  const dots = points.map((p, i) =>
    `<circle cx="${x(i).toFixed(1)}" cy="${y(p.value).toFixed(1)}" r="3" fill="${colour}">
       <title>${esc(p.label || p.date)}: ${fmt(p.value, 2)} ${esc(unit)}</title></circle>`).join("");
  const labels = points.map((p, i) => {
    if (points.length > 4 && i % Math.ceil(points.length / 4) !== 0 && i !== points.length - 1) return "";
    const anchor = i === 0 ? "start" : i === points.length - 1 ? "end" : "middle";
    return `<text x="${x(i).toFixed(1)}" y="${H - 5}" text-anchor="${anchor}" class="chart-tick">${esc((p.date || "").slice(2, 7))}</text>`;
  }).join("");
  return `
  <svg class="line-chart" viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" role="img"
       aria-label="${points.length} readings from ${fmt(vals[0], 2)} to ${fmt(vals[vals.length - 1], 2)} ${esc(unit)}">
    <path d="${area}" fill="${colour}" opacity="0.10"/>
    <path d="${path}" fill="none" stroke="${colour}" stroke-width="2" stroke-linejoin="round"/>
    ${dots}${labels}
  </svg>`;
}

function directionBadge(direction) {
  const map = {
    improving: ["high", t("trend.improving")],
    rising: ["high", t("trend.rising")],
    declining: ["low", t("trend.falling")],
    worsening: ["low", t("trend.worsening")],
    stable: ["", t("trend.steady")],
    steady: ["", t("trend.steady")],
  };
  const [cls, label] = map[direction] || ["", direction || ""];
  return `<span class="badge ${cls}">${esc(label)}</span>`;
}

/* A soil-test picker used by several screens. */
async function testOptions(selectedId) {
  const list = await api("/api/soil-tests?limit=100");
  return list.items.map((item) =>
    `<option value="${item.id}" ${String(item.id) === String(selectedId) ? "selected" : ""}>
       ${esc(item.sample_label || `Test ${item.id}`)} — ${fmtDate(item.sample_date)}
     </option>`).join("");
}

/* ---------- Analysis page ---------- */

async function analysisPage(id) {
  const seq = renderSeq;
  mountShell("advisory", `<a href="#/tests/${id}">Soil test</a> / Analysis`,
             `<div class="loading">Loading analysis…</div>`);
  let data;
  try {
    data = await api(`/api/soil-tests/${id}/analysis`);
  } catch (err) {
    if (stale(seq)) return;
    return mountShell("advisory", "Analysis", errorBlock(err, `#/tests/${id}/analysis`));
  }

  const d = data.deficiency_diagnosis;
  const s = data.soil_health_score;
  const shap = Object.entries(d.shap_contributions || {});
  const maxShap = Math.max(1e-6, ...shap.map(([, v]) => Math.abs(v)));
  const ti = data.threshold_interpretation;
  const fusion = data.hybrid_fusion;

  const nutrientRows = Object.entries(ti.nutrients).map(([key, n]) => `
    <tr>
      <td>${esc(t("m." + key))}</td>
      <td class="num">${fmt(n.value_kg_ha, 1)}</td>
      <td><span class="badge ${STATUS_BADGE[n.status] || ""}">${esc(n.status)}</span></td>
      <td class="muted">below ${n.bands_kg_ha.low_below} · above ${n.bands_kg_ha.high_above}</td>
    </tr>`).join("");

  if (stale(seq)) return;
  mountShell("advisory", `<a href="#/tests/${id}">Soil test</a> / Analysis`, `
    <div class="page-head">
      <h1>Soil analysis</h1>
      <div class="btn-row">
        <a class="btn secondary" href="/api/soil-tests/${id}/report.pdf?kind=soil" target="_blank" rel="noopener">${t("act.download")}</a>
        <a class="btn" href="#/tests/${id}/advisory">${t("nav.advisory")} →</a>
      </div>
    </div>

    <div class="notice warn" style="margin-bottom:16px">${t("warn.not_measured")}</div>

    <div class="two-col">
      <section class="stack">
        <div class="panel">
          <div class="panel-head"><h2>${t("adv.deficiency")}</h2>${provenanceBadge(d)}</div>
          <p class="headline-label">${esc(t("def." + d.label))}</p>
          <p class="muted" style="margin-bottom:12px">Model confidence ${fmt(d.confidence * 100, 1)}%
            — confidence in its own output, not evidence that the output is right.</p>
          <p>${esc(d.explanation)}</p>
          <h3 style="margin-top:18px">What pushed the model to this answer</h3>
          <p class="muted" style="font-size:13px;margin-bottom:10px">${esc(d.shap_note)}</p>
          ${shap.map(([k, v]) => barRow(t("m." + k), v, maxShap,
              v >= 0 ? "var(--rust)" : "var(--moss)")).join("")}
          <div class="notice warn" style="margin-top:14px">${esc(d.disclaimer)}</div>
        </div>

        <div class="panel">
          <div class="panel-head"><h2>Nutrient bands</h2>${provenanceBadge(ti)}</div>
          <div class="table-scroll">
            <table>
              <thead><tr><th>Nutrient</th><th class="num">Value (kg/ha)</th><th>Status</th><th>Published band</th></tr></thead>
              <tbody>${nutrientRows}</tbody>
            </table>
          </div>
          <dl class="kv" style="margin-top:14px">
            <dt>${t("m.ph")}</dt><dd>${fmt(ti.ph.value, 1)} — ${esc(ti.ph.class)}</dd>
          </dl>
          ${(ti.observations || []).map((o) => `<p class="muted" style="margin-top:8px">${esc(o)}</p>`).join("")}
          <div class="notice" style="margin-top:14px">${esc(ti.disclaimer)}</div>
        </div>
      </section>

      <section class="stack">
        <div class="panel score-panel">
          <div class="panel-head"><h2>${t("adv.soil_health")}</h2></div>
          ${scoreRing(s.score, s.rating)}
          <div style="margin-top:12px">
            ${Object.entries(s.components).map(([k, v]) =>
              barRow(t("m." + k), v, 100, v >= 70 ? "var(--moss)" : v >= 45 ? "var(--ochre)" : "var(--rust)")).join("")}
          </div>
          <p class="muted" style="font-size:13px;margin-top:12px">${esc(s.note)}</p>
        </div>

        <div class="panel">
          <div class="panel-head"><h2>Soil type from photograph</h2></div>
          ${data.soil_type_from_image
            ? `<dl class="kv"><dt>Type</dt><dd>${esc(data.soil_type_from_image.label)}</dd>
                 <dt>Confidence</dt><dd>${fmt(data.soil_type_from_image.confidence * 100, 1)}%</dd></dl>`
            : `<div class="notice warn">${t("warn.not_trained")}</div>`}
          <h3 style="margin-top:16px">Hybrid fusion</h3>
          <dl class="kv" style="margin-top:8px">
            <dt>Fused</dt><dd>${fusion.fused ? "Yes" : "No"}</dd>
            <dt>Image weight</dt><dd>${fmt(fusion.image_reliability, 2)}</dd>
            <dt>Soil-test weight</dt><dd>${fmt(fusion.structured_reliability, 2)}</dd>
          </dl>
          <p class="muted" style="font-size:13px;margin-top:10px">${esc(fusion.reason || fusion.note || "")}</p>
        </div>
      </section>
    </div>`);
}

/* ---------- Crop advisory page ---------- */

async function advisoryPage(id) {
  const seq = renderSeq;
  mountShell("advisory", `<a href="#/tests/${id}">Soil test</a> / ${t("nav.advisory")}`,
             `<div class="loading">Loading advisory…</div>`);
  let a;
  try {
    a = await api(`/api/soil-tests/${id}/advisory`);
  } catch (err) {
    if (stale(seq)) return;
    return mountShell("advisory", t("nav.advisory"), errorBlock(err, `#/tests/${id}/advisory`));
  }

  const crops = a.crop_recommendations;
  const fert = a.fertiliser_plan;
  const total = fert.total_for_field;

  const cropCards = crops.ranking.map((c, i) => `
    <article class="crop-card${i === 0 ? " top" : ""}">
      <header>
        <span class="crop-rank">${i + 1}</span>
        <div>
          <h3>${esc(tCrop(c.key, c.crop))}</h3>
          <span class="muted">${esc(c.family)} · ${esc(c.water_need)} water · ${esc((c.seasons || []).join(", "))}</span>
        </div>
        <span class="badge ${SUITABILITY_BADGE[c.suitability] || ""}">${esc(c.suitability)}</span>
      </header>
      <div class="bar-row">
        <span class="bar-label">${t("adv.suitability")}</span>
        <span class="bar-track"><span class="bar-fill" style="width:${Math.min(100, c.score).toFixed(1)}%;background:var(--moss)"></span></span>
        <span class="bar-value">${fmt(c.score, 1)}</span>
      </div>
      <details>
        <summary>${t("adv.why")}</summary>
        <ul>${(c.reasons || []).map((r) => `<li>${esc(r)}</li>`).join("")}</ul>
        <p class="muted">Recommended N:P₂O₅:K₂O —
          ${c.recommended_npk_kg_ha.N}:${c.recommended_npk_kg_ha.P2O5}:${c.recommended_npk_kg_ha.K2O} kg/ha.
          ${esc(c.note || "")}</p>
      </details>
    </article>`).join("");

  const productRows = Object.entries(fert.products)
    .filter(([, p]) => p.per_hectare_kg > 0)
    .map(([key, p]) => `
      <tr>
        <td>${esc(t("prod." + key))}</td>
        <td class="num">${fmt(p.per_acre_kg, 1)}</td>
        <td class="num">${fmt(p.per_hectare_kg, 1)}</td>
        <td class="muted">${esc(p.supplies)}</td>
      </tr>`).join("");

  const scheduleCards = fert.schedule.map((st) => `
    <article class="stage-card">
      <header><span class="stage-num">${st.stage}</span><h4>${esc(st.name)}</h4></header>
      <p class="muted">${esc(st.timing)}</p>
      <dl class="kv" style="margin-top:8px">
        ${Object.entries(st.apply).map(([k, v]) =>
          `<dt>${esc(k.replace(/_/g, " ").replace(" per hectare", "/ha"))}</dt><dd>${fmt(v, 1)}</dd>`).join("")}
      </dl>
      <p class="muted" style="font-size:13px;margin-top:8px">${esc(st.why)}</p>
    </article>`).join("");

  if (stale(seq)) return;
  mountShell("advisory", `<a href="#/tests/${id}">Soil test</a> / ${t("nav.advisory")}`, `
    <div class="page-head">
      <h1>${t("adv.title")}</h1>
      <div class="btn-row">
        ${languageSelectHTML()}
        <a class="btn secondary" href="/api/soil-tests/${id}/report.pdf?kind=advisory" target="_blank" rel="noopener">${t("act.download")}</a>
      </div>
    </div>

    <div class="notice warn" style="margin-bottom:14px">${t("warn.rules")}</div>
    ${speakControlHTML("advisory-speech")}

    <div id="advisory-speech" class="stack" style="margin-top:14px">
      <div class="panel">
        <div class="panel-head">
          <h2>${t("adv.recommended_crops")}</h2>${provenanceBadge(crops)}
        </div>
        <p class="muted" style="margin-bottom:14px">
          Ranked for ${esc(a.farm ? a.farm.name : "this soil test")} at
          pH ${fmt(crops.considered.ph, 1)}, ${t("m.organic_matter")} ${fmt(crops.considered.organic_matter, 1)}%.
        </p>
        <div class="crop-list">${cropCards}</div>
        <div class="notice" style="margin-top:14px">${esc(crops.disclaimer)}</div>
      </div>

      <div class="panel">
        <div class="panel-head">
          <h2>${t("adv.fertiliser")}</h2>${provenanceBadge(fert)}
        </div>
        <p class="muted" style="margin-bottom:12px">
          For ${esc(tCrop(fert.crop_key, fert.crop))}${fert.crop_assumed ? " (top-ranked crop, assumed)" : ""}.
          Requirement after adjusting for your soil:
          N ${fmt(fert.nutrient_requirement_kg_ha.N, 1)},
          P₂O₅ ${fmt(fert.nutrient_requirement_kg_ha.P2O5, 1)},
          K₂O ${fmt(fert.nutrient_requirement_kg_ha.K2O, 1)} kg/ha.
        </p>
        <div class="table-scroll">
          <table>
            <thead><tr><th>Product</th><th class="num">kg ${t("adv.per_acre")}</th><th class="num">kg per hectare</th><th>Supplies</th></tr></thead>
            <tbody>${productRows}</tbody>
          </table>
        </div>

        ${total ? `
        <h3 style="margin-top:18px">Total for ${esc(a.farm ? a.farm.name : "this field")} (${fmt(total.area_acres, 2)} acres)</h3>
        <div class="total-grid">
          <div><strong>${fmt(total.urea_kg, 1)} kg</strong><span>${t("prod.urea")} · ${total.urea_bags} bags</span></div>
          <div><strong>${fmt(total.dap_kg, 1)} kg</strong><span>${t("prod.dap")} · ${total.dap_bags} bags</span></div>
          <div><strong>${fmt(total.mop_kg, 1)} kg</strong><span>${t("prod.mop")} · ${total.mop_bags} bags</span></div>
          <div><strong>${fmt(total.fym_tonnes, 2)} t</strong><span>Farmyard manure</span></div>
        </div>
        <p class="muted" style="font-size:13px;margin-top:8px">Bag counts are rounded up to whole 50 kg bags, so they exceed the exact kilogram figure.</p>
        ` : `<p class="muted" style="margin-top:14px">Link this soil test to a farm with an area to get whole-field quantities and bag counts.</p>`}

        ${fert.organic_manure ? `
        <div class="notice" style="margin-top:14px">
          <strong>${esc(fert.organic_manure.name)}:</strong>
          ${fmt(fert.organic_manure.tonnes_per_acre, 2)} t ${t("adv.per_acre")}
          (${fmt(fert.organic_manure.tonnes_per_hectare, 1)} t/ha). ${esc(fert.organic_manure.why)}
        </div>` : ""}

        <h3 style="margin-top:20px">${t("adv.schedule")}</h3>
        <div class="stage-list">${scheduleCards}</div>
        <div class="notice warn" style="margin-top:14px">${esc(fert.disclaimer)}</div>
      </div>

      ${(fert.soil_improvement || []).length ? `
      <div class="panel">
        <div class="panel-head"><h2>${t("adv.improvement")}</h2></div>
        ${fert.soil_improvement.map((s) => `
          <article class="alert-card ${esc(s.severity)}">
            <header><strong>${esc(s.issue)}</strong>
              <span class="badge ${STATUS_BADGE[s.severity] === "high" ? "low" : s.severity === "medium" ? "medium" : ""}">${esc(t("sev." + s.severity))}</span>
            </header>
            <p>${esc(s.suggestion)}</p>
            <p class="muted" style="font-size:13px">${esc(s.why)}</p>
          </article>`).join("")}
      </div>` : ""}
    </div>

    <div class="notice" style="margin-top:16px">${esc(a.disclaimer)}</div>`);
}

/* ---------- Trends page ---------- */

async function trendsPage(params) {
  const seq = renderSeq;
  mountShell("trends", t("nav.trends"), `<div class="loading">Loading trends…</div>`);
  const farmId = params.get("farm") || "";
  let farms = { items: [] };
  try { farms = await api("/api/farms?limit=100"); } catch { /* farms are optional */ }

  let data;
  try {
    data = await api(farmId ? `/api/farms/${farmId}/trends` : "/api/trends");
  } catch (err) {
    if (stale(seq)) return;
    return mountShell("trends", t("nav.trends"), errorBlock(err, "#/trends"));
  }

  const picker = `
    <label class="field inline">
      <span>Farm</span>
      <select id="trend-farm">
        <option value="">All soil tests</option>
        ${farms.items.map((f) => `<option value="${f.id}" ${String(f.id) === farmId ? "selected" : ""}>${esc(f.name)}</option>`).join("")}
      </select>
    </label>`;

  if (!data.sufficient_data) {
    if (stale(seq)) return;
    mountShell("trends", t("nav.trends"), `
      <div class="page-head"><h1>${t("trend.title")}</h1>${picker}</div>
      <div class="notice warn">${t("trend.not_enough")} ${esc(data.note || "")}</div>
      <p style="margin-top:14px"><a class="btn" href="#/tests/new">${t("nav.test")}</a></p>`);
    bindTrendPicker();
    return;
  }

  const colours = { nitrogen: "var(--c-n)", phosphorus: "var(--c-p)", potassium: "var(--c-k)",
                    ph: "var(--c-ph)", organic_matter: "var(--c-om)", moisture: "var(--c-moist)" };

  const charts = Object.entries(data.measures).map(([key, m]) => `
    <article class="panel chart-card">
      <div class="panel-head">
        <h3><span class="measure-key" style="background:${colours[key]}"></span>${esc(t("m." + key))}${help(key)}</h3>
        ${directionBadge(m.direction)}
      </div>
      ${lineChart(data.series[key], { unit: m.unit, colour: colours[key] })}
      <dl class="kv" style="margin-top:10px">
        <dt>First → latest</dt><dd>${fmt(m.first, 2)} → ${fmt(m.latest, 2)} ${esc(m.unit)}</dd>
        <dt>Change</dt><dd>${m.change > 0 ? "+" : ""}${fmt(m.change, 2)} (${m.percent_change > 0 ? "+" : ""}${fmt(m.percent_change, 1)}%)</dd>
        <dt>Now</dt><dd><span class="badge ${STATUS_BADGE[m.current_status] || ""}">${esc(m.current_status)}</span></dd>
      </dl>
      ${regressionBlock(m)}
    </article>`).join("");

  const alerts = (data.alerts || []).map((al) => `
    <article class="alert-card ${esc(al.severity)}">
      <header><strong>${esc(al.title)}</strong>
        <span class="badge ${al.severity === "high" ? "low" : al.severity === "medium" ? "medium" : ""}">${esc(t("sev." + al.severity))}</span>
      </header>
      <p>${esc(al.detail)}</p>
      <p class="muted" style="font-size:13px">${esc(al.action)}</p>
    </article>`).join("");

  if (stale(seq)) return;
  // Without a farm selected the series interleaves readings from every farm in
  // date order. The arithmetic is right but the line is meaningless: it joins
  // one field's reading to another field's. Say so rather than let the chart
  // imply a trend that does not exist.
  const mixedFarms = !farmId && farms.items.length > 1;

  mountShell("trends", t("nav.trends"), `
    <div class="page-head">
      <h1>${t("trend.title")}</h1>
      <div class="btn-row">${picker}<a class="btn secondary" href="#/compare">Compare tests</a></div>
    </div>

    ${mixedFarms ? `<div class="notice warn" style="margin-bottom:16px">
      These readings come from ${farms.items.length} different farms, shown together in date
      order. A line joining one field's reading to another field's is not a trend. Choose a
      farm above to see how that field has actually changed.</div>` : ""}

    <div class="panel" style="margin-bottom:16px">
      <div class="panel-head">
        <h2>${esc(data.summary.headline)}</h2>${provenanceBadge(data)}
      </div>
      <dl class="kv">
        <dt>Readings</dt><dd>${data.test_count} between ${fmtDate(data.from_date)} and ${fmtDate(data.to_date)} (${data.span_days} days)</dd>
        <dt>Improving</dt><dd>${data.summary.improving.length ? esc(data.summary.improving.join(", ")) : "—"}</dd>
        <dt>Declining</dt><dd>${data.summary.declining.length ? esc(data.summary.declining.join(", ")) : "—"}</dd>
        <dt>Stable</dt><dd>${data.summary.stable.length ? esc(data.summary.stable.join(", ")) : "—"}</dd>
      </dl>
      <p class="muted" style="font-size:13px;margin-top:10px">${esc(data.note)}</p>
    </div>

    ${alerts ? `<div class="panel" style="margin-bottom:16px">
      <div class="panel-head"><h2>Alerts</h2></div>${alerts}</div>` : ""}

    <div class="chart-grid">${charts}</div>`);
  bindTrendPicker();
}

/* The regression panel on each measure card.

   When the fit is not significant this still renders, showing the reason. A
   predictor that silently shows nothing when it has nothing to say is
   indistinguishable from one that is broken. */
function regressionBlock(m) {
  const r = m.regression;
  if (!r) {
    return `<p class="muted" style="font-size:12px;margin-top:8px">${esc(m.explanation || "")}</p>`;
  }

  if (!r.significant) {
    return `
      <div class="reg-block muted" style="font-size:12px;margin-top:8px;border-top:1px solid var(--line);padding-top:8px">
        <strong>No trend reported.</strong> ${esc(m.explanation || "")}
        <br>Fitted slope ${fmt(r.slope_per_year, 3)}/yr, p = ${fmt(r.p_value, 3)}, R² = ${fmt(r.r_squared, 2)}.
      </div>`;
  }

  const f = (m.forecasts || []).map((x) =>
    `<dt>In ${esc(x.horizon_label)}</dt><dd>${fmt(x.predicted, 2)} ${esc(m.unit)}
       <small class="muted">(${fmt(x.low, 2)} – ${fmt(x.high, 2)})</small></dd>`).join("");

  const p = m.projection;
  let proj = "";
  if (p && p.already_crossed) {
    proj = `<p class="muted" style="font-size:12px;margin-top:6px">
      Already past the ${fmt(p.threshold, 2)} threshold — ${esc(p.description)}.</p>`;
  } else if (p) {
    const range = p.latest_years === null
      ? `earliest ~${fmt(p.earliest_years, 1)} yr`
      : `${fmt(p.earliest_years, 1)}–${fmt(p.latest_years, 1)} yr`;
    proj = `<p style="font-size:12px;margin-top:6px">${help("projection")}<strong>Reaches ${fmt(p.threshold, 2)}
      in ~${fmt(p.years, 1)} years</strong> <small class="muted">(${esc(range)})</small><br>
      <span class="muted">${esc(p.description)}</span></p>`;
  }

  const robust = r.robust_disagreement
    ? `<p class="muted" style="font-size:12px;margin-top:6px">⚠ A robust re-fit gives
         ${fmt(r.robust_slope_per_year, 3)}/yr against the least-squares ${fmt(r.slope_per_year, 3)}/yr.
         One reading is driving most of this trend.</p>` : "";

  return `
    <div class="reg-block" style="margin-top:8px;border-top:1px solid var(--line);padding-top:8px">
      <dl class="kv" style="font-size:12px">
        <dt>Fitted slope${help("confidence_interval")}</dt><dd>${fmt(r.slope_per_year, 3)} ${esc(m.unit)}/yr
          <small class="muted">(95% CI ${fmt(r.slope_ci_per_year[0], 3)} – ${fmt(r.slope_ci_per_year[1], 3)})</small></dd>
        <dt>Fit${help("p_value")}${help("r_squared")}</dt><dd>p = ${fmt(r.p_value, 4)}, R² = ${fmt(r.r_squared, 2)}, n = ${r.readings}</dd>
        ${f}
      </dl>
      ${proj}${robust}
    </div>`;
}

function bindTrendPicker() {
  const sel = document.getElementById("trend-farm");
  if (sel) sel.addEventListener("change", () => go(sel.value ? `#/trends?farm=${sel.value}` : "#/trends"));
}

/* ---------- Compare page ---------- */

async function comparePage(params) {
  const seq = renderSeq;
  mountShell("trends", "Compare", `<div class="loading">Loading…</div>`);
  const ids = (params.get("ids") || "").split(",").filter(Boolean);
  let options;
  try { options = await api("/api/soil-tests?limit=100"); } catch (err) {
    if (stale(seq)) return;
    return mountShell("trends", "Compare", errorBlock(err, "#/compare"));
  }

  const checkboxes = options.items.map((item) => `
    <label class="check-item">
      <input type="checkbox" name="ids" value="${item.id}" ${ids.includes(String(item.id)) ? "checked" : ""}>
      <span>${esc(item.sample_label || `Test ${item.id}`)}<small>${fmtDate(item.sample_date)}</small></span>
    </label>`).join("");

  let resultHTML = `<p class="muted">Choose at least two soil tests, then select Compare.</p>`;
  if (ids.length >= 2) {
    try {
      const c = await api(`/api/compare?ids=${ids.join(",")}`);
      resultHTML = `
        <div class="table-scroll">
          <table>
            <thead><tr><th>Measure</th>
              ${c.tests.map((tst) => `<th class="num">${esc(tst.label)}<br><small class="muted">${fmtDate(tst.date)}</small></th>`).join("")}
              <th class="num">Change</th><th>Direction</th></tr></thead>
            <tbody>
              ${c.rows.map((r) => `
                <tr>
                  <td>${esc(t("m." + r.measure))} <small class="muted">${esc(r.unit)}</small></td>
                  ${r.values.map((v) => `<td class="num">${v === null ? "—" : fmt(v, 2)}</td>`).join("")}
                  <td class="num">${r.change === null ? "—" : `${r.change > 0 ? "+" : ""}${fmt(r.change, 2)}`}</td>
                  <td>${directionBadge(r.direction)}</td>
                </tr>`).join("")}
            </tbody>
          </table>
        </div>
        <p class="muted" style="font-size:13px;margin-top:10px">${esc(c.note)}</p>`;
    } catch (err) {
      resultHTML = errorBlock(err);
    }
  }

  if (stale(seq)) return;
  mountShell("trends", "Compare", `
    <div class="page-head"><h1>Compare soil tests</h1>
      <a class="btn secondary" href="#/trends">${t("nav.trends")}</a></div>
    <div class="two-col">
      <section class="panel">${resultHTML}</section>
      <section class="panel">
        <div class="panel-head"><h2>Select tests</h2></div>
        <form id="compare-form">
          <div class="check-list">${checkboxes}</div>
          <div class="btn-row" style="margin-top:14px">
            <button class="btn" type="submit">Compare</button>
          </div>
        </form>
      </section>
    </div>`);

  const form = document.getElementById("compare-form");
  form.addEventListener("submit", (e) => {
    e.preventDefault();
    const picked = [...form.querySelectorAll('input[name="ids"]:checked')].map((i) => i.value);
    if (picked.length < 2) return toast("Choose at least two soil tests.", "error");
    if (picked.length > 10) return toast("Compare at most ten at a time.", "error");
    go(`#/compare?ids=${picked.join(",")}`);
  });
}

/* ---------- Advisory landing (pick a test) ---------- */

async function advisoryLandingPage() {
  const seq = renderSeq;
  mountShell("advisory", t("nav.advisory"), `<div class="loading">Loading…</div>`);
  let list;
  try { list = await api("/api/soil-tests?limit=20"); } catch (err) {
    if (stale(seq)) return;
    return mountShell("advisory", t("nav.advisory"), errorBlock(err, "#/advisory"));
  }
  if (!list.items.length) {
    if (stale(seq)) return;
    return mountShell("advisory", t("nav.advisory"), `
      <div class="page-head"><h1>${t("adv.title")}</h1></div>
      <div class="empty-state"><p>${t("adv.no_data")}</p>
        <a class="btn" href="#/tests/new">${t("nav.test")}</a></div>`);
  }
  if (stale(seq)) return;
  mountShell("advisory", t("nav.advisory"), `
    <div class="page-head"><h1>${t("adv.title")}</h1>${languageSelectHTML()}</div>
    <p class="muted" style="margin-bottom:14px">Choose a soil test to get crop and fertiliser advice for it.</p>
    <div class="table-scroll"><table>
      <thead><tr><th>Sample</th><th>Date</th><th>Farm</th><th>pH</th><th></th></tr></thead>
      <tbody>${list.items.map((item) => `
        <tr>
          <td>${esc(item.sample_label || `Test ${item.id}`)}</td>
          <td>${fmtDate(item.sample_date)}</td>
          <td>${esc(item.farm_name || "—")}</td>
          <td class="num">${item.ph === null ? "—" : fmt(item.ph, 1)}</td>
          <td class="num"><a href="#/tests/${item.id}/advisory">${t("act.analyse")} →</a></td>
        </tr>`).join("")}</tbody>
    </table></div>`);
}

/* ---------- Settings ---------- */

function languageSelectHTML() {
  return `
    <label class="field inline">
      <span>${t("lang.title")}</span>
      <select id="lang-select">
        ${LANGUAGES.map((l) => `<option value="${l.code}" ${l.code === getLanguage() ? "selected" : ""}>${esc(l.native)}</option>`).join("")}
      </select>
    </label>`;
}

function settingsPage() {
  const missing = untranslatedCount(getLanguage());
  mountShell("settings", t("nav.settings"), `
    <div class="page-head"><h1>${t("nav.settings")}</h1></div>
    <div class="two-col">
      <section class="stack">
        <div class="panel">
          <div class="panel-head"><h2>${t("lang.title")}</h2></div>
          <p class="muted" style="margin-bottom:12px">${t("lang.choose")}</p>
          <div class="lang-grid">
            ${LANGUAGES.map((l) => `
              <button class="lang-btn${l.code === getLanguage() ? " active" : ""}" type="button" data-lang="${l.code}">
                <strong>${esc(l.native)}</strong><span>${esc(l.label)}</span>
                <small>${untranslatedCount(l.code)} ${t("lang.missing")}</small>
              </button>`).join("")}
          </div>
          <div class="notice" style="margin-top:14px">${t("lang.partial")}</div>
          <div class="notice warn" style="margin-top:10px">${t("lang.unreviewed")}</div>
          ${missing ? `<p class="muted" style="margin-top:10px;font-size:13px">${missing} ${t("lang.missing")}.</p>` : ""}
        </div>

        <div class="panel">
          <div class="panel-head"><h2>${t("voice.title")}</h2></div>
          <p class="muted" style="margin-bottom:10px">
            Advice can be read aloud using the voices installed on this device. No cloud
            speech service is used, so nothing leaves your phone.</p>
          <dl class="kv">
            <dt>Speech support</dt><dd>${speechSupported() ? "Available" : "Not available in this browser"}</dd>
            <dt>Voice for ${esc(LANGUAGES.find((l) => l.code === getLanguage()).native)}</dt>
            <dd>${voiceAvailable(getLanguage()) ? "Installed" : "Not installed on this device"}</dd>
          </dl>
          ${voiceAvailable(getLanguage()) ? "" : `<div class="notice warn" style="margin-top:12px">${t("voice.no_voice")}</div>`}
        </div>
      </section>

      <section class="stack">
        <div class="panel">
          <div class="panel-head"><h2>${t("pwa.title")}</h2></div>
          ${installCardHTML()}
        </div>
        <div class="panel">
          <div class="panel-head"><h2>Offline data</h2></div>
          <p class="muted">The app's screens are cached so it opens without a connection.
            Soil records and images are never cached — a stale reading shown as current could
            lead to the wrong fertiliser being applied.</p>
          <div class="btn-row" style="margin-top:12px">
            <button class="btn secondary" type="button" id="clear-cache-btn">Clear offline cache</button>
          </div>
        </div>
      </section>
    </div>`);

  document.querySelectorAll("[data-lang]").forEach((btn) => {
    btn.addEventListener("click", () => {
      setLanguage(btn.getAttribute("data-lang"));
      stopSpeaking();
      settingsPage();
      toast("Language changed.");
    });
  });
  const clear = document.getElementById("clear-cache-btn");
  if (clear) clear.addEventListener("click", async () => {
    await clearOfflineCaches();
    toast("Offline cache cleared.");
  });
}

/* The language dropdown appears on several pages; bind it globally. */
document.addEventListener("change", (e) => {
  if (e.target && e.target.id === "lang-select") {
    setLanguage(e.target.value);
    stopSpeaking();
    render();
  }
});

/* ---------- Week 4: soil-type classification and Grad-CAM ---------- */

/* Rendered into the image detail page. The CNN ships without weights, so the
   usual state of this panel is "no soil type predicted" — which is the point:
   an empty result is shown as an empty result, never as a guess. */
async function renderClassification(imageId) {
  const seq = renderSeq;
  const slot = document.getElementById("classify-slot");
  if (!slot) return;
  slot.innerHTML = `<section class="panel"><div class="loading">Checking the soil-type model…</div></section>`;

  let c;
  try {
    c = await api(`/api/images/${imageId}/classify`);
  } catch (err) {
    if (stale(seq)) return;
    slot.innerHTML = `<section class="panel">
      <div class="panel-head"><h2>Soil type from photograph</h2></div>
      ${errorBlock(err)}</section>`;
    return;
  }

  if (!c.available) {
    if (stale(seq)) return;
    slot.innerHTML = `
      <section class="panel">
        <div class="panel-head"><h2>Soil type from photograph</h2>
          <span class="badge warn">No trained weights</span></div>
        <div class="notice warn">${esc(c.note || t("warn.not_trained"))}</div>
        <p class="muted" style="margin-top:12px;font-size:13.5px">
          The classifier, the training script and the Grad-CAM explainer are all implemented,
          and the model has been trained. Its weights are not stored in the repository, so this
          server does not have them. Until they are deployed here, this panel reports no
          prediction rather than showing a number that would mean nothing.</p>
        <p class="muted" style="margin-top:8px;font-size:13.5px">
          To train it: <code>python ml/tools/train_soil_cnn.py --raw ml/data/soil_types</code>
          with at least 30 images per soil type.</p>
      </section>`;
    return;
  }

  const probs = Object.entries(c.probabilities || {}).sort((a, b) => b[1] - a[1]);
  const topProb = probs.length ? probs[0][1] : 1;
  if (stale(seq)) return;
  slot.innerHTML = `
    <section class="panel">
      <div class="panel-head"><h2>Soil type from photograph</h2>${provenanceBadge(c)}</div>
      ${c.trained_on_real_data === false
        ? `<div class="notice warn" style="margin-bottom:12px">${esc(c.note || "")}</div>` : ""}
      <p class="headline-label">${esc(c.label_text || c.label)}</p>
      <p class="muted" style="margin-bottom:12px">Confidence ${fmt(c.confidence * 100, 1)}%</p>
      ${probs.map(([k, v]) => barRow(k.replace(/_/g, " "), v * 100, Math.max(1, topProb * 100),
          v === topProb ? "var(--moss)" : "var(--loam-3)", "%")).join("")}
      <div class="btn-row" style="margin-top:14px">
        <button class="btn secondary" type="button" id="gradcam-btn">Show Grad-CAM</button>
      </div>
      <div id="gradcam-slot"></div>
    </section>`;

  const btn = document.getElementById("gradcam-btn");
  btn.addEventListener("click", async () => {
    const slotEl = document.getElementById("gradcam-slot");
    setBusy(btn, true, "Loading…");
    try {
      // The endpoint returns a PNG, not JSON, so fetch it directly and show the
      // body text when it fails — that is where the reason lives.
      const res = await fetch(`/api/images/${imageId}/grad-cam`, { credentials: "same-origin" });
      if (!res.ok) {
        let reason = `Grad-CAM is not available (HTTP ${res.status}).`;
        try { const j = await res.json(); if (j.detail) reason = j.detail; } catch { /* not JSON */ }
        slotEl.innerHTML = `<div class="notice warn" style="margin-top:12px">${esc(reason)}</div>`;
        return;
      }
      const url = URL.createObjectURL(await res.blob());
      slotEl.innerHTML = `
        <figure style="margin-top:14px">
          <img src="${url}" alt="Grad-CAM heat map over the soil photograph" style="max-width:100%;border-radius:var(--radius-s)">
          <figcaption class="muted" style="font-size:13px;margin-top:8px">
            Warmer areas influenced the predicted soil type most. Grad-CAM shows where the
            network looked, not whether it was right.</figcaption>
        </figure>`;
    } catch (err) {
      slotEl.innerHTML = `<div class="notice error" style="margin-top:12px">${esc(err.message)}</div>`;
    } finally {
      setBusy(btn, false);
    }
  });
}
