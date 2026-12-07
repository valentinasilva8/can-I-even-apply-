const VEGA_CONFIG = {
  background: "transparent",
  font: "IBM Plex Mono, ui-monospace, monospace",
  mark: { color: "#2F5D5B" },
  range: { category: ["#2F5D5B", "#B9C7C3"] },
  axis: {
    labelFont: "IBM Plex Mono, ui-monospace, monospace",
    titleFont: "IBM Plex Mono, ui-monospace, monospace",
    labelFontSize: 12,
    titleFontSize: 12,
    labelColor: "#5F5A51",
    titleColor: "#5F5A51",
    gridColor: "#D8D1C4",
    labelAngle: 0,
    domainColor: "#D8D1C4",
    tickColor: "#D8D1C4",
  },
  legend: {
    labelFont: "IBM Plex Mono, ui-monospace, monospace",
    titleFont: "IBM Plex Mono, ui-monospace, monospace",
    labelColor: "#5F5A51",
    orient: "bottom",
  },
  view: { stroke: null },
  bar: { cornerRadiusEnd: 0 },
};

const DECIDING_PHRASES = [
  "unable to offer opt/cpt sponsorship",
  "opt/cpt sponsorship",
  "h-1b visa sponsorship",
  "visa sponsorship",
  "us work authorization",
  "u.s. work authorization",
  "security clearance",
  "u.s. citizen",
  "us citizen",
  "f-1",
  "sponsorship",
];

const VERDICT_WORDS = {
  "OPEN": "Open",
  "OPEN WITH RISK": "Open, with risk",
  "CLOSED": "Closed",
  "NOT MENTIONED": "Not mentioned",
  "UNCLEAR": "Unclear",
};

let generation = 0;
let lastCard = null;
let views = [];

function el(tag, attrs, text) {
  const node = document.createElement(tag);
  if (attrs) {
    Object.keys(attrs).forEach((key) => {
      if (attrs[key] != null) node.setAttribute(key, attrs[key]);
    });
  }
  if (text != null) node.textContent = text;
  return node;
}

function still(gen) {
  return gen === generation;
}

function dropViews() {
  views.forEach((view) => {
    try { view.finalize(); } catch (err) { /* already gone */ }
  });
  views = [];
}

function narrowScreen() {
  return window.matchMedia("(max-width: 600px)").matches;
}

function yearLabel(label) {
  const text = String(label || "");
  if (narrowScreen() && /^FY20\d\d$/.test(text)) return "FY" + text.slice(4);
  return text;
}

function plural(n, one, many) {
  return Number(n) === 1 ? one : many;
}

function yearWord(n) {
  return n === 4 ? "four years" : n + " " + plural(n, "year", "years");
}

function verdictWords(verdict) {
  return VERDICT_WORDS[verdict] || verdict || "";
}

function highlightQuote(quote) {
  const lower = quote.toLowerCase();
  let best = null;
  DECIDING_PHRASES.forEach((phrase) => {
    const at = lower.indexOf(phrase);
    if (at < 0) return;
    if (!best || at < best.at || (at === best.at && phrase.length > best.len)) {
      best = { at: at, len: phrase.length };
    }
  });
  if (!best) return [{ text: quote, clay: false }];
  const parts = [];
  if (best.at > 0) parts.push({ text: quote.slice(0, best.at), clay: false });
  parts.push({ text: quote.slice(best.at, best.at + best.len), clay: true });
  if (best.at + best.len < quote.length) parts.push({ text: quote.slice(best.at + best.len), clay: false });
  return parts;
}

function evidenceCaption(source) {
  if (source === "employer_text") return "From the employer's text";
  if (source === "platform_field") return "From a job-board field, not the employer's text.";
  return "";
}

function displayedAverage(avg) {
  const exact = Math.round(avg);
  if (exact >= 20) {
    const rounded = Math.round(exact / 10) * 10;
    return { text: "about " + rounded, n: rounded };
  }
  return { text: String(exact), n: exact };
}

function comma(n) {
  return Number(n).toLocaleString("en-US");
}

function shareText(part, whole) {
  if (!whole) return "0%";
  const rounded = Math.round((100 * part) / whole * 10) / 10;
  const shown = Number.isInteger(rounded) ? String(rounded) : rounded.toFixed(1);
  return shown + "%";
}

function sponsorPhrase(perYear) {
  if (perYear >= 1000) return "a large sponsor";
  if (perYear >= 50) return "a regular sponsor";
  return "an occasional sponsor";
}

function ordinal(n) {
  const value = Number(n);
  const mod100 = value % 100;
  const mod10 = value % 10;
  let suffix = "th";
  if (mod100 < 11 || mod100 > 13) {
    if (mod10 === 1) suffix = "st";
    else if (mod10 === 2) suffix = "nd";
    else if (mod10 === 3) suffix = "rd";
  }
  return comma(value) + suffix;
}

