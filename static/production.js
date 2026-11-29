const dateTime = new Intl.DateTimeFormat(undefined, { dateStyle: "medium", timeStyle: "short" });
for (const time of document.querySelectorAll("time[datetime]")) {
  time.textContent = dateTime.format(new Date(time.dateTime));
}

const production = document.querySelector("#production");
if (production) {
  const active = new Set(["queued", "retrying", "running"]);
  const done = new Set(["cached", "completed", "skipped"]);
  const labels = { pending: "Pending", queued: "Queued", running: "Running", retrying: "Retrying",
    cached: "Cached", completed: "Completed", waiting_for_review: "Waiting for review", skipped: "Skipped",
    failed: "Failed", interrupted: "Interrupted", cancelled: "Stopped" };
  const meter = document.querySelector("#progress");
  const units = document.querySelector("#units");
  const timer = document.querySelector("#elapsed");
  const connection = document.querySelector("#connection");
  const copy = document.querySelector("#copy-diagnostics");
  const diagnostics = document.querySelector("#diagnostics");
  let latest = null;
  let disconnected = false;

  function elapsed() {
    if (!latest?.started_at || !active.has(latest.status)) return;
    const end = disconnected ? new Date(latest.updated_at).getTime() : Date.now();
    const seconds = Math.max(0, Math.floor((end - new Date(latest.started_at).getTime()) / 1000));
    timer.textContent = "Elapsed " + Math.floor(seconds / 60) + "m " + seconds % 60 + "s";
  }

  async function refresh() {
    try {
      const response = await fetch(production.dataset.stateUrl, { cache: "no-store" });
      if (!response.ok) throw new Error("State unavailable");
      const state = await response.json();
      latest = state;
      disconnected = false;
      if (active.has(production.dataset.status) && !active.has(state.status)) {
        location.reload();
        return;
      }
      const row = state.stages[state.stage] || {};
      const live = active.has(state.status);
      const status = document.querySelector("#run-status");
      status.dataset.state = state.status;
      if (status.textContent !== labels[state.status]) status.textContent = labels[state.status];
      meter.hidden = !live;
      if (Number.isInteger(row.total_units) && row.total_units > 0) {
        meter.max = row.total_units;
        meter.value = row.completed_units;
        units.textContent = row.completed_units + " / " + row.total_units +
          (state.stage === "images" ? " illustrations saved" : row.operation === "Encoding video" ? " frames encoded" : " items");
        if (row.cache_hits) units.textContent += " · " + row.cache_hits + " cached";
      } else {
        meter.removeAttribute("value");
        units.textContent = "";
      }
      const current = document.querySelector("[data-stage='" + state.stage + "'] > span");
      if (live) {
        document.querySelector("#current-stage").textContent = current?.textContent || "Waiting for the local worker";
        document.querySelector("#operation").textContent = state.stop_requested ? "Stopping at the next safe boundary…" :
          [row.operation || state.next_action, row.current_item_id].filter(Boolean).join(" · ");
      }
      for (const [key, item] of Object.entries(state.stages)) {
        const element = document.querySelector("[data-stage='" + key + "'] .status");
        if (element) {
          element.dataset.state = item.status;
          element.textContent = labels[item.status];
        }
      }
      const total = Object.values(state.stages);
      document.querySelector("#stage-count").textContent = total.filter(item => done.has(item.status)).length +
        " of " + total.length + " resolved";
      connection.textContent = live ? "Confirmed " + dateTime.format(new Date(row.last_confirmed_at || state.updated_at)) : "";
      diagnostics.textContent = JSON.stringify({ status: state.status, stage: state.stage, run_id: state.run_id,
        error: state.error, history: state.history, current: row }, null, 2);
      elapsed();
      if (!live) return;
    } catch {
      disconnected = true;
      const status = latest?.updated_at;
      const msg = "Connection lost." + (status ? " Last confirmed " + dateTime.format(new Date(status)) : "");
      if (connection.textContent !== msg) connection.textContent = msg;
    }
    window.setTimeout(refresh, 1350);
  }

  copy?.addEventListener("click", async () => {
    const status = document.querySelector("#copy-result");
    try {
      await navigator.clipboard.writeText(diagnostics.textContent);
      status.textContent = "Copied.";
    } catch {
      const selection = window.getSelection();
      selection.selectAllChildren(diagnostics);
      status.textContent = "Diagnostics selected. Press Ctrl+C to copy.";
    }
  });
  if (active.has(production.dataset.status)) {
    refresh();
    window.setInterval(elapsed, 1000);
  }
}

const ticketForm = document.querySelector("#new-project");
if (ticketForm) {
  let dirty = false;
  ticketForm.addEventListener("input", () => { dirty = true; });
  window.addEventListener("beforeunload", event => {
    if (dirty) event.preventDefault();
  });
  ticketForm.addEventListener("submit", () => { dirty = false; });
}
