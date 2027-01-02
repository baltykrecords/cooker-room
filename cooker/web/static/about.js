// Help, version history and a few words about the app, in one window. The texts come from cooker/about.py.
import { language, onLanguage } from "./i18n.js";
import { el } from "./util.js";
import { button, dialog } from "./widgets.js";

const SEEN = "cooker.version_seen";
const TABS = [["help", "How to use"], ["history", "What changed"], ["about", "About the app"]];
const say = (text) => text[{ en: 0, pl: 1, pt: 2 }[language()]];
const day = (iso) => new Date(`${iso}T12:00`).toLocaleDateString({ en: "en-GB", pl: "pl-PL", pt: "pt-BR" }[language()], { day: "numeric", month: "long", year: "numeric" });

export class About {
  constructor(app) {
    this.app = app;
    this.data = app.meta.about;
    onLanguage(() => this.mark());
  }

  // the version number in the corner, with a dot when there is something new since the last look
  badge() {
    this.button = button("", () => this.open("history"), { class: "version", title: "See what changed in each version" });
    this.mark();
    return this.button;
  }

  mark() {
    let seen = null;
    try { seen = localStorage.getItem(SEEN); } catch { /* storage blocked */ }
    this.button.textContent = this.data.version;
    this.button.classList.toggle("news", seen !== this.data.version);
  }

  help() {
    return this.data.help.map(({ title, rows }) => el("section", {}, el("h3", { raw: say(title) }),
      el("dl", {}, rows.map(([name, text]) => [el("dt", { raw: say(name) }), el("dd", { raw: say(text) })]))));
  }

  history() {
    const first = this.data.history.findIndex((v) => v.version === this.data.first_web);
    return this.data.history.map(({ version, date, items }, i) => [
      i === first + 1 ? el("p", { class: "era", raw: say(this.data.before_web) }) : null,
      el("section", {}, el("h3", {}, el("span", { raw: version }), i === 0 ? el("span", { class: "now", text: "this version" }) : null, date ? el("small", { raw: day(date) }) : null),
        el("ul", {}, items.map((item) => el("li", { raw: say(item) })))),
    ]);
  }

  about() { return this.data.about.map((text) => el("p", { raw: say(text) })); }

  open(tab) {
    if (document.querySelector("dialog[open]")) return;
    if (this.app.tutorial.box) this.app.tutorial.close();
    const page = el("div", { class: "aboutpage", tabIndex: 0 });
    const tabs = el("div", { class: "abouttabs", role: "tablist" }, TABS.map(([key, name]) => button(name, () => show(key), { role: "tab", dataset: { key } })));
    const show = (key) => {
      for (const b of tabs.children) {
        b.classList.toggle("selected", b.dataset.key === key);
        b.setAttribute("aria-selected", b.dataset.key === key);
      }
      page.replaceChildren(...[this[key]()].flat(Infinity).filter(Boolean));
      page.scrollTop = 0;
      if (key === "history") {
        try { localStorage.setItem(SEEN, this.data.version); } catch { /* the dot stays */ }
        this.mark();
      }
    };
    show(tab);
    dialog({ title: `Cooker Room Song Analyzer ${this.data.version}`, content: [tabs, page], className: "about",
      buttons: [{ text: "Start the tutorial", value: "tour" }, { text: "Close", value: null, primary: true }] })
      .then((answer) => { if (answer === "tour") this.app.tutorial.open(); });
  }
}
