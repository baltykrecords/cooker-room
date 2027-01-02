// The eleven tabs on the right (the desktop's build_* and show_inspector methods).
import { setText, tr } from "./i18n.js";
import { el, fitCanvas, fmt, rgba } from "./util.js";
import { button, check, colorButton, confirm, dialog, form, group, note, number, row, select, slider, timeEdit } from "./widgets.js";

export const TABS = ["Inspector", "Sections", "Special effects", "Layers", "Show quality", "Design", "Effects", "Colours", "Music", "Analysis", "Performance"];

// how the colour of an effect is shown: one colour, several, or the whole rainbow
const RAINBOW = "linear-gradient(90deg, #ff3030, #ffb000, #ffee30, #30e060, #30c8ff, #5060ff, #d050ff)";
export const paint = (c) => (c === "rainbow" ? RAINBOW : c === "multi" ? "conic-gradient(#ff3b6b 0 20%, #ffe838 0 40%, #3df58a 0 60%, #4f7bff 0 80%, #b45cff 0)"
  : Array.isArray(c) ? `linear-gradient(90deg, ${c.map((x, i) => `${x} ${(i * 100) / c.length}% ${((i + 1) * 100) / c.length}%`).join(", ")})` : c);
const chip = (c, title) => el("span", { class: "chip", title, style: `background:${paint(c)}` });
const USUAL_NAMES = { confetti: ["Paper colour", "many colours", "Many colours"], flame_burst: ["Fire colour"], fire: ["Fire colour"], strobe: ["Strobe colour"],
  screen_strobe: ["Strobe colour"], mirrorball: ["Mirror ball colour"] };

// ---------- inspector ----------
function segmentInspector(page, app) {
  const [name, k] = app.picked;
  const layer = app.map.instruments.layers[name];
  const s = layer?.segments[k];
  if (!s) return false;
  const change = (field, value) => app.op("change_segment", { name, k, field, value });
  const evidence = Object.entries(s.evidence).map(([source, v]) => [source, el("span", { text: v.toFixed(2) })]);
  page.append(
    el("p", { text: `${layer.label}: ${fmt(s.start)} to ${fmt(s.end)}` }),
    form([
      ["Start", timeEdit(s.start, (v) => change("start", v))],
      ["End", timeEdit(s.end, (v) => change("end", v))],
      ["Fade-in (ms)", timeEdit(s.fade_ms, (v) => change("fade_ms", v))],
      ["Activity (%)", number(Math.round(s.intensity * 100), 0, 100, 1, 0, (v) => change("activity", v))],
      ["Confidence", el("span", { text: s.user ? "set by you" : `${Math.trunc(s.confidence * 100)}%` })],
      ["Trend", el("span", { text: s.trend })],
      ["Entrance", el("span", { text: s.entrance + (s.fade_ms ? ` over ${(s.fade_ms / 1000).toFixed(1)} s` : "") })],
    ]),
    group("Evidence, average over this segment (model scores are not probabilities of being right)", form(evidence)),
    button("Delete segment (false detection)", () => { app.picked = null; change("delete"); }),
  );
  return true;
}

// the Studio FX figures that this event can take (cooker/stagefx.py: choices)
function figuresFor(e, meta) {
  if (e.type === "lasers") return e.value === "off" ? [] : meta.figures.lasers;
  if (e.type === "movement") return meta.figures.heads;
  if (e.type === "pattern" && e.groups?.length === 1) return Object.keys(meta.figures.groups).filter((k) => meta.figures.groups[k].includes(e.groups[0]));
  return [];
}

