// The playback model: a line-by-line port of the second half of cooker/preset.py and of Stage.level.
// tests/test_web_playback.py compares the two, moment by moment.

export const GROUP_DARK = ["STROBES", "BLINDERS", "DANCE_FLOOR"];
const FIRE_SECONDS = { jets: 2, columns: 4, rings: 8, finale: 7 };
const TRANSIENT = ["pattern", "hits", "pulse", "flash", "strobe", "screen_strobe"];
const get = (o, k, fallback) => (o[k] === undefined ? fallback : o[k]);
export const pymod = (a, n) => ((a % n) + n) % n;

// Python rounds halves to even
function pyround(v) {
  const r = Math.round(v);
  return Math.abs(v % 1) === 0.5 && r % 2 !== 0 ? r - 1 : r;
}

// flashing light is never red (design.safe_flash)
export function safeFlash(color) {
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(color.slice(i, i + 2), 16));
  return r > 1.6 * Math.max(g, b) ? "#FFF4E8" : color;
}

function mix(a, b, k) {
  let out = "#";
  for (const i of [1, 3, 5]) {
    const x = parseInt(a.slice(i, i + 2), 16), y = parseInt(b.slice(i, i + 2), 16);
    out += pyround(x + (y - x) * k).toString(16).padStart(2, "0");
  }
  return out;
}

function bisectRight(list, value) {
  let lo = 0, hi = list.length;
  while (lo < hi) {
    const mid = (lo + hi) >> 1;
    if (value < list[mid]) hi = mid;
    else lo = mid + 1;
  }
  return lo;
}

// ----- Studio FX figures (cooker/stagefx.py) -----
export function beatAt(times, bpm, t) {
  if (!times || !times.length) return (t * bpm) / 60;
  const i = Math.max(0, Math.min(times.length - 2, bisectRight(times, t) - 1));
  return i + (t - times[i]) / (times[i + 1] - times[i]);
}

function figureWeight(e, u, age) {
  const phase = get(e, "direction", 1) > 0 ? age : 1 - age;
  const crest = (d, w) => {
    const v = Math.max(0, 1 - Math.abs(d) / w);
    return v * v * (3 - 2 * v);
  };
  const row = u.row / Math.max(1, u.rows - 1);
  if (e.stage === "ring") return crest(Math.hypot(u.x, u.z) - phase * 44, 10);
  if (e.stage === "runway") return crest(u.z - (phase * 104 - 52), 15);
  if (e.stage === "heat") {
    const d = phase * 1.6 - 0.15 - row;
    return d < 0 ? crest(d, 0.15) : Math.exp(-4 * d);
  }
  if (e.stage === "reactor") return 0.775 + 0.225 * Math.cos(2 * Math.atan2(u.z + 70, u.x) - phase * 2 * Math.PI);
  return crest(row - phase, 0.3);
}

// The length of a beat around `at` (cooker/timing.py: period).
export function beatPeriod(map, at) {
  const fallback = 60000 / Math.max(1, map.tempo.bpm), beats = map.beats_ms || [];
  if (beats.length < 4) return fallback;
  let i = bisectRight(beats, at);
  while (i > 0 && beats[i - 1] === at) i--;
  const near = beats.slice(Math.max(0, i - 4), i + 5);
  const gaps = near.slice(1).map((b, n) => b - near[n]).filter((g) => g >= 265 && g <= 1500);
  if (gaps.length < 3) return fallback;
  const sorted = [...gaps].sort((a, b) => a - b), half = sorted.length >> 1;
  const mid = sorted.length % 2 ? sorted[half] : (sorted[half - 1] + sorted[half]) / 2;
  const good = gaps.filter((d) => Math.abs(d - mid) <= mid * 0.18);
  return good.length >= 3 ? good.reduce((a, b) => a + b, 0) / good.length : fallback;
}

export class Playback {
  constructor(events, defaultColor, groups) {
    this.events = events;
    this.defaultColor = defaultColor;
    this.groups = groups;
    this.reset();
  }

  reset() {
    const groups = {};
    for (const g of this.groups) {
      const dark = GROUP_DARK.includes(g);
      groups[g] = { on: !dark, bright: dark ? 0.0 : 0.3, color: this.defaultColor, effect: "none", speed: 1.0 };
    }
    this.base = {
      groups, move: { pattern: "none", speed: 1, range: 1 }, fan: "NORMAL", smoke: 1, laser: "off", laser_colors: null, laser_cue: {}, flame_mode: null, confetti_color: null, flame_color: null, fire_color: null, ball_color: null, ball: 0, fog: 0.0,
      fire: ["", -1.0], at: { flame_burst: -99.0, co2: -99.0, confetti: -99.0 }, sparks_until: -1.0,
    };
    this.next = 0;
    this.waiting = [];
    this.active = [];
    this.t = -1.0;
  }

  ids(e) {
    const g = e.groups || [];
    return g.includes("ALL") ? this.groups.filter((x) => x !== "STROBES" && x !== "BLINDERS") : g;
  }

