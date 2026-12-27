/* DEEPKIN — the news page's RX-1 radio (0.12.0). A small take on the game's WAYFARER RADIO app: a waterfall with the
   LOCAL carriers, a dial you drag (mouse, touch) or step with the arrow keys, a signal meter and a scope whose static
   falls as you near a station, and a LOCK after holding the needle on one for about a second, which types out a line
   of its broadcast. Stations, frequencies and lines come from the game's data/wayfarer/radio.json (build.py writes them
   into the page). Sound is off until the visitor turns it on. No libraries. */
(function () {
  "use strict";
  var reduce = window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches;
  var HEAR = 0.3;     // MHz: how wide a carrier sounds on the dial (Gaussian width)
  var WINDOW = 0.12;  // MHz: the lock window around a carrier (wider than the game's 0.05, for fingers)
  var HOLD = 1.0;     // s: hold the needle there this long to lock

  document.querySelectorAll("[data-radio]").forEach(function (root) {
    try { init(root); } catch (err) { /* the card keeps its text if the demo cannot start */ }
  });

  function init(root) {
    var D = JSON.parse(root.querySelector(".rx-data").textContent);
    var lo = D.lo, hi = D.hi, span = hi - lo, ST = D.stations, ui = D.ui;
    var fall = root.querySelector(".rx-fall"), fx = fall.getContext("2d");
    var scope = root.querySelector(".rx-scope"), sx = scope.getContext("2d");
    var dialEl = root.querySelector(".rx-dial"), dial = dialEl.querySelector("canvas"), dx = dial.getContext("2d");
    var freqEl = root.querySelector(".rx-freq"), log = root.querySelector(".rx-log"), snd = root.querySelector(".rx-snd");
    var bars = root.querySelectorAll(".rx-meter i");
    var W = fall.width, H = fall.height;
    var freq = D.start, sig = 0, near = null, lockT = 0, locked = null, state = "hint", lineIx = {};
    var typer = null, visible = true, running = false, last = 0, acc = 0, phase = 0, dragging = false, pending = 0;

    var clamp = function (v) { return Math.max(lo, Math.min(hi, v)); };
    var fmt = function (v) { return v.toFixed(2); };

    // --- signal --------------------------------------------------------------------------------------------------
    function measure() {
      var best = null, k = 0;
      for (var i = 0; i < ST.length; i++) {
        var d = (freq - ST[i].f) / HEAR, v = ST[i].s * Math.exp(-d * d);
        if (v > k) { k = v; best = ST[i]; }
      }
      sig = k; near = best;
    }

    // --- waterfall: one new row on top, the rest slides down --------------------------------------------------------
    function row() {
      fx.drawImage(fall, 0, 0, W, H - 1, 0, 1, W, H - 1);
      var line = fx.createImageData(W, 1), px = span / W;
      for (var x = 0; x < W; x++) {
        var v = lo + (x + 0.5) * px, l = Math.pow(Math.random(), 3) * 0.32;
        for (var i = 0; i < ST.length; i++) {
          var s = ST[i], d = (v - s.f - Math.sin(phase * 0.08 + i * 1.7) * 0.05) / (px * 1.3), weak = s.s < 0.45 && Math.random() < 0.35 ? 0.25 : 1;
          l += s.s * weak * Math.exp(-d * d) * (0.6 + Math.random() * 0.4);
        }
        l = Math.min(1, l);
        var j = x * 4;
        line.data[j] = 255 * l; line.data[j + 1] = 168 * l; line.data[j + 2] = 64 * l * l; line.data[j + 3] = 255;
      }
      fx.putImageData(line, 0, 0);
    }

    // --- scope: static when far, a clean carrier when close ---------------------------------------------------------
    function drawScope() {
      var w = scope.width, h = scope.height, noise = 1 - Math.min(1, sig * 1.35), amp = Math.min(1, sig * 1.2);
      sx.fillStyle = "#050302"; sx.fillRect(0, 0, w, h);
      sx.strokeStyle = locked ? "#ffc266" : "#d39a4b"; sx.lineWidth = 1; sx.beginPath();
      for (var x = 0; x <= w; x += 2) {
        var y = h / 2 + ((Math.random() - 0.5) * noise * 1.6 + Math.sin(phase + x * (locked ? 0.35 : 0.18)) * amp * 0.7) * h / 2 * 0.9;
        if (x === 0) sx.moveTo(x, y); else sx.lineTo(x, y);
      }
      sx.stroke();
    }

    // --- dial ----------------------------------------------------------------------------------------------------
    function fitDial() {
      var r = window.devicePixelRatio || 1, cw = Math.max(200, Math.round(dialEl.clientWidth * r)), ch = Math.round(52 * r);
      if (dial.width !== cw || dial.height !== ch) { dial.width = cw; dial.height = ch; }
    }
    function drawDial() {
      var r = window.devicePixelRatio || 1, w = dial.width, h = dial.height, toX = function (v) { return (v - lo) / span * w; };
      dx.clearRect(0, 0, w, h);
      dx.strokeStyle = "#6b4a1c"; dx.fillStyle = "#9a7338"; dx.lineWidth = r;
      dx.font = Math.round(11 * r) + "px 'IBM Plex Mono', ui-monospace, monospace";
      dx.beginPath(); dx.moveTo(0, h * 0.42); dx.lineTo(w, h * 0.42); dx.stroke();
      var step = w / r < 480 ? 4 : 2;
      for (var v = Math.ceil(lo * 2) / 2; v <= hi + 1e-6; v += 0.5) {
        var x = toX(v), big = Math.abs(v - Math.round(v)) < 1e-6 && Math.round(v) % step === 0;
        dx.beginPath(); dx.moveTo(x, h * 0.42 - (big ? 8 : 3) * r); dx.lineTo(x, h * 0.42 + (big ? 8 : 3) * r); dx.stroke();
        if (big) { var t = String(Math.round(v)), tw = dx.measureText(t).width; dx.fillText(t, Math.min(w - tw - 2, Math.max(2, x - tw / 2)), h - 4 * r); }
      }
      for (var i = 0; i < ST.length; i++) {
        var cx = toX(ST[i].f);
        dx.fillStyle = "rgba(255,176,64," + (0.25 + ST[i].s * 0.6) + ")";
        dx.fillRect(cx - 2 * r, 2 * r, 4 * r, 7 * r);
      }
      var nx = toX(freq);
      if (locked) {
        dx.strokeStyle = "#ffc266"; dx.lineWidth = r;
        var bx = toX(locked.f), bw = WINDOW / span * w;
        dx.strokeRect(bx - bw, 1 * r, bw * 2, h * 0.42 + 8 * r);
      }
      dx.strokeStyle = "#ffb347"; dx.lineWidth = 3 * r; dx.shadowColor = "#ffb347"; dx.shadowBlur = 10 * r;
      dx.beginPath(); dx.moveTo(nx, 1 * r); dx.lineTo(nx, h - 16 * r); dx.stroke(); dx.shadowBlur = 0;
    }

    // --- readouts, lock and the RX log ---------------------------------------------------------------------------
    var shownFreq = "";
    function readouts() {
      var f = fmt(freq);
      if (f !== shownFreq) {
        shownFreq = f; freqEl.textContent = f;
        dialEl.setAttribute("aria-valuenow", f); dialEl.setAttribute("aria-valuetext", f + " MHz");
      }
      var n = Math.round(sig * bars.length);
      for (var i = 0; i < bars.length; i++) bars[i].className = i < n ? (i >= bars.length - 2 ? "hot" : "on") : "";
    }
    function say(text, typed) {
      clearInterval(typer);
      if (!typed || reduce) { log.textContent = text; return; }
      var head = text.split("\n")[0] + "\n", body = text.slice(head.length), i = 0;
      log.textContent = head;
      typer = setInterval(function () { i += 2; log.textContent = head + body.slice(0, i); if (i >= body.length) clearInterval(typer); }, 28);
    }
    function lockState(dt) {
      var inWin = near && Math.abs(freq - near.f) <= WINDOW && sig >= 0.2;
      if (locked && (!inWin || near !== locked)) { locked = null; }
      if (!locked && inWin) {
        lockT += dt;
        if (lockT >= HOLD) {
          locked = near; lockT = 0;
          var k = lineIx[near.f] || 0; lineIx[near.f] = (k + 1) % near.lines.length;
          state = "lock";
          say("› " + ui.lock + " " + fmt(near.f) + " · " + near.name + "\n" + near.lines[k], true);
        }
      } else if (!inWin) { lockT = 0; }
      if (!locked && state !== "hint") {
        var s2 = sig > 0.08 ? "search" : "noise";
        if (s2 !== state) { state = s2; say(ui[s2], false); }
      }
      pending = !locked && inWin;
    }

    // --- loop: runs while the card is on screen (with reduced motion only while something is changing) ---------------
    function frame(t) {
      var dt = Math.min(0.1, (t - last) / 1000); last = t;
      measure(); lockState(dt); readouts(); audio();
      if (!reduce) {
        acc += dt; phase += dt * 9;
        if (acc > 0.08) { acc = 0; row(); }
        drawScope();
      }
      drawDial();
      if (visible && (!reduce || pending || dragging)) { requestAnimationFrame(frame); } else { running = false; if (reduce) drawScope(); }
    }
    function kick() {
      if (running || !visible) return;
      running = true; last = performance.now(); requestAnimationFrame(frame);
    }
    function moved() {
      if (state === "hint") state = "moved";
      kick();
      if (reduce) { measure(); readouts(); drawScope(); drawDial(); }
    }

    // --- input -------------------------------------------------------------------------------------------------
    function setFromX(cx) {
      var r = dialEl.getBoundingClientRect();
      freq = clamp(lo + (cx - r.left) / r.width * span);
      moved();
    }
    dialEl.addEventListener("pointerdown", function (ev) {
      dragging = true; try { dialEl.setPointerCapture(ev.pointerId); } catch (e2) { /* old browsers */ }
      setFromX(ev.clientX);
    });
    dialEl.addEventListener("pointermove", function (ev) { if (dragging) setFromX(ev.clientX); });
    ["pointerup", "pointercancel", "lostpointercapture"].forEach(function (k) { dialEl.addEventListener(k, function () { dragging = false; kick(); }); });
    dialEl.addEventListener("keydown", function (ev) {
      var step = ev.shiftKey ? 0.01 : 0.1, k = ev.key;
      if (k === "ArrowRight" || k === "ArrowUp") freq = clamp(freq + step);
      else if (k === "ArrowLeft" || k === "ArrowDown") freq = clamp(freq - step);
      else if (k === "PageUp") freq = clamp(freq + 1);
      else if (k === "PageDown") freq = clamp(freq - 1);
      else if (k === "Home") freq = lo;
      else if (k === "End") freq = hi;
      else return;
      ev.preventDefault(); moved();
    });
    fall.addEventListener("click", function (ev) {
      var r = fall.getBoundingClientRect(), v = lo + (ev.clientX - r.left) / r.width * span, best = null, bd = 1e9;
      for (var i = 0; i < ST.length; i++) { var d = Math.abs(ST[i].f - v); if (d < bd) { bd = d; best = ST[i]; } }
      if (best && bd < 1.5) { freq = clamp(best.f + (Math.random() - 0.5) * WINDOW); moved(); }
    });

    // --- optional sound: static that thins out near a carrier, a whistle that falls in pitch, off by default ------------
    var ac = null, noiseG = null, tone = null, toneG = null, soundOn = false;
    function audioStart() {
      var AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return false;
      if (!ac) {
        ac = new AC();
        var len = ac.sampleRate * 2, buf = ac.createBuffer(1, len, ac.sampleRate), ch = buf.getChannelData(0);
        for (var i = 0; i < len; i++) ch[i] = Math.random() * 2 - 1;
        var src = ac.createBufferSource(); src.buffer = buf; src.loop = true;
        var bp = ac.createBiquadFilter(); bp.type = "bandpass"; bp.frequency.value = 1800; bp.Q.value = 0.6;
        noiseG = ac.createGain(); noiseG.gain.value = 0;
        src.connect(bp); bp.connect(noiseG); noiseG.connect(ac.destination); src.start();
        tone = ac.createOscillator(); tone.type = "sine"; tone.frequency.value = 800;
        toneG = ac.createGain(); toneG.gain.value = 0;
        tone.connect(toneG); toneG.connect(ac.destination); tone.start();
      }
      if (ac.state === "suspended") ac.resume();
      return true;
    }
    function audio() {
      if (!ac || !soundOn) return;
      var t = ac.currentTime, d = near ? Math.abs(freq - near.f) : 9;
      noiseG.gain.setTargetAtTime(0.06 * (1 - Math.min(1, sig * 1.3)) + 0.004, t, 0.05);
      if (locked) {
        var beep = locked.kind === "tone" || locked.kind === "numbers";
        tone.frequency.setTargetAtTime(beep ? 1000 : 220 + 60 * Math.sin(t * 7), t, 0.02);
        toneG.gain.setTargetAtTime(beep ? (Math.floor(t * 2.5) % 3 < 2 ? 0.03 : 0) : 0.012, t, 0.01);
      } else if (d < 1) {
        tone.frequency.setTargetAtTime(120 + d * 2600, t, 0.03);
        toneG.gain.setTargetAtTime(0.02 * sig, t, 0.05);
      } else {
        toneG.gain.setTargetAtTime(0, t, 0.05);
      }
    }
    snd.addEventListener("click", function () {
      soundOn = !soundOn;
      if (soundOn && !audioStart()) soundOn = false;
      if (!soundOn && ac) { noiseG.gain.setTargetAtTime(0, ac.currentTime, 0.02); toneG.gain.setTargetAtTime(0, ac.currentTime, 0.02); setTimeout(function () { if (!soundOn && ac) ac.suspend(); }, 120); }
      snd.textContent = soundOn ? ui.on : ui.off;
      snd.setAttribute("aria-pressed", soundOn ? "true" : "false");
      if (soundOn) { kick(); if (reduce) audio(); }
    });

    // --- start ---------------------------------------------------------------------------------------------------
    fx.fillStyle = "#000"; fx.fillRect(0, 0, W, H);
    for (var i = 0; i < H; i++) row();
    fitDial(); measure(); readouts(); drawScope(); drawDial();
    if (window.ResizeObserver) new ResizeObserver(function () { fitDial(); drawDial(); }).observe(dialEl);
    else window.addEventListener("resize", function () { fitDial(); drawDial(); });
    if (window.IntersectionObserver) {
      new IntersectionObserver(function (es) {
        visible = es[0].isIntersecting;
        if (visible && !reduce) kick();
      }).observe(root);
    } else if (!reduce) { kick(); }
  }
})();