function takeawayParagraph(card, baseline) {
  const name = card.employer_name || "This employer";
  const history = card.history;
  if (!history || history.found === false) {
    return name + " was not found in the H-1B filings. There is no yearly record to read, so this card has no entry-level signal from the data.";
  }
  const years = history.by_year || [];
  if (!years.length) return name + " has no yearly filing counts on this card.";
  const total = years.reduce((sum, row) => sum + Number(row.filings || 0), 0);
  const entry = years.reduce((sum, row) => sum + Number(row.level_i || 0), 0);
  const latest = years[years.length - 1];
  const shown = displayedAverage(total / years.length);
  if (total === 0) {
    return name + " filed no H-1Bs in these " + yearWord(years.length) + ".";
  }
  const amount = shown.n === 0
    ? comma(total) + " " + plural(total, "H-1B", "H-1Bs") + " across " + yearWord(years.length)
    : (shown.text.indexOf("about ") === 0 ? "about " + comma(shown.n) : comma(shown.n))
      + " " + plural(shown.n, "H-1B", "H-1Bs") + " a year";
  let opening = baseline
    ? name + " is " + sponsorPhrase(shown.n) + ", " + amount
    : name + " files " + amount;
  const role = (history.role_family || "").trim();
  const stateName = (history.state_name || "").trim();
  if (role && stateName && baseline && baseline.rank && baseline.ranked_of) {
    opening += ", and ranks " + ordinal(baseline.rank) + " of " + comma(baseline.ranked_of)
      + " companies filing for " + role + " in " + stateName;
  }
  opening += ".";
  const ownShare = shareText(entry, total);
  const allShare = baseline && baseline.filings ? shareText(baseline.level_i, baseline.filings) : null;
  const belowAll = !allShare || (entry / total) < (baseline.level_i / baseline.filings);
  const compared = allShare ? ", compared with " + allShare + " across all sponsors" : "";
  const latestN = Number(latest.level_i || 0);
  const latestBit = latestN === 0
    ? ", and none in FY" + latest.fiscal_year
    : ", and " + comma(latestN) + " " + plural(latestN, "entry-level filing", "entry-level filings") + " in FY" + latest.fiscal_year;
  const lead = belowAll ? "But only " : "";
  return opening + " " + lead + ownShare + " of its filings were entry level" + compared + latestBit + ".";
}

function axis(field, title, labels) {
  return {
    field: field,
    type: "ordinal",
    title: title,
    sort: labels || null,
    axis: { labelAngle: 0, grid: false },
  };
}

function valueAxis(title) {
  return {
    field: "filings",
    type: "quantitative",
    title: title,
    stack: "zero",
    axis: { grid: true, gridColor: "#D8D1C4" },
  };
}

function chartHeight() {
  return narrowScreen() ? 240 : 280;
}

function trendSpec(spec) {
  const grouped = {};
  (spec.data && spec.data.values || []).forEach((row) => {
    const year = row.fiscal_year;
    grouped[year] = grouped[year] || {};
    grouped[year][row.series] = Number(row.filings || 0);
  });
  const order = ["FY2023", "FY2024", "FY2025", "FY2026"].filter((year) => grouped[year]);
  const values = [];
  order.forEach((year) => {
    const all = grouped[year]["All certified"] || 0;
    const level = grouped[year]["Level I"] || 0;
    const label = yearLabel(year);
    values.push({ fiscal_year: label, series: "Level I", filings: level });
    values.push({ fiscal_year: label, series: "Other levels", filings: Math.max(0, all - level) });
  });
  const labels = order.map(yearLabel);
  return {
    $schema: spec.$schema,
    data: { values: values },
    width: "container",
    height: chartHeight(),
    mark: { type: "bar" },
    encoding: {
      x: axis("fiscal_year", "Fiscal year", labels),
      y: valueAxis("Certified LCAs"),
      color: {
        field: "series",
        type: "nominal",
        title: null,
        scale: { domain: ["Level I", "Other levels"], range: ["#2F5D5B", "#B9C7C3"] },
        legend: { title: null },
      },
    },
  };
}

function wageSpec(spec) {
  const values = (spec.data && spec.data.values || []).map((row) => ({
    wage_level: narrowScreen() ? String(row.wage_level || "").replace("Level ", "") : row.wage_level,
    filings: row.filings,
    series: row.wage_level === "Level I" ? "Level I" : "Other levels",
  }));
  return {
    $schema: spec.$schema,
    data: { values: values },
    width: "container",
    height: chartHeight(),
    mark: { type: "bar" },
    encoding: {
      x: axis("wage_level", "Wage level", values.map((row) => row.wage_level)),
      y: {
        field: "filings",
        type: "quantitative",
        title: "Certified LCAs",
        axis: { grid: true },
      },
      color: {
        field: "series",
        type: "nominal",
        title: null,
        scale: { domain: ["Level I", "Other levels"], range: ["#2F5D5B", "#B9C7C3"] },
        legend: null,
      },
    },
  };
}

function alternativesSpec(spec) {
  const values = (spec.data && spec.data.values || []).map((row) => ({
    employer: row.employer,
    filings: row.level_i_filings,
  }));
  return {
    $schema: spec.$schema,
    data: { values: values },
    width: "container",
    height: chartHeight(),
    mark: { type: "bar", color: "#2F5D5B" },
    encoding: {
      x: axis("employer", "Employer", null),
      y: {
        field: "filings",
        type: "quantitative",
        title: "Level I filings",
        axis: { grid: true },
      },
    },
  };
}

async function mountChart(host, spec, gen) {
  if (typeof vegaEmbed !== "function") return;
  await new Promise((resolve) => requestAnimationFrame(resolve));
  const panel = host.parentElement;
  const measured = (panel && panel.clientWidth) || host.clientWidth || 0;
  const drawn = Object.assign({}, spec, {
    width: Math.max(140, (measured || 420) - 88),
    height: spec.height || chartHeight(),
  });
  delete drawn.autosize;
  try {
    const result = await vegaEmbed(host, drawn, {
      actions: false,
      renderer: "svg",
      hover: false,
      config: VEGA_CONFIG,
    });
    if (!still(gen)) {
      result.finalize();
      return;
    }
    views.push(result);
  } catch (err) {
    host.appendChild(el("p", { class: "caption" }, "The chart could not be drawn."));
  }
}

function chartFrame(title) {
  const panel = el("div", { class: "chart-panel" });
  if (title) panel.appendChild(el("h3", { class: "chart-title" }, title));
  const host = el("div", { class: "vega-host" });
  panel.appendChild(host);
  return { panel: panel, host: host };
}

