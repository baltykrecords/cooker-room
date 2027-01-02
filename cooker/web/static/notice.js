// Tells people that the app is about to be updated, waits with them and brings the page back afterwards.
import { setText } from "./i18n.js";
import { el } from "./util.js";
import { Rescue } from "./rescue.js";
import { alert, button } from "./widgets.js";

const FLAG = "cooker.updated_from";
const AUTOSAVE = 45; // seconds before the update when work nobody saved is saved for them
const keep = (value) => { try { value === null ? sessionStorage.removeItem(FLAG) : sessionStorage.setItem(FLAG, value); } catch { /* only the greeting is lost */ } };

export class Notice {
  constructor(app) {
    this.app = app;
    this.end = null; // performance.now() of the update
    this.boot = null;
    this.saved = false; // the page has already saved the work by itself
    this.text = el("span");
    this.save = button("Save project", () => app.saveProject(), { primary: true });
    this.bar = el("div", { id: "notice", role: "status", hidden: true }, this.text, this.save);
    document.body.prepend(this.bar);
    setInterval(() => this.tick(), 1000);
  }

  // what every answer of the server says: seconds left, or null, and which run of the server it is
  heard({ update, boot }) {
    if (this.boot !== null && boot !== this.boot) return this.back();
    this.boot = boot;
    if (update === null) { this.end = null; this.saved = false; }
    else {
      const end = performance.now() + update * 1000;
      if (this.end === null || Math.abs(end - this.end) > 3000) this.end = end;
    }
    this.tick();
  }

  // no answer: normal during the update, otherwise just a poor connection
  lost() { if (this.end !== null && this.end - performance.now() < 20000) this.wait(); }

  get left() { return this.end === null ? null : Math.max(0, Math.ceil((this.end - performance.now()) / 1000)); }

  tick() {
    const { left, app } = this, safe = !app.map || app.keptInFile();
    this.bar.hidden = left === null;
    if (left === null) return this.title("");
    const clock = `${Math.floor(left / 60)}:${String(left % 60).padStart(2, "0")}`;
    setText(this.text, left === 0 ? "The app is being updated now. This page will come back by itself."
      : !app.map ? `The app will be updated in ${clock}. Come back a few minutes later.`
      : safe ? `The app will be updated in ${clock}. Your project is saved. Come back a few minutes later and open it.`
      : `The app will be updated in ${clock}. Save your project now, and come back a few minutes later.`);
    this.save.hidden = safe || left === 0;
    this.title(left ? `${clock} · ` : "");
    if (left <= AUTOSAVE && left > 5 && !safe && !this.saved && !app.busy()) { this.saved = true; app.saveProject(true); }
  }

  title(prefix) { this.app.warning = prefix; this.app.title(); }

  wait() {
    if (this.curtain) return;
    this.curtain = el("dialog", { class: "updating" }, el("h2", { text: "The app is being updated" }), el("p", { text: "It takes a minute or two. This page will come back by itself." }));
    const { rescue } = this.app, copy = rescue.needed && rescue.last;
    if (copy?.preset) {
      const box = Rescue.code(copy);
      this.curtain.append(el("p", { text: "You did not save your show. Here is the code of its preset, just in case. This page also keeps a copy." }), box,
        el("div", { class: "row end" }, button("Copy the code", () => Rescue.copy(box), { primary: true })));
    }
    this.curtain.addEventListener("cancel", (ev) => ev.preventDefault());
    for (const open of document.querySelectorAll("dialog[open]")) open.close();
    document.body.append(this.curtain);
    this.curtain.showModal();
    this.app.player.pause?.();
  }

  // the server is running again: its memory is empty, so the page starts from the beginning
  back() {
    keep(this.app.meta.about.version);
    this.app.leaving = true;
    location.reload();
  }

  static greet(app, rescued) {
    let before = null;
    try { before = sessionStorage.getItem(FLAG); } catch { /* storage blocked */ }
    if (before === null) return;
    keep(null);
    if (rescued) return; // that window has already said what happened
    const now = app.meta.about.version;
    alert(now === before ? "The app is back" : `The app is now version ${now}`,
      "If you had a show open, press Open project and choose the file you saved. Click the version number in the corner to see what changed.");
  }
}
