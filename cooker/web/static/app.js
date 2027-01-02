// The window: toolbar, transport, keyboard, files and the talk with the server (cooker/ui/main.py).
import { Game } from "./game.js";
import { languageSwitch, onLanguage, put, setText, tr } from "./i18n.js";
import { baltykUrl, chooseFile, download, el, fmt, parseTime } from "./util.js";
import { alert, button, check, confirm, dialog, select } from "./widgets.js";
import { PANELS, TABS, paletteEditor } from "./panels.js";
import { About } from "./about.js";
import { Notice } from "./notice.js";
import { Overlay, Tutorial, lineWords } from "./overlay.js";
import { Player } from "./player.js";
import { Rescue } from "./rescue.js";
import { beatPeriod } from "./playback.js";
import { Stage } from "./stage.js";
import { Timeline } from "./timeline.js";

const $ = (id) => document.getElementById(id);
const AUDIO = [".mp3", ".wav", ".flac", ".ogg"];
const isAudio = (file) => file && AUDIO.some((ext) => file.name.toLowerCase().endsWith(ext));
const stem = (name) => name.replace(/\.[^.]*$/, "");
const stored = {
  get: (key) => { try { return sessionStorage.getItem(key); } catch { return null; } },
  set: (key, value) => { try { sessionStorage.setItem(key, value); } catch { /* not essential */ } },
};

class App {
  constructor() {
    this.map = null;
    this.wave = null;
    this.events = [];
    this.view = null;
    this.rev = null;
    this.selected = new Set();
    this.picked = null;
    this.rows = new Set();
    this.clipboard = [];
    this.tab = "Inspector";
    this.snap = "Beat";
    this.loop = null;
    this.loopOn = false;
    this.addKind = "pattern";
    this.evaluation = null;
    this.suggestion = null;
    this.reference = null; // the show remembered with "Pin A"
    this.comparing = false;
    this.audioFile = null; // the browser's own copy of the track, for playback and for sending it again
    this.job = null;
    this.chain = Promise.resolve();
    this.drawn = "";
    this.inFile = false; // the show was saved to a file or opened from one
    this.savedForThem = false; // that file was saved by the page, not by the person
    this.rescue = new Rescue(this);
    this.page = Math.random().toString(36).slice(2); // tells open pages apart
    this.warning = ""; // time left to an update, for the title of the tab
  }

  // ---------- server ----------
  async api(path, options = {}) {
    const headers = { "X-Cooker": "1", ...options.headers };
    let response;
    try {
      response = await fetch(path, { ...options, headers });
    } catch {
      throw new Error("The server cannot be reached. Check the internet connection and try again.");
    }
    if (response.status === 401) {
      this.leaving = true;
      location.reload();
      throw new Error("Sign in again.");
    }
    if (!response.ok) {
      let detail = `The server answered with an error (${response.status}).`;
      try { detail = (await response.json()).detail || detail; } catch { /* not JSON */ }
      const error = new Error(typeof detail === "string" ? detail : "That could not be done.");
      error.status = response.status;
      throw error;
    }
    return response;
  }

