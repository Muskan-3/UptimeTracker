(() => {
  const $ = (id) => document.getElementById(id);
  const reducedMotion = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  const state = {
    mode: "live",
    charts: {},
    siteCharts: {},
    autoRefreshTimer: null,
  };

  function cssVar(name) {
    return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  }

  async function getJSON(url, options) {
    const response = await fetch(url, options);
    if (!response.ok) {
      const body = await response.json().catch(() => ({}));
      throw new Error(body.detail || `Request failed (${response.status})`);
    }
    return response.json();
  }

  function showToast(message) {
    const toast = $("toast");
    toast.textContent = message;
    toast.hidden = false;
    clearTimeout(showToast._timer);
    showToast._timer = setTimeout(() => { toast.hidden = true; }, 4000);
  }

  function fmtMs(value) { return value == null ? "No data yet" : `${Math.round(value)} ms`; }
  function fmtTime(value) {
    if (!value) return "–";
    const date = new Date(value);
    return Number.isNaN(date.getTime()) ? value : date.toLocaleString();
  }

  function animateNumber(el, to, suffix, decimals) {
    if (to == null) { el.textContent = "–"; return; }
    if (reducedMotion()) { el.textContent = `${to.toFixed(decimals)}${suffix}`; return; }
    const start = performance.now();
    const duration = 700;
    function tick(now) {
      const progress = Math.min(1, (now - start) / duration);
      el.textContent = `${(to * progress).toFixed(decimals)}${suffix}`;
      if (progress < 1) requestAnimationFrame(tick);
    }
    requestAnimationFrame(tick);
  }

  function baseOptions(extra, withScales) {
    const muted = cssVar("--text-muted");
    const border = cssVar("--border");
    const options = {
      responsive: true,
      maintainAspectRatio: false,
      animation: reducedMotion() ? false : { duration: 450 },
      plugins: { legend: { labels: { color: muted } } },
    };
    if (withScales !== false) {
      options.scales = {
        x: { ticks: { color: muted }, grid: { color: border } },
        y: { ticks: { color: muted }, grid: { color: border } },
      };
    }
    return Object.assign(options, extra || {});
  }

  function upsertChart(key, canvasId, config) {
    if (state.charts[key]) state.charts[key].destroy();
    const canvas = $(canvasId);
    if (!canvas) return;
    state.charts[key] = new Chart(canvas.getContext("2d"), config);
  }

  // --- Summary ---

  async function loadSummary() {
    const data = await getJSON("/api/summary");
    $("demo-badge").hidden = !data.is_demo;
    animateNumber($("metric-uptime"), data.uptime_pct, "%", 1);
    animateNumber($("metric-avg"), data.avg_response_ms, " ms", 0);
    animateNumber($("metric-total"), data.total_checks, "", 0);
    animateNumber($("metric-failures"), data.failed_checks, "", 0);
    animateNumber($("metric-up"), data.sites_up, "", 0);
    animateNumber($("metric-down"), data.sites_down, "", 0);
    $("last-checked").textContent = fmtTime(data.last_checked_at);
    toggleEmptyState(data.total_checks === 0);
    return data;
  }

  function toggleEmptyState(isEmpty) {
    $("empty-state").hidden = !isEmpty;
    $("dashboard-content").hidden = isEmpty;
    if (isEmpty) {
      $("empty-state-text").textContent = state.mode === "demo"
        ? "No sample data yet. Run python seed_demo_data.py --demo from a terminal, or switch to live data and run a check."
        : "No data yet. Click “Run a check now” or switch to sample data.";
    }
  }

  // --- Site grid ---

  function renderSiteGrid(sites) {
    const grid = $("site-grid");
    grid.innerHTML = "";
    Object.values(state.siteCharts).forEach((chart) => chart.destroy());
    state.siteCharts = {};

    sites.forEach((site) => {
      const known = site.checked_at != null;
      const up = site.is_up === 1;

      const card = document.createElement("div");
      card.className = "site-card";

      const head = document.createElement("div");
      head.className = "site-card-head";
      const urlEl = document.createElement("span");
      urlEl.className = "site-url";
      urlEl.textContent = site.url;
      const badge = document.createElement("span");
      badge.className = `status-pill ${!known ? "status-pending" : up ? "status-up" : "status-down"}`;
      badge.textContent = !known ? "PENDING" : up ? "UP" : "DOWN";
      head.append(urlEl, badge);

      const meta = document.createElement("div");
      meta.className = "site-meta";
      [
        fmtMs(site.response_ms),
        site.status_code != null ? `HTTP ${site.status_code}` : "",
        site.uptime_24h != null ? `${site.uptime_24h.toFixed(1)}% / 24h` : "",
      ].filter(Boolean).forEach((text) => {
        const span = document.createElement("span");
        span.textContent = text;
        meta.append(span);
      });

      const canvas = document.createElement("canvas");
      canvas.id = `sparkline-${site.id}`;

      card.append(head, meta, canvas);
      grid.append(card);
    });
  }

  async function loadSparklines(sites) {
    await Promise.all(sites.map(async (site) => {
      try {
        const data = await getJSON(`/api/sites/${site.id}/history?limit=20`);
        const canvas = $(`sparkline-${site.id}`);
        if (!canvas) return;
        const values = data.points.map((point) => point.response_ms);
        state.siteCharts[site.id] = new Chart(canvas.getContext("2d"), {
          type: "line",
          data: { labels: values.map((_, index) => index), datasets: [{
            data: values, borderColor: cssVar("--teal"), borderWidth: 1.5,
            pointRadius: 0, tension: .3, spanGaps: true,
          }] },
          options: {
            responsive: true, maintainAspectRatio: false, animation: false,
            plugins: { legend: { display: false }, tooltip: { enabled: false } },
            scales: { x: { display: false }, y: { display: false } },
          },
        });
      } catch { /* one site's sparkline failing should not block the rest */ }
    }));
  }

  function renderSiteManager(sites) {
    const list = $("site-manager-list");
    list.innerHTML = "";
    sites.forEach((site) => {
      const li = document.createElement("li");
      const span = document.createElement("span");
      span.textContent = site.url;
      const button = document.createElement("button");
      button.type = "button";
      button.textContent = "Remove";
      button.dataset.siteId = site.id;
      li.append(span, button);
      list.append(li);
    });
  }

  function populateHistorySelect(sites) {
    const select = $("history-site-select");
    const previous = select.value;
    select.innerHTML = "";
    sites.forEach((site) => {
      const option = document.createElement("option");
      option.value = String(site.id);
      option.textContent = site.url;
      select.append(option);
    });
    if (sites.some((site) => String(site.id) === previous)) select.value = previous;
  }

  async function loadSites() {
    const sites = await getJSON("/api/sites");
    renderSiteGrid(sites);
    renderSiteManager(sites);
    populateHistorySelect(sites);
    await loadSparklines(sites);
    if ($("history-site-select").value) await loadHistoryChart();
  }

  // --- Charts fed by aggregate endpoints ---

  function renderSiteBarChart(rows) {
    const measured = rows.filter((row) => row.avg_ms != null);
    upsertChart("sites", "chart-sites", {
      type: "bar",
      data: {
        labels: measured.map((row) => row.url.replace(/^https?:\/\//, "")),
        datasets: [{ label: "Avg response (ms)", data: measured.map((row) => row.avg_ms), backgroundColor: cssVar("--teal") }],
      },
      options: baseOptions({ indexAxis: "y", plugins: { legend: { display: false } } }),
    });
  }

  function renderHourlyChart(hours) {
    const byHour = new Map(hours.map((row) => [Number(row.hour), row.avg_ms]));
    const labels = Array.from({ length: 24 }, (_, hour) => `${String(hour).padStart(2, "0")}:00`);
    const data = Array.from({ length: 24 }, (_, hour) => (byHour.has(hour) ? byHour.get(hour) : null));
    let slowIndex = -1;
    let slowValue = -Infinity;
    data.forEach((value, index) => { if (value != null && value > slowValue) { slowValue = value; slowIndex = index; } });

    upsertChart("hourly", "chart-hourly", {
      type: "line",
      data: {
        labels,
        datasets: [{
          label: "Avg response (ms)", data, borderColor: cssVar("--teal"), tension: .3, spanGaps: true,
          pointBackgroundColor: data.map((_, index) => (index === slowIndex ? cssVar("--amber") : cssVar("--teal"))),
          pointRadius: data.map((_, index) => (index === slowIndex ? 6 : 3)),
        }],
      },
      options: baseOptions({ plugins: { legend: { display: false } } }),
    });
  }

  function renderStatusChart(rows) {
    const palette = [cssVar("--teal"), cssVar("--amber"), cssVar("--danger"), "#60A5FA", "#A78BFA", "#F472B6"];
    upsertChart("status", "chart-status", {
      type: "doughnut",
      data: {
        labels: rows.map((row) => (row.status_code == null ? "No response" : String(row.status_code))),
        datasets: [{ data: rows.map((row) => row.check_count), backgroundColor: rows.map((_, index) => palette[index % palette.length]) }],
      },
      options: baseOptions({ plugins: { legend: { position: "bottom", labels: { color: cssVar("--text-muted") } } } }, false),
    });
  }

  async function loadHistoryChart() {
    const siteId = $("history-site-select").value;
    if (!siteId) return;
    const hours = Number($("history-range-select").value);
    const data = await getJSON(`/api/sites/${siteId}/history?hours=${hours}`);
    upsertChart("history", "chart-history", {
      type: "line",
      data: {
        labels: data.points.map((point) => fmtTime(point.checked_at)),
        datasets: [{ label: data.url, data: data.points.map((point) => point.response_ms), borderColor: cssVar("--teal"), tension: .25, pointRadius: 2 }],
      },
      options: baseOptions({ plugins: { legend: { display: false } } }),
    });
  }

  function renderSlowestTable(rows) {
    const body = $("slowest-body");
    body.innerHTML = "";
    if (!rows.length) {
      body.append(emptyRow(2, "No completed HTTP requests."));
      return;
    }
    rows.forEach((row) => {
      body.append(makeRow([row.url, fmtMs(row.avg_ms)]));
    });
  }

  function renderFailuresTable(rows) {
    const body = $("failures-body");
    body.innerHTML = "";
    if (!rows.length) {
      body.append(emptyRow(4, "No failed checks."));
      return;
    }
    rows.forEach((row) => {
      body.append(makeRow([
        row.url, fmtTime(row.checked_at),
        row.status_code != null ? String(row.status_code) : "No HTTP response",
        row.error || "–",
      ]));
    });
  }

  function makeRow(cells) {
    const tr = document.createElement("tr");
    cells.forEach((text) => {
      const td = document.createElement("td");
      td.textContent = text;
      tr.append(td);
    });
    return tr;
  }

  function emptyRow(span, text) {
    const tr = document.createElement("tr");
    const td = document.createElement("td");
    td.colSpan = span;
    td.textContent = text;
    tr.append(td);
    return tr;
  }

  function renderFindings(lines) {
    const list = $("findings-list");
    list.innerHTML = "";
    lines.forEach((line) => {
      const li = document.createElement("li");
      li.textContent = line;
      list.append(li);
    });
  }

  async function loadSiteAverages() { renderSiteBarChart(await getJSON("/api/site-averages")); }
  async function loadSlowest() { renderSlowestTable(await getJSON("/api/slowest")); }
  async function loadFailures() { renderFailuresTable(await getJSON("/api/failures?limit=20")); }
  async function loadHourly() { renderHourlyChart(await getJSON("/api/hourly")); }
  async function loadStatusCodes() { renderStatusChart(await getJSON("/api/status-codes")); }
  async function loadFindings() { renderFindings((await getJSON("/api/findings")).lines); }

  async function loadAll() {
    try {
      await loadSummary();
      await Promise.all([
        loadSites(), loadSiteAverages(), loadSlowest(), loadFailures(), loadHourly(), loadStatusCodes(), loadFindings(),
      ]);
    } catch (error) {
      showToast(error.message || "Could not load dashboard data.");
    }
  }

  // --- Mode switching ---

  async function setMode(mode) {
    if (state.mode === mode) return true;
    try {
      await getJSON("/api/mode", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ mode }) });
      state.mode = mode;
      updateModeUI();
      await loadAll();
      return true;
    } catch (error) {
      showToast(error.message);
      return false;
    }
  }

  function updateModeUI() {
    $("mode-live").classList.toggle("pill-active", state.mode === "live");
    $("mode-demo").classList.toggle("pill-active", state.mode === "demo");
    $("simulate-failure-btn").hidden = state.mode !== "demo";
    $("check-now-btn").disabled = state.mode === "demo";
    $("check-now-btn").title = state.mode === "demo" ? "Switch to live data to run a check." : "";
    $("empty-switch-demo").textContent = state.mode === "demo" ? "Switch to live data" : "Switch to sample data";
  }

  // --- Run check now (Server-Sent Events over a POST request) ---

  async function runCheckNow(button) {
    $("progress-wrap").hidden = false;
    $("progress-fill").style.width = "0%";
    $("progress-log").innerHTML = "";
    $("progress-label").textContent = "Checking sites…";
    button.disabled = true;
    try {
      const response = await fetch("/api/check-now", { method: "POST" });
      if (!response.ok) {
        const body = await response.json().catch(() => ({}));
        throw new Error(body.detail || "Could not start the check.");
      }
      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";
      for (;;) {
        const { value, done } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        let separator;
        while ((separator = buffer.indexOf("\n\n")) >= 0) {
          handleSSEChunk(buffer.slice(0, separator));
          buffer = buffer.slice(separator + 2);
        }
      }
      $("progress-label").textContent = "Done.";
      await loadAll();
    } catch (error) {
      showToast(error.message);
    } finally {
      button.disabled = state.mode === "demo";
    }
  }

  function handleSSEChunk(chunk) {
    let eventType = "message";
    let payload = "";
    chunk.split("\n").forEach((line) => {
      if (line.startsWith("event:")) eventType = line.slice(6).trim();
      else if (line.startsWith("data:")) payload = line.slice(5).trim();
    });
    if (!payload) return;
    const data = JSON.parse(payload);

    if (eventType === "result") {
      $("progress-fill").style.width = `${Math.round((data.index / data.total) * 100)}%`;
      $("progress-label").textContent = `Checked ${data.index} of ${data.total}`;
      const li = document.createElement("li");
      const urlSpan = document.createElement("span");
      urlSpan.textContent = data.url;
      const stateSpan = document.createElement("span");
      stateSpan.textContent = data.is_up ? "UP" : "DOWN";
      stateSpan.style.color = data.is_up ? cssVar("--teal") : cssVar("--danger");
      li.append(urlSpan, stateSpan);
      $("progress-log").append(li);
    } else if (eventType === "error") {
      showToast(data);
    }
  }

  async function triggerHeroCheck() {
    $("dashboard").scrollIntoView({ behavior: reducedMotion() ? "auto" : "smooth" });
    if (state.mode === "demo" && !(await setMode("live"))) return;
    await runCheckNow($("check-now-btn"));
  }

  async function simulateFailure() {
    const button = $("simulate-failure-btn");
    button.disabled = true;
    try {
      const results = await getJSON("/api/demo/simulate-failure", { method: "POST" });
      showToast(`Recorded ${results.length} demo probes.`);
      await loadAll();
    } catch (error) {
      showToast(error.message);
    } finally {
      button.disabled = false;
    }
  }

  // --- Site manager ---

  async function handleAddSite(event) {
    event.preventDefault();
    const input = $("add-site-url");
    $("add-site-error").textContent = "";
    try {
      await getJSON("/api/sites", {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ url: input.value.trim() }),
      });
      input.value = "";
      showToast("Site added.");
      await loadSites();
    } catch (error) {
      $("add-site-error").textContent = error.message;
    }
  }

  async function handleRemoveSite(event) {
    const button = event.target.closest("button[data-site-id]");
    if (!button) return;
    try {
      await getJSON(`/api/sites/${button.dataset.siteId}`, { method: "DELETE" });
      showToast("Site removed.");
      await Promise.all([loadSites(), loadSummary()]);
    } catch (error) {
      showToast(error.message);
    }
  }

  // --- Theme and presentation mode ---

  function applyTheme(theme) {
    document.documentElement.dataset.theme = theme;
    localStorage.setItem("theme", theme);
    $("theme-toggle").setAttribute("aria-pressed", String(theme === "light"));
  }

  function bindEvents() {
    $("theme-toggle").addEventListener("click", () => {
      applyTheme(document.documentElement.dataset.theme === "light" ? "dark" : "light");
      loadAll();
    });
    $("presentation-toggle").addEventListener("click", () => {
      const active = document.body.classList.toggle("presentation-mode");
      $("presentation-toggle").setAttribute("aria-pressed", String(active));
    });
    $("mode-live").addEventListener("click", () => setMode("live"));
    $("mode-demo").addEventListener("click", () => setMode("demo"));
    $("check-now-btn").addEventListener("click", () => runCheckNow($("check-now-btn")));
    $("hero-check-btn").addEventListener("click", triggerHeroCheck);
    $("empty-run-check").addEventListener("click", triggerHeroCheck);
    $("empty-switch-demo").addEventListener("click", () => setMode(state.mode === "demo" ? "live" : "demo"));
    $("simulate-failure-btn").addEventListener("click", simulateFailure);
    $("auto-refresh-toggle").addEventListener("change", (event) => {
      clearInterval(state.autoRefreshTimer);
      if (event.target.checked) state.autoRefreshTimer = setInterval(loadAll, 30000);
    });
    $("add-site-form").addEventListener("submit", handleAddSite);
    $("site-manager-list").addEventListener("click", handleRemoveSite);
    $("history-site-select").addEventListener("change", loadHistoryChart);
    $("history-range-select").addEventListener("change", loadHistoryChart);
  }

  document.addEventListener("DOMContentLoaded", async () => {
    applyTheme(localStorage.getItem("theme") || "dark");
    bindEvents();
    try {
      state.mode = (await getJSON("/api/mode")).mode;
    } catch { /* default to live */ }
    updateModeUI();
    await loadAll();
  });
})();
