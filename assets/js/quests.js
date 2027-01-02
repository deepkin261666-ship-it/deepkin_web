/* The Quests page (0.17.0): filter chips (type, level band, flags), the place select and the search box narrow the
   table; each row shows the reader's own progress from the quest checklists (localStorage "dk-quest:<id>"). Sorting and
   the phone cards come from site.js. Without JS every quest is listed. */
(function () {
  "use strict";
  var table = document.getElementById("t-quests");
  if (!table) return;
  var es = document.documentElement.lang === "es";
  var rows = Array.prototype.slice.call(table.tBodies[0].rows);
  var q = document.getElementById("qx-q"), zone = document.getElementById("qx-zone");
  var out = document.getElementById("qx-n"), none = document.getElementById("qx-none");
  var state = { type: "", band: "", flags: {} };
  function done(tr) {
    try { return (JSON.parse(localStorage.getItem("dk-quest:" + tr.getAttribute("data-id")) || "[]") || []).length; } catch (e) { return 0; }
  }
  rows.forEach(function (tr) {
    var n = done(tr), of = +tr.getAttribute("data-steps"), cell = tr.querySelector(".qx-me");
    tr.setAttribute("data-done", n >= of ? "1" : "0");
    if (n) {
      cell.setAttribute("data-v", String(n / of));
      cell.querySelector(".qx-prog").textContent = n >= of ? (es ? "✓ Hecha" : "✓ Done") : n + " / " + of;
      if (n >= of) tr.classList.add("qx-done");
    }
  });
  function run() {
    var text = (q.value || "").trim().toLowerCase(), z = zone.value, shown = 0;
    rows.forEach(function (tr) {
      var ok = (!state.type || tr.getAttribute("data-type") === state.type) &&
        (!state.band || tr.getAttribute("data-band") === state.band) &&
        (!z || tr.getAttribute("data-zone") === z) &&
        (!state.flags.rep || tr.getAttribute("data-rep") === "1") &&
        (!state.flags.unl || tr.getAttribute("data-unl") === "1") &&
        (!state.flags.gear || tr.getAttribute("data-gear") === "1") &&
        (!state.flags.todo || tr.getAttribute("data-done") !== "1") &&
        (!text || tr.getAttribute("data-q").indexOf(text) > -1 || tr.textContent.toLowerCase().indexOf(text) > -1);
      tr.hidden = !ok;
      if (ok) shown++;
    });
    out.textContent = shown + (es ? (shown === 1 ? " misión" : " misiones") : (shown === 1 ? " quest" : " quests"));
    none.hidden = shown > 0;
  }
  Array.prototype.forEach.call(document.querySelectorAll("#qx-tools .chip"), function (b) {
    b.addEventListener("click", function () {
      var grp = b.hasAttribute("data-type") ? "type" : b.hasAttribute("data-band") ? "band" : "flag";
      if (grp === "flag") {
        var f = b.getAttribute("data-flag"), on = b.getAttribute("aria-pressed") !== "true";
        state.flags[f] = on;
        b.setAttribute("aria-pressed", on ? "true" : "false");
      } else {
        state[grp] = b.getAttribute("data-" + grp);
        Array.prototype.forEach.call(document.querySelectorAll("#qx-tools [data-" + grp + "]"), function (o) {
          o.setAttribute("aria-pressed", o === b ? "true" : "false");
        });
      }
      run();
    });
  });
  document.getElementById("qx-clear").addEventListener("click", function () {
    state = { type: "", band: "", flags: {} };
    q.value = ""; zone.value = "";
    Array.prototype.forEach.call(document.querySelectorAll("#qx-tools .chip"), function (o) {
      var first = (o.hasAttribute("data-type") && !o.getAttribute("data-type")) || (o.hasAttribute("data-band") && !o.getAttribute("data-band"));
      o.setAttribute("aria-pressed", first ? "true" : "false");
    });
    run();
  });
  q.addEventListener("input", run);
  zone.addEventListener("change", run);
  var m = /[?&]q=([^&]+)/.exec(location.search);
  if (m) q.value = decodeURIComponent(m[1].replace(/\+/g, " "));
  run();
})();
