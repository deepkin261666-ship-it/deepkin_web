/* The growth guide (0.17.0): one step at a time. A choice adds the next step to the reader's path and may set a
   variable (style, company, focus) that picks which gear and tips show. The path is kept in this browser
   (localStorage "dk-guide"); the trail goes back to any earlier step, "Back" undoes one choice, "Start over" clears
   it. Without JS every step is on the page and the choices are anchor links. */
(function () {
  "use strict";
  var root = document.getElementById("guide");
  if (!root) return;
  var KEY = "dk-guide";
  var steps = {};
  Array.prototype.forEach.call(root.querySelectorAll(".gd-step"), function (s) { steps[s.getAttribute("data-step")] = s; });
  var trail = document.getElementById("gd-trail"), bar = document.getElementById("gd-bar");
  var state = null;
  try { state = JSON.parse(localStorage.getItem(KEY) || "null"); } catch (e) { state = null; }
  if (!state || !state.path || !state.path.length || !state.path.every(function (id) { return steps[id]; })) {
    state = { path: [root.getAttribute("data-start")], vars: {} };
  }
  // ?style=melee (the home page's style cards): start with that style picked, at the first hunts.
  var pick = /[?&]style=(melee|firearms|tech)/.exec(location.search);
  if (pick && steps.first) state = { path: [root.getAttribute("data-start"), "first"], vars: { style: pick[1] } };
  function save() { try { localStorage.setItem(KEY, JSON.stringify(state)); } catch (e) {} }
  function title(id) { return steps[id].querySelector("h2").textContent; }
  function paint(scroll) {
    var cur = state.path[state.path.length - 1];
    root.classList.add("gd-live");
    Object.keys(steps).forEach(function (id) { steps[id].hidden = id !== cur; });
    var s = steps[cur];
    Array.prototype.forEach.call(s.querySelectorAll(".gd-style"), function (g) {
      g.hidden = !!state.vars.style && g.getAttribute("data-style") !== state.vars.style;
    });
    Array.prototype.forEach.call(s.querySelectorAll(".gd-comp"), function (p) {
      p.hidden = !!state.vars.company && p.getAttribute("data-company") !== state.vars.company;
    });
    trail.innerHTML = "";
    state.path.forEach(function (id, i) {
      var b = document.createElement(i === state.path.length - 1 ? "span" : "button");
      b.textContent = title(id);
      if (b.tagName === "BUTTON") {
        b.type = "button";
        b.addEventListener("click", function () { state.path = state.path.slice(0, i + 1); save(); paint(true); });
      } else b.setAttribute("aria-current", "step");
      trail.appendChild(b);
    });
    trail.hidden = false;
    bar.hidden = false;
    bar.hidden = state.path.length < 2;
    if (scroll) root.scrollIntoView({ behavior: window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth", block: "start" });
  }
  root.addEventListener("click", function (ev) {
    var a = ev.target.closest && ev.target.closest(".gd-choice");
    if (!a) return;
    ev.preventDefault();
    (a.getAttribute("data-set") || "").split(",").forEach(function (kv) {
      if (!kv) return;
      var p = kv.split("=");
      state.vars[p[0]] = p[1];
    });
    state.path.push(a.getAttribute("data-go"));
    save();
    paint(true);
  });
  document.getElementById("gd-back").addEventListener("click", function () {
    if (state.path.length > 1) { state.path.pop(); save(); paint(true); }
  });
  document.getElementById("gd-restart").addEventListener("click", function () {
    state = { path: [root.getAttribute("data-start")], vars: {} };
    save();
    paint(true);
  });
  paint(false);
})();
