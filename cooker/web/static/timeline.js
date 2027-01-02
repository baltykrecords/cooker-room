// Timeline: sections, waveform and beat grid, analysis layers and lighting lanes (cooker/ui/timeline.py).
import { tr } from "./i18n.js";
import { sectionName } from "./panels.js";
import { el, fitCanvas, rgba } from "./util.js";

const LEFT = 104, RULER = 16, SECTION = 34, WAVE = 66, ANALYSIS_H = 14, LIGHT_H = 23, EFFECTS = 6, EFFECTS_H = 50; // the last lane is taller: its events lie in up to three rows
const RAINBOW = ["#ff3030", "#ffb000", "#ffee30", "#30e060", "#30c8ff", "#5060ff", "#d050ff"];
const inside = (x, a, b) => Math.min(Math.max(x, a), b);

export class Timeline {
  constructor(area, scroll, app) {
    this.app = app;
    this.area = area;
    this.canvas = el("canvas", { class: "timeline" });
    area.append(this.canvas);
    this.scroll = scroll;
    this.spacer = el("div", { class: "spacer" });
    scroll.append(this.spacer);
    this.start = 0;
    this.span = 90000;
    this.drag = null;
    this.hidden = new Set();
    this.canvas.addEventListener("pointerdown", (ev) => this.press(ev));
    this.canvas.addEventListener("pointermove", (ev) => this.move(ev));
    this.canvas.addEventListener("pointerup", () => this.release());
    this.canvas.addEventListener("pointercancel", () => { this.drag = null; this.draw(); });
    this.canvas.addEventListener("wheel", (ev) => this.wheel(ev), { passive: false });
    scroll.addEventListener("scroll", () => {
      if (Math.abs(scroll.scrollLeft - this.expected) < 2) return; // our own move
      const room = scroll.scrollWidth - scroll.clientWidth;
      if (room > 0) this.setView((scroll.scrollLeft / room) * (this.duration() - this.span), this.span, true);
    });
  }

  get map() { return this.app.map; }
  get meta() { return this.app.meta; }
  get picked() { return this.app.picked; }

  // ----- analysis lanes -----
  lanes() {
    const have = this.map?.instruments?.layers || {};
    const out = this.meta.lane_order.filter((n) => n in have && !this.hidden.has(n) && (have[n].segments.length || ["kick", "bass", "vocals"].includes(n)));
    return this.hidden.has("harmony") ? out : [...out, "harmony"];
  }

  minHeight() { return RULER + SECTION + WAVE + ANALYSIS_H * this.lanes().length + LIGHT_H * (this.meta.light_lanes.length - 1) + EFFECTS_H + 4; }

  // ----- coordinates -----
  width() { return this.canvas.clientWidth; }
  x(ms) { return LEFT + ((ms - this.start) / this.span) * (this.width() - LEFT); }
  ms(x) { return this.start + ((x - LEFT) / Math.max(1, this.width() - LEFT)) * this.span; }
  lightsTop() { return RULER + SECTION + WAVE + ANALYSIS_H * this.lanes().length; }
  duration() { return this.map ? this.map.track.duration_ms : 1; }

  setView(start, span, fromScroll = false) {
    this.span = inside(span, 2000, Math.max(2000, this.duration()));
    this.start = inside(start, 0, Math.max(0, this.duration() - this.span));
    this.sync(fromScroll);
    this.draw();
  }

  sync(fromScroll = false) {
    const total = this.duration(), view = this.scroll.clientWidth;
    this.spacer.style.width = `${this.map ? Math.min(2e7, view * Math.max(1, total / this.span)) : view}px`;
    if (!fromScroll) {
      const room = this.scroll.scrollWidth - view;
      this.expected = total > this.span ? Math.round((this.start / (total - this.span)) * room) : 0;
      this.scroll.scrollLeft = this.expected;
      this.expected = this.scroll.scrollLeft;
    }
  }

  zoom(factor, around = this.start + this.span / 2) {
    const span = Math.min(Math.max(2000, this.span * factor), this.duration());
    this.setView(around - ((around - this.start) * span) / this.span, span);
  }

  snapped(ms) {
    const m = this.map, snap = this.app.snap;
    if (snap === "Off" || !m) return Math.round(ms);
    const grid = snap.startsWith("Downbeat") ? m.downbeats_ms : m.beats_ms;
    if (!grid.length) return Math.round(ms);
    const divide = { Eighth: 2, Sixteenth: 4 }[snap] || 1;
    let i = 0;
    while (i + 1 < grid.length && grid[i + 1] <= ms) i++;
    const a = grid[i];
    const step = (i + 1 < grid.length ? grid[i + 1] - a : 60000 / m.tempo.bpm) / divide;
    if (divide > 1) return Math.round(a + Math.round((ms - a) / step) * step);
    return grid.slice(Math.max(0, i - 1), i + 2).reduce((best, g) => (Math.abs(g - ms) < Math.abs(best - ms) ? g : best));
  }