function fillNumbers(history) {
  const wrap = document.getElementById("numbers");
  const toggle = document.getElementById("numbers-toggle");
  const box = document.getElementById("numbers-check");
  const label = document.getElementById("numbers-label");
  wrap.replaceChildren();
  wrap.hidden = true;
  toggle.hidden = true;
  box.checked = false;
  box.setAttribute("aria-expanded", "false");
  label.textContent = "See the numbers";
  const years = history && history.by_year;
  if (!years || !years.length) return;
  const table = el("table");
  const head = el("tr");
  ["Year", "Filings", "Entry level", "New employment"].forEach((name) => head.appendChild(el("th", null, name)));
  table.appendChild(head);
  years.forEach((row) => {
    const line = el("tr");
    [row.fiscal_year, row.filings, row.level_i, row.new_employment].forEach((cell, index) => {
      line.appendChild(el(index === 0 ? "th" : "td", null, String(cell)));
    });
    table.appendChild(line);
  });
  wrap.appendChild(table);
  toggle.hidden = false;
}

function hostLabel(url) {
  try {
    return new URL(url).hostname.replace(/^www\./, "");
  } catch (err) {
    return url;
  }
}

function fillRules(card) {
  const section = document.getElementById("rules");
  const title = document.getElementById("rules-title");
  const line = document.getElementById("rules-line");
  const body = document.getElementById("rules-body");
  const details = document.getElementById("rules-details");
  details.open = false;
  body.replaceChildren();
  const cites = card.guidance || [];
  const groups = [];
  const byUrl = {};
  cites.forEach((cite) => {
    if (!byUrl[cite.url]) {
      byUrl[cite.url] = { url: cite.url, date: cite.fetch_date, title: cite.page_title, claims: [] };
      groups.push(byUrl[cite.url]);
    }
    byUrl[cite.url].claims.push(cite.quoted_claim);
  });
  title.textContent = "Rules for " + card.situation + " (" + groups.length + ")";
  line.textContent = "What the official government pages say about " + card.situation + ", each sentence linked to its source.";
  if (!groups.length) {
    const reason = (card.guidance_skip_reason || "").trim();
    if (reason) body.appendChild(el("p", null, reason));
  } else {
    const list = el("ul", { class: "rules-list" });
    groups.forEach((group) => {
      const item = el("li");
      item.appendChild(document.createTextNode(group.claims.join(" ")));
      const tag = el("span", { class: "source-tag" });
      const link = el("a", { href: group.url }, hostLabel(group.url) + " · " + group.date);
      link.target = "_blank";
      link.rel = "noreferrer";
      tag.appendChild(link);
      item.appendChild(document.createElement("br"));
      item.appendChild(tag);
      list.appendChild(item);
    });
    body.appendChild(list);
  }
  section.hidden = false;
}

let askGeneration = 0;

function followSpec(spec) {
  const mark = spec.mark;
  const colorEncoding = spec.encoding && spec.encoding.color;
  const styled = typeof mark === "string"
    ? (colorEncoding ? { type: mark } : { type: mark, color: "#2F5D5B" })
    : Object.assign({}, mark || { type: "bar" }, colorEncoding ? {} : { color: (mark && mark.color) || "#2F5D5B" });
  const count = (spec.data && spec.data.values && spec.data.values.length) || 0;
  const drawn = Object.assign({}, spec, {
    width: "container",
    height: colorEncoding ? Math.max(chartHeight(), count * 36) : chartHeight(),
    mark: styled,
  });
  delete drawn.title;
  return drawn;
}

function clearFollowResult() {
  document.getElementById("follow-answer").textContent = "";
  document.getElementById("follow-answer").hidden = true;
  document.getElementById("follow-chart").replaceChildren();
  const cites = document.getElementById("follow-cites");
  cites.replaceChildren();
  cites.hidden = true;
  const query = document.getElementById("follow-query");
  query.hidden = true;
  query.open = false;
  const scope = document.getElementById("follow-scope");
  scope.hidden = true;
  scope.textContent = "";
  document.getElementById("follow-sql").textContent = "";
  document.getElementById("follow-result").hidden = true;
}

function showFollowError(message) {
  clearFollowResult();
  clearAskSteps();
  const status = document.getElementById("follow-up-status");
  status.classList.remove("spinning");
  status.hidden = false;
  status.textContent = message || "The model did not respond. Try again.";
}

function renderFollowCitations(citations) {
  const host = document.getElementById("follow-cites");
  host.replaceChildren();
  if (!citations || !citations.length) {
    host.hidden = true;
    return;
  }
  host.hidden = false;
  const list = el("ul", { class: "rules-list" });
  citations.forEach((cite) => {
    const item = el("li");
    const claim = ((cite && cite.quoted_claim) || "").trim();
    if (claim) item.appendChild(document.createTextNode(claim));
    if (cite && cite.url) {
      const tag = el("span", { class: "source-tag" });
      const when = cite.fetch_date ? " · " + cite.fetch_date : "";
      const link = el("a", { href: cite.url }, hostLabel(cite.url) + when);
      link.target = "_blank";
      link.rel = "noreferrer";
      tag.appendChild(link);
      if (claim) item.appendChild(document.createElement("br"));
      item.appendChild(tag);
    }
    list.appendChild(item);
  });
  host.appendChild(list);
}

