"use strict";

// The paste box and the four sample buttons call POST /check.
// The follow-up box calls POST /ask. Fixtures stay on GET /fixtures/cards for tests.
// Lottery and no-record sentences are copied off the card payload, never retyped here.

const CHECK_SPAN_MS = 40000;
const SOURCE_LABEL = {
  employer_text: "Quoted from the employer's posting",
  platform_field: "Quoted from a job-board field",
};
const PURPOSE_LABEL = {
  explains_wording: "These filings explain the wording of the verdict.",
  context: "These filings are context. They do not decide the verdict.",
};

const VEGA_CONFIG = {
  mark: { color: "#0c5c5c" },
  range: { category: ["#0c5c5c", "#d4a017"] },
  axis: {
    labelFont: "system-ui, sans-serif",
    titleFont: "system-ui, sans-serif",
    labelFontSize: 12,
    titleFontSize: 12,
    labelColor: "#3f3a33",
    titleColor: "#3f3a33",
    gridColor: "#e6e0d4",
  },
  legend: {
    labelFont: "system-ui, sans-serif",
    titleFont: "system-ui, sans-serif",
    orient: "bottom",
  },
  view: { stroke: null },
  bar: { cornerRadiusTopLeft: 2, cornerRadiusTopRight: 2 },
};

let generation = 0;
let raf = 0;
let lastCard = null;
let views = [];
let followGen = 0;

function el(tag, attrs, text) {
  const node = document.createElement(tag);
  if (attrs) {
    Object.entries(attrs).forEach(([key, value]) => {
      if (key === "class") node.className = value;
      else node.setAttribute(key, value);
    });
  }
  if (text != null && text !== "") node.textContent = String(text);
  return node;
}

function still(gen) {
  return gen === generation;
}

function stopClock() {
  if (raf) cancelAnimationFrame(raf);
  raf = 0;
}

function dropViews() {
  const pending = views;
  views = [];
  pending.forEach((view) => {
    Promise.resolve(view.finalize()).catch(() => {});
  });
}

function setProgress(pct, stage, elapsed) {
  const bar = document.getElementById("loading-bar");
  const fill = document.getElementById("loading-bar-fill");
  const rounded = Math.round(pct);
  bar.setAttribute("aria-valuenow", String(rounded));
  const items = document.querySelectorAll("#loading-stages li");
  items.forEach((item, index) => {
    item.classList.toggle("is-done", index < stage);
    item.classList.toggle("is-current", index === stage);
  });
  if (items[stage]) bar.setAttribute("aria-valuetext", items[stage].textContent);
  fill.style.width = rounded + "%";
  const seconds = Math.floor((elapsed || 0) / 1000);
  document.getElementById("loading-elapsed").textContent = seconds === 1 ? "1 second" : seconds + " seconds";
}

function beginLoading(mode) {
  const gen = ++generation;
  stopClock();
  document.getElementById("page-status").hidden = true;
  document.getElementById("empty-hint").hidden = true;
  document.getElementById("card").hidden = true;
  const loading = document.getElementById("loading");
  const bar = document.getElementById("loading-bar");
  loading.hidden = false;
  if (mode === "check") {
    document.getElementById("loading-heading").textContent = "Checking this posting";
    document.getElementById("loading-copy").textContent =
      "A full check usually takes 10 to 50 seconds.";
    bar.classList.remove("is-indeterminate");
  } else {
    document.getElementById("loading-heading").textContent = "Opening a saved example";
    document.getElementById("loading-copy").textContent = "This card was saved. No model call.";
    bar.classList.add("is-indeterminate");
  }
  setProgress(mode === "check" ? 6 : 8, 0, 0);
  const started = performance.now();
  const span = mode === "check" ? CHECK_SPAN_MS : 8000;
  const tick = (now) => {
    if (!still(gen)) return;
    const elapsed = now - started;
    const stage = Math.min(4, Math.floor(elapsed / (span / 5)));
    const pct = mode === "check"
      ? Math.max(6, Math.min(95, (elapsed / span) * 100))
      : Math.min(90, (elapsed / span) * 100);
    setProgress(pct, stage, elapsed);
    raf = requestAnimationFrame(tick);
  };
  raf = requestAnimationFrame(tick);
  loading.scrollIntoView({ behavior: "smooth", block: "nearest" });
  return gen;
}