  apply(state, e, t) {
    const kind = e.type, rel = t - e.time;
    if (kind === "movement") state.move = e;
    else if (kind === "fan_speed") state.fan = e.value;
    else if (kind === "smoke") state.smoke = e.value;
    else if (kind === "lasers") { state.laser_cue = e; state.laser = e.value; state.laser_colors = get(e, "colors", null); }
    else if (kind === "fog") state.fog = e.value;
    else if (kind === "fire") { state.fire = [e.value, e.time + get(FIRE_SECONDS, e.value, 2)]; state.fire_color = get(e, "color", null); }
    else if (kind === "mirrorball") { state.ball = e.value; state.ball_color = get(e, "color", null); }
    else if (kind === "flame_burst" || kind === "co2" || kind === "confetti") {
      if (kind === "flame_burst") { state.flame_mode = e.value; state.flame_color = get(e, "color", null); }
      if (kind === "confetti") state.confetti_color = get(e, "color", null);
      state.at[kind] = e.time;
    }
    else if (kind === "sparks") state.sparks_until = e.time + e.duration;
    else {
      for (const g of this.ids(e)) {
        const x = state.groups[g];
        if (!x) continue;
        if (kind === "set_color") x.color = e.color;
        else if (kind === "set_intensity") { x.bright = e.intensity; x.on = e.intensity > 0; }
        else if (kind === "effect") { x.effect = e.effect; x.speed = get(e, "speed", 1); }
        else if (kind === "group_disable") x.on = false;
        else if (kind === "group_enable") { x.on = true; x.bright = x.bright || 0.6; }
        else if (kind === "fade") {
          const p = Math.min(1, Math.max(0, rel / e.duration));
          if ("intensity" in e) { x.bright += (e.intensity - x.bright) * p; x.on = x.bright > 0.005; }
          if ("color" in e) x.color = mix(x.color, e.color, p);
        }
      }
    }
  }

  ends(e) {
    return e.type === "hits" ? e.time + e.times[e.times.length - 1] + e.duration : e.time + e.duration;
  }

  finish(state, transients, t) {
    let patterns = [];
    const temporary = [];
    let screen = null;
    for (const e of transients) {
      const kind = e.type, rel = t - e.time;
      if (kind === "pattern") {
        if (rel < e.duration) {
          let k, age;
          if ("times" in e) {
            k = bisectRight(e.times, rel) - 1;
            if (k < 0) continue;
            age = rel - e.times[k];
          } else {
            k = Math.floor(rel / e.step);
            age = rel - k * e.step;
          }
          if (age < e.hold) patterns.push({ e, k, left: e.stage ? 1 : 1 - age / e.hold, age: age / e.hold, ids: new Set(this.ids(e)) });
        }
      } else if (kind === "hits") {
        const k = bisectRight(e.times, rel) - 1;
        if (k >= 0 && rel - e.times[k] < e.duration) temporary.push([e, 1 - (rel - e.times[k]) / e.duration]);
      } else if (kind === "screen_strobe") {
        if (rel < e.duration) screen = { on: pymod(rel * get(e, "rate", 3), 1) < 0.4, color: get(e, "color", "#ffffff") };
      } else if (rel < e.duration) temporary.push([e, 1 - rel / e.duration]);
    }
    const groups = state.groups;
    for (const [e, left] of temporary) {
      for (const g of this.ids(e)) {
        const x = groups[g];
        if (!x) continue;
        if (e.type === "pulse" || e.type === "hits") {
          const peak = get(e, "intensity", 1);
          if (!x.on) x.bright = 0;
          x.bright += (Math.max(peak, x.bright) - x.bright) * left;
          x.on = x.bright > 0.005;
        } else if (e.type === "flash") Object.assign(x, { bright: get(e, "intensity", 1), on: true, effect: "none" });
        else Object.assign(x, { bright: get(e, "intensity", 0.6), on: true, effect: "strobe", speed: get(e, "rate", 2) / 2.5 });
        if ("color" in e) x.color = e.type === "strobe" ? safeFlash(e.color) : e.color;
      }
    }
    if (screen) { // the whole room and the screen switch between full and dark together
      for (const x of Object.values(groups)) Object.assign(x, { bright: screen.on ? 1.0 : 0.0, on: screen.on, color: screen.color, effect: "none" });
      patterns = [];
    }
    const [fireKind, fireUntil] = state.fire;
    return {
      laser_cue: state.laser_cue, flame_mode: state.flame_mode, groups, patterns, move: state.move, fan: state.fan, smoke: state.smoke, laser: state.laser, laser_colors: state.laser_colors, fog: state.fog,
      screen, fire: t < fireUntil ? fireKind : "", ball: state.ball, flame: t - state.at.flame_burst, co2: t - state.at.co2,
      confetti: t - state.at.confetti, confetti_color: state.confetti_color, flame_color: state.flame_color, fire_color: state.fire_color, ball_color: state.ball_color, sparks: state.sparks_until - t,
    };
  }