function inspector(page, app) {
  const meta = app.meta, chosen = app.chosen();
  if (!chosen.length && app.map && app.picked && segmentInspector(page, app)) return;
  if (!chosen.length) {
    const kinds = select(meta.templates.map((k) => [k, k]), app.addKind, (v) => { app.addKind = v; });
    page.append(el("p", { text: "Click an event on the timeline, Shift-click for several, or add one:" }), kinds,
      button("Add at cursor", () => app.addEvent(app.addKind)));
    return;
  }
  const inspect = (field, value) => app.op("inspect", { ids: chosen.map((e) => e.id), field, value });
  const combo = (items, value, on) => select(items.map((i) => [i, i]), value, on);
  if (chosen.length > 1) {
    page.append(el("p", { text: `${chosen.length} events selected` }), form([
      ["Move by (seconds)", number(0, -600, 600, 0.01, 3, (v) => inspect("move_by", v))],
      ["Intensity (%)", number(0, 0, 100, 5, 0, (v) => inspect("intensity", v))],
      ["Colour", colorButton(null, (c) => inspect("color", c), "choose for all")],
      ["Send to group", combo(["choose", ...meta.groups], "choose", (g) => g !== "choose" && inspect("send_to_group", g))],
    ]));
    return;
  }
  const e = chosen[0], rows = [];
  const near = app.timeline.neighbours(e); // what lies on top of each other on the timeline
  if (near.length > 1) {
    page.append(el("p", { class: "note", text: "More than one thing happens here. Choose which one to edit (or click the same place again):" }),
      el("div", { class: "row stack" }, near.map((q) => button("", () => { app.selected = new Set([q.id]); app.picked = null; app.selectionChanged(); app.timeline.draw(); },
        { class: q.id === e.id ? "selected" : "" }, )).map((b, i) => {
        b.append(chip(app.timeline.colourOf(near[i])), el("span", { text: near[i].type }), el("span", { raw: ` ${fmt(near[i].t).slice(4, 10)}` }));
        return b;
      })));
  }
  rows.push(["Type", combo([...meta.templates, ...(e.type === "hits" ? ["hits"] : [])], e.type, (v) => inspect("type", v))]);
  const figures = figuresFor(e, meta);
  if (figures.length) {
    rows.push(["Studio figure", combo(["base", ...figures], e.stage || "base", (v) => inspect("stage", v))]);
    if (e.stage) {
      rows.push(["Direction", select([[1, "Forward"], [-1, "Backward"]], e.direction ?? 1, (v) => inspect("direction", v))]);
      if (e.type !== "pattern") rows.push(["Cycle (beats)", number(e.cycle ?? 8, 2, 64, 1, 2, (v) => inspect("cycle", v))]);
      if (e.type === "lasers") {
        if (["wall","ceiling","helix","bloom","scissors"].includes(e.stage))
          rows.push(["Lift",number(e.lift ?? 1,.5,1.4,.05,2,v=>inspect("lift",v))]);
        rows.push(["Blend (beats)",number(e.blendBeats ?? 1,.15,4,.1,2,v=>inspect("blendBeats",v))]);
        rows.push(["Spread", number(e.spread ?? 1, 0.5, 1.4, 0.05, 2, (v) => inspect("spread", v))]);
        for (const [bank, text] of [["front", "Front"], ["side", "Side"], ["rear", "Rear"], ["corners", "Corners"]]) {
          rows.push([text, combo(["auto", "base", ...(bank === "corners" ? ["cage"] : figures)], e.banks?.[bank] || "auto", (v) => inspect("bank", [bank, v]))]);
        }
      }
    }
  }
  rows.push(["Start", timeEdit(e.t, (v) => inspect("start", v))]);
  if ("dur" in e) {
    rows.push(["End", timeEdit(e.t + e.dur, (v) => inspect("end", v))]);
    rows.push(["Duration (s)", number(e.dur / 1000, 0.05, 240, 0.05, 3, (v) => inspect("duration", v))]);
  }
  if (["fade", "set_color", "set_intensity"].includes(e.type)) rows.push(["Transition (s, 0 is instant)", number((e.dur || 0) / 1000, 0, 30, 0.1, 3, (v) => inspect("transition", v))]);
  if ("intensity" in e || ["fade", "pattern", "pulse", "flash"].includes(e.type)) rows.push(["Intensity (%)", number((e.intensity ?? 1) * 100, 0, 100, 5, 0, (v) => inspect("intensity", v))]);
  if ("groups" in e && !["strobe", "effect", "set_intensity"].includes(e.type)) rows.push(["Colour", colorButton(e.color, (c) => inspect("color", c), "section colour")]);
  if (USUAL_NAMES[e.type]) { // confetti, fire, strobes and the mirror ball may wear a colour of their own
    const [label, empty = "usual colour", back = "Usual colour"] = USUAL_NAMES[e.type];
    rows.push([label, colorButton(e.color, (c) => inspect("color", c), empty)]);
    if (e.color) rows.push(["", button(back, () => inspect("color", null))]);
  }
  if (e.type === "pattern") {
    rows.push(["Pattern and direction", combo(meta.patterns, e.pattern, (v) => inspect("pattern", v))]);
    if ("times" in e) rows.push([`Steps on ${e.times.length} musical hits`, button("Use a fixed delay instead of the music", () => inspect("fixed_delay"))]);
    else {
      rows.push(["Delay between steps (s)", number(e.step / 1000, 0.05, 8, 0.05, 3, (v) => inspect("step", v))]);
      rows.push(["Repetitions", number(Math.round(e.dur / e.step), 1, 4000, 1, 0, (v) => inspect("repetitions", v))]);
    }
    rows.push(["Each light stays on (s)", number(e.hold / 1000, 0.05, 8, 0.05, 3, (v) => inspect("hold", v))]);
    const maximum = meta.fixtures_count[(e.groups || [""])[0]];
    if (maximum) {
      const input = el("input", { type: "text", value: (e.fixtures || []).join(","), placeholder: `all, or e.g. 1-4,7 of ${maximum}, left to right` });
      input.addEventListener("change", () => inspect("fixtures", input.value));
      rows.push(["Single lights", input]);
    }
  }
  if (e.type === "movement") {
    rows.push(["Path", combo(meta.moves, e.pattern, (v) => inspect("path", v))]);
    rows.push(["Speed", number(e.speed, 0.25, 3, 0.05, 2, (v) => inspect("speed", v))]);
    rows.push(["Size", number(e.range, 0.25, 2, 0.05, 2, (v) => inspect("range", v))]);
  }
  if (e.type === "effect") {
    rows.push(["Effect", combo(meta.effects, e.effect, (v) => inspect("effect", v))]);
    rows.push(["Speed", number(e.speed ?? 1, 0.25, 3, 0.05, 2, (v) => inspect("speed", v))]);
  }
  if (e.type === "strobe" || e.type === "screen_strobe") rows.push(["Flashes per second", number(e.rate, 1, 3, 0.5, 1, (v) => inspect("rate", v))]);
  if (e.type === "lasers") {
    const now = e.colors === "rainbow" ? "rainbow" : e.colors ? "palette" : "one";
    rows.push(["Beam colours", select([["one", "One colour"], ["rainbow", "Rainbow"], ["palette", "Palette colours"]], now, (v) => inspect("beam_colours", v))]);
  }
  for (const [kind, choices] of [["flame_burst", meta.flames], ["lasers", meta.laser_modes], ["fan_speed", meta.fans], ["fire", meta.fires]]) {
    if (e.type === kind) rows.push(["Setting", combo(choices, e.value, (v) => inspect("setting", v))]);
  }
  if (e.type === "smoke") rows.push(["Smoke (0-4)", number(e.value, 0, 4, 1, 0, (v) => inspect("amount", v))]);
  if (e.type === "fog") rows.push(["Floor fog (0-1)", number(e.value, 0, 1, 0.1, 2, (v) => inspect("amount", v))]);
  if (e.type === "mirrorball") rows.push(["Mirror ball (0 retracts)", number(e.value, 0, 1, 0.1, 2, (v) => inspect("amount", v))]);
  page.append(form(rows));
  if ("groups" in e) {
    page.append(group("Fixture groups", meta.groups.map((g) => check(meta.labels[g], e.groups.includes(g), (on) => inspect("group", [g, on])))));
  }
  page.append(el("p", { text: e.suggested ? "Suggestion: not in the show until you keep it." : e.off ? "Disabled." : e.manual ? "Your edit. Rebuilding keeps it." : "Made by the generator." }));
}

