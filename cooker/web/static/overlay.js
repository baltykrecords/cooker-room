// The card over the editor (welcome, progress, finished, failed) and the tour for first-time users.
import { setText, tr } from "./i18n.js";
import { el } from "./util.js";
import { button } from "./widgets.js";

export function durationWords(seconds) {
  seconds = Math.round(seconds);
  return seconds < 60 ? `${seconds} s` : `${Math.floor(seconds / 60)} min ${String(seconds % 60).padStart(2, "0")} s`;
}

const rough = (seconds) => durationWords(5 * Math.max(1, Math.round(seconds / 5)));

// what everybody can see: how busy the server is
export function lineWords(line, short = false) {
  if (!line) return "";
  if (!line.running && !line.waiting) return "Server free";
  const now = `analyzing ${line.running}${line.waiting ? `, waiting ${line.waiting}` : ""}`;
  return short ? `Queue: ${now}` : `Server busy: ${now}  ·  about ${rough(line.wait)} for a new track`;
}

// what the person who waits sees
export function placeWords(job) {
  if (!job.position) return "Starting…";
  const before = job.ahead === 1 ? "1 analysis before yours" : `${job.ahead} analyses before yours`;
  return `You are number ${job.position} of ${job.in_line} in the queue  ·  ${before}  ·  about ${rough(job.wait)} to wait`;
}

export class Overlay {
  constructor(root, app) {
    this.app = app;
    this.root = root;
    this.state = "hidden";
    this.wave = el("img", { src: "static/wave.png", alt: "Cooker Room", class: "wave" });
    this.title = el("h1");
    this.body = el("div", { class: "body" });
    this.steps = el("ul", { class: "steps" });
    this.bar = el("div", { class: "bar", role: "progressbar", "aria-label": "Analysis progress" }, el("div", { class: "chunk" }), el("span"));
    this.detail = el("p", { class: "detail" });
    this.buttons = el("div", { class: "buttons" });
    this.card = el("div", { class: "card" }, this.wave, this.title, this.body, this.steps, this.bar, this.detail, this.buttons);
    root.append(this.card);
    setInterval(() => this.tick(), 250); // the clock keeps moving even when a step is slow
  }

  show(state, title, body, buttons) {
    this.state = state;
    this.root.hidden = false;
    this.wave.hidden = state !== "welcome";
    setText(this.title, title);
    this.body.replaceChildren(...[body].flat().map((part) => (typeof part === "string" ? el("p", { text: part }) : part)));
    for (const node of [this.steps, this.bar, this.detail]) node.hidden = state !== "working";
    this.buttons.classList.toggle("two", buttons.length > 2);
    this.buttons.replaceChildren(...buttons.map(([text, slot, primary]) => button(text, slot, { primary })));
    this.buttons.querySelector(".primary")?.focus();
  }

  welcome() {
    const { minutes, audio_minutes } = this.app.meta.limits;
    this.show("welcome", "Make a light show from a track", [
      "Drop an audio file anywhere in this window, or choose one.",
      el("ol", {}, el("li", { text: `The track is sent to our server and analyzed there. The music is deleted from it after ${audio_minutes} minutes at the latest.` }),
        el("li", { text: "It drafts a show you can watch, listen to and change." }), el("li", { text: "You copy it into the Cooker Room control panel." })),
      `MP3, WAV, FLAC or OGG, up to ${minutes} minutes.`,
      el("p", { class: "queueline", text: lineWords(this.app.line) }),
    ], [["Open a track…  (Ctrl+O)", () => this.app.openTrack(), true]]);
  }

  ask(title, body, buttons) { this.show("ask", title, body, buttons); }

  working(name, note) {
    this.job = { step: 0, value: 0 };
    this.started = performance.now();
    this.upload = null;
    this.name = name;
    this.stopping = false;
    this.show("working", `Analyzing “${name}”`,
      note || "This takes a few minutes for a new track. You can switch to other tabs; the tab title shows how far it is.",
      [["Cancel", () => this.app.cancel(), false]]);
    this.tick();
  }

  update(job) {
    this.job = job;
    if (job.elapsed) this.started = performance.now() - job.elapsed * 1000;
    this.upload = null;
    if (!this.stopping) setText(this.title, job.waiting ? `In the queue: “${this.name}”` : `Analyzing “${this.name}”`);
    this.tick();
  }

  uploading(fraction) {
    this.upload = fraction;
    this.tick();
  }

  cancelling() { this.stopping = true; setText(this.title, "Cancelling…"); }

  tick() {
    if (this.state !== "working" || this.root.hidden) return;
    const job = this.job, elapsed = (performance.now() - this.started) / 1000, labels = this.app.meta.steps;
    this.steps.replaceChildren(...labels.map((label, i) => el("li", {
      class: i < job.step ? "done" : i === job.step && !job.waiting && this.upload === null ? "now" : "later",
      raw: (i < job.step ? "✓  " : i === job.step && !job.waiting && this.upload === null ? "▶  " : "○  ") + tr(label) + (i === job.step && !job.waiting && this.upload === null ? "…" : ""),
    })));
    const percent = Math.floor(job.value * 100);
    this.bar.firstChild.style.width = `${job.value * 100}%`;
    this.bar.lastChild.textContent = `${percent}%`;
    let left = "";
    if (job.value > 0.08 && elapsed > 6) {
      const estimate = (elapsed * (1 - job.value)) / job.value;
      left = estimate < 8 ? "  ·  almost done" : `  ·  about ${durationWords(5 * Math.round(estimate / 5))} left`;
    }
    setText(this.detail, this.upload !== null ? `Uploading the track: ${Math.floor(this.upload * 100)}%`
      : job.waiting ? placeWords(job)
        : `Step ${job.step + 1} of ${labels.length}  ·  ${durationWords(elapsed)} so far${left}`);
  }

