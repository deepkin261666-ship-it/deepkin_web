/* DEEPKIN — wiki: skill calculator (2026-12-27). The same model as src/skills_page.py (dps, kill, hit, xp_seconds),
   which mirrors the game's server (RpgRules.outgoing_damage, the WeaponSkills perks, AmmoEffects poison,
   ExecutionRules). The build runs compute() in node and asserts it agrees with the Python. No dependencies. */
(function (root) {
  "use strict";

  function roundi(x) { return x >= 0 ? Math.floor(x + 0.5) : -Math.floor(-x + 0.5); }

  function hit(K, w, skill, level, bonus) {
    var factor = 1 + K.skillStep * (Math.max(skill, 1) - 1) + K.levelStep * (Math.max(level, 1) - 1);
    var scale = factor * w.ammo * 1 * (1 + bonus);
    return Math.max(1, roundi(w.base * 1 * 1 * scale));
  }

  function perk(K, w, i, m) {
    switch (w.fam) {
      case "skill.edge": return K.heatStep * (w.fuel ? K.heatMax : (w.itv <= K.heatWindow ? Math.min(i + 1, K.heatMax) : 1));
      case "skill.firearms": return K.supStep * (w.itv <= K.supWindow ? Math.min(i + 1, K.supMax) : 1);
      case "skill.precision": return K.precision;
      case "skill.tech": return K.overcharge;
      case "skill.blades": return i % 2 === 0 ? K.ambush : 0;
      case "skill.blunt": return m && m.elite ? w.crush : 0;
    }
    return 0;
  }

  function dps(K, w, skill, level, m) {
    var avg = w.fam === "skill.blades"
      ? K.ambushUptime * hit(K, w, skill, level, K.ambush) + (1 - K.ambushUptime) * hit(K, w, skill, level, 0)
      : hit(K, w, skill, level, perk(K, w, 99, m));
    return avg / w.itv + w.ps;
  }

  function kill(K, w, skill, level, m) {
    var hpMax = m.hp, hp = hpMax, itv = Math.round(w.itv * 1000), psecMs = Math.round(w.psec * 1000);
    var execute = w.fam === "skill.blades" && w.type === "melee" && m.humanoid;
    var hits = 0, tHit = 0, tick = null, until = -1;
    for (var n = 0; n < 100000; n++) {
      if (tick !== null && tick < tHit && tick <= until) {
        hp -= w.ps;
        if (hp <= 0) return [hits, tick / 1000];
        tick += 1000;
        continue;
      }
      if (execute && hp <= hpMax * K.execute) hp = 0;
      else hp -= hit(K, w, skill, level, perk(K, w, hits, m));
      hits += 1;
      if (w.ps > 0 && psecMs >= 1000) {
        if (tick === null || tick > until) tick = tHit + 1000;
        until = tHit + psecMs;
      }
      if (hp <= 0) return [hits, tHit / 1000];
      tHit += itv;
    }
    return [hits, tHit / 1000];
  }

  function xpNext(K, skill) {
    if (skill < 1 || skill >= K.maxSkill) return 0;
    return Math.floor(K.xpBase * Math.pow(K.xpRatio, skill - 1) + 0.5);
  }

  function find(arr, id) { for (var i = 0; i < arr.length; i++) if (arr[i].id === id) return arr[i]; return null; }

  /* Everything the page shows for one choice; the build compares hit, dps, hits, ttk and next with Python. */
  function compute(D, wid, mid, skill, level) {
    var K = D.k, w = find(D.weapons, wid), m = find(D.mobs, mid);
    var k = kill(K, w, skill, level, m);
    return {
      hit: hit(K, w, skill, level, w.fam === "skill.blades" ? K.ambush : perk(K, w, 99, m)),
      plain: hit(K, w, skill, level, 0),
      dps: dps(K, w, skill, level, m), hits: k[0], ttk: k[1],
      next: skill >= K.maxSkill ? 0 : xpNext(K, skill) / K.xpPerSecond
    };
  }

  var SK = { compute: compute, hit: hit, dps: dps, kill: kill };
  if (typeof module !== "undefined" && module.exports) { module.exports = SK; return; }

  var box = root.document && root.document.getElementById("skcalc");
  var dataEl = root.document && root.document.getElementById("sk-data");
  if (!box || !dataEl) return;
  var D = JSON.parse(dataEl.textContent), es = D.lang === "es";
  var $ = function (id) { return root.document.getElementById(id); };
  var W = $("sk-w"), M = $("sk-m"), S = $("sk-s"), Lv = $("sk-l");
  function num(v, d) {
    var s = d === undefined ? String(v) : v.toFixed(d);
    return es ? s.replace(".", ",") : s;
  }
  function dur(s) {
    if (s < 60) return num(Math.round(s * 10) / 10) + "\u00a0s";
    if (s < 5400) return num(Math.round(s / 6) / 10) + "\u00a0min";
    return num(Math.round(s / 360) / 10) + "\u00a0h";
  }
  function clamp(el, lo, hi, dflt) {
    var v = parseInt(el.value, 10);
    if (isNaN(v)) return dflt;
    return Math.max(lo, Math.min(hi, v));
  }
  function run() {
    var K = D.k, skill = clamp(S, 1, K.maxSkill, 1), level = clamp(Lv, 1, K.maxLevel, 1);
    var w = find(D.weapons, W.value), m = find(D.mobs, M.value);
    if (!w || !m) return;
    var r = compute(D, w.id, m.id, skill, level);
    $("sk-hit").textContent = w.fam === "skill.blades" ? r.hit + " / " + r.plain : String(r.hit);
    $("sk-dps").textContent = num(r.dps, 1);
    $("sk-hits").textContent = String(r.hits);
    $("sk-ttk").textContent = r.hits === 1 && r.ttk === 0 ? (es ? "1 golpe" : "1 hit") : dur(r.ttk);
    $("sk-next").textContent = r.next > 0 ? dur(r.next) : "—";
    var bits = [];
    if (skill < w.reqSkill || level < w.reqLevel)
      bits.push(es ? "Para usarla: habilidad " + w.reqSkill + " y nivel " + w.reqLevel + "."
                   : "To use it: skill " + w.reqSkill + " and level " + w.reqLevel + ".");
    var p = {
      "skill.edge": es ? "Calor crece golpe a golpe" : "Heat builds hit by hit",
      "skill.firearms": es ? "Supresión crece golpe a golpe" : "Suppression builds hit by hit",
      "skill.precision": (es ? "a " : "from ") + num(K.precisionDist) + (es ? " m o más" : " m or more"),
      "skill.tech": es ? "batería por encima de la mitad" : "battery above half",
      "skill.blades": es ? "Emboscada / sin Emboscada, la mitad de los golpes cada una" : "with / without Ambush, half the hits each",
      "skill.blunt": m.elite ? (es ? "con Aplastar" : "with Crush") : (es ? "sin Aplastar (no es élite ni jefe)" : "no Crush (not an elite or boss)")
    }[w.fam];
    if (p) bits.push(w.famName + ": " + p + ".");
    if (w.ps) bits.push((es ? "Veneno " : "Poison ") + w.ps + "/s" + (es ? " incluido." : " included."));
    if (w.fam === "skill.blades" && w.type === "melee" && m.humanoid)
      bits.push(es ? "Remata con " + Math.round(K.execute * 100) + "% de vida o menos." : "Finishes it at " + Math.round(K.execute * 100) + "% health or less.");
    $("sk-note").textContent = bits.join(" ");
  }
  [W, M, S, Lv].forEach(function (el) { el.addEventListener("input", run); el.addEventListener("change", run); });
  run();
})(typeof window !== "undefined" ? window : this);