function renderFollow(payload, gen) {
  if (gen !== askGeneration) return;
  hideAskSpinner();
  if (!payload || payload.ok === false) {
    showFollowError(payload && payload.error ? payload.error : "The model did not respond. Try again.");
    return;
  }
  finishAskSteps();
  const status = document.getElementById("follow-up-status");
  status.hidden = true;
  status.textContent = "";
  const citations = payload.citations || [];
  const note = (payload.note || "").trim();
  const joined = citations.map((cite) => ((cite && cite.quoted_claim) || "").trim()).filter(Boolean).join(" ");
  const answer = document.getElementById("follow-answer");
  answer.hidden = !note || (citations.length > 0 && note === joined);
  answer.textContent = note;
  renderFollowCitations(citations);
  const chartHost = document.getElementById("follow-chart");
  chartHost.replaceChildren();
  const spec = payload.chart && payload.chart.spec;
  if (spec) {
    const frame = chartFrame(spec.title || "");
    chartHost.appendChild(frame.panel);
    const lottery = ((payload.chart && payload.chart.lottery_note) || "").trim();
    if (lottery) chartHost.appendChild(el("p", { class: "caption" }, lottery));
    mountChart(frame.host, followSpec(spec), generation);
  }
  const sql = (payload.sql || "").trim();
  const query = document.getElementById("follow-query");
  query.hidden = !sql;
  query.open = false;
  const scope = document.getElementById("follow-scope");
  const who = ((payload.family_name || (lastCard && lastCard.employer_name) || "") + "").trim();
  const aboutEmployer = payload.route === "employer" || /\bemployer_lca\b/i.test(sql);
  if (sql && aboutEmployer && who) {
    scope.hidden = false;
    scope.textContent = "employer_lca holds only " + who + "'s filings.";
  } else {
    scope.hidden = true;
    scope.textContent = "";
  }
  document.getElementById("follow-sql").textContent = sql;
  document.getElementById("follow-result").hidden = false;
}

function clearAskSteps() {
  const list = document.getElementById("ask-steps");
  list.replaceChildren();
  list.hidden = true;
}

function hideAskSpinner() {
  document.getElementById("follow-up-status").classList.remove("spinning");
}

function showAskSpinner() {
  clearAskSteps();
  const status = document.getElementById("follow-up-status");
  status.hidden = false;
  status.classList.add("spinning");
  status.textContent = "Looking that up.";
}

function showAskStep(event) {
  const list = document.getElementById("ask-steps");
  const status = document.getElementById("follow-up-status");
  status.hidden = true;
  status.classList.remove("spinning");
  status.textContent = "";
  const name = String((event && event.progress) || "");
  if (!name) return;
  list.hidden = false;
  list.querySelectorAll("[data-step]").forEach((row) => {
    if (row.dataset.state === "now") row.dataset.state = "done";
    paintStep(row);
  });
  let item = null;
  list.querySelectorAll("[data-step]").forEach((row) => {
    if (row.dataset.step === name) item = row;
  });
  const label = event.label || name;
  if (!item) {
    item = el("li");
    item.dataset.step = name;
    item.appendChild(el("span", { class: "step-icon" }));
    item.appendChild(el("span", { class: "step-label" }, label));
    list.appendChild(item);
  } else {
    const text = item.querySelector(".step-label");
    if (text) text.textContent = label;
  }
  item.dataset.state = "now";
  paintStep(item);
}

function finishAskSteps() {
  const list = document.getElementById("ask-steps");
  list.querySelectorAll("[data-step]").forEach((row) => {
    if (row.dataset.state === "now") row.dataset.state = "done";
    paintStep(row);
  });
  list.hidden = true;
}

async function readAskEvents(response, gen) {
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  let result = null;
  let failed = "";
  while (true) {
    const chunk = await reader.read();
    if (chunk.done) break;
    if (gen !== askGeneration) return null;
    buffer += decoder.decode(chunk.value, { stream: true });
    let split = buffer.indexOf("\n\n");
    while (split >= 0) {
      const block = buffer.slice(0, split);
      buffer = buffer.slice(split + 2);
      const data = block.split("\n").filter((line) => line.startsWith("data:")).map((line) => line.slice(5).trim()).join("");
      if (data) {
        let event = null;
        try { event = JSON.parse(data); } catch (err) { event = null; }
        if (event && gen === askGeneration) {
          if (event.progress) showAskStep(event);
          if (event.result) result = event.result;
          else if (event.ok === false) failed = event.error || "The model did not respond. Try again.";
        }
      }
      split = buffer.indexOf("\n\n");
    }
  }
  return { result: result, failed: failed };
}

async function askFollow(question) {
  const text = (question || "").trim();
  if (!text) return;
  document.getElementById("follow-up-note").value = text;
  const gen = ++askGeneration;
  clearFollowResult();
  clearAskSteps();
  hideAskSpinner();
  const status = document.getElementById("follow-up-status");
  status.hidden = true;
  status.textContent = "";
  const employer = (lastCard && lastCard.employer_name) || "";
  try {
    const response = await fetch("/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "text/event-stream" },
      body: JSON.stringify({ employer: employer, question: text }),
    });
    if (gen !== askGeneration) return;
    const type = response.headers.get("content-type") || "";
    if (type.indexOf("text/event-stream") !== -1 && response.ok && response.body) {
      let parsed = null;
      try {
        parsed = await readAskEvents(response, gen);
      } catch (err) {
        if (gen !== askGeneration) return;
        showFollowError("The model did not respond. Try again.");
        return;
      }
      if (!parsed || gen !== askGeneration) return;
      if (parsed.result) {
        renderFollow(parsed.result, gen);
        return;
      }
      showFollowError(parsed.failed || "The model did not respond. Try again.");
      return;
    }
    showAskSpinner();
    let payload = null;
    try { payload = await response.json(); } catch (err) { payload = null; }
    if (gen !== askGeneration) return;
    hideAskSpinner();
    if (!response.ok || !payload || payload.ok === false) {
      showFollowError(payload && payload.error ? payload.error : "The model did not respond. Try again.");
      return;
    }
    renderFollow(payload, gen);
  } catch (err) {
    if (gen !== askGeneration) return;
    showFollowError("The model did not respond. Try again.");
  }
}

