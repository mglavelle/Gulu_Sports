// Gulu Sports — small progressive enhancements. Everything works without JS.
(function () {
  "use strict";

  // Confidence points: picking a value another game already has swaps the two.
  const form = document.querySelector("form[data-confidence]");
  if (form) {
    const selects = () => Array.from(form.querySelectorAll("select.conf-select"));
    selects().forEach((sel) => {
      sel.dataset.prev = sel.value;
      sel.addEventListener("change", () => {
        const val = sel.value;
        if (val) {
          const other = selects().find((s) => s !== sel && s.value === val);
          if (other) {
            other.value = sel.dataset.prev || "";
            other.dataset.prev = other.value;
            flash(other);
            const live = document.getElementById("live");
            if (live) live.textContent = "Swapped: " + other.getAttribute("aria-label").replace("Points for ", "") + " now has " + (other.value || "no") + " points.";
          }
        }
        sel.dataset.prev = sel.value;
        markDirty();
        refreshCounts();
      });
    });

    // Auto-fill: favorites by spread, most confidence on the biggest spreads.
    const auto = document.getElementById("autofill");
    if (auto) {
      auto.addEventListener("click", () => {
        const rows = Array.from(form.querySelectorAll(".pick[data-open]"));
        const free = JSON.parse(form.dataset.free || "[]").sort((a, b) => b - a);
        rows.sort((a, b) => Math.abs(+b.dataset.spread || 0) - Math.abs(+a.dataset.spread || 0));
        rows.forEach((row, i) => {
          const spread = row.dataset.spread === "" ? null : +row.dataset.spread;
          const side = spread === null ? "home" : spread <= 0 ? "home" : "away";
          const radio = row.querySelector(`input[type=radio][value=${side}]`);
          if (radio && !row.querySelector("input[type=radio]:checked")) radio.checked = true;
          const sel = row.querySelector("select.conf-select");
          if (sel && free[i] !== undefined) { sel.value = String(free[i]); sel.dataset.prev = sel.value; }
        });
        markDirty();
        refreshCounts();
      });
    }

    const clear = document.getElementById("clearpicks");
    if (clear) {
      clear.addEventListener("click", () => {
        form.querySelectorAll(".pick[data-open]").forEach((row) => {
          row.querySelectorAll("input[type=radio]").forEach((r) => (r.checked = false));
          const sel = row.querySelector("select.conf-select");
          if (sel) { sel.value = ""; sel.dataset.prev = ""; }
        });
        markDirty();
        refreshCounts();
      });
    }

    form.addEventListener("change", (e) => { if (e.target.type === "radio") { markDirty(); refreshCounts(); } });
    form.addEventListener("submit", () => { dirty = false; });
  }

  let dirty = false;
  function markDirty() {
    dirty = true;
    const s = document.getElementById("savestate");
    if (s) s.textContent = "Unsaved changes";
  }
  window.addEventListener("beforeunload", (e) => { if (dirty) { e.preventDefault(); e.returnValue = ""; } });

  // Points budget: chips spend down as confidence values are assigned.
  const chips = document.getElementById("budget-chips");
  const openSelects = () => Array.from(document.querySelectorAll("select.conf-select"));
  const lockedUsed = chips ? (+chips.dataset.used - openSelects().filter((s) => s.value).length) : 0;
  function refreshBudget() {
    if (!chips) return;
    const total = +chips.dataset.total;
    const used = lockedUsed + openSelects().filter((s) => s.value).length;
    Array.from(chips.children).forEach((c, i) => c.classList.toggle("spent", i < used));
    const left = document.getElementById("budget-left");
    if (left) left.textContent = String(total - used);
  }

  function refreshCounts() {
    refreshBudget();
    const el = document.getElementById("pickcount");
    if (!el || !form) return;
    const rows = Array.from(form.querySelectorAll(".pick"));
    const done = rows.filter((r) => r.querySelector("input[type=radio]:checked") || r.dataset.lockedPick).length;
    el.textContent = `${done}/${rows.length} picked`;
  }
  refreshCounts();

  function flash(el) {
    const gold = getComputedStyle(document.documentElement).getPropertyValue("--gold").trim() || "#f2b632";
    el.animate([{ boxShadow: "0 0 0 4px " + gold }, { boxShadow: "0 0 0 0 transparent" }], { duration: 900, easing: "cubic-bezier(.16, 1, .3, 1)" });
  }

  // Countdown timers: <span data-countdown="ISO">
  function tick() {
    document.querySelectorAll("[data-countdown]").forEach((el) => {
      const ms = new Date(el.dataset.countdown) - new Date();
      if (ms <= 0) { el.textContent = "locked"; return; }
      const d = Math.floor(ms / 864e5), h = Math.floor(ms / 36e5) % 24, m = Math.floor(ms / 6e4) % 60, s = Math.floor(ms / 1e3) % 60;
      el.textContent = d > 0 ? `${d}d ${h}h ${m}m` : h > 0 ? `${h}h ${m}m` : `${m}m ${s}s`;
    });
  }
  tick();
  setInterval(tick, 1000);

  // Pages with live games refresh themselves (unless you're mid-edit).
  const live = document.body.dataset.refresh;
  if (live) setInterval(() => { if (!dirty && document.visibilityState === "visible") location.reload(); }, +live * 1000);

  // Signature motion: pennants unfurl once, left to right. They're fully visible without this.
  if (!window.matchMedia("(prefers-reduced-motion: reduce)").matches && Element.prototype.animate) {
    document.querySelectorAll(".pennant .flag").forEach((flag, i) => {
      flag.animate(
        [{ clipPath: "polygon(0 0, 0 50%, 0 100%)" },
         { clipPath: "polygon(0 0, 100% 50%, 0 100%)" }],
        { duration: 900, delay: i * 70, easing: "cubic-bezier(.16, 1, .3, 1)", fill: "backwards" }
      );
    });
  }

  // Slate picker
  document.querySelectorAll("select[data-nav]").forEach((s) => s.addEventListener("change", () => (location.href = s.value)));

  // Confirm dangerous buttons
  document.querySelectorAll("[data-confirm]").forEach((b) =>
    b.addEventListener("click", (e) => { if (!confirm(b.dataset.confirm)) e.preventDefault(); })
  );
})();