  at(t) {
    if (t < this.t) this.reset();
    this.t = t;
    const events = this.events;
    while (this.next < events.length && events[this.next].time <= t) {
      const e = events[this.next];
      (TRANSIENT.includes(e.type) ? this.active : this.waiting).push(e);
      this.next += 1;
    }
    let done = 0;
    for (const e of this.waiting) {
      if (e.type === "fade" && t < e.time + e.duration) break;
      this.apply(this.base, e, t);
      done += 1;
    }
    this.waiting.splice(0, done);
    this.active = this.active.filter((e) => this.ends(e) > t);
    const groups = {};
    for (const [g, x] of Object.entries(this.base.groups)) groups[g] = { ...x };
    const state = { ...this.base, groups, at: { ...this.base.at } };
    for (const e of this.waiting) this.apply(state, e, t);
    return this.finish(state, this.active, t);
  }
}

// How strongly an active pattern lights one light (preset.weight).
export function weight(pattern, unit) {
  const { e, k, age } = pattern;
  const fixtures = e.fixtures;
  if (fixtures && fixtures.length && !fixtures.includes(unit.lr + 1) && !fixtures.includes(unit.mirror + 1)) return 0.0;
  const columns = unit.cols;
  const slots = Math.min(columns, 6);
  const slot = Math.floor((unit.col * slots) / columns); // 0 = middle
  const m = pymod(k, slots);
  if (e.stage) return figureWeight(e, unit, age);
  const name = e.pattern;
  if (name === "pulse") return 1.0;
  if (name === "wave") {
    const c = Math.cos(2 * Math.PI * (unit.col / columns - (k + age) / slots));
    return c > 0 ? c * c : 0.0;
  }
  if (name === "left_right" || name === "right_left") { // one whole half, then the other
    const right = (pymod(k, 2) === 1) === (name === "left_right");
    return Math.abs(unit.x) < 1.5 || unit.x > 0 === right ? 1.0 : 0.0;
  }
  const rows = Math.min(unit.rows, 6);
  const tests = {
    alternate: () => slot % 2 === pymod(k, 2), center_out: () => slot === m, outside_in: () => slot === slots - 1 - m,
    rotate: () => Math.floor((unit.row * rows) / unit.rows) === pymod(k, rows),
    chase: () => (slots <= 2 ? slot % 2 === pymod(k, 2) : pymod(slot - k, slots) < 2), sequential: () => slot <= m,
    random: () => pymod((unit.col * 31 + unit.row) * 131 + k * 17, 97) < 34,
  };
  return tests[name]() ? 1.0 : 0.0;
}

// Colour and brightness of one light of one group at time t (Stage.level).
export function level(state, group, item, t, calm, bpm = 120) {
  const s = state.groups[group];
  let effect = s.effect;
  if (calm && ["chase", "alternate", "strobe", "flash"].includes(effect)) effect = "breathe";
  const i = item.col, v = s.speed;
  let f = 1.0;
  if (effect !== "flash" && effect !== "strobe") t *= Math.min(bpm / 120, 1.3);
  if (effect === "pulse") f = 0.6 + 0.4 * Math.sin(t * v * 3);
  else if (effect === "sequence") f = i / item.cols <= pymod(t * v * 0.25, 1.3) ? 1 : 0.08;
  else if (effect === "flash") f = pymod(t * Math.min(v * 2, 3), 1) < 0.3 ? 1.2 : 0.15;
  else if (effect === "breathe") f = 0.6 + 0.4 * Math.sin(t * v * 1.2);
  else if (effect === "wave") f = 0.6 + 0.4 * Math.sin(t * v * 2.5 - i * 0.45);
  else if (effect === "chase") f = pymod(Math.trunc(t * Math.min(v * 4, 6)) - i, 6) < 2 ? 1.0 : 0.15;
  else if (effect === "alternate") f = pymod(Math.trunc(t * Math.min(v * 2, 3)) + i, 2) === 0 ? 1.0 : 0.15;
  else if (effect === "strobe") f = pymod(t * Math.min(v * 2.5, 3), 1) < 0.2 ? 1.0 : 0.05;
  let b = s.on ? s.bright * f : 0.0;
  let color = s.color;
  for (const p of state.patterns) {
    if (!p.ids.has(group)) continue;
    const env = group === "DANCE_FLOOR" && !calm ? Math.min(1.0, p.left * 2.5) : p.left;
    const w = weight(p, item) * env * (calm ? 0.7 : 1);
    if (w > 0) {
      const peak = get(p.e, "intensity", 1);
      if (peak * w > b * 0.6) color = p.e.color || s.color;
      b += Math.max(0, peak - b) * w;
    }
  }
  if (group === "DANCE_FLOOR" && !calm) b = (b - 0.12) / 0.5; // the game raises the contrast of the tiles
  if (group === "FAN_LIGHTING") b = Math.max(0.55, b);
  if (group === "STROBES" && calm) b = 0;
  return [color, Math.min(1.0, Math.max(0.0, b))];
}