  finished(title, body, buttons) { this.show("done", title, body, buttons); }

  failed(message) {
    this.show("failed", "The analysis did not finish", [message, "Nothing you had open was changed."],
      [["Close", () => this.dismiss(), false], ["Choose a track…", () => this.app.openTrack(), true]]);
  }

  dismiss() {
    this.state = "hidden";
    this.root.hidden = true;
  }
}

// title, text, the element to frame (or null), the tab to open (or null)
const STEPS = [
  ["What this app does", "You give it a song. Our server listens to it, writes a light show for Cooker Room, lets you change anything, and gives you a text that you paste into the game. The game plays the lights, not the music.", null, null],
  ["1. Open a track", "Press Open track, or drop an MP3, WAV, FLAC or OGG file on the window. The first analysis of a song takes about a minute or a few; a progress card shows what is happening and you can cancel it.", "open", null],
  ["2. Check the parts of the song", "The app marks intro, verses, choruses, bridge and so on. The show depends on them, so fix a wrong one first: pick another type in the Sections tab, or drag its edge on the timeline.", "tabs", "Sections"],
  ["3. Watch it", "This is the club seen from above. Press Space to play or pause. Click the timeline to jump.", "stage", null],
  ["4. Choose the big moments", "Special effects lists where the app wants fire, confetti, sparks, the full-screen strobe and so on. Untick what you do not want, rainbow lasers too. Click a colour to change it, double-click a row to watch it.", "tabs", "Special effects"],
  ["5. Change the look", "At the top: palette, density and energy. In the tabs: Design (how lights move), Effects (which machines may be used) and Colours.", "tabs", "Design"],
  ["6. Fine-tune on the timeline", "Every block is one command for the lights. Click it to edit it in the Inspector, drag it to move it, or add your own with Add event. When blocks overlap, click again to take the next one. Your own changes are kept when the show is rebuilt. Ctrl+Z undoes.", "lower", "Inspector"],
  ["7. Send it to the game", "Press Export preset, then Copy for the game. In the game open the Control panel → Music sync, paste, press Import preset, start the song yourself and press Play at the same moment.", "export", null],
  ["8. Save your work", "Save project downloads a file with the show and your changes. Without it the show is lost when you close this tab. Help and info at the top has shortcuts, answers to common problems and what changed in each version.", "save", null],
  ["Before you show it to people", "Strobes and flashing lights can trigger seizures. The app never flashes more than 3 times a second, but that does not make them safe for everyone. Warn visitors; in game they can turn Reduce Flash on.", null, null],
];

const SEEN = "cooker.tutorial_seen";

export class Tutorial {
  constructor(app) {
    this.app = app;
    this.box = null;
  }

  static seen() {
    try { return localStorage.getItem(SEEN) === "1"; } catch { return false; }
  }

  open(offer = false) {
    if (this.box) return;
    this.step = offer ? -1 : 0;
    this.frame = el("div", { class: "tourframe", hidden: true });
    this.box = el("div", { class: "tour", role: "dialog", "aria-label": "Tutorial" });
    document.body.append(this.frame, this.box);
    this.render();
  }

  close() {
    if (!this.box) return;
    this.box.remove();
    this.frame.remove();
    this.box = null;
    try { localStorage.setItem(SEEN, "1"); } catch { /* it will just be offered again */ }
    if (!this.app.map && !this.app.busy()) this.app.overlay.welcome();
  }

  go(delta) {
    if (this.step + delta >= STEPS.length) return this.close();
    this.step = Math.max(0, this.step + delta);
    this.render();
  }

  render() {
    const offer = this.step < 0;
    const [title, text, target, tab] = offer
      ? ["First time here?", "A one-minute tour shows what each part of the window is for and how to get a show into the game. You can open it later from Help and info at the top.", null, null]
      : STEPS[this.step];
    const next = button(offer ? "Show me" : this.step === STEPS.length - 1 ? "Finish" : "Next", () => this.go(1), { primary: true });
    this.box.replaceChildren(el("h2", { text: title }), el("p", { text }),
      el("div", { class: "row" }, el("span", { class: "count grow", text: offer ? "" : `${this.step + 1} of ${STEPS.length}` }),
        button(offer ? "Skip" : "Skip tour", () => this.close()), offer ? null : button("Back", () => this.go(-1), { disabled: this.step === 0 }), next));
    if (tab) this.app.showTab(tab);
    const node = target && document.querySelector(`[data-tour="${target}"]`);
    if (!offer) this.app.overlay.dismiss(); // the welcome card would cover what is being pointed at
    this.frame.hidden = !node;
    const { offsetWidth: w, offsetHeight: h } = this.box;
    let x = (innerWidth - w) / 2, y = (innerHeight - h) / 2; // beside the framed part, so it does not cover it
    if (node) {
      const r = node.getBoundingClientRect();
      Object.assign(this.frame.style, { left: `${r.left}px`, top: `${r.top}px`, width: `${r.width}px`, height: `${r.height}px` });
      if (r.right + w + 20 <= innerWidth) [x, y] = [r.right + 12, r.top + 20];
      else if (r.left - w - 20 >= 0) [x, y] = [r.left - w - 12, r.top + 20];
      else if (r.top + r.height / 2 > innerHeight / 2) y = r.top - h - 10;
      else y = r.bottom + 40;
    }
    this.box.style.left = `${Math.max(8, Math.min(innerWidth - w - 8, x))}px`;
    this.box.style.top = `${Math.max(8, Math.min(innerHeight - h - 8, y))}px`;
    next.focus();
  }
}