// ---------- sections ----------
// a part that was not renamed is called after its type, in the language of the page
export const sectionName = (s) => (s.name === s.type ? tr(s.name) : s.name);

function sections(page, app) {
  const meta = app.meta, m = app.map, palette = app.view.palette;
  const head = el("tr", {}, ["", "Name", "Type", "Start", "End", "Sure", "Palette", "Colours", "Lasers", "Character"].map((t) => el("th", { text: t })));
  const body = (m?.sections || []).map((s, i) => {
    const view = palette.sections[i] || { auto: "", colors: [] };
    const name = el("input", { type: "text", value: sectionName(s), maxLength: 16, class: "name" });
    name.addEventListener("change", () => app.op("rename_section", { i, name: name.value }));
    const line = el("tr", { class: app.rows.has(i) ? "selected" : "" },
      el("td", { class: "pick", text: String(i + 1), title: "Select this part (Ctrl or Shift for several)" }),
      el("td", {}, name),
      el("td", {}, select(meta.section_types.map((t) => [t, t]), s.type, (kind) => app.op("set_section_type", { i, kind }))),
      el("td", {}, timeEdit(s.start, (ms) => app.op("set_boundary", { i, ms }))),
      el("td", {}, timeEdit(s.end, (ms) => app.op("set_boundary", { i: i + 1, ms }))),
      el("td", { text: s.user ? "yours" : `${Math.trunc(s.confidence * 100)}%` }),
      el("td", {}, select([["", `Auto: ${view.auto}`], ...palette.names.map((p) => [p.name, p.name, true])], s.palette || "", (value) => app.op("set_section_palette", { i, name: value }))),
      el("td", { class: "swatches" }, view.colors.map((c, k) => colorButton(c, (color) => app.op("set_section_color", { i, k, color }), "", { blank: true }))),
      el("td", { class: "nowrap" }, select(Object.entries(meta.section_lasers), s.lasers || "", (mode) => app.op("set_section_lasers", { i, mode }), { title: "Colours of the laser beams in this part" }),
        view.lasers === null || view.lasers === undefined ? el("span", { class: "dim", text: "no lasers" }) : view.lasers.length ? chip(view.lasers, view.lasers === "rainbow" ? "Rainbow lasers here" : "Beam colours") : null),
      el("td", { class: "nowrap", raw: `${tr(s.character)} · ${s.elements.map(tr).join(", ")}` }));
    line.addEventListener("pointerdown", (ev) => {
      if (["INPUT", "SELECT", "BUTTON"].includes(ev.target.tagName)) return;
      if (ev.ctrlKey || ev.metaKey) app.rows.has(i) ? app.rows.delete(i) : app.rows.add(i);
      else if (ev.shiftKey && app.rows.size) {
        const from = Math.min(...app.rows);
        for (let r = Math.min(from, i); r <= Math.max(from, i); r++) app.rows.add(r);
      } else app.rows = app.rows.size === 1 && app.rows.has(i) ? new Set() : new Set([i]);
      app.renderPanel();
    });
    return line;
  });
  const act = (op) => () => app.op(op, { rows: [...app.rows], t: app.player.positionMs() });
  const split = () => app.op("split_section", { t: app.timeline.snapped(app.player.positionMs()) });
  page.classList.add("fill"); // the table scrolls inside, so both of its scroll bars stay in sight
  page.append(el("div", { class: "row" }, button("Split at cursor", split), button("Merge with next", act("merge_section")), button("Duplicate", act("duplicate_section")),
      button("New at cursor", split), button("Delete", act("delete_section")), button("Regenerate selected", act("regenerate_sections"))),
    el("div", { class: "tablewrap" }, el("table", {}, el("thead", {}, head), el("tbody", {}, body))));
}