function markActive(name) {
  document.querySelectorAll("[data-sample]").forEach((button) => {
    button.setAttribute("aria-pressed", button.dataset.sample === name ? "true" : "false");
  });
}

function showFailure(gen, message) {
  if (!still(gen)) return;
  stopClock();
  document.getElementById("loading").hidden = true;
  const status = document.getElementById("page-status");
  status.hidden = false;
  status.textContent = message;
  if (lastCard) {
    document.getElementById("card").hidden = false;
    document.getElementById("empty-hint").hidden = true;
  } else {
    document.getElementById("empty-hint").hidden = false;
  }
}

function formatUsd(amount) {
  const value = Number(amount) || 0;
  const digits = value > 0 && value < 0.01 ? 4 : 2;
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    minimumFractionDigits: 2,
    maximumFractionDigits: digits,
  }).format(value);
}

function categoryLabel(value) {
  return String(value || "").replaceAll("_", " ");
}

function lotteryNote(text) {
  const note = el("p", { class: "lottery-note" }, text);
  return note;
}

function presentSpec(spec) {
  const next = Object.assign({}, spec, {
    width: "container",
    height: 300,
    autosize: { type: "fit", contains: "padding", resize: true },
  });
  delete next.title;
  const x = spec.encoding && spec.encoding.x;
  if (x && x.type === "nominal") {
    next.encoding = Object.assign({}, spec.encoding, {
      x: Object.assign({}, x, {
        axis: Object.assign({}, x.axis || {}, { labelAngle: -32, labelLimit: 180 }),
      }),
    });
  }
  return next;
}

async function mountChart(panel, spec, gen) {
  const mount = el("div", { class: "chart-mount" });
  mount.setAttribute("role", "img");
  mount.setAttribute("aria-label", spec.description || spec.title || "Chart");
  panel.appendChild(mount);
  if (typeof vegaEmbed !== "function") {
    mount.appendChild(el("p", { class: "chart-fallback" }, "The chart could not be drawn in this browser."));
    return;
  }
  try {
    const result = await vegaEmbed(mount, presentSpec(spec), {
      actions: false,
      renderer: "svg",
      config: VEGA_CONFIG,
    });
    if (!still(gen)) {
      result.finalize();
      return;
    }
    views.push(result);
  } catch (err) {
    mount.appendChild(el("p", { class: "chart-fallback" }, "The chart could not be drawn."));
  }
}

function chartPanel(spec) {
  const panel = el("div", { class: "chart-panel" });
  if (spec && spec.title) panel.appendChild(el("h3", { class: "chart-title" }, spec.title));
  return panel;
}

function fillVerdict(card) {
  const band = document.getElementById("verdict-band");
  const slug = String(card.verdict || "").toLowerCase().replaceAll(" ", "-");
  band.className = "verdict-band verdict-" + slug;
  band.replaceChildren(
    el("p", { class: "verdict-kicker" }, "Verdict"),
    el("h2", { class: "verdict-word", id: "verdict-word" }, card.verdict),
    el("p", { class: "role" }, card.role_title),
    el("p", { class: "employer" }, card.employer_name + " · " + card.situation)
  );
}

function fillDecision(card) {
  const root = document.getElementById("decision");
  root.replaceChildren();
  if ((card.note || "").trim()) root.appendChild(el("p", { class: "note" }, card.note));
  if ((card.platform_only_note || "").trim()) {
    root.appendChild(el("p", { class: "platform-note" }, card.platform_only_note));
  }
  if (card.situation_warnings && card.situation_warnings.length) {
    const list = el("ul", { class: "warnings" });
    card.situation_warnings.forEach((warning) => list.appendChild(el("li", null, warning.text)));
    root.appendChild(list);
  }
  const evidence = card.evidence || {};
  if (evidence.source && evidence.source !== "none" && (evidence.quote || "").trim()) {
    const block = el("blockquote", { class: "evidence" });
    block.appendChild(el("p", { class: "evidence-quote" }, evidence.quote));
    if (SOURCE_LABEL[evidence.source]) {
      block.appendChild(el("p", { class: "evidence-source" }, SOURCE_LABEL[evidence.source]));
    }
    root.appendChild(block);
  }
}