  laneOf(e) {
    const kind = e.type;
    if (this.meta.effect_types.includes(kind)) return 6;
    if (kind === "lasers") return 5;
    if (kind === "movement") return 3;
    if (["fade", "set_color", "set_intensity", "effect", "group_enable", "group_disable", "reset"].includes(kind)) return 0;
    const groups = e.groups || [];
    if (groups.includes("DANCE_FLOOR") || groups[0] === "FLOOR_LEDS") return 1;
    if (groups.includes("MOVING_HEADS") || groups.includes("SPOTLIGHTS")) return 3;
    if (groups.includes("PIXEL_TUBES")) return 4;
    return 2;
  }

  colourOf(e) {
    return (e.type === "lasers" && e.value !== "off" && e.colors) || e.color || (this.meta.effect_types.includes(e.type) ? "#c0602c" : "#8a6a52");
  }

  laneAt(y) { return Math.min(EFFECTS, Math.floor((y - this.lightsTop()) / LIGHT_H)); }

  // Effects that would cover each other get rows of their own: Map id -> [row, rows]
  rows() {
    const out = new Map(), lane = this.app.events.filter((e) => this.laneOf(e) === EFFECTS).sort((a, b) => a.t - b.t || a.id - b.id);
    let cluster = [], ends = [], far = -Infinity;
    const close = () => { for (const [id, row] of cluster) out.set(id, [row, ends.length]); cluster = []; ends = []; far = -Infinity; };
    for (const e of lane) {
      const a = this.x(e.t), b = Math.max(a + 6, this.x(this.endOf(e)));
      if (a >= far) close();
      let row = ends.findIndex((end) => end <= a);
      if (row < 0) row = ends.length < 3 ? ends.length : ends.indexOf(Math.min(...ends));
      ends[row] = Math.max(ends[row] ?? -Infinity, b);
      cluster.push([e.id, row]);
      far = Math.max(far, b);
    }
    close();
    return out;
  }

  // where an event is drawn: [x, y, width, height]
  box(e, rows) {
    const x = this.x(e.t), width = Math.max(5, this.x(this.endOf(e)) - x), lane = this.laneOf(e), top = this.lightsTop() + lane * LIGHT_H + 3;
    if (lane !== EFFECTS) return [x, top, width, LIGHT_H - 7];
    const [row, count] = rows.get(e.id) || [0, 1], h = (EFFECTS_H - 7) / count;
    return [x, top + row * h, width, h - (count > 1 ? 2 : 0)];
  }

  endOf(e) { return e.t + (e.dur || (e.times && e.times.length ? e.times[e.times.length - 1] + 200 : 0)); }