// ---------- special effects ----------
const painted = (box, colour) => { box.querySelector("button").style.background = paint(colour); return box; };

function suggestions(page, app) {
  const rows = app.view.suggestions;
  const play = (s) => { if (s) { app.seek(Math.max(0, s.t - 3000)); app.player.play(); } };
  const body = rows.map((s) => {
    const box = el("input", { type: "checkbox", checked: s.on, disabled: !s.available });
    box.addEventListener("change", () => app.op("set_moments", { chosen: { [s.id]: box.checked } }));
    const line = el("tr", { class: app.suggestion === s.id ? "selected" : "", ondblclick: () => play(s) },
      el("td", { class: "nowrap" }, el("label", { class: "check" }, box, el("span", { text: fmt(s.t).slice(3, 8) }))),
      el("td", { class: "nowrap", text: s.title }),
      el("td", { class: "swatches nowrap moment" }, s.can_colour
        ? [painted(colorButton(s.own ? s.colour : null, (color) => app.op("set_moment_colour", { id: s.id, color }), "", { blank: true, title: "Colour of this effect. Click to choose another." }), s.colour),
          s.own ? button("×", () => app.op("set_moment_colour", { id: s.id, color: null }), { class: "small", title: "Usual colour" }) : null]
        : chip(s.colour)), el("td", { class: "why", text: s.why }));
    line.addEventListener("click", () => {
      app.suggestion = s.id;
      for (const other of line.parentNode.children) other.classList.toggle("selected", other === line);
    });
    return line;
  });
  const all = (on) => () => rows.length && app.op("set_moments", { chosen: Object.fromEntries(rows.map((s) => [s.id, on])) });
  page.append(note("Moments this song is made for. Untick one to leave it out. Double-click a row to watch it in the preview."),
    el("div", { class: "tablewrap" }, el("table", {}, el("thead", {}, el("tr", {}, ["Time", "Effect", "Colour", "Why here"].map((t) => el("th", { text: t })))), el("tbody", {}, body))),
    row(button("▶ Watch selected", () => play(rows.find((s) => s.id === app.suggestion)), { title: "Plays the preview from just before this moment" }),
      button("Use all", all(true), { title: "Tick every suggestion" }), button("Use none", all(false), { title: "Untick every suggestion" })));
}