function historyIntro(card, root) {
  root.appendChild(el("h2", { class: "block-title" }, "Filing history"));
  if (PURPOSE_LABEL[card.history_purpose]) {
    root.appendChild(el("p", { class: "purpose" }, PURPOSE_LABEL[card.history_purpose]));
  }
  if ((card.history_strength_line || "").trim()) {
    root.appendChild(el("p", { class: "strength" }, card.history_strength_line));
  }
}

function fillHistory(card) {
  const root = document.getElementById("history");
  const history = card.history;
  root.replaceChildren();
  if (!history || history.found !== false) {
    root.hidden = true;
    return;
  }
  root.hidden = false;
  historyIntro(card, root);
  if ((history.no_record_note || "").trim()) {
    root.appendChild(el("p", { class: "no-record" }, history.no_record_note));
  }
}

function countTable(history, title) {
  const wrap = el("div", { class: "table-wrap" });
  const table = el("table", { class: "counts" });
  if (title) table.appendChild(el("caption", null, title));
  const head = el("tr");
  ["Fiscal year", "Certified", "Level I", "New employment", "Level I new", "Worker positions"].forEach((label) => {
    head.appendChild(el("th", { scope: "col" }, label));
  });
  const thead = el("thead");
  thead.appendChild(head);
  table.appendChild(thead);
  const body = el("tbody");
  (history.by_year || []).forEach((row) => {
    const tr = el("tr");
    [
      "FY" + row.fiscal_year,
      Number(row.filings).toLocaleString("en-US"),
      Number(row.level_i).toLocaleString("en-US"),
      Number(row.new_employment).toLocaleString("en-US"),
      Number(row.level_i_new_employment).toLocaleString("en-US"),
      Number(row.worker_positions).toLocaleString("en-US"),
    ].forEach((value, index) => {
      const cell = el("td", null, value);
      if (index === 0) cell.setAttribute("scope", "row");
      tr.appendChild(cell);
    });
    body.appendChild(tr);
  });
  table.appendChild(body);
  wrap.appendChild(table);
  return wrap;
}

function fillCharts(card, gen) {
  const root = document.getElementById("charts");
  root.replaceChildren();
  const history = card.history;
  const charts = card.charts;
  if (!history || history.found === false || !charts) {
    root.hidden = true;
    return;
  }
  root.hidden = false;
  historyIntro(card, root);
  const bits = [];
  if (history.legal_names && history.legal_names.length) {
    bits.push("Legal name on the filings: " + history.legal_names.join(", "));
  }
  const place = [];
  if ((history.role_family || "").trim()) place.push(history.role_family);
  if (history.soc_codes && history.soc_codes.length) place.push("SOC " + history.soc_codes.join(", "));
  if ((history.state_name || "").trim()) place.push(history.state_name + " (" + history.state + ")");
  if (place.length) bits.push(place.join(" · "));
  bits.forEach((text) => root.appendChild(el("p", { class: "history-meta" }, text)));
  if ((charts.context_line || "").trim()) {
    root.appendChild(el("p", { class: "context-line" }, charts.context_line));
  }
  const grid = el("div", { class: "chart-grid" });
  const trend = charts.trend && charts.trend.spec;
  const wage = charts.wage_levels && charts.wage_levels.spec;
  if (trend) {
    const panel = chartPanel(trend);
    grid.appendChild(panel);
    mountChart(panel, trend, gen);
  }
  if (wage) {
    const panel = chartPanel(wage);
    grid.appendChild(panel);
    mountChart(panel, wage, gen);
  }
  root.appendChild(grid);
  if ((charts.lottery_note || "").trim()) root.appendChild(lotteryNote(charts.lottery_note));
  if (history.by_year && history.by_year.length) {
    root.appendChild(countTable(history, trend && trend.title));
  }
}