function comparisonQuestion(card) {
  const employer = card.employer_name || "this employer";
  const history = card.history || {};
  const role = String(history.role_family || "").trim();
  const state = String(history.state_name || "").trim();
  if (role && state) {
    const hiring = /roles$/i.test(role) ? role : role + " roles";
    return "How does " + employer + " compare with other companies hiring " + hiring + " in " + state + "?";
  }
  return "How does " + employer + " compare with other companies?";
}

function fillFollow(card) {
  const section = document.getElementById("follow-up");
  const examples = document.getElementById("follow-examples");
  const status = document.getElementById("follow-up-status");
  examples.replaceChildren();
  clearFollowResult();
  const employer = card.employer_name || "this employer";
  const questions = [
    comparisonQuestion(card),
    "How many entry-level H-1Bs did " + employer + " file each year?",
    "If my H-1B is selected while I'm on OPT, can I keep working after my OPT ends?",
  ];
  questions.forEach((question, index) => {
    if (index) examples.appendChild(el("span", { class: "dot", "aria-hidden": "true" }, "·"));
    const link = el("a", { href: "#follow-up" }, question);
    link.addEventListener("click", (event) => {
      event.preventDefault();
      askFollow(question);
    });
    examples.appendChild(link);
  });
  status.hidden = true;
  status.textContent = "";
  document.getElementById("follow-up-note").value = "";
  section.hidden = false;
}

const VERDICT_HEADLINES = {
  "OPEN": "This posting lets you apply.",
  "OPEN WITH RISK": "You can apply, with a risk.",
  "CLOSED": "This posting rules you out.",
  "NOT MENTIONED": "The posting doesn't say.",
  "UNCLEAR": "The wording doesn't settle it.",
};

const STAMP_LINES = {
  "OPEN": ["Open"],
  "OPEN WITH RISK": ["Open", "with risk"],
  "CLOSED": ["Closed"],
  "NOT MENTIONED": ["Not", "mentioned"],
  "UNCLEAR": ["Unclear"],
};

function checkedOn(when) {
  const parts = new Intl.DateTimeFormat("en-US", {
    timeZone: "America/New_York",
    month: "short",
    day: "numeric",
    year: "numeric",
  }).formatToParts(when || new Date());
  const pick = (type) => parts.find((part) => part.type === type).value;
  return "Checked " + pick("month") + " " + pick("day") + ", " + pick("year");
}

const STATE_NAMES = {
  AL: "Alabama", AK: "Alaska", AZ: "Arizona", AR: "Arkansas", CA: "California",
  CO: "Colorado", CT: "Connecticut", DE: "Delaware", DC: "District of Columbia",
  FL: "Florida", GA: "Georgia", HI: "Hawaii", ID: "Idaho", IL: "Illinois",
  IN: "Indiana", IA: "Iowa", KS: "Kansas", KY: "Kentucky", LA: "Louisiana",
  ME: "Maine", MD: "Maryland", MA: "Massachusetts", MI: "Michigan", MN: "Minnesota",
  MS: "Mississippi", MO: "Missouri", MT: "Montana", NE: "Nebraska", NV: "Nevada",
  NH: "New Hampshire", NJ: "New Jersey", NM: "New Mexico", NY: "New York",
  NC: "North Carolina", ND: "North Dakota", OH: "Ohio", OK: "Oklahoma", OR: "Oregon",
  PA: "Pennsylvania", RI: "Rhode Island", SC: "South Carolina", SD: "South Dakota",
  TN: "Tennessee", TX: "Texas", UT: "Utah", VT: "Vermont", VA: "Virginia",
  WA: "Washington", WV: "West Virginia", WI: "Wisconsin", WY: "Wyoming",
};

const FILING_HISTORY_NOTE = "A filing history isn't a promise to sponsor this role. And OPT and CPT hires don't show up in this data, so a company with no filings may still hire students.";

function recruiterQuestion(card) {
  const value = ((card && card.ask_recruiter) || "").trim();
  if (/\?\s*$/.test(value)) return value;
  if (/Handshake sponsorship badge|platform's AI summary/i.test(value)) {
    return "Can you confirm the platform's AI summary? It is not in the job description.";
  }
  const situation = (card && card.situation) || "";
  if (card && card.verdict === "OPEN") return "Does the sponsorship in this posting cover your timeline?";
  if (card && card.verdict === "OPEN WITH RISK") return "Will you sponsor an H-1B after this role?";
  if (card && card.verdict === "NOT MENTIONED") {
    return "Do you hire students on " + situation + ", and will you sponsor an H-1B later?";
  }
  if (card && card.verdict === "UNCLEAR") {
    return "Is this role open to students on " + situation + ", and will you sponsor an H-1B?";
  }
  return value;
}