// ---------- layers ----------
function layers(page, app) {
  const meta = app.meta, off = app.view.settings.layers_off;
  page.append(note("Show: draw the lane on the timeline. Use: let the layer influence the lights. Click a segment on the timeline to see the evidence and edit it."));
  for (const name of [...meta.lane_order, "harmony"]) {
    const line = el("div", { class: "layer" }, el("span", { class: "grow", text: meta.lane_names[name] }),
      check("Show", !app.timeline.hidden.has(name), (on) => {
        on ? app.timeline.hidden.delete(name) : app.timeline.hidden.add(name);
        app.picked = null;
        app.timeline.draw();
      }));
    if (name !== "harmony") {
      line.append(check("Use", !off.includes(name), (on) => app.op("set_setting", { key: "layers_off", value: on ? off.filter((n) => n !== name) : [...off, name] })),
        button("Add segment at cursor", () => app.addSegment(name)));
    }
    page.append(line);
  }
  page.append(note("Electric piano is not listed: neither model can tell it from piano or synth."));
}

// ---------- show quality ----------
function drawActivation(canvas, app) {
  const [p, width, height] = fitCanvas(canvas);
  if (!width || !height) return;
  p.fillStyle = "#000000";
  p.fillRect(0, 0, width, height);
  const data = app.evaluation?.timeline;
  if (!data || !data.t.length) return;
  const LEFT = 96, groups = Object.entries(data.groups), count = data.t.length;
  const w = width - LEFT, rowHeight = Math.max(8, (height - 90) / groups.length);
  p.font = "10px system-ui, sans-serif";
  const columns = Math.max(1, Math.min(count, Math.floor(w)));
  groups.forEach(([name, values], n) => {
    const y = 16 + n * rowHeight;
    p.fillStyle = "#b59c8d";
    p.fillText(tr(app.meta.labels[name]), 4, y + rowHeight - 2);
    for (let c = 0; c < columns; c++) {
      const a = Math.floor((c * count) / columns), b = Math.max(a + 1, Math.floor(((c + 1) * count) / columns));
      let v = 0;
      for (let i = a; i < b; i++) v += values[i];
      p.fillStyle = rgba("#ff7a14", Math.min(1, v / (b - a)));
      p.fillRect(LEFT + (c * w) / columns, y, w / columns + 0.6, rowHeight - 1);
    }
  });
  const base = height - 6;
  p.fillStyle = "#f4e6d0";
  p.fillText(tr("Room fullness"), 4, base - 30);
  p.strokeStyle = "#ff4d00";
  p.lineWidth = 1.2;
  p.beginPath();
  for (let c = 0; c < columns; c++) {
    const v = data.density[Math.floor((c * count) / columns)];
    c ? p.lineTo(LEFT + (c * w) / columns, base - v * 62) : p.moveTo(LEFT, base - v * 62);
  }
  p.stroke();
  const total = data.t[data.t.length - 1] || 1;
  for (const s of app.map.sections) {
    const x = LEFT + (s.start / 1000 / total) * w;
    p.fillStyle = "rgba(255,255,255,0.35)";
    p.fillRect(x, 0, 1, height);
    p.fillStyle = "#ffffff";
    p.fillText(sectionName(s), x + 2, 11);
  }
  canvas.onpointerdown = (ev) => {
    const x = ev.clientX - canvas.getBoundingClientRect().left;
    if (x > LEFT) app.seek(Math.trunc(((x - LEFT) / (width - LEFT)) * total * 1000));
  };
}