function uniqueNotes(items) {
  const seen = [];
  items.forEach((item) => {
    const text = (item.lottery_note || "").trim();
    if (text && seen.indexOf(text) === -1) seen.push(text);
  });
  return seen;
}

function fillAlternatives(card, gen) {
  const root = document.getElementById("alternatives");
  root.replaceChildren();
  const items = card.alternatives || [];
  if (!items.length) {
    root.hidden = true;
    return;
  }
  root.hidden = false;
  root.appendChild(el("h2", { class: "block-title" }, "Other employers"));
  const spec = card.alternatives_chart && card.alternatives_chart.spec;
  if (spec) {
    const panel = chartPanel(spec);
    panel.classList.add("chart-panel-wide");
    root.appendChild(panel);
    mountChart(panel, spec, gen);
  }
  uniqueNotes(items).forEach((text) => root.appendChild(lotteryNote(text)));
  const list = el("ol", { class: "alt-list" });
  items.forEach((alt) => {
    const item = el("li", { class: "alt" });
    item.appendChild(el("h3", { class: "alt-name" }, alt.employer_name));
    item.appendChild(el("p", { class: "alt-why" }, alt.why));
    item.appendChild(el("p", { class: "alt-meta" }, [
      alt.role_family,
      alt.state,
      alt.years_label,
      Number(alt.level_i_filings).toLocaleString("en-US") + " Level I",
      Number(alt.new_employment_filings).toLocaleString("en-US") + " new employment",
    ].join(" · ")));
    list.appendChild(item);
  });
  root.appendChild(list);
}

function fillGuidance(card) {
  const root = document.getElementById("guidance");
  root.replaceChildren();
  root.hidden = false;
  root.appendChild(el("h2", { class: "block-title" }, "Official guidance"));
  root.appendChild(el("p", { class: "guidance-lead" }, card.guidance_summary));
  const skip = (card.guidance_skip_reason || "").trim();
  if (!(card.guidance || []).length && skip && skip !== (card.guidance_summary || "").trim()) {
    root.appendChild(el("p", { class: "guidance-lead" }, skip));
  }
  const list = el("div", { class: "citations" });
  (card.guidance || []).forEach((cite) => {
    const block = el("article", { class: "citation" });
    if (cite.chunk_id) block.dataset.chunkId = cite.chunk_id;
    const link = el("a", { class: "citation-link" });
    if (typeof cite.url === "string" && cite.url.startsWith("https://")) {
      link.href = cite.url;
      link.target = "_blank";
      link.rel = "noopener noreferrer";
    }
    link.appendChild(el("span", { class: "citation-title" }, cite.page_title));
    link.appendChild(el("span", { class: "citation-url" }, cite.url));
    block.appendChild(link);
    block.appendChild(el("p", { class: "citation-date" }, "Fetched " + cite.fetch_date));
    block.appendChild(el("blockquote", { class: "citation-claim" }, cite.quoted_claim));
    list.appendChild(block);
  });
  root.appendChild(list);
}

function fillAsk(card) {
  const root = document.getElementById("ask");
  root.replaceChildren();
  if (!(card.ask_recruiter || "").trim()) {
    root.hidden = true;
    return;
  }
  root.hidden = false;
  root.appendChild(el("h2", { class: "block-title" }, "Ask the recruiter"));
  root.appendChild(el("p", { class: "ask-text" }, card.ask_recruiter));
}

