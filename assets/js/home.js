/* Home descent (0.17.0): a scrollytelling stage. The picture of the step in view fills a sticky stage behind the text
   and the gauge shows its depth. Pictures load one step ahead. Without JS, or with reduced motion, each step shows its
   own picture above its line (the static, stacked version). */
(function () {
  "use strict";
  var root = document.getElementById("descent");
  if (!root || !("IntersectionObserver" in window)) return;
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  var steps = Array.prototype.slice.call(root.querySelectorAll(".dsc-step"));
  var box = root.querySelector(".dsc-imgs"), val = root.querySelector(".dsc-val"), fill = root.querySelector(".dsc-line i");
  var small = window.matchMedia("(max-width: 720px)").matches;
  var figs = steps.map(function (st) {
    var f = document.createElement("div");
    f.className = "dsc-img";
    f.setAttribute("data-src", st.getAttribute(small ? "data-img-s" : "data-img"));
    box.appendChild(f);
    return f;
  });
  function load(i) {
    var f = figs[i];
    if (!f || f.style.backgroundImage) return;
    f.style.backgroundImage = "url(" + f.getAttribute("data-src") + ")";
  }
  root.classList.add("dsc-live");
  var cur = -1;
  function show(i) {
    if (i === cur) return;
    cur = i;
    load(i); load(i + 1);
    figs.forEach(function (f, k) { f.classList.toggle("is-on", k === i); });
    steps.forEach(function (s, k) { s.classList.toggle("is-on", k === i); });
    val.textContent = steps[i].getAttribute("data-depth");
    fill.style.height = (100 * (i + 1) / steps.length) + "%";
  }
  show(0);
  var io = new IntersectionObserver(function (es) {
    es.forEach(function (en) { if (en.isIntersecting) show(+en.target.getAttribute("data-i")); });
  }, { rootMargin: "-45% 0px -45% 0px" });
  steps.forEach(function (s) { io.observe(s); });
})();