function quality(page, app) {
  const canvas = el("canvas", { class: "activation" });
  const list = el("ul", { class: "list" }, (app.evaluation?.lines || []).map(([text, t]) =>
    el("li", { text, class: t === null ? "" : "jump", ondblclick: t === null ? null : () => app.seek(t) })));
  page.append(row(button("Evaluate show", () => app.op("evaluate_show")), button("Repair weak spots", () => app.op("repair_show")),
    button("New variation", () => app.op("new_variation"))), canvas, list);
  requestAnimationFrame(() => drawActivation(canvas, app));
}

// ---------- design ----------
function design(page, app) {
  const meta = app.meta, o = app.view.settings;
  const set = (key) => (value) => app.op("set_setting", { key, value });
  const rows = [
    ["Chorus look", select([["auto", "Auto (from the song)"], ...Object.entries(meta.looks)], o.chorus_look, set("chorus_look"),
      { title: "How choruses and drops move light through the room. \"New variation\" also tries another one." })],
    ["Laser colours", select(Object.entries(meta.laser_colours), o.laser_colours, set("laser_colours"), { title: "Whether the laser beams of one moment share a colour or show many" })],
    el("p", { text: app.view.chorus_info }),
  ];
  for (const [key, text, lo, hi, step] of [["intensity", "Overall intensity", 0.4, 1.3, 0.05], ["movement", "Movement intensity", 0.4, 1.8, 0.1],
    ["fade", "Transition smoothness", 0.25, 3, 0.25], ["variation", "Fixture variation", 0, 1, 0.1]]) rows.push([text, slider(o[key], lo, hi, step, set(key))]);
  rows.push(["Major effects at once", select([[1, "1"], [2, "2"], [3, "3"]], o.max_major, set("max_major"))]);
  for (const [key, text] of [["high_confidence", "Confidence needed for major effects"], ["low_confidence", "Ignore predictions below"]]) rows.push([text, slider(o[key], 0.2, 0.9, 0.05, set(key))]);
  for (const [key, text] of [["blackout", "Blackout before a drop"], ["flashes", "Flash accents"], ["follow", "Follow the notes, voice and stops"],
    ["rush", "Blink faster when the music speeds up (builds, risers, fills)"]]) rows.push(check(text, o[key], set(key)));
  rows.push(check("Studio FX · lasers, heads and accents", o.studio_fx !== false, set("studio_fx"), { title: "Adds the new figures to chosen moments. Minimal density leaves them out." }));
  rows.push(check("Colourful quiet parts (blues and violets)", o.calm_colours === "contrast", (v) => set("calm_colours")(v ? "contrast" : "palette")));
  rows.push(check("Check the show and repair weak spots after generating", o.quality_pass, set("quality_pass")));
  const mapping = [["kick", "Kick"], ["bass", "Bass"], ["snare", "Snare and clap"], ["hats", "Hi-hats"], ["vocals", "Vocals"], ["melody", "Melody"], ["energy", "Energy"],
    ["piano", "Piano"], ["synth", "Synth"], ["pads", "Sustained layer"], ["lead", "Melodic layer"], ["guitar", "Guitar"], ["strings", "Strings"]]
    .map(([part, text]) => [text, select(meta.groups.filter((g) => part !== "vocals" || !["DANCE_FLOOR", "FLOOR_LEDS"].includes(g)).map((g) => [g, meta.labels[g]]),
      part === "vocals" && ["DANCE_FLOOR", "FLOOR_LEDS"].includes(o.mapping[part]) ? "SPOTLIGHTS" : o.mapping[part], (g) => app.op("set_mapping", { part, group: g }))]);
  page.append(form(rows), group("Which fixtures answer to the music", form(mapping)));
}