  // ----- painting -----
  draw() {
    if (this.map) this.canvas.style.height = `${Math.max(this.minHeight(), this.area.clientHeight)}px`;
    else this.canvas.style.height = `${this.area.clientHeight}px`;
    const [p, w, h] = fitCanvas(this.canvas);
    if (!w || !h) return;
    const fill = (x, y, width, height, color) => { p.fillStyle = color; p.fillRect(x, y, width, height); };
    const text = (value, x, y, color) => { p.fillStyle = color; p.fillText(value, x, y); };
    const boxed = (value, x, y, width, height, color, align = "start") => { // text kept inside a rectangle
      if (width <= 1) return;
      p.save();
      p.beginPath();
      p.rect(x, y, width, height);
      p.clip();
      p.fillStyle = color;
      p.textBaseline = "middle";
      p.textAlign = align;
      p.fillText(value, align === "center" ? x + width / 2 : x, y + height / 2);
      p.restore();
    };
    fill(0, 0, w, h, "#000000");
    const m = this.map;
    if (!m) {
      p.font = "13px system-ui, sans-serif";
      p.textAlign = "center";
      text(tr("Open a track to see its timeline"), w / 2, h / 2, "#b59c8d");
      return;
    }
    const visible = (a, b) => b >= this.start && a <= this.start + this.span;
    const ink = "#f4e6d0", dim = "#b59c8d";
    p.font = "10px system-ui, sans-serif";
    p.lineWidth = 1;
    const vline = (x, y0, y1, color) => fill(Math.round(x), y0, 1, y1 - y0, color);
    const step = [1000, 5000, 10000, 30000, 60000].find((s) => this.span / s <= 14) || 60000;
    for (let t = (Math.floor(this.start / step) + 1) * step; t < this.start + this.span; t += step) {
      text(`${Math.floor(t / 60000)}:${String(Math.floor(t / 1000) % 60).padStart(2, "0")}`, this.x(t) + 2, 11, dim);
    }
    for (const s of m.sections) {
      if (!visible(s.start, s.end)) continue;
      const x = this.x(s.start), x2 = this.x(s.end);
      fill(x, RULER, x2 - x - 1, SECTION - 2, this.meta.section_colors[s.type] || "#444444");
      boxed(sectionName(s) + (s.user ? "" : `  ${Math.trunc(s.confidence * 100)}%`), x + 4, RULER, x2 - x - 6, SECTION - 2, ink);
      fill(x - 1, RULER, 2, h, "#7a5030");
    }
    const top = RULER + SECTION;
    const wave = this.app.wave;
    if (wave && wave.length) {
      const per = this.duration() / wave.length;
      for (let px = LEFT; px < w; px += 2) {
        const i = Math.floor(this.ms(px) / per);
        if (i >= 0 && i < wave.length) {
          const v = (wave[i] * (WAVE - 14)) / 2;
          fill(px, Math.round(top + WAVE / 2 - v), 1, Math.max(1, Math.round(2 * v)), rgba("#f4e6d0", 110 / 255));
        }
      }
    }
    if (this.span < 60000) for (const b of m.beats_ms) if (visible(b, b)) vline(this.x(b), top, h, rgba("#f4e6d0", 40 / 255));
    for (const b of this.app.view.grid_flags) if (visible(b, b)) fill(Math.trunc(this.x(b)) - 1, top + WAVE - 9, 3, 9, "#ffba4a"); // odd gaps between beats
    m.downbeats_ms.forEach((b, n) => {
      if (!visible(b, b)) return;
      vline(this.x(b), top, h, rgba("#f4e6d0", 80 / 255));
      if (this.span < 80000 || n % 4 === 0) text(String(n + 1), this.x(b) + 2, top + 10, dim);
    });
    // analysis layers: bar height is activity, opacity is confidence, outlines are detected segments
    const y = top + WAVE;
    const data = m.instruments || {};
    const width = data.step_ms || 500;
    this.lanes().forEach((name, n) => {
      const topL = y + n * ANALYSIS_H;
      text(tr(this.meta.lane_names[name]), 4, topL + 11, dim);
      if (name === "harmony") {
        for (const c of m.harmony?.chords || []) {
          if (c.chord !== "-" && visible(c.start, c.end)) {
            const x = this.x(c.start), cw = Math.max(1, this.x(c.end) - x - 1);
            fill(x, topL + 1, cw, ANALYSIS_H - 2, rgba("#ff4d00", (25 + 110 * c.confidence) / 255));
            if (cw > 20) boxed(c.chord, x, topL + 1, cw, ANALYSIS_H - 2, ink, "center");
          }
        }
        return;
      }
      const layer = data.layers[name];
      const base = this.meta.lane_colors[name];
      const first = Math.max(0, Math.floor(this.start / width));
      const last = Math.min(layer.intensity.length, Math.floor((this.start + this.span) / width) + 2);
      for (let i = first; i < last; i++) {
        const value = layer.intensity[i], confidence = layer.confidence[i];
        if (value > 0.02 && confidence > 0.05) {
          const hv = Math.max(1.5, value * (ANALYSIS_H - 3));
          fill(this.x(i * width), topL + ANALYSIS_H - 1 - hv, Math.max(1, this.x((i + 1) * width) - this.x(i * width)), hv, rgba(base, 0.12 + 0.88 * Math.min(1, confidence)));
        }
      }
      layer.segments.forEach((seg, k) => {
        if (!visible(seg.start, seg.end)) return;
        const x = this.x(seg.start), sw = this.x(seg.end) - x;
        const chosen = this.picked && this.picked[0] === name && this.picked[1] === k;
        p.strokeStyle = chosen ? "#ffffff" : base;
        p.lineWidth = chosen ? 2 : 1;
        p.strokeRect(x, topL + 1, sw, ANALYSIS_H - 2);
        if (seg.entrance === "gradual" && seg.fade_ms) {
          p.beginPath();
          p.moveTo(x, topL + ANALYSIS_H - 1);
          p.lineTo(Math.min(x + sw, this.x(seg.start + seg.fade_ms)), topL + 1);
          p.stroke();
        }
        p.lineWidth = 1;
      });
      if (["kick", "snare", "hats"].includes(name) && this.span < 60000) {
        const kinds = { kick: ["kick"], snare: ["snare", "clap"], hats: ["closed_hat", "open_hat", "cymbal"] }[name];
        for (const d of m.drums) if (kinds.includes(d.type) && visible(d.t, d.t)) fill(this.x(d.t), topL + 2, 2, ANALYSIS_H - 4, "#ffffff");
      }
    });
    // lighting lanes
    const lights = this.lightsTop();
    this.meta.light_lanes.forEach((name, i) => {
      fill(LEFT, lights + i * LIGHT_H, w - LEFT, 1, "#3d1606");
      text(tr(name), 4, lights + i * LIGHT_H + 18, dim);
    });
    p.save();
    p.beginPath();
    p.rect(LEFT, lights, w - LEFT, h - lights);
    p.clip();
    const rows = this.rows(), chosen = (e) => this.app.selected.has(e.id);
    for (const e of [...this.app.events.filter((q) => !chosen(q)), ...this.app.events.filter(chosen)]) { // the selected ones on top
      if (!visible(e.t, this.endOf(e))) continue;
      const [x, topE, ew, eh] = this.box(e, rows);
      const look = this.colourOf(e), many = look === "rainbow" ? RAINBOW : Array.isArray(look) ? look : null;
      const colour = many ? many[0] : look;
      const alpha = e.off ? 0.22 : 1;
      if (e.times && e.times.length) {
        fill(x, topE, ew, eh, rgba(colour, 0.25 * alpha));
        for (const off of e.times) {
          const px = this.x(e.t + off);
          if (px >= LEFT && px <= w) fill(px, topE, 2, eh, rgba(colour, alpha));
        }
      } else {
        fill(x, topE, ew - 1, eh, rgba(colour, 0.65 * alpha));
        fill(x, topE, 3, eh, rgba(colour, alpha));
        if (many) many.forEach((c, i) => fill(x, topE + (i * eh) / many.length, Math.max(3, ew - 1), eh / many.length + 0.3, rgba(c, 0.85 * alpha)));
      }
      if (ew > 46 && eh > 9) boxed(tr(e.pattern || e.value || e.type), x + 6, topE, ew - 8, eh, "#ffffff");
      if (chosen(e)) {
        p.strokeStyle = "#ffffff";
        p.lineWidth = 2;
        p.strokeRect(x, topE - 1, Math.max(6, ew - 1), eh + 2);
        p.lineWidth = 1;
      }
    }
    p.restore();
    if (this.app.loop) fill(this.x(this.app.loop[0]), 0, this.x(this.app.loop[1]) - this.x(this.app.loop[0]), RULER, "rgba(255,156,50,0.27)");
    const px = this.x(this.app.player.positionMs());
    if (px >= LEFT) fill(px - 1, 0, 2, h, "#ffffff");
  }