function stampSvg(uid, verdict) {
  const lines = STAMP_LINES[verdict] || ["Unclear"];
  const spoken = verdict === "OPEN WITH RISK" ? "Open, with risk" : verdict === "NOT MENTIONED" ? "Not mentioned" : lines[0];
  const center = lines.length === 1
    ? '<text x="115" y="122" fill="#2F5D5B" stroke="none" text-anchor="middle" font-family="IBM Plex Mono, monospace" font-size="22" font-weight="500">' + lines[0] + "</text>"
    : '<text x="115" y="110" fill="#2F5D5B" stroke="none" text-anchor="middle" font-family="IBM Plex Mono, monospace" font-size="21" font-weight="500">' + lines[0] + "</text>"
      + '<text x="115" y="134" fill="#2F5D5B" stroke="none" text-anchor="middle" font-family="IBM Plex Mono, monospace" font-size="15" font-weight="500">' + lines[1] + "</text>";
  return '<svg id="verdict-stamp" class="stamp" role="img" aria-label="Verdict: ' + spoken + '" viewBox="0 0 230 230">'
    + "<defs>"
    + '<filter id="' + uid + '-ink" x="-5%" y="-5%" width="110%" height="110%">'
    + '<feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" seed="4" result="n"/>'
    + '<feDisplacementMap in="SourceGraphic" in2="n" scale="2.6" result="d"/>'
    + '<feColorMatrix in="n" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 -2.2 2.15" result="speck"/>'
    + '<feComposite in="d" in2="speck" operator="in"/>'
    + "</filter>"
    + '<path id="' + uid + '-arc-top" d="M 40 115 A 75 75 0 0 1 190 115"/>'
    + '<path id="' + uid + '-arc-bot" d="M 36 115 A 79 79 0 0 0 194 115"/>'
    + "</defs>"
    + '<g filter="url(#' + uid + '-ink)" fill="none" stroke="#2F5D5B" opacity="1">'
    + '<circle cx="115" cy="115" r="106" stroke-width="5"/>'
    + '<circle cx="115" cy="115" r="97" stroke-width="1.6"/>'
    + '<circle cx="115" cy="115" r="58" stroke-width="1.6"/>'
    + "</g>"
    + '<g fill="#2F5D5B" stroke="none" opacity="1">'
    + '<text font-family="IBM Plex Mono, monospace" font-size="13" letter-spacing="2"><textPath href="#' + uid + '-arc-top" startOffset="50%" text-anchor="middle">Can I even apply?</textPath></text>'
    + '<text font-family="IBM Plex Mono, monospace" font-size="12" letter-spacing="1.5"><textPath href="#' + uid + '-arc-bot" startOffset="50%" text-anchor="middle">' + checkedOn() + "</textPath></text>"
    + center
    + "</g></svg>";
}

function mountStamp(verdict) {
  const current = document.getElementById("verdict-stamp");
  const holder = document.createElement("div");
  holder.innerHTML = stampSvg("s" + generation, verdict);
  current.replaceWith(holder.firstElementChild);
}

function renderCard(card, gen) {
  if (!still(gen)) return;
  dropViews();
  lastCard = card;
  mountStamp(card.verdict);
  document.getElementById("verdict-headline").textContent = VERDICT_HEADLINES[card.verdict] || verdictWords(card.verdict);
  document.getElementById("role-line").textContent = card.role_title || "";
  document.getElementById("employer-line").textContent = (card.employer_name || "") + " · " + (card.situation || "");
  document.getElementById("means").textContent = window.meansFor(card);
  const closed = card.verdict === "CLOSED";
  document.getElementById("ask-block").hidden = closed;
  if (!closed) document.getElementById("ask-recruiter").textContent = recruiterQuestion(card);

  const quote = ((card.evidence && card.evidence.quote) || "").trim();
  const evidence = document.getElementById("evidence");
  const caption = document.getElementById("evidence-caption");
  evidence.replaceChildren();
  if (quote) {
    highlightQuote(quote).forEach((part) => {
      if (part.clay) evidence.appendChild(el("mark", null, part.text));
      else evidence.appendChild(document.createTextNode(part.text));
    });
    evidence.hidden = false;
    const captionText = evidenceCaption(card.evidence && card.evidence.source);
    caption.hidden = !captionText;
    caption.textContent = captionText;
  } else {
    evidence.hidden = true;
    caption.hidden = true;
  }

  const takeaway = document.getElementById("takeaway");
  const takeawaySection = document.getElementById("takeaway-section");
  const chartRow = document.getElementById("chart-row");
  const lottery = document.getElementById("lottery-caption");
  const more = document.getElementById("more-context");
  takeaway.replaceChildren();
  chartRow.replaceChildren();
  more.replaceChildren();
  if (!closed && card.history) {
    const paragraph = el("p");
    paragraph.textContent = takeawayParagraph(card, null);
    takeaway.appendChild(paragraph);
    loadBaseline(card, gen).then((baseline) => {
      if (!still(gen) || !baseline) return;
      paragraph.textContent = takeawayParagraph(card, baseline);
    });
    (card.more_context || []).forEach((item) => {
      if (item && item.text) more.appendChild(el("p", null, item.text));
    });
    more.hidden = more.childNodes.length === 0;
    if (card.charts && card.charts.trend && card.charts.trend.spec) {
      const frame = chartFrame(card.charts.trend.spec.title || "");
      chartRow.appendChild(frame.panel);
      mountChart(frame.host, trendSpec(card.charts.trend.spec), gen);
    }
    if (card.charts && card.charts.wage_levels && card.charts.wage_levels.spec) {
      const frame = chartFrame(card.charts.wage_levels.spec.title || "");
      chartRow.appendChild(frame.panel);
      mountChart(frame.host, wageSpec(card.charts.wage_levels.spec), gen);
    }
    const note = (card.charts && card.charts.lottery_note) || (card.history && card.history.lottery_note) || "";
    lottery.hidden = !note;
    lottery.textContent = note;
    fillNumbers(card.history);
    takeawaySection.hidden = false;
  } else {
    takeawaySection.hidden = true;
    lottery.hidden = true;
    document.getElementById("numbers").hidden = true;
    document.getElementById("numbers-toggle").hidden = true;
  }

  const alternatives = document.getElementById("alternatives");
  const altLead = document.getElementById("alternatives-lead");
  const altChart = document.getElementById("alternatives-chart");
  const altNote = document.getElementById("alternatives-note");
  const altLottery = document.getElementById("alternatives-lottery");
  altChart.replaceChildren();
  if (closed && card.alternatives_chart && card.alternatives_chart.spec) {
    const frame = chartFrame(card.alternatives_chart.spec.title || "");
    altChart.appendChild(frame.panel);
    mountChart(frame.host, alternativesSpec(card.alternatives_chart.spec), gen);
    const code = (card.alternatives && card.alternatives[0] && card.alternatives[0].state) || "";
    const state = STATE_NAMES[code] || code;
    altLead.hidden = !state;
    altLead.textContent = state ? "Companies that filed for this role in " + state + "." : "";
    altNote.hidden = false;
    altNote.textContent = FILING_HISTORY_NOTE;
    const note = (card.alternatives_chart.spec.description || "").trim();
    altLottery.hidden = !note;
    altLottery.textContent = note;
    alternatives.hidden = false;
  } else {
    alternatives.hidden = true;
    altLead.hidden = true;
  }

  fillFollow(card);
  fillRules(card);

  const button = document.getElementById("check-button");
  button.disabled = false;
  button.textContent = "Check this posting";
  document.getElementById("loading").hidden = true;
  document.getElementById("page-status").hidden = true;
  document.getElementById("verdict-sheet").hidden = false;
  document.getElementById("verdict-sheet").scrollIntoView({ behavior: "auto", block: "start" });
}