function fillMeta(card) {
  const root = document.getElementById("card-meta");
  const runs = card.run_agreement || {};
  const categories = (runs.categories || []).map(categoryLabel);
  const agreement = runs.agreed
    ? "3 reads agreed: " + (categories[0] || "")
    : "3 reads did not agree: " + categories.join("; ");
  const line = [
    "Reasoning effort: " + card.reasoning_effort,
    agreement,
    Number(card.input_tokens).toLocaleString("en-US") + " in",
    Number(card.output_tokens).toLocaleString("en-US") + " out",
    formatUsd(card.cost_usd),
    Number(card.latency_ms).toLocaleString("en-US") + " ms",
  ].join(" · ");
  root.replaceChildren(
    el("p", { class: "meta-line" }, line),
    el("p", { class: "disclaimer" }, card.disclaimer)
  );
}

function syncSituation(value) {
  const input = document.querySelector('input[name="situation"][value="' + CSS.escape(value) + '"]');
  if (input) input.checked = true;
}

function fillMoreContext(card, gen) {
  const root = document.getElementById("more-context");
  if (!root) return;
  root.replaceChildren();
  const items = Array.isArray(card.more_context) ? card.more_context : [];
  if (!items.length) {
    root.hidden = true;
    return;
  }
  root.hidden = false;
  root.appendChild(el("h2", { class: "block-title" }, "More context"));
  items.forEach((item) => {
    const block = el("article", { class: "more-context-item" });
    if (item.tool) block.appendChild(el("p", { class: "sample-kicker" }, String(item.tool)));
    if (item.text) block.appendChild(el("p", null, String(item.text)));
    const spec = item.chart && item.chart.spec;
    if (spec) {
      const panel = chartPanel(spec);
      block.appendChild(panel);
      mountChart(panel, spec, gen);
    }
    root.appendChild(block);
  });
}

function renderCard(card, gen, saved) {
  if (!still(gen)) return;
  dropViews();
  lastCard = card;
  const label = document.getElementById("saved-example");
  if (label) label.hidden = !saved;
  fillVerdict(card);
  fillDecision(card);
  fillHistory(card);
  fillCharts(card, gen);
  fillAlternatives(card, gen);
  fillMoreContext(card, gen);
  fillGuidance(card);
  fillAsk(card);
  fillMeta(card);
  syncSituation(card.situation);
  stopClock();
  document.getElementById("loading").hidden = true;
  document.getElementById("empty-hint").hidden = true;
  document.getElementById("page-status").hidden = true;
  const cardNode = document.getElementById("card");
  cardNode.hidden = false;
  cardNode.scrollIntoView({ behavior: "smooth", block: "start" });
  clearFollowUp();
}

async function postCheck(posting, situation, gen) {
  try {
    const response = await fetch("/check", {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify({ posting: posting, situation: situation, student_note: "" }),
    });
    if (!still(gen)) return;
    let payload = null;
    try {
      payload = await response.json();
    } catch (err) {
      payload = null;
    }
    if (!still(gen)) return;
    if (!response.ok || !payload || payload.ok === false || !payload.verdict) {
      const message = payload && payload.error ? payload.error : "This check could not be completed.";
      showFailure(gen, message);
      return;
    }
    renderCard(payload, gen);
  } catch (err) {
    showFailure(gen, "This check could not be completed.");
  }
}

document.getElementById("check-form").addEventListener("submit", (event) => {
  event.preventDefault();
  const posting = document.getElementById("posting").value.trim();
  const situation = document.querySelector('input[name="situation"]:checked');
  const error = document.getElementById("form-error");
  if (!posting || !situation) {
    error.hidden = false;
    error.textContent = "Paste a posting and pick CPT, OPT, or STEM OPT.";
    return;
  }
  error.hidden = true;
  markActive("");
  const gen = beginLoading("check");
  postCheck(posting, situation.value, gen);
});

document.getElementById("loading-cancel").addEventListener("click", () => {
  generation += 1;
  stopClock();
  document.getElementById("loading").hidden = true;
  if (lastCard) {
    document.getElementById("card").hidden = false;
    document.getElementById("empty-hint").hidden = true;
  } else {
    document.getElementById("empty-hint").hidden = false;
    markActive("");
  }
});