  // ----- interaction -----
  point(ev) {
    const box = this.canvas.getBoundingClientRect();
    return [ev.clientX - box.left, ev.clientY - box.top];
  }

  // every event under the pointer, the best match first
  eventsAt(x, y) {
    const lane = this.laneAt(y), rows = this.rows(), found = [];
    if (lane < 0) return found;
    for (const e of this.app.events) {
      if (this.laneOf(e) !== lane) continue;
      const [a, top, width, height] = this.box(e, rows);
      if (x >= a - 3 && x <= a + Math.max(6, width)) found.push([y >= top - 1 && y <= top + height + 1 ? 0 : 1, Math.abs(x - a), e]);
    }
    return found.sort((p, q) => p[0] - q[0] || p[1] - q[1]).map((f) => f[2]);
  }

  // the events that lay under the last click, if `e` is one of them
  neighbours(e) {
    const here = (this.stack || []).map((id) => this.app.events.find((q) => q.id === id)).filter(Boolean);
    return here.some((q) => q.id === e.id) ? here.sort((a, b) => a.t - b.t || a.id - b.id).slice(0, 12) : [];
  }

  press(ev) {
    const m = this.map;
    if (!m || this.app.busy() || ev.button !== 0) return;
    const [x, y] = this.point(ev);
    this.canvas.setPointerCapture(ev.pointerId);
    if (y >= RULER && y < RULER + SECTION) {
      for (let i = 1; i < m.sections.length; i++) {
        if (Math.abs(this.x(m.sections[i].start) - x) < 7) {
          this.drag = { kind: "edge", i, value: m.sections[i].start, before: m.sections[i].start };
          return;
        }
      }
    }
    const lane = Math.floor((y - (RULER + SECTION + WAVE)) / ANALYSIS_H);
    const lanes = this.lanes();
    if (lane >= 0 && lane < lanes.length && y >= RULER + SECTION + WAVE && lanes[lane] !== "harmony") {
      const name = lanes[lane], at = this.ms(x);
      const k = m.instruments.layers[name].segments.findIndex((seg) => seg.start <= at && at <= seg.end);
      if (k >= 0) {
        this.app.picked = [name, k];
        this.app.selected = new Set();
        this.app.selectionChanged();
        return;
      }
    }
    if (y < this.lightsTop()) {
      this.app.seek(Math.max(0, this.ms(x)));
      this.drag = { kind: "scrub" };
      return;
    }
    const here = this.eventsAt(x, y), only = this.app.selected.size === 1 && here.findIndex((q) => this.app.selected.has(q.id));
    const again = !ev.shiftKey && typeof only === "number" && only >= 0 && here.length > 1;
    const e = again ? here[only] : here[0]; // a selected event can be dragged; a second click takes the next one under it
    if (!again || here.length !== this.stack?.length || here.some((q) => !this.stack.includes(q.id))) this.stack = here.map((q) => q.id);
    this.app.picked = null;
    if (e) {
      if (ev.shiftKey) this.app.selected.has(e.id) ? this.app.selected.delete(e.id) : this.app.selected.add(e.id);
      else if (!this.app.selected.has(e.id)) this.app.selected = new Set([e.id]);
      this.drag = { kind: "move", x0: x, moved: false, next: again ? this.stack[(this.stack.indexOf(e.id) + 1) % this.stack.length] : null, lead: e.t, items: this.app.events.filter((q) => this.app.selected.has(q.id)).map((q) => [q, q.t]) };
    } else {
      if (!ev.shiftKey) this.app.selected = new Set();
      this.drag = { kind: "pan", x0: x, start: this.start };
    }
    this.app.selectionChanged();
  }