function showFailure(gen, message) {
  if (!still(gen)) return;
  const button = document.getElementById("check-button");
  button.disabled = false;
  button.textContent = "Check this posting";
  document.getElementById("loading").hidden = true;
  const status = document.getElementById("page-status");
  status.hidden = false;
  status.textContent = message;
}

const STEP_ICONS = {
  done: '<svg aria-hidden="true" width="18" height="18" viewBox="0 0 18 18"><path d="M3 9.5 L7.5 14 L15 4" stroke="#2F5D5B" stroke-width="2" fill="none" stroke-linecap="round"/></svg>',
  now: '<svg class="dot-now" aria-hidden="true" width="18" height="18" viewBox="0 0 18 18"><circle cx="9" cy="9" r="5" fill="#B4532A"/></svg>',
  pending: '<svg aria-hidden="true" width="18" height="18" viewBox="0 0 18 18"><circle cx="9" cy="9" r="4.5" stroke="#B9C7C3" stroke-width="1.6" fill="none"/></svg>',
};

function paintStep(item) {
  const state = item.dataset.state || "pending";
  const icon = item.querySelector(".step-icon");
  if (!icon || icon.dataset.drawn === state) return;
  icon.innerHTML = STEP_ICONS[state] || STEP_ICONS.pending;
  icon.dataset.drawn = state;
}

function resetSteps() {
  document.querySelectorAll("#loading-steps [data-step]").forEach((item) => {
    item.dataset.state = "pending";
    const label = item.querySelector(".step-label");
    if (label && item.dataset.label) label.textContent = item.dataset.label;
    const meta = item.querySelector(".meta");
    if (meta) meta.textContent = "";
    const icon = item.querySelector(".step-icon");
    if (icon) icon.dataset.drawn = "";
    paintStep(item);
  });
}

function showStep(name, extra) {
  const items = [...document.querySelectorAll("#loading-steps [data-step]")];
  let reached = false;
  items.forEach((item) => {
    if (item.dataset.step === name) {
      item.dataset.state = "now";
      reached = true;
      if (extra && extra.label) {
        const label = item.querySelector(".step-label");
        if (label) label.textContent = extra.label;
      }
      if (extra && extra.meta) {
        const meta = item.querySelector(".meta");
        if (meta) meta.textContent = extra.meta;
      }
    } else if (!reached && item.dataset.state === "now") {
      item.dataset.state = "done";
    }
    paintStep(item);
  });
}

function beginCheck() {
  const gen = ++generation;
  dropViews();
  resetSteps();
  document.getElementById("page-status").hidden = true;
  document.getElementById("verdict-sheet").hidden = true;
  document.getElementById("takeaway-section").hidden = true;
  document.getElementById("alternatives").hidden = true;
  document.getElementById("follow-up").hidden = true;
  document.getElementById("rules").hidden = true;
  const loading = document.getElementById("loading");
  loading.hidden = false;
  const button = document.getElementById("check-button");
  button.disabled = true;
  button.textContent = "Checking…";
  loading.scrollIntoView({ behavior: "auto", block: "nearest" });
  return gen;
}

async function readEvents(response, gen) {
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  let card = null;
  let failed = "";
  while (true) {
    const chunk = await reader.read();
    if (chunk.done) break;
    if (!still(gen)) return;
    buffer += decoder.decode(chunk.value, { stream: true });
    let split = buffer.indexOf("\n\n");
    while (split >= 0) {
      const block = buffer.slice(0, split);
      buffer = buffer.slice(split + 2);
      const data = block.split("\n").filter((line) => line.startsWith("data:")).map((line) => line.slice(5).trim()).join("");
      if (data) {
        let event = null;
        try { event = JSON.parse(data); } catch (err) { event = null; }
        if (event && still(gen)) {
          if (event.progress) showStep(event.progress, event);
          if (event.card) card = event.card;
          if (event.ok === false) failed = event.error || "This check could not be completed.";
        }
      }
      split = buffer.indexOf("\n\n");
    }
  }
  if (!still(gen)) return;
  if (failed) showFailure(gen, failed);
  else if (card && card.verdict) renderCard(card, gen);
  else showFailure(gen, "This check could not be completed.");
}