// ---------- effects ----------
function effects(page, app) {
  const meta = app.meta, o = app.view.settings;
  page.append(el("p", { text: "The generator only uses what is ticked." }));
  // effects that may wear a colour of their own have the choice right next to them
  const tint = (key, title, choices) => {
    const now = o[key] || "usual", own = !(now in choices), set = (value) => app.op("set_setting", { key, value });
    return [select([...Object.entries(choices), ["own", "One colour of your choice"]], own ? "own" : now, (v) => set(v === "own" ? (key === "confetti_colour" ? "#FF4D00" : "#22D3EE") : v), { title }),
      own ? colorButton(now, set) : null];
  };
  const tints = { confetti: ["confetti_colour", "Confetti colour", meta.confetti_colours], flames: ["fire_colour", "Fire colour", meta.tint_colours],
    strobes: ["strobe_colour", "Strobe colour", meta.tint_colours], mirror: ["ball_colour", "Mirror ball colour", meta.tint_colours] };
  for (const [key, text] of Object.entries(meta.fx_names)) {
    page.append(el("div", { class: "fxrow" }, check(text, o.fx[key], async (on, box) => {
      if (on && (key === "strobes" || key === "screen_strobe")) {
        const yes = await confirm("Strobes", [el("p", { class: "warn", text: app.plainWarning() }), el("p", { text: "Switch strobes on?" })], "Yes", "No", true);
        if (!yes) { box.checked = false; return; }
      }
      app.op("set_effect", { key, value: on }, "Rebuilding the show…");
    }), tints[key] ? tint(...tints[key]) : null));
  }
  page.append(note("Flashes are never red: a red strobe turns warm white."));
  page.append(check("Let the show deploy the mirror ball by itself", o.auto_mirror, (v) => app.op("set_setting", { key: "auto_mirror", value: v })));
  const strobe = [["rate", "Flashes per second", 1, 3, 0.5], ["duration", "Seconds", 0.1, 3, 0.1], ["intensity", "Intensity", 0.05, 1, 0.05]]
    .map(([key, text, lo, hi, step]) => [text, slider(o.strobe[key], lo, hi, step, (value) => app.op("set_strobe", { key, value }))]);
  strobe.push(["Lights", select(["STROBES", "MOVING_HEADS", "BLINDERS", "SPOTLIGHTS"].map((g) => [g, meta.labels[g]]), o.strobe.group, (value) => app.op("set_strobe", { key: "group", value }))]);
  page.append(group("Strobe", form(strobe)));
}

// ---------- colours ----------
export async function paletteEditor(app, name, colors, taken) {
  const draft = [...colors];
  const input = el("input", { type: "text", value: name, maxLength: 40 });
  const strip = el("div", { class: "strip" });
  const problem = el("p", { class: "warn" });
  const rows = app.meta.palette_slots.map(([slot, use], i) => {
    const holder = el("div", {});
    const show = () => holder.replaceChildren(colorButton(draft[i], (c) => { draft[i] = c; show(); paint(); }));
    show();
    return [`${slot}  (${use})`, holder];
  });
  const paint = () => strip.replaceChildren(...draft.map((c) => el("span", { style: `background:${c}` })));
  paint();
  const check_ = () => {
    const value = input.value.trim();
    if (!value) setText(problem, "Give the palette a name.");
    else if (app.meta.builtin_palettes.includes(value) || value === "song" || value === "Auto" || taken.includes(value)) setText(problem, "A palette with this name already exists. Choose another name.");
    else return true;
    return false;
  };
  const saved = await dialog({ title: "Your palette", content: [form([["Name", input], ...rows]), strip, problem], buttons: [{ text: "Cancel", value: false }, { text: "Save", value: true, primary: true, check: check_ }] });
  return saved ? { name: input.value.trim(), colors: draft } : null;
}

function colours(page, app) {
  const meta = app.meta, o = app.view.settings, palette = app.view.palette;
  page.append(el("p", {}, el("b", { raw: palette.picked }), ": the song's main palette"),
    row(button("New palette", () => app.newPalette()), button("Edit", () => app.editPalette()), button("Delete", () => app.deletePalette(), { disabled: !palette.custom })),
    el("div", { class: "row main-colours" }, palette.colors.map((c, index) => colorButton(c, (color) => app.op("edit_palette", { index, color }), "", { blank: true, title: "Click to change this colour" }))));
  const parts = [check("Change colours from part to part", o.journey, (value) => app.op("set_setting", { key: "journey", value }))];
  for (const [part, text] of Object.entries(meta.parts)) {
    const options = [["", `Auto: ${palette.part_auto[part]}`], [meta.song_palette_value, "Same as the song"], ...palette.names.map((p) => [p.name, p.name, true])];
    parts.push([text, select(options, o.part_palettes[part] || "", (name) => app.op("set_part_palette", { part, name }))]);
  }
  parts.push(el("p", { class: "note", text: "One section on its own: the Palette column in the Sections tab." }));
  page.append(group("Colours per part of the song", form(parts)), el("p", { text: "A colour chosen for a group replaces the section colour for it." }),
    form(meta.groups.filter((g) => g !== "STROBES").map((g) => [meta.labels[g], el("div", { class: "row tight" },
      colorButton(o.group_colors[g], (color) => app.op("set_group_color", { group: g, color }), "follow palette"),
      button("×", () => app.op("set_group_color", { group: g, color: null }), { class: "small", title: "Follow the palette" }))])));
}