  move(ev) {
    const [x, y] = this.point(ev);
    const drag = this.drag, m = this.map;
    if (!drag) {
      const near = y >= RULER && y < RULER + SECTION && m && m.sections.some((s, i) => i && Math.abs(this.x(s.start) - x) < 7);
      this.canvas.style.cursor = near ? "col-resize" : "default";
      return;
    }
    if (drag.kind === "scrub") this.app.seek(Math.max(0, this.ms(x)));
    else if (drag.kind === "pan") this.setView(drag.start - ((x - drag.x0) / Math.max(1, this.width() - LEFT)) * this.span, this.span);
    else if (drag.kind === "edge") {
      const s = m.sections, i = drag.i;
      drag.value = Math.min(Math.max(this.snapped(this.ms(x)), s[i - 1].start + 500), s[i].end - 500);
      s[i].start = s[i - 1].end = drag.value;
      s[i].user = s[i - 1].user = true;
      this.draw();
    } else if (drag.kind === "move") {
      if (!drag.moved && Math.abs(x - drag.x0) <= 4) return;
      drag.moved = true;
      const delta = this.snapped(drag.lead + ((x - drag.x0) / Math.max(1, this.width() - LEFT)) * this.span) - drag.lead;
      for (const [q, old] of drag.items) q.t = Math.trunc(inside(old + delta, 0, this.duration() - 50));
      this.draw();
    }
  }

  release() {
    const drag = this.drag;
    this.drag = null;
    if (!drag) return;
    if (drag.kind === "edge" && drag.value !== drag.before) this.app.op("drag_boundary", { i: drag.i, ms: drag.value });
    else if (drag.kind === "move" && !drag.moved && drag.next) {
      this.app.selected = new Set([drag.next]);
      this.app.selectionChanged();
      this.draw();
    } else if (drag.kind === "move" && drag.moved) this.app.op("move_events", { times: Object.fromEntries(drag.items.map(([q]) => [q.id, q.t])) });
  }

  wheel(ev) {
    if (!this.map) return;
    ev.preventDefault();
    const unit = ev.deltaMode === 1 ? 40 : 1;
    const dx = ev.deltaX * unit, dy = ev.deltaY * unit;
    if (ev.shiftKey || Math.abs(dx) > Math.abs(dy)) this.setView(this.start + ((dx || dy) / 800) * this.span, this.span);
    else if (dy) this.zoom(dy < 0 ? 0.8 : 1.25, this.ms(this.point(ev)[0]));
  }
}