  async json(path, body, method = "POST", signal = undefined) {
    const options = body === undefined ? { signal } : { method, headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) };
    return (await this.api(path, options)).json();
  }

  session(path = "") { return `api/sessions/${this.sid}${path}`; }

  // ---------- start ----------
  async start() {
    this.meta = await this.json("api/meta");
    this.player = new Player(() => (this.map ? this.map.track.duration_ms : 0));
    this.overlay = new Overlay($("overlay"), this);
    this.tutorial = new Tutorial(this);
    this.about = new About(this);
    this.stage = new Stage($("stage"), this);
    this.timeline = new Timeline($("timeline-area"), $("timeline-scroll"), this);
    this.build();
    this.notice = new Notice(this);
    const previous = stored.get("cooker.session");
    let state = null;
    if (previous) {
      this.sid = previous;
      try { state = await this.json(this.session()); } catch { this.sid = null; }
    }
    if (!this.sid) {
      this.sid = (await this.json("api/sessions", {})).id;
      stored.set("cooker.session", this.sid);
      state = await this.json(this.session());
    }
    this.apply(state);
    if (state.job && ["queued", "working"].includes(state.job.status)) {
      this.overlay.working(state.job.name, state.job.note);
      this.watch();
    } else if (this.map) {
      this.timeline.setView(0, Math.min(90000, this.map.track.duration_ms));
      if (state.audio.on_server) this.player.load(this.session("/audio"));
    } else {
      this.overlay.welcome();
      if (!Tutorial.seen()) this.tutorial.open(true);
    }
    this.tick();
    this.watchLine();
    this.rescue.offer().then((found) => Notice.greet(this, found));
    onLanguage(() => this.translated());
  }

  // the language was changed: the page is already translated, this redraws what is painted or put together here
  translated() {
    this.baltyk.href = baltykUrl();
    this.showNow();
    this.title();
    this.renderPanel();
    this.overlay.tick();
    this.timeline.draw();
    this.stage.draw();
  }

  // how many people are being served and waiting, refreshed for everybody
  async watchLine() {
    for (let round = 0; ; round++) {
      // a hidden page asks less often, but still hears about an update
      if (!document.hidden || round % 4 === 0) {
        try {
          this.line = await this.json(`api/queue?page=${this.page}&work=${this.map || this.busy() ? 1 : 0}`, undefined, "GET", AbortSignal.timeout(8000));
          const words = lineWords(this.line);
          setText(this.queueNote, lineWords(this.line, true));
          put(this.queueNote, "title", `${words}. Tracks are analyzed one at a time, in the order they arrive.`);
          this.queueNote.classList.toggle("busy", !!(this.line.running || this.line.waiting));
          for (const node of document.querySelectorAll(".queueline")) setText(node, words);
          this.notice.heard(this.line);
          this.rescue.keep(this.line.update !== null);
        } catch { this.notice.lost(); }
      }
      await new Promise((r) => setTimeout(r, 5000));
    }
  }

  // ---------- layout ----------
  build() {
    const bar = $("toolbar");
    const needs = (node) => { node.dataset.needs = "track"; return node; };
    this.openButton = button("Open track", () => this.openTrack(), { primary: true, title: "Analyze an audio file (Ctrl+O). You can also drop it on the window.", dataset: { tour: "open" } });
    this.cancelButton = button("Cancel", () => this.cancel(), { title: "Stop the analysis (Esc). Nothing is changed.", hidden: true });
    this.openProjectButton = button("Open project", () => this.openProject(), { title: "Reopen saved work" });
    this.exportButton = needs(button("Export preset", () => this.exportPreset(), { primary: true, title: "Check the show and copy it for the game (Ctrl+E)", dataset: { tour: "export" } }));
    const setting = (key) => (value) => this.op("set_setting", { key, value });
    this.modeBox = select([["automatic", "Automatic"], ["professional", "Professional"], ["manual", "Manual assisted"]], "professional", setting("mode"));
    this.paletteBox = el("select", { title: "The song's main palette. Auto picks one for each song. Each part of the song can have its own: see the Colours and Sections tabs." });
    this.paletteBox.addEventListener("change", () => setting("palette")(this.paletteBox.value));
    this.paletteStrip = el("span", { class: "palette-strip" });
    this.densityBox = select(this.meta.density.map((k) => [k, k[0].toUpperCase() + k.slice(1)]), "balanced", setting("density"), { title: "How much is layered and how often the composition changes" });
    this.energyBox = select(Object.entries(this.meta.energy), "auto", (v) => this.chooseEnergy(v),
      { title: "How hard the show hits. Match the track: judged from loudness, drums and tempo.\nPeak: the whole room swings on the kick." });
    this.settingBoxes = [this.modeBox, this.paletteBox, this.densityBox, this.energyBox];
    const labelled = (text, ...nodes) => el("label", { class: "tool" }, el("span", { text }), ...nodes);
    bar.append(this.openButton, this.cancelButton, this.openProjectButton,
      needs(button("Save project", () => this.saveProject(), { title: "Save the analysis and your edits (Ctrl+S)", dataset: { tour: "save" } })),
      needs(button("Import preset", () => this.importPreset(), { title: "Load a preset made earlier, to edit it" })),
      this.exportButton,
      button("Help and info", () => this.about.open("help"), { title: "How to use the app, the tutorial, what changed in each version (F1)" }),
      el("span", { class: "separator" }),
      labelled("Mode", this.modeBox), labelled("Palette", this.paletteStrip, this.paletteBox), button("+", () => this.newPalette(), { title: "New palette: your own colours" }),
      labelled("Density", this.densityBox), labelled("Energy", this.energyBox),
      el("span", { class: "tail" }, (this.queueNote = el("span", { class: "queue-note", title: "Tracks are analyzed one at a time, in the order they arrive" })),
      this.about.badge(), button("Sign out", () => this.signOut()), languageSwitch(),
      (this.baltyk = el("a", { class: "baltyk", href: baltykUrl(), target: "_blank", rel: "noopener noreferrer", title: "Bałtyk Records (opens in a new tab, your work stays here)" },
        el("img", { src: "static/baltyk.webp", alt: "Bałtyk Records" })))));

    // what is playing now, and the comparison with a remembered version of the show
    this.live = el("span", { class: "now" });
    this.pinButton = needs(button("Pin A", () => this.pin(), { title: "Remember this version of the show until another track is opened. Editing and export always use the current show." }));
    this.compareButton = button("View A", () => this.compare(!this.comparing), { title: "Switch the preview between the remembered show and the current one, at the same moment" });
    this.expandButton = button("Expand", () => this.expand(), { title: "Make the stage as large as the window, or go back to editing (F11)" });
    $("live").append(this.live, this.pinButton, this.compareButton, this.expandButton);

    // transport
    const jump = el("input", { type: "text", placeholder: "Jump to 00:01:23.450", class: "jumpbox" });
    jump.addEventListener("keydown", (ev) => { if (ev.key === "Enter" && parseTime(jump.value) !== null) this.seek(parseTime(jump.value)); });
    this.clock = el("span", { class: "clock", text: fmt(0) });
    this.loopCheck = check("Loop", false, (on) => this.setLoop(on), { title: "Loop the selected events, or the section under the cursor" });
    $("transport").append(button("Play / Pause", () => this.toggle()), button("Stop", () => this.stop()), button("Restart", () => this.restart()), this.clock,
      select([0.5, 0.75, 1, 1.25, 1.5].map((v) => [v, `${Number.isInteger(v) ? v.toFixed(1) : v}×`]), 1, (v) => this.player.setSpeed(v)), this.loopCheck, jump);
    const filters = $("filters");
    filters.append(check("Calm preview", false, (on) => this.stage.setCalm(on)));
    for (const [name, groups] of [["Floor", ["DANCE_FLOOR", "FLOOR_LEDS"]], ["Ceiling", ["MAIN_CEILING_LEDS", "HEATING_ELEMENTS", "FAN_LIGHTING"]],
      ["Movers", ["MOVING_HEADS", "SPOTLIGHTS"]], ["Tubes", ["PIXEL_TUBES"]], ["Lasers", ["LASERS"]], ["Effects", ["EFFECTS"]]]) {
      filters.append(check(name, true, (on) => { groups.forEach((g) => (on ? this.stage.muted.delete(g) : this.stage.muted.add(g))); this.stage.draw(); }));
    }
    filters.append(this.volumeSlider());
    this.gameRow();

    // tabs
    for (const name of TABS) $("tabs").append(button(name, () => this.showTab(name), { role: "tab", dataset: { tab: name } }));

    // timeline toolbar
    const tools = $("timeline-tools");
    const snap = select(this.meta.snaps.map((s) => [s, s]), this.snap, (v) => { this.snap = v; });
    tools.append(el("label", { class: "tool" }, el("span", { text: "Snap" }), snap));
    for (const [text, slot] of [["−", () => this.timeline.zoom(1.5)], ["+", () => this.timeline.zoom(0.66)], ["Whole track", () => this.timeline.setView(0, 1e12)],
      ["Add event", () => this.addEvent("pattern")], ["Copy", () => this.copyEvents()], ["Paste", () => this.pasteEvents()],
      ["Duplicate", () => this.selected.size && this.op("duplicate_events", { ids: [...this.selected] })],
      ["Disable", () => this.op("disable_events", { ids: [...this.selected] })], ["Delete", () => this.deleteEvents()], ["Undo", () => this.op("undo")],
      ["Keep suggestion", () => this.op("keep_suggestions", { ids: [...this.selected] })], ["Keep all", () => this.op("keep_suggestions", { everything: true })],
      ["Rebuild show", () => this.op("rebuild_all", {}, "Rebuilding the show…")]]) tools.append(button(text, slot));

    this.splitter($("split-v"), (ev) => {
      const top = $("main").getBoundingClientRect().top;
      $("upper").style.height = `${Math.max(180, Math.min(ev.clientY - top, $("main").clientHeight - 140))}px`;
    });
    this.splitter($("split-h"), (ev) => {
      $("left").style.width = `${Math.max(300, Math.min(ev.clientX, $("upper").clientWidth - 320))}px`;
    });
    new ResizeObserver(() => { this.timeline.sync(); this.timeline.draw(); }).observe($("timeline-area"));
    new ResizeObserver(() => this.stage.draw()).observe($("stage"));
    this.keys();
    this.dropping();
    addEventListener("beforeunload", (ev) => {
      if (!this.leaving && this.view?.dirty && this.map) ev.preventDefault();
    });
    // an update need not wait for a closed page
    addEventListener("pagehide", () => { fetch(`api/leave?page=${this.page}`, { method: "POST", keepalive: true, headers: { "X-Cooker": "1" } }).catch(() => {}); });
  }

  volumeSlider() {
    const input = el("input", { type: "range", min: 0, max: 100, step: 1, value: Math.round(this.player.volume * 100) });
    const label = el("span", { class: "percent" });
    const show = () => { label.textContent = `${input.value}%`; };
    input.addEventListener("input", () => { this.player.setVolume(input.value / 100); show(); });
    show();
    return el("label", { class: "tool volume", title: "Only what you hear here; the preset does not change" }, el("span", { text: "Volume" }), input, label);
  }

  // ---------- following the game ----------
  gameRow() {
    this.game = new Game(this);
    this.gameCheck = check("Studio Test", false, (on) => this.setGame(on), { title: "The track plays here together with Music sync in Roblox Studio" });
    this.gameStatus = el("span", { class: "game-status", role: "status" });
    const offset = el("input", { type: "number", min: -1000, max: 1000, step: 10, value: 0, title: "Positive: the sound comes earlier. Negative: later." });
    offset.addEventListener("input", () => { this.game.offset = Math.max(-1000, Math.min(1000, Number(offset.value) || 0)); });
    $("filters").append(this.gameCheck);
    $("game").append(button("Copy Lua", () => this.copyLua(), { title: "Paste it once in the Command Bar, Server view, during Play" }),
      el("label", { class: "tool" }, offset, el("span", { text: "ms" })), this.gameStatus);
  }

  setGame(on) {
    $("game").hidden = !on;
    this.gameCheck.querySelector("input").checked = on;
    for (const node of $("transport").querySelectorAll("button, select, input")) node.disabled = on;
    if (on) {
      this.game.start();
      this.showGame(this.map ? "Waiting for Studio" : "Open the track of the preset first");
    } else this.game.stop();
    this.redraw();
  }

  showGame(text) {
    setText(this.gameStatus, text);
    this.gameStatus.classList.toggle("good", text === "Ready" || text === "Playing");
  }

  async copyLua() {
    let code;
    try { code = await this.game.command(); } catch (error) { return this.problem(error); }
    try {
      await navigator.clipboard.writeText(code);
      this.status("Copied. In Studio press Play, switch to Server, paste it into the Command Bar and press Enter.");
    } catch {
      const box = el("textarea", { readOnly: true, value: code });
      setTimeout(() => box.select(), 50);
      await dialog({ title: "Copy this text (Ctrl+C) into the Command Bar in Studio", className: "report", content: box, buttons: [{ text: "Close", value: true, primary: true }] });
    }
  }

  splitter(handle, onMove) {
    handle.addEventListener("pointerdown", (down) => {
      down.preventDefault();
      handle.setPointerCapture(down.pointerId);
      const move = (ev) => onMove(ev);
      handle.addEventListener("pointermove", move);
      handle.addEventListener("pointerup", () => handle.removeEventListener("pointermove", move), { once: true });
    });
  }

  // ---------- drawing ----------
  apply(state) {
    const before = this.view?.preview;
    this.view = state;
    if (this.comparing && JSON.stringify(before) !== JSON.stringify(state.preview)) this.comparing = false; // show what was just changed
    this.rev = state.rev;
    if ("map" in state) {
      this.map = state.map;
      this.wave = state.wave;
    }
    this.events = state.events;
    if (state.selected) this.selected = new Set(state.selected);
    const ids = new Set(this.events.map((e) => e.id));
    this.selected = new Set([...this.selected].filter((id) => ids.has(id)));
    if (state.picked !== undefined) this.picked = state.picked;
    if (this.picked && !this.map?.instruments?.layers[this.picked[0]]?.segments[this.picked[1]]) this.picked = null;
    this.rows = new Set([...this.rows].filter((i) => i < (this.map?.sections.length || 0)));
    if (state.evaluation) this.evaluation = state.evaluation;
    if (state.notice) this.status(state.notice);
    this.render();
  }

  busy() { return !!this.job; }
  preview() { return this.map ? this.view.preview : null; }
  defaultColor() { return this.view.palette.colors[0]; }
  chosen() { return this.events.filter((e) => this.selected.has(e.id)); }
  plainWarning() { return this.meta.flash_warning.replace(/<[^>]+>/g, ""); }

  render() {
    const view = this.view, o = view.settings, busy = this.busy();
    const names = view.palette.names.map((p) => p.name);
    this.paletteBox.replaceChildren(el("option", { value: this.meta.auto_palette_value, text: "Auto (per song)" }), ...names.map((n) => el("option", { value: n, raw: n })));
    this.paletteBox.value = o.palette;
    this.paletteStrip.replaceChildren(...view.palette.colors.map((c) => el("i", { style: `background:${c}` })));
    this.modeBox.value = o.mode;
    this.densityBox.value = o.density;
    this.energyBox.value = o.energy;
    for (const node of document.querySelectorAll("[data-needs=track]")) node.disabled = !this.map || busy;
    this.openButton.disabled = this.openProjectButton.disabled = busy;
    this.cancelButton.hidden = !busy;
    for (const box of this.settingBoxes) box.disabled = busy;
    $("tabpanel").classList.toggle("busy", busy);
    $("panel").inert = busy;
    $("lower").inert = busy;
    this.compareButton.disabled = !this.reference || busy;
    this.showNow();
    this.title();
    this.renderPanel();
    this.timeline.sync();
    this.timeline.draw();
    this.stage.draw();
    if (!this.statusText) this.status(this.meta.model_status);
  }

  // ---------- comparing two versions ----------
  pinned() { return this.comparing ? this.reference : null; }

  pin() {
    if (!this.map) return;
    this.reference = { events: this.view.preview, color: this.defaultColor(), bpm: this.map.tempo.bpm, beats: this.view.preview_beats };
    this.compareButton.disabled = false;
    this.compare(false);
    this.status("Pinned A. Make changes, then use View A to compare at the same time.", 6000);
  }

  compare(on) {
    this.comparing = on && !!this.reference;
    this.showNow();
    this.stage.draw();
  }

  expand() {
    const on = $("main").classList.toggle("expanded");
    setText(this.expandButton, on ? "Restore" : "Expand");
    this.expandButton.setAttribute("aria-pressed", on);
  }

  // the tempo and the part of the song at the cursor
  showNow() {
    setText(this.compareButton, this.comparing ? "View edit" : "View A");
    this.compareButton.setAttribute("aria-pressed", this.comparing);
    let words = "RHYTHM   /   Open a track";
    if (this.map) {
      const t = this.player.positionMs();
      const s = this.map.sections.find((x) => x.start <= t && t < x.end);
      const bpm = (60000 / beatPeriod(this.map, t)).toFixed(1);
      words = null;
      const grid = this.map.beats_ms, bar = this.map.downbeats_ms, meter = this.map.tempo.beats_per_bar || 4;
      const k = grid.findLastIndex(x=>x<=t), first = Math.max(0,grid.indexOf(bar[0]));
      const pos = k<0 ? "–" : ((k-first)%meter+meter)%meter+1;
      const laser = (this.pinned()?.events ?? this.preview()).findLast(e=>e.time<=t/1000 && ["lasers","reset"].includes(e.type));
      this.live.textContent = `${this.comparing ? "A" : tr("LIVE")}   ${bpm} BPM · ${pos}/${meter} · ${tr(s ? s.type : "end").toUpperCase()} · ${tr(laser?.stage ?? laser?.value ?? "off")}`;
    }
    if (words) setText(this.live, words);
  }

  title() {
    const name = `${this.warning || ""}${this.map ? `${this.map.track.name}${this.view.dirty ? " •" : ""} · ` : ""}`;
    const place = this.job && this.overlay.job?.waiting && this.overlay.job.position;
    if (place) {
      document.title = tr(`${place}. in the queue · Cooker Room Song Analyzer`);
      return;
    }
    document.title = this.job ? tr(`${Math.floor(this.overlay.job?.value * 100 || 0)}% · analyzing · Cooker Room Song Analyzer`) : `${name}Cooker Room Song Analyzer ${this.meta.version}`;
  }

  showTab(name) {
    this.tab = name;
    this.renderPanel();
  }

  renderPanel() {
    if (!this.view) return;
    for (const tab of $("tabs").children) {
      tab.classList.toggle("selected", tab.dataset.tab === this.tab);
      tab.setAttribute("aria-selected", tab.dataset.tab === this.tab);
    }
    const panel = $("panel");
    const scroll = this.drawn === this.tab ? panel.scrollTop : 0;
    const down = this.drawn === this.tab ? panel.querySelector(".tablewrap")?.scrollTop ?? 0 : 0;
    const inner = panel.querySelector(".tablewrap");
    const sideways = this.drawn === this.tab && inner ? inner.scrollLeft : 0;
    const page = el("div", { class: "page" });
    PANELS[this.tab](page, this);
    panel.replaceChildren(page);
    panel.scrollTop = scroll;
    const after = panel.querySelector(".tablewrap");
    if (after) { after.scrollLeft = sideways; after.scrollTop = down; }
    this.drawn = this.tab;
  }

  selectionChanged() {
    if (this.tab === "Inspector") this.renderPanel();
    this.timeline.draw();
  }

  status(message, forMs = 0) {
    this.statusText = message;
    setText($("status"), message);
    clearTimeout(this.statusTimer);
    if (forMs) this.statusTimer = setTimeout(() => { setText($("status"), ""); }, forMs);
  }

  tick() {
    requestAnimationFrame(() => this.tick());
    if (!this.map) return;
    const player = this.player;
    player.follow();
    const t = player.positionMs();
    const moved = t !== this.shownT;
    this.shownT = t;
    if (!moved && !player.playing) return;
    this.clock.textContent = fmt(t);
    this.showNow();
    if (player.playing) {
      const tl = this.timeline;
      if ((t > tl.start + tl.span * 0.92 || t < tl.start) && !tl.drag) tl.setView(t - tl.span * 0.1, tl.span);
    }
    this.timeline.draw();
    this.stage.draw();
  }

  // ---------- operations ----------
  op(name, args = {}, message = "") {
    // one after another, so each click acts on what the one before it made
    this.chain = this.chain.then(() => this.send(name, args, message)).catch((error) => this.problem(error));
    return this.chain;
  }

  async send(name, args, message) {
    if (this.busy()) return this.status("Still working on the previous step.");
    if (message) this.status(message);
    document.body.classList.add("waiting");
    try {
      let state = await this.json(this.session("/op"), { op: name, args, rev: this.rev });
      if (state.need_audio) {
        if (!(await this.sendAgain())) return this.render();
        state = await this.json(this.session("/op"), { op: name, args, rev: this.rev });
      }
      this.apply(state);
      if (message) this.status("Done.", 4000);
      if (state.export) await this.showExport(state.export);
      if (state.job && ["queued", "working"].includes(state.job.status)) {
        this.overlay.working(state.job.name, state.job.note);
        await this.watch();
      }
    } finally {
      document.body.classList.remove("waiting");
    }
  }

  async problem(error) {
    if (error.status === 404 && this.map) return this.lost();
    this.status(error.message);
    if (this.view) this.render(); // a control may show what was refused
    await alert("Cooker Room Song Analyzer", error.message);
  }

  async lost() {
    if (await confirm("The editing session has ended", el("p", { text: "The server was restarted or the session was idle too long. Save what is on the screen as a project file, then reload and open it." }), "Save project", "Reload without saving")) {
      const o = this.view.settings;
      const project = { format: "COOKER_PROJECT", version: 1, audio: this.audioFile?.name || `${this.map.track.name}.mp3`, map: this.map, events: this.events, removed: [], settings: o, corrections: this.view.corrections };
      download(`${this.map.track.name}.cooker.json`, JSON.stringify(project));
      await alert("Project saved", "Reload the page and use Open project.");
    }
    this.leaving = true;
    location.reload();
  }

  // ---------- analysis ----------
  async confirmDiscard() {
    if (!this.view?.dirty || !this.map) return true;
    const answer = await dialog({ title: "Unsaved changes", content: el("p", { text: `Save your changes to “${this.map.track.name}” first?` }),
      buttons: [{ text: "Cancel", value: null }, { text: "Discard", value: "discard" }, { text: "Save", value: "save", primary: true }] });
    if (answer === "save") {
      await this.saveProject();
      return !this.view.dirty;
    }
    return answer === "discard";
  }

  async openTrack() {
    if (this.busy() || !(await this.confirmDiscard())) return;
    const file = await chooseFile(AUDIO.join(","));
    if (file) await this.analyse(file);
  }

  upload(file, restore, onProgress) {
    return new Promise((resolve, reject) => {
      const request = new XMLHttpRequest();
      this.request = request;
      request.open("PUT", this.session(`/audio?name=${encodeURIComponent(file.name)}${restore ? "&restore=true" : ""}`));
      request.setRequestHeader("X-Cooker", "1");
      request.setRequestHeader("Content-Type", "application/octet-stream");
      if (onProgress) request.upload.onprogress = (ev) => ev.lengthComputable && onProgress(ev.loaded / ev.total);
      request.onload = () => {
        if (request.status < 300) return resolve();
        let detail = `The server answered with an error (${request.status}).`;
        try { detail = JSON.parse(request.responseText).detail || detail; } catch { /* a proxy's page */ }
        if (request.status === 413 && !detail.includes("MB") && !detail.includes("minutes")) detail = "The file is too large for the server.";
        reject(new Error(detail));
      };
      request.onerror = () => reject(new Error("The upload did not finish. Check the internet connection and try again."));
      request.onabort = () => reject(new Error("Analysis cancelled."));
      request.send(file);
    });
  }

  async analyse(file, project = null, rescued = false) {
    if (this.busy()) return;
    if (!isAudio(file)) return alert("Cooker Room Song Analyzer", "Use WAV, FLAC, OGG or MP3.");
    if (file.size > this.meta.limits.bytes) return alert("Cooker Room Song Analyzer", `The file is larger than ${Math.round(this.meta.limits.bytes / 1048576)} MB.`);
    this.player.pause();
    this.job = "upload";
    this.pending = { file, project, rescued };
    this.overlay.working(stem(file.name));
    this.render();
    try {
      await this.json(this.session("/project"), { project });
      await this.upload(file, false, (f) => this.overlay.uploading(f));
    } catch (error) {
      return this.failed(error.message);
    }
    this.request = null;
    await this.watch();
  }

  async watch() {
    this.job = "analysis";
    this.render();
    let job = null, misses = 0;
    for (;;) {
      try {
        ({ job } = await this.json(this.session("/job")));
        misses = 0;
      } catch (error) {
        if (error.status === 404 || ++misses > 20) return this.failed(error.message);
        await new Promise((r) => setTimeout(r, 2000));
        continue;
      }
      if (!job || !["queued", "working"].includes(job.status)) break;
      this.overlay.update(job);
      this.status(job.waiting ? `Waiting in the queue${job.position ? `: number ${job.position}` : ""}…` : job.stage || "Working…");
      this.title();
      await new Promise((r) => setTimeout(r, 600));
    }
    if (!job || job.status === "failed") return this.failed(job?.error || "The analysis did not finish.");
    let state;
    try { state = await this.json(this.session()); } catch (error) { return this.failed(error.message); }
    this.job = null;
    if (job.kind !== "analyse") {
      this.apply(state);
      this.overlay.dismiss();
      return this.status("Analysis updated.", 8000);
    }
    this.player.stop();
    this.selected = new Set();
    this.picked = null;
    this.rows = new Set();
    this.evaluation = null;
    this.reference = null;
    this.comparing = false;
    if (this.pending) {
      this.audioFile = this.pending.file;
      this.player.load(this.audioFile);
    } else if (state.audio.on_server) this.player.load(this.session("/audio"));
    this.inFile = !!this.pending?.project && !this.pending.rescued;
    this.savedForThem = false;
    this.pending = null;
    this.apply(state);
    this.timeline.setView(0, Math.min(90000, this.map.track.duration_ms));
    this.clock.textContent = fmt(0);
    this.announce(state.ready);
  }

  failed(message) {
    this.job = null;
    this.request = null;
    this.pending = null;
    this.render();
    if (message.includes("cancelled")) {
      this.status("Analysis cancelled. Nothing was changed.", 8000);
      this.map ? this.overlay.dismiss() : this.overlay.welcome();
    } else {
      this.status("The analysis did not finish.");
      this.overlay.failed(message);
    }
  }

  announce(ready) {
    if (!ready) return this.overlay.dismiss();
    this.api(this.session("/ready"), { method: "POST" }).catch(() => {});
    this.status(ready.status);
    const body = [...ready.lines];
    const buttons = [["Close", () => this.overlay.dismiss(), false], ["Play the show  (Space)", () => { this.overlay.dismiss(); if (!this.game.on) this.player.play(); }, true]];
    if (!ready.restored) {
      body.push(el("p", {}, "Show energy: ", el("b", { text: ready.energy }), ". Change it at the top under Energy."));
      if (ready.suggestions) {
        body.push(`${ready.suggestions} special moments are suggested (fire, confetti, sparks, strobe and more).`);
        buttons.splice(1, 0, ["See the suggestions", () => { this.overlay.dismiss(); this.showTab("Special effects"); }, false]);
      }
    }
    if (ready.strobes) {
      body.push(el("p", {}, el("b", { text: "Photosensitivity warning." }), this.plainWarning().replace("Photosensitivity warning.", "")));
      buttons.unshift(["Remove strobes", async () => { this.overlay.dismiss(); await this.op("remove_strobes", {}, "Removing the strobes…"); }, false]);
    }
    this.overlay.finished("Your show is ready", body, buttons);
  }

  async sendAgain() {
    // the server deletes music after a while; the browser still has it, or asks for it
    let file = this.audioFile;
    if (!file) {
      const yes = await confirm("The music is needed again", el("p", { text: `The server deleted the music of “${this.map.track.name}”. Choose the same file again to apply the correction.` }), "Choose file", "Cancel");
      if (!yes) return false;
      file = await chooseFile(AUDIO.join(","));
      if (!file) return false;
    }
    this.status("Sending the track again…");
    await this.upload(file, true);
    this.request = null;
    this.audioFile = file;
    this.player.load(file);
    return true;
  }

  cancel() {
    if (!this.busy()) return;
    this.status("Cancelling. This takes a few seconds while the current step stops…");
    this.overlay.cancelling();
    if (this.request) this.request.abort();
    else this.api(this.session("/cancel"), { method: "POST" }).catch((error) => this.status(error.message));
  }

  // ---------- settings ----------
  async chooseEnergy(value) {
    await this.op("set_setting", { key: "energy", value }, "Rebuilding the show…");
    if (value === "peak" && !this.view.settings.fx.strobes && this.map) {
      const yes = await confirm("Peak show", [el("p", { text: "Also add strobes, sparks and confetti?" }), el("p", { class: "warn", text: this.plainWarning() })], "Yes", "No", true);
      if (yes) {
        await this.op("add_peak_effects", {}, "Adding strobes, sparks and confetti…");
        this.overlay.dismiss();
      }
    }
  }

  async newPalette() {
    const mine = this.view.palette.names.map((p) => p.name).filter((n) => !this.meta.builtin_palettes.includes(n));
    const first = tr("My palette");
    let name = first, i = 2;
    while (mine.includes(name)) name = `${first} ${i++}`;
    const made = await paletteEditor(this, name, this.view.palette.colors, mine);
    if (made) await this.op("new_palette", made);
  }

  async editPalette() {
    const current = this.view.palette.current;
    const mine = this.view.palette.names.map((p) => p.name).filter((n) => !this.meta.builtin_palettes.includes(n));
    const own = mine.includes(current);
    const made = await paletteEditor(this, own ? current : `${current} (mine)`, this.view.palette.colors, mine.filter((n) => n !== current));
    if (made) await this.op("edit_current_palette", made);
  }

  async deletePalette() {
    const name = this.view.settings.palette;
    if (await confirm("Delete palette", el("p", { text: `Delete the palette “${name}”?` }))) await this.op("delete_palette");
  }

  // ---------- events ----------
  addEvent(kind) {
    if (this.map) this.op("add_event", { kind, t: this.timeline.snapped(this.player.positionMs()) });
  }

  async addSegment(name) {
    if (!this.map) return;
    await this.op("add_segment", { name, t: this.timeline.snapped(this.player.positionMs()) });
    this.showTab("Inspector");
  }

  copyEvents() {
    if (this.selected.size) this.clipboard = structuredClone(this.chosen());
  }

  pasteEvents() {
    if (this.clipboard.length && this.map) this.op("paste_events", { clipboard: this.clipboard, at: this.timeline.snapped(this.player.positionMs()) });
  }

  deleteEvents() {
    if (this.selected.size) this.op("delete_events", { ids: [...this.selected] });
  }

  // ---------- transport ----------
  toggle() {
    if (this.busy() || this.game.on) return;
    this.player.playing ? this.player.pause() : this.player.play();
  }

  stop() { if (!this.game.on) this.player.stop(); this.redraw(); }
  restart() { if (!this.game.on) { this.player.stop(); this.player.play(); } }
  seek(ms) { if (!this.game.on) this.player.seek(ms); this.redraw(); }

  redraw() {
    this.clock.textContent = fmt(this.player.positionMs());
    this.showNow();
    this.timeline.draw();
    this.stage.draw();
  }

  setLoop(on) {
    this.loop = null;
    if (on && this.map) {
      const chosen = this.chosen();
      if (chosen.length) this.loop = [Math.min(...chosen.map((e) => e.t)), Math.max(...chosen.map((e) => e.t + Math.max(e.dur || 0, 2000)))];
      else {
        const t = this.player.positionMs();
        const s = this.map.sections.find((x) => x.start <= t && t < x.end);
        this.loop = s ? [s.start, s.end] : null;
      }
    }
    this.player.loop = this.game.on ? null : this.loop;
    this.timeline.draw();
  }

  // ---------- files ----------
  async fetchDownload(what) {
    const response = await this.api(this.session(`/download/${what}`));
    const match = /filename\*=UTF-8''([^;]+)/.exec(response.headers.get("Content-Disposition") || "");
    download(match ? decodeURIComponent(match[1]) : `${what}.json`, await response.text());
  }

  // the show as it is now can be opened again from a file
  keptInFile() { return !!this.inFile && !this.view.dirty; }

  async saveProject(forThem = false) {
    if (!this.map || this.busy()) return;
    try {
      await this.chain;
      await this.fetchDownload("project");
      this.apply(await this.json(this.session(`?rev=${this.rev}`)));
      this.inFile = true;
      this.savedForThem = forThem === true;
      this.status("Project saved.", 8000);
    } catch (error) { await this.problem(error); }
  }

  async openProject() {
    if (this.busy() || !(await this.confirmDiscard())) return;
    const file = await chooseFile(".json");
    if (!file) return;
    let project;
    try {
      project = JSON.parse(await file.text());
      if (project.format !== "COOKER_PROJECT") throw new Error();
    } catch {
      return alert("Project", "This is not a Cooker project file.");
    }
    await this.openSaved(project);
  }

  // the rest of opening a project: its audio is not in the file. True when the show is open.
  async openSaved(project, rescued = false) {
    const name = String(project.audio || "").split(/[\\/]/).pop();
    const yes = await confirm("Open project", el("p", { text: `Now choose the audio file of this project: ${name}` }), "Choose file", "Cancel");
    if (!yes) return false;
    const audio = await chooseFile(AUDIO.join(","));
    if (audio) await this.analyse(audio, project, rescued);
    return !!audio && !!this.map;
  }

  async importPreset() {
    if (!this.map) return this.status("Open the track first, then import its preset.");
    const file = await chooseFile(".json,.txt");
    if (file) await this.op("load_preset", { text: await file.text() });
  }

  exportPreset() {
    if (this.map && !this.busy()) this.op("export_report");
  }

  async showExport({ report, preset, name }) {
    const buttons = [{ text: "Cancel", value: null }];
    if (preset) buttons.push({ text: "Save to file", value: "save" }, { text: "Copy for the game", value: "copy", primary: true });
    const answer = await dialog({ title: "Validation report", className: "report", content: el("textarea", { readOnly: true, value: tr(report) }), buttons });
    if (answer === "save") download(`${name}.preset.txt`, preset);
    if (answer === "copy") {
      try {
        await navigator.clipboard.writeText(preset);
        this.status("Copied. Paste it into Control → Music sync.");
      } catch { // no clipboard without https: let the person copy it by hand
        const box = el("textarea", { readOnly: true, value: preset });
        setTimeout(() => box.select(), 50);
        await dialog({ title: "Copy this text (Ctrl+C) into Control → Music sync", className: "report", content: box, buttons: [{ text: "Close", value: true, primary: true }] });
      }
    }
  }

  async exportMap() {
    if (this.map) await this.fetchDownload("map").catch((error) => this.problem(error));
  }

  async compareMap() {
    if (!this.map) return;
    const file = await chooseFile(".json");
    if (file) await this.op("compare_map", { text: await file.text() });
  }

  async signOut() {
    if (!(await this.confirmDiscard())) return;
    this.leaving = true;
    await this.rescue.forget(this.sid);
    try {
      await this.api(this.session(), { method: "DELETE" });
      await this.api("logout", { method: "POST" });
    } catch { /* leaving anyway */ }
    stored.set("cooker.session", "");
    location.reload();
  }

  // ---------- keyboard and dropping ----------
  keys() {
    addEventListener("keydown", (ev) => {
      if (document.querySelector("dialog[open]")) return;
      const command = ev.ctrlKey || ev.metaKey, key = ev.key.toLowerCase();
      const typing = ev.target.matches("input:not([type=checkbox]):not([type=range]):not([type=color]), textarea, select");
      const run = (slot) => { ev.preventDefault(); slot(); };
      if (command && key === "o") return run(() => this.openTrack());
      if (command && key === "s") return run(() => this.saveProject());
      if (command && key === "e") return run(() => this.exportPreset());
      if (ev.key === "F1") return run(() => this.about.open("help"));
      if (ev.key === "F11") return run(() => this.expand());
      if (ev.key === "Escape") {
        if (this.tutorial.box) return run(() => this.tutorial.close());
        if (this.busy()) return run(() => this.cancel());
        if (["done", "failed"].includes(this.overlay.state)) return run(() => this.overlay.dismiss());
        return;
      }
      if (typing || this.busy()) return;
      if (ev.code === "Space" && !command) return run(() => { ev.target.blur?.(); this.toggle(); });
      if (command && key === "c" && !String(getSelection())) return run(() => this.copyEvents());
      if (command && key === "v") return run(() => this.pasteEvents());
      if (command && key === "z") return run(() => this.op("undo"));
      if (ev.key === "Delete" || ev.key === "Backspace") return run(() => this.deleteEvents());
    });
    // a pressed button must not be pressed again by Space, which plays the music
    addEventListener("keyup", (ev) => { if (ev.code === "Space" && ev.target.matches("button, input[type=checkbox]")) ev.preventDefault(); });
  }

  dropping() {
    addEventListener("dragover", (ev) => ev.preventDefault());
    addEventListener("drop", async (ev) => {
      ev.preventDefault();
      const file = [...(ev.dataTransfer?.files || [])].find(isAudio);
      if (file && !this.busy() && (await this.confirmDiscard())) await this.analyse(file);
    });
  }
}

const app = new App();
window.cooker = app; // for looking at from the browser console
app.start().catch((error) => { setText(document.getElementById("status"), error.message); });