async function loadSaved(name, gen) {
  try {
    const response = await fetch("/demo-cards/" + encodeURIComponent(name));
    if (!still(gen)) return;
    let payload = null;
    try {
      payload = await response.json();
    } catch (err) {
      payload = null;
    }
    if (!still(gen)) return;
    if (!response.ok || !payload || !payload.verdict) {
      showFailure(gen, "This saved example could not be opened.");
      return;
    }
    renderCard(payload, gen, true);
  } catch (err) {
    showFailure(gen, "This saved example could not be opened.");
  }
}

document.querySelectorAll("[data-sample]").forEach((button) => {
  button.addEventListener("click", () => {
    const name = button.dataset.sample;
    document.getElementById("form-error").hidden = true;
    markActive(name);
    const gen = beginLoading("sample");
    loadSaved(name, gen);
  });
});

function clearFollowUp() {
  followGen += 1;
  const status = document.getElementById("follow-up-status");
  const result = document.getElementById("follow-up-result");
  status.hidden = true;
  status.textContent = "";
  result.hidden = true;
  result.replaceChildren();
}

function safeLine(text) {
  const value = String(text || "").trim();
  if (!value || value.length > 400) return "";
  if (/api[_-]?key|token|secret|bearer|authorization/i.test(value)) return "";
  return value;
}

function showAskResult(responseOk, payload) {
  const status = document.getElementById("follow-up-status");
  const result = document.getElementById("follow-up-result");
  result.replaceChildren();
  result.hidden = true;
  if (!payload || typeof payload !== "object") {
    status.hidden = false;
    status.textContent = "The follow-up could not be completed.";
    return;
  }
  const error = safeLine(payload.error);
  const note = safeLine(payload.note);
  if (payload.ok === false && error) status.textContent = error;
  else if (!responseOk) status.textContent = "The follow-up could not be completed.";
  else status.textContent = note || "The follow-up ran.";
  status.hidden = false;
  if (payload.ok === false) return;
  if (note) result.appendChild(el("p", null, note));
  const rows = Array.isArray(payload.rows) ? payload.rows : [];
  const columns = Array.isArray(payload.columns) ? payload.columns : [];
  if (rows.length) {
    const table = el("table", { class: "follow-table" });
    if (columns.length) {
      const head = el("tr");
      columns.forEach((name) => head.appendChild(el("th", null, String(name))));
      table.appendChild(head);
    }
    rows.forEach((row) => {
      const line = el("tr");
      (Array.isArray(row) ? row : []).forEach((cell) => {
        line.appendChild(el("td", null, cell == null ? "" : String(cell)));
      });
      table.appendChild(line);
    });
    result.appendChild(table);
  }
  const spec = payload.chart && payload.chart.spec;
  if (spec) {
    const panel = chartPanel(spec);
    result.appendChild(panel);
    mountChart(panel, spec, generation);
  }
  if (result.childNodes.length) result.hidden = false;
}

async function sendAsk(card, question) {
  const gen = ++followGen;
  const status = document.getElementById("follow-up-status");
  const result = document.getElementById("follow-up-result");
  result.hidden = true;
  result.replaceChildren();
  status.hidden = false;
  status.textContent = "Sending your question.";
  if (!card || !(card.employer_name || "").trim()) {
    status.textContent = "Open a card before sending a question.";
    return;
  }
  try {
    const response = await fetch("/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify({ employer: card.employer_name, question: question }),
    });
    if (gen !== followGen) return;
    let payload = null;
    try {
      payload = await response.json();
    } catch (err) {
      payload = null;
    }
    if (gen !== followGen) return;
    showAskResult(response.ok, payload);
  } catch (err) {
    if (gen !== followGen) return;
    status.hidden = false;
    status.textContent = "The follow-up could not be completed.";
  }
}

document.getElementById("follow-up-send").addEventListener("click", () => {
  const status = document.getElementById("follow-up-status");
  const note = document.getElementById("follow-up-note").value.trim();
  if (!lastCard) {
    status.hidden = false;
    status.textContent = "Open a card before sending a question.";
    return;
  }
  if (!note) {
    status.hidden = false;
    status.textContent = "Write a question first.";
    return;
  }
  sendAsk(lastCard, note);
});
