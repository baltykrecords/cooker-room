// A copy of the show in this browser, kept while you work. When the server forgets a show that nobody saved (an update, a
// restart, a closed tab), the page offers its preset code and project, so it cannot be lost.
import { tr } from "./i18n.js";
import { download, el } from "./util.js";
import { dialog, note } from "./widgets.js";

const DAYS = 14;

// one table in IndexedDB; without it (private window, full disk) the copy lives only as long as the page
async function store(mode, run) {
  const db = await new Promise((resolve, reject) => {
    const open = indexedDB.open("cooker", 1);
    open.onupgradeneeded = () => open.result.createObjectStore("shows", { keyPath: "sid" });
    open.onsuccess = () => resolve(open.result);
    open.onerror = () => reject(open.error);
  });
  try {
    return await new Promise((resolve, reject) => {
      const work = db.transaction("shows", mode), request = run(work.objectStore("shows"));
      work.oncomplete = () => resolve(request.result);
      work.onerror = work.onabort = () => reject(work.error);
    });
  } finally { db.close(); }
}

export class Rescue {
  constructor(app) {
    this.app = app;
    this.last = null; // the newest copy
    this.at = -Infinity;
    this.working = false;
  }

  // a file the page saved by itself does not count: the browser may have refused it, or nobody noticed it
  get needed() { return !!this.app.map && (!this.app.keptInFile() || this.app.savedForThem); }

  // called every few seconds; asks the server only when the show has changed
  async keep(hurry = false) {
    const { app } = this;
    if (this.working || app.busy()) return;
    if (!this.needed) {
      if (this.last) await this.forget(this.last.sid);
      return;
    }
    if (this.last?.sid === app.sid && this.last.rev === app.rev) return;
    if (performance.now() - this.at < (hurry ? 8000 : 40000)) return;
    this.working = true;
    try {
      const copy = await app.json(app.session("/rescue"));
      this.at = performance.now();
      this.last = { ...copy, sid: app.sid, time: Date.now() };
      await store("readwrite", (shows) => shows.put(this.last));
    } catch { /* next time */ } finally { this.working = false; }
  }

  async forget(sid) {
    if (this.last?.sid === sid) this.last = null;
    try { await store("readwrite", (shows) => shows.delete(sid)); } catch { /* it gets old */ }
  }

  // the code of the show with a button that copies it
  static code(copy) {
    return el("textarea", { class: "code", readOnly: true, value: copy.preset, onclick: (ev) => ev.target.select() });
  }

  static async copy(box) {
    box.select();
    try { await navigator.clipboard.writeText(box.value); } catch { document.execCommand("copy"); }
  }

  // after the page has started: shows that the server no longer has. Returns true when there was one.
  async offer() {
    let copies = [], found = false;
    try { copies = await store("readonly", (shows) => shows.getAll()); } catch { return false; }
    for (const copy of copies.sort((a, b) => b.time - a.time)) {
      if (copy.sid === this.app.sid) continue;
      if (Date.now() - copy.time > DAYS * 86400000) { await this.forget(copy.sid); continue; }
      try {
        await this.app.json(`api/sessions/${copy.sid}?rev=${copy.rev}`);
        continue; // still open, in another tab
      } catch (error) { if (error.status !== 404) continue; }
      found = true;
      if (await this.show(copy)) return true;
    }
    return found;
  }

  async show(copy) {
    let taken = false;
    const box = copy.preset ? Rescue.code(copy) : null;
    const take = (run) => () => { run(); taken = true; done.textContent = tr("Done. Your show is safe."); return false; };
    const done = el("p", { class: "note", role: "status" });
    const answer = await dialog({
      title: "Your show was not saved, but it is not lost", className: "report rescue",
      content: [
        el("p", { text: `The server was restarted before “${copy.name}” was saved. Copy the code of its preset or save it to a file.` }),
        box || note("This show has errors, so it has no preset. Save the project, open it and correct it."),
        done,
      ],
      buttons: [
        { text: "Close", value: "close" },
        { text: "Open this show", value: "open" },
        { text: "Save project", check: take(() => download(`${copy.name}.cooker.json`, copy.project)) },
        box && { text: "Copy the code", primary: true, check: take(() => Rescue.copy(box)) },
      ].filter(Boolean),
    });
    if (answer === "open") {
      // the copy stays until the show is open again
      if (await this.app.openSaved(JSON.parse(copy.project), true)) await this.forget(copy.sid);
      return true;
    }
    if (taken) await this.forget(copy.sid); // otherwise it is offered again next time
    return false;
  }
}
