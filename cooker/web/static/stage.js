// Top view of the rig (cooker/ui/stage.py drawn on a canvas).
import { tr } from "./i18n.js";
import { Playback, beatAt, level, pymod } from "./playback.js";
import { fitCanvas, rgba } from "./util.js";

// The same little generator is enough for sparks and confetti: only their scatter is random.
function random(seed) {
  let a = seed * 2654435761 >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function hsv(h, s, v) {
  const f = (n) => {
    const k = (n + h * 6) % 6;
    return Math.round(255 * (v - v * s * Math.max(0, Math.min(k, 4 - k, 1))));
  };
  return "#" + [f(5), f(3), f(1)].map((x) => x.toString(16).padStart(2, "0")).join("");
}

// the flame machines, and the order in which the two travelling sequences light them: [delay, seconds, machines]
const FLAME_POINTS = [[-40, -40], [-40, -18], [-40, 18], [-40, 34], [-30, -64], [-25.4, -64], [-11, -11], [-11, 11],
  [11, -11], [11, 11], [25.4, -64], [30, -64], [40, -40], [40, -18], [40, 18], [40, 34]];
const FLAME_ORDER = {
  "INWARD SWEEP": [[0, 0.38, [4, 16]], [0.24, 0.38, [3, 15]], [0.48, 0.38, [2, 14]], [0.72, 0.38, [1, 13]], [1.08, 0.62, [7, 8, 9, 10]]],
  "STAGE ECHO": [[0, 0.38, [6, 11]], [0.22, 0.38, [5, 12]], [0.68, 0.45, [1, 13]], [0.92, 0.45, [2, 14]], [1.16, 0.45, [3, 15]], [1.4, 0.55, [4, 16]]],
};

export class Stage {
  constructor(canvas, app) {
    this.canvas = canvas;
    this.app = app;
    this.calm = false;
    this.muted = new Set();
    this.playback = null;
  }

  setCalm(on) {
    this.calm = on;
    this.playback = null;
    this.draw();
  }

  // beats since the event began, and how far its figure has turned
  phase(cue) {
    const beats = this.beat - beatAt(this.grid, this.bpm, cue.time ?? 0);
    return [beats, (beats * 2 * Math.PI * (cue.direction ?? 1)) / (cue.cycle ?? 8)];
  }

  lasers(p, at, item, state, color, alpha, t, scale) {
    const base = Math.atan2(-item.z, -Math.abs(item.x)); // worked out on one side, flipped for the other
    const phase = Math.trunc(Math.abs(item.x) / 12) + Math.trunc(Math.abs(item.z) / 12);
    const mode = state.laser, colors = state.laser_colors, cue = state.laser_cue;
    const x = Math.abs(item.x), z = item.z;
    const bank = Math.abs(z) < 5 ? "side" : x > 25 ? "corners" : z > 0 ? "rear" : "front";
    let figure = cue.banks?.[bank] ?? cue.stage;
    const [beats, angle] = this.phase(cue), spread = cue.spread ?? 1;
    if (bank === "corners" && figure !== "cage") figure = null;
    for (let k = -3; k <= 3; k++) {
      let a = base + k * 0.14 + 0.2 * Math.sin(t * 1.3 + phase), reach = 45.0;
      if (mode === "cross") a = base + (pymod(k, 2) ? 1 : -1) * (0.15 + 0.3 * Math.abs(Math.sin(t + k)));
      else if (mode === "sweep") a = base + 0.7 * Math.sin(t * 1.1 + phase) + k * 0.025;
      else if (mode === "tunnel") a = base + 0.3 * Math.cos(t * 1.4 + k);
      else if (mode === "wave") {
        a = base + k * 0.16 + 0.22 * Math.sin(t * 2.2 - k * 0.8 + phase);
        reach = 45 + 12 * Math.sin(t * 2.2 - k * 0.8);
      } else if (mode === "circle") {
        const turn = t * 1.6 + (k * 2 * Math.PI) / 7 + phase;
        a = base + 0.35 * Math.cos(turn);
        reach = 40 + 14 * Math.sin(turn);
      } else if (mode === "bloom") a = base + k * (0.04 + 0.16 * (0.5 - 0.5 * Math.cos(t * 1.5 + phase * 0.6)));
      else if (mode === "liquid") {
        a = base + k * 0.12 + 0.18 * Math.sin(t * 0.7 + k * 1.7 + phase) + 0.1 * Math.sin(t * 1.1 - k);
        reach = 42 + 10 * Math.sin(t * 0.9 + k * 2.1);
      }
      const v = (k / 3) * spread;
      if (figure === "wall") {
        const [dx, dz] = bank === "side" ? [-x, 16 * v - z] : [24 * v - x, -z];
        a = Math.atan2(dz, dx);
        reach = Math.hypot(dx, dz) * (1 + 0.09 * Math.sin(angle));
      } else if (figure === "vortex") {
        const turn = angle * (z > 5 ? -1 : 1) + (k * 2 * Math.PI) / 7;
        a = base + Math.cos(turn) * ((bank === "side" ? 0.16 : 0.34) + 0.09 * Math.cos(2 * angle)) * spread;
        reach = 42 + 10 * Math.sin(turn);
      } else if (figure === "cage") {
        if (bank === "corners" && k % 3) continue;
        a = base + v * (0.44 + 0.24 * Math.sin(angle));
        reach = bank === "corners" ? 66 : 48;
      } else if (figure === "punch") a = base + v * (0.28 + (this.calm ? 0.18 : 0.54) * Math.exp(-5 * pymod(beats, 2)));
      else if (figure === "scissors") {
        a = base+.42*Math.sin(angle)+v*.18;
        reach = 48+v*9;
      } else if (figure === "ceiling") {
        a = base+v*.78;
        reach = 56+6*Math.sin(angle)*(cue.lift ?? 1);
      } else if (figure === "helix") {
        const turn = angle*(item.z>5?-1:1)*(item.x<0?-1:1)+k/3*Math.PI*.88;
        a = base+.48*Math.cos(turn)*spread;
        reach = 46+14*Math.sin(turn)*(cue.lift ?? 1);
      } else if (figure === "bloom") a=base+v*(.025+.92*(.5-.5*Math.cos(angle))**.7);
      let c = color;
      if (colors === "rainbow") c = hsv(pymod((k + 3) / 7 + (this.calm ? 0 : t * 0.18) + phase * 0.05, 1), 0.9, 1.0);
      else if (colors && colors.length) c = colors[pymod(k + 3 + phase + (this.calm ? 0 : Math.trunc(t * 1.5)), colors.length)];
      p.strokeStyle = rgba(c, alpha);
      p.lineWidth = 1;
      p.beginPath();
      p.moveTo(at[0], at[1]);
      p.lineTo(at[0] + (item.x < 0 ? -1 : 1) * Math.cos(a) * reach * scale, at[1] + Math.sin(a) * reach * scale);
      p.stroke();
    }
  }

  draw() {
    const [p, width, height] = fitCanvas(this.canvas);
    if (!width || !height) return;
    const app = this.app;
    p.fillStyle = "#000000";
    p.fillRect(0, 0, width, height);
    const scale = Math.min(width / 148, height / 150);
    const ox = width / 2, oy = height / 2 + 3 * scale;
    const pt = (x, z) => [ox + x * scale, oy + z * scale];
    const line = (a, b) => { p.beginPath(); p.moveTo(...a); p.lineTo(...b); p.stroke(); };
    const oval = (at, rx, ry = rx) => { p.beginPath(); p.ellipse(at[0], at[1], Math.max(0, rx), Math.max(0, ry), 0, 0, 2 * Math.PI); p.fill(); };
    p.strokeStyle = "#2a1a15";
    p.lineWidth = 2;
    const [x0, y0] = pt(-64, -74), [x1, y1] = pt(64, 64);
    p.strokeRect(x0, y0, x1 - x0, y1 - y0);
    line(pt(-44, -74), pt(-44, 64));
    line(pt(44, -74), pt(44, 64));
    p.fillStyle = "#17100e";
    const booth = pt(-14.5, -61.5), far = pt(14.5, -52);
    p.beginPath();
    p.roundRect(booth[0], booth[1], far[0] - booth[0], far[1] - booth[1], 4 * scale);
    p.fill();
    p.stroke();
    p.fillStyle = "#6a5248";
    p.font = "13px system-ui, sans-serif";
    p.fillText("DJ", ...pt(-3, -55.5));
    const pinned = app.pinned(); // "View A" draws the remembered show instead of the current one
    const preview = pinned ? pinned.events : app.preview();
    if (!preview) {
      p.textAlign = "center";
      p.fillText(tr("Lighting preview"), width / 2, height - 4);
      p.textAlign = "start";
      return;
    }
    const t = app.player.positionMs() / 1000;
    if (!this.playback || this.source !== preview) {
      this.source = preview;
      const cues = this.calm ? preview.filter((e) => !["flash", "strobe", "screen_strobe"].includes(e.type)) : preview;
      this.playback = new Playback(cues, pinned ? pinned.color : app.defaultColor(), app.meta.groups);
    }
    this.bpm = pinned ? pinned.bpm : app.map.tempo.bpm;
    this.grid = pinned ? pinned.beats : app.view.preview_beats;
    this.beat = beatAt(this.grid, this.bpm, t);
    const state = this.playback.at(t);
    const ambient = state.groups.AMBIENT;
    if (ambient.color && ambient.on) {
      p.fillStyle = rgba(ambient.color, 0.18 * Math.min(1, ambient.bright));
      p.fillRect(x0, y0, x1 - x0, y1 - y0);
    }
    const move = state.move;
    for (const [group, items] of Object.entries(app.meta.fixtures)) {
      if (this.muted.has(group) || group === "AMBIENT") continue;
      for (const item of items) {
        const [color, b] = level(state, group, item, t, this.calm, this.bpm);
        const base = b > 0.015 ? color : "#3a2a24";
        p.fillStyle = rgba(base, 0.1 + 0.9 * b);
        const at = pt(item.x, item.z);
        if (group === "DANCE_FLOOR") {
          p.fillStyle = rgba(base, 0.1 + 0.72 * b);
          p.fillRect(at[0] - 2.5 * scale, at[1] - 2.5 * scale, 5 * scale, 5 * scale);
        } else if (item.len !== undefined) {
          p.save();
          p.translate(...at);
          p.rotate(item.ang);
          p.fillRect((-item.len / 2) * scale, -0.45 * scale, item.len * scale, 0.9 * scale);
          p.restore();
        } else if (item.w !== undefined) {
          p.fillRect(at[0] - (item.w / 2) * scale, at[1] - (item.h / 2) * scale, item.w * scale, item.h * scale);
        } else {
          oval(at, (group === "BLINDERS" ? 1.8 : 1.1) * scale);
          if ((group === "MOVING_HEADS" || group === "SPOTLIGHTS") && b > 0.02) {
            let tx = item.x * 0.45, tz = item.z * 0.45;
            if (group === "MOVING_HEADS") {
              const pair = Math.trunc(Math.abs(item.z) / 8 + 0.5) + Math.trunc(Math.abs(item.x) / 16 + 0.5); // the same for both sides
              const side = item.x > 1 ? 1 : item.x < -1 ? -1 : 0;
              const speed = move.speed === undefined ? 1 : move.speed;
              const q = t * speed + pair * 0.5, r = (move.range === undefined ? 1 : move.range) * 11;
              const paths = {
                sweep: () => [Math.sin(q * 0.8) * 1.4, 0], circle: () => [Math.cos(q), Math.sin(q)],
                eight: () => [Math.sin(q) * 1.3, Math.sin(q * 2) * 0.6],
                alternate: () => [Math.sin(t * speed + (pair % 2) * Math.PI) * 1.3, 0],
                random: () => [Math.sin(q * 1.7 + pair * 3) * 1.8, Math.cos(q * 1.3 + pair) * 1.8],
                crowd: () => [Math.sin(q * 0.6) * 1.9, Math.sin(q * 0.23) * 1.3],
              };
              const [dx, dz] = paths[move.pattern] ? paths[move.pattern]() : [0, 0];
              tx += dx * r * side;
              tz += dz * r;
              if (move.stage) {
                const [, angle] = this.phase(move);
                if (move.stage === "arch") [tx, tz] = [-side * (8 + 5 * Math.sin(angle)), item.z * 0.6];
                else if (move.stage === "focus") {
                  const narrow = 0.39 * (1 - Math.cos(angle));
                  [tx, tz] = [item.x * narrow, -8 + item.z * narrow];
                } else [tx, tz] = [21 * Math.sin(angle), item.z * 0.66];
              }
            }
            p.fillStyle = rgba(base, 0.2 * b);
            const end = pt(tx, tz);
            p.beginPath();
            p.moveTo(...at);
            p.lineTo(end[0] - 4 * scale, end[1]);
            p.lineTo(end[0] + 4 * scale, end[1]);
            p.closePath();
            p.fill();
            oval(end, 4 * scale);
          }
          if (group === "LASERS" && state.laser !== "off" && b > 0.02) this.lasers(p, at, item, state, base, 0.55 * b, t, scale);
        }
      }
    }
    if (!this.muted.has("EFFECTS")) this.effects(p, state, t, pt, oval, scale);
    const screen = state.screen;
    if (screen && !this.muted.has("EFFECTS") && !this.calm) { // the whole picture flashes, as the game screen does
      const [r, g, b] = [1, 3, 5].map((i) => parseInt(screen.color.slice(i, i + 2), 16));
      const light = r > 1.6 * Math.max(b, g) ? "#fff4e8" : screen.color; // never a red flash
      p.fillStyle = screen.on ? rgba(light, 0.8) : rgba("#000000", 0.7);
      p.fillRect(0, 0, width, height);
    }
  }

  effects(p, state, t, pt, oval, scale) {
    const glow = (x, z, radius, color, alpha) => {
      const at = pt(x, z), r = Math.max(0, radius * scale);
      const g = p.createRadialGradient(at[0], at[1], 0, at[0], at[1], r);
      g.addColorStop(0, rgba(color, alpha));
      g.addColorStop(1, rgba(color, 0));
      p.fillStyle = g;
      oval(at, r);
    };
    if (state.ball > 0) {
      p.fillStyle = state.ball_color || "#cdd6e6";
      oval(pt(0, 0), 2.6 * scale);
      for (let k = 0; k < 96; k++) {
        const a = k * 2.4 + t * 0.5, r = 7 + ((k * 13) % 53);
        oval(pt(Math.cos(a) * r, Math.sin(a) * r), 0.5 * scale);
      }
    }
    if (FLAME_ORDER[state.flame_mode]) {
      for (const [delay, duration, ids] of FLAME_ORDER[state.flame_mode]) {
        if (delay <= state.flame && state.flame < delay + duration) for (const id of ids) glow(...FLAME_POINTS[id - 1], 7, state.flame_color || "#ffb030", 1);
      }
    } else if (state.flame >= 0 && state.flame < 1.6) {
      for (const [x, z] of [[-11, -11], [11, -11], [-11, 11], [11, 11], [-30, -64], [30, -64], [-40, -18], [40, -18], [-40, 18], [40, 18], [-40, 34], [40, 34]]) {
        glow(x, z, 7 * (1 - state.flame / 1.8), state.flame_color || "#ffb030", 1);
      }
    }
    const fire = state.fire;
    if (fire) {
      const flicker = 0.8 + 0.2 * Math.sin(t * 17);
      if ((fire === "jets" || fire === "finale") && (fire === "jets" || this.calm || Math.trunc(t * 1.5) % 2 === 0)) {
        for (const x of [-22, -14, 14, 22]) glow(x, -18, 6 * flicker, state.fire_color || "#ff9a20", 0.95);
      }
      if (fire === "columns" || fire === "finale") for (const x of [-34, 34]) for (const z of [-8, 20]) glow(x, z, 8 * flicker, state.fire_color || "#ff7a10", 0.95);
      if (fire === "rings" || fire === "finale") {
        for (const x of [-24, 24]) for (let k = 0; k < 10; k++) glow(x + 6 * Math.cos((k * Math.PI) / 5), 26 + 9 * Math.sin((k * Math.PI) / 5), 3 * flicker, state.fire_color || "#ff8c18", 0.9);
      }
    }
    if (state.co2 >= 0 && state.co2 < 1.5) {
      for (const [x, z] of [[-18, -12], [18, -12], [-26, 30], [26, 30]]) glow(x, z, 3 + 8 * state.co2, "#e8f4ff", 1 - state.co2 / 1.5);
    }
    if (state.sparks > 0) {
      const rnd = random(Math.trunc(t * 12));
      p.fillStyle = "#fff2c0";
      for (const [x, z] of [[-15, 0], [15, 0], [-12, -64], [12, -64], [-33, 14], [33, 14]]) {
        for (let k = 0; k < 12; k++) oval(pt(x + rnd() * 6 - 3, z + rnd() * 6 - 3), 0.3 * scale);
      }
    }
    if (state.confetti >= 0 && state.confetti < 5) {
      const fixed = random(3);
      const colors = ["#ff3b30", "#ff9500", "#ffd60a", "#34c759", "#00c7be", "#0a84ff", "#af52de", "#ff2d92", "#ffffff"];
      for (let k = 0; k < 120; k++) {
        const one = colors[Math.floor(fixed() * colors.length)];
        p.fillStyle = rgba(state.confetti_color || one, 1 - state.confetti / 5);
        const at = pt(fixed() * 120 - 60, fixed() * 120 - 70 + state.confetti * 5);
        p.fillRect(at[0], at[1], scale, 1.6 * scale);
      }
    }
    if (state.fog > 0) for (let k = 0; k < 14; k++) glow(-33 + pymod(k * 19 + t * 3, 66), -30 + ((k * 29) % 62), 15, "#cfc6c4", 0.13 * state.fog);
    if (state.smoke > 0) for (let k = 0; k < 6; k++) glow(-55 + pymod(k * 23 + t * 2, 110), -50 + k * 20, 26, "#96786e", 0.06 * state.smoke);
  }
}