async function postCheck(posting, situation, gen) {
  try {
    const response = await fetch("/check", {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "text/event-stream" },
      body: JSON.stringify({ posting: posting, situation: situation, student_note: "" }),
    });
    if (!still(gen)) return;
    const type = response.headers.get("content-type") || "";
    if (type.indexOf("text/event-stream") !== -1 && response.ok && response.body) {
      await readEvents(response, gen);
      return;
    }
    let payload = null;
    try { payload = await response.json(); } catch (err) { payload = null; }
    if (!still(gen)) return;
    if (!response.ok || !payload || payload.ok === false || !payload.verdict) {
      showFailure(gen, payload && payload.error ? payload.error : "This check could not be completed.");
      return;
    }
    renderCard(payload, gen);
  } catch (err) {
    showFailure(gen, "This check could not be completed.");
  }
}

async function loadSaved(name, gen) {
  try {
    const response = await fetch("/demo-cards/" + encodeURIComponent(name));
    if (!still(gen)) return;
    let payload = null;
    try { payload = await response.json(); } catch (err) { payload = null; }
    if (!still(gen)) return;
    if (!response.ok || !payload || !payload.verdict) {
      showFailure(gen, "This saved card could not be opened.");
      return;
    }
    renderCard(payload, gen);
  } catch (err) {
    showFailure(gen, "This saved card could not be opened.");
  }
}

document.getElementById("check-form").addEventListener("submit", (event) => {
  event.preventDefault();
  const posting = document.getElementById("posting").value.trim();
  const situation = document.querySelector('.pill[aria-pressed="true"]');
  const error = document.getElementById("form-error");
  if (!posting || !situation) {
    error.hidden = false;
    error.textContent = "Paste a posting and pick CPT, OPT, or STEM OPT.";
    return;
  }
  error.hidden = true;
  const gen = beginCheck();
  postCheck(posting, situation.dataset.situation, gen);
});

document.getElementById("loading-cancel").addEventListener("click", () => {
  generation += 1;
  const button = document.getElementById("check-button");
  button.disabled = false;
  button.textContent = "Check this posting";
  document.getElementById("loading").hidden = true;
  if (lastCard) renderCard(lastCard, generation);
});

const SNIPPETS = [
  "Must be a U.S. citizen with the ability to obtain and maintain a U.S. Government security clearance",
  "This role is not eligible for visa or immigration sponsorship, now or in the future.",
  "Eligible for visa sponsorship and open to candidates with OPT/CPT",
];

function setupGhost() {
  const box = document.getElementById("posting");
  const ghost = document.getElementById("paste-ghost");
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)");
  let index = 0;
  let timer = null;

  function visible() {
    return box.value.trim() === "" && document.activeElement !== box;
  }

  function paint() {
    ghost.textContent = SNIPPETS[index];
    ghost.hidden = !visible();
  }

  function stop() {
    if (timer != null) {
      window.clearInterval(timer);
      timer = null;
    }
  }

  function start() {
    stop();
    if (reduce.matches || !visible()) return;
    timer = window.setInterval(() => {
      if (!visible()) {
        stop();
        return;
      }
      index = (index + 1) % SNIPPETS.length;
      paint();
    }, 3200);
  }

  box.addEventListener("focus", () => {
    stop();
    ghost.hidden = true;
  });
  box.addEventListener("blur", paint);
  box.addEventListener("input", () => {
    if (box.value.trim()) {
      stop();
      ghost.hidden = true;
    } else {
      paint();
    }
  });
  reduce.addEventListener("change", () => {
    if (reduce.matches) stop();
    else start();
    paint();
  });
  paint();
  start();
}

setupGhost();
resetSteps();

document.querySelectorAll(".pill").forEach((pill) => {
  pill.addEventListener("click", () => {
    document.querySelectorAll(".pill").forEach((other) => {
      other.setAttribute("aria-pressed", other === pill ? "true" : "false");
    });
  });
});

document.querySelectorAll("[data-fill]").forEach((link) => {
  link.addEventListener("click", (event) => {
    event.preventDefault();
    const error = document.getElementById("form-error");
    fetch("/samples/" + encodeURIComponent(link.dataset.fill)).then((response) => {
      if (!response.ok) return null;
      return response.json();
    }).then((payload) => {
      if (!payload || !payload.posting) {
        error.hidden = false;
        error.textContent = "This example could not be loaded.";
        return;
      }
      const box = document.getElementById("posting");
      box.value = payload.posting;
      box.dispatchEvent(new Event("input"));
      document.querySelectorAll(".pill").forEach((pill) => {
        pill.setAttribute("aria-pressed", pill.dataset.situation === payload.situation ? "true" : "false");
      });
      error.hidden = true;
    }).catch(() => {
      error.hidden = false;
      error.textContent = "This example could not be loaded.";
    });
  });
});

document.getElementById("numbers-check").addEventListener("change", () => {
  const box = document.getElementById("numbers-check");
  const table = document.getElementById("numbers");
  table.hidden = !box.checked;
  box.setAttribute("aria-expanded", box.checked ? "true" : "false");
  document.getElementById("numbers-label").textContent = box.checked ? "Hide the numbers" : "See the numbers";
});

document.getElementById("follow-up-note").addEventListener("keydown", (event) => {
  if (event.key !== "Enter") return;
  event.preventDefault();
  askFollow(event.currentTarget.value);
});

function loadBaseline(card, gen) {
  const history = card.history;
  if (!history || !history.found) return Promise.resolve(null);
  const params = new URLSearchParams();
  params.set("family", card.employer_name || "");
  if ((history.role_family || "").trim() && (history.state || "").trim()) {
    params.set("state", history.state);
    params.set("soc", (history.soc_codes || []).join(","));
  }
  return fetch("/baselines?" + params.toString()).then((response) => {
    if (!response.ok || !still(gen)) return null;
    return response.json();
  }).catch(() => null);
}

window.takeawayParagraph = takeawayParagraph;
window.showSavedCard = function (name) {
  const gen = ++generation;
  return loadSaved(name, gen);
};