// ---------- music ----------
function music(page, app) {
  const view = app.view, a = view.analysis_settings, m = app.map;
  const correct = (values) => app.op("correct", { values });
  const shift = d => correct({bar_offset: ((app.view.corrections?.bar_offset ?? 0)+d) % (app.map.tempo.beats_per_bar || 4)});
  const rows = [["BPM", number(m ? m.tempo.bpm : 40, 40, 220, 1, 2, (bpm) => app.op("apply_bpm", { bpm }))]];
  rows.push(row(button("−1 beat",()=>shift(-1)),button("+1 beat",()=>shift(1))));
  rows.push(row(button("Half time", () => correct({ tempo_scale: 0.5, bpm: null })), button("Double time", () => correct({ tempo_scale: 2, bpm: null })),
    button("First beat here", () => correct({ first_beat: app.player.positionMs() })), button("Bar starts here", () => correct({ first_downbeat: app.player.positionMs(), bar_offset: 0 })),
    button("Undo corrections", () => app.op("clear_corrections"))));
  rows.push(row(button("Beats −10 ms", () => app.op("nudge", { delta: -10 })), button("Beats +10 ms", () => app.op("nudge", { delta: 10 }))));
  rows.push(["Time signature", select([[0, "Detected"], [4, "4/4"], [3, "3/4"]], view.corrections.beats_per_bar || 0, (n) => correct({ beats_per_bar: n || null }))]);
  for (const [key, text] of [["drum_sensitivity", "Drum detection"], ["bass_sensitivity", "Bass detection"], ["vocal_sensitivity", "Vocal detection"], ["melody_sensitivity", "Melodic activity"],
    ["section_sensitivity", "Section detection"], ["build_sensitivity", "Build-up detection"], ["drop_sensitivity", "Drop detection"]]) {
    rows.push([text, slider(a[key], 0.5, 1.8, 0.1, (value) => app.op("reinterpret", { key, value }))]);
  }
  const fields = el("fieldset", { class: "plain", disabled: !m }, form(rows));
  page.append(fields, el("p", { text: "Changes reuse the model results, so they take seconds. Sections you edited are kept." }));
}

// ---------- analysis ----------
function analysis(page, app) {
  const list = el("ul", { class: "list" }, app.view.uncertain.map(([t, text]) => el("li", { text, class: "jump", ondblclick: () => app.seek(t) })));
  page.classList.add("fill");
  page.append(el("textarea", { readOnly: true, class: "maptext", value: tr(app.view.map_text) }), el("p", { text: "Uncertain predictions (double-click to listen)" }), list,
    row(button("Export Musical Map", () => app.exportMap()), button("Compare with another map", () => app.compareMap())));
}

// ---------- performance ----------
function performance_(page, app) {
  const a = app.view.analysis_settings;
  const set = (key) => (value) => app.op("set_analysis_setting", { key, value });
  page.append(form([
    ["Run models on", select([["auto", "Automatic (GPU if available)"], ["cpu", "CPU"], ["gpu", "GPU when available"]], a.device, set("device"))],
    ["Instrument analysis", select([["fast", "Fast: one tag model, window moved every 1.5 s"], ["balanced", "Balanced: two tag models, every 0.75 s"], ["detailed", "Detailed: two tag models, every 0.25 s"]], a.analysis_mode, set("analysis_mode"))],
    ["Source separation", select([[true, "On: separate vocals, piano, drums and bass"], [false, "Off: much less accurate, no vocals or piano stem"]], a.use_stems, set("use_stems"))],
    check("Low memory mode (slower)", a.low_memory, set("low_memory")),
  ]), el("p", { text: `Available on the server: ${app.meta.providers}` }), el("p", { text: "Quality and device apply to the next track you open." }), el("p", { text: app.meta.model_status }));
}

export const PANELS = {
  "Inspector": inspector, "Sections": sections, "Special effects": suggestions, "Layers": layers, "Show quality": quality, "Design": design,
  "Effects": effects, "Colours": colours, "Music": music, "Analysis": analysis, "Performance": performance_,
};
