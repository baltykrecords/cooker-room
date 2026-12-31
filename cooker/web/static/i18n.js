// Everything on the page is written in English in the code and translated when it is shown, so that the engine, the
// server and the presets stay the same in every language. The language is shared with the other Bałtyk pages.
import { PATTERNS, WORDS } from "./strings.js";

export const LANGS = { pl: "Polski", en: "English", pt: "Português (Brasil)" };
const KEY = "baltyk_lang";
const RULES = PATTERNS.map(([source, pl, pt]) => ({ test: new RegExp(`^${source}$`), pl, pt }));
export const missing = new Set(); // texts without a translation, for the test

function pick() {
  const asked = new URLSearchParams(location.search).get("lang");
  if (asked in LANGS) return asked;
  try {
    const saved = localStorage.getItem(KEY);
    if (saved in LANGS) return saved;
  } catch { /* storage blocked */ }
  const browser = navigator.language || "pl";
  return browser.startsWith("pt") ? "pt" : browser.startsWith("en") ? "en" : "pl";
}

let lang = pick();
export const language = () => lang;

function remember() {
  document.documentElement.lang = lang === "pt" ? "pt-BR" : lang;
  try { localStorage.setItem(KEY, lang); } catch { /* storage blocked */ }
}
remember();

// {1} is the first group, translated; {1!} as it is; {1|sekcja|sekcje|sekcji} the word that goes with that number
function fill(template, groups) {
  return template.replace(/\{(\d)(!|(?:\|[^}]*)?)\}/g, (_all, index, how) => {
    const value = groups[index];
    if (how === "!") return value;
    if (!how) return tr(value);
    const [one, few, many] = how.slice(1).split("|"), n = Number(value);
    if (lang !== "pl") return n === 1 ? one : few;
    if (n === 1) return one;
    return n % 10 >= 2 && n % 10 <= 4 && (n % 100 < 12 || n % 100 > 14) ? few : many;
  });
}

function lookup(text) {
  if (Object.hasOwn(WORDS, text)) return WORDS[text][lang === "pl" ? 0 : 1];
  for (const rule of RULES) {
    const found = rule.test.exec(text);
    if (found) return fill(rule[lang], found);
  }
  return null;
}

export function tr(value) {
  const text = String(value);
  if (lang === "en" || !/[a-z]/i.test(text)) return text;
  const core = text.trim();
  const direct = lookup(core);
  if (direct !== null) return text.replace(core, () => direct);
  for (const separator of ["\n", "  ·  "]) if (core.includes(separator)) return text.split(separator).map(tr).join(separator);
  const parts = core.split(", ");
  if (parts.length > 1 && parts.every((p) => Object.hasOwn(WORDS, p))) return parts.map(tr).join(", ");
  missing.add(core);
  return text;
}

// A node keeps the English it was made from, so that the language can change while the page is open.
const SOURCE = Symbol("english");
export function put(node, key, english) {
  if (/[a-z]/i.test(english)) (node[SOURCE] ??= {})[key] = english;
  else if (node[SOURCE]) delete node[SOURCE][key];
  if (key in node) node[key] = tr(english);
  else node.setAttribute(key, tr(english));
}
export const setText = (node, english) => put(node, "textContent", english);

export function textNode(english) {
  const node = document.createTextNode("");
  put(node, "data", english);
  return node;
}

export function retranslate(root = document.body) {
  const walk = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT);
  const nodes = [];
  for (let node = walk.currentNode; node; node = walk.nextNode()) if (node[SOURCE]) nodes.push(node);
  for (const node of nodes) for (const [key, english] of Object.entries(node[SOURCE])) put(node, key, english);
}

const listeners = [];
export const onLanguage = (listener) => listeners.push(listener);

export function setLanguage(next) {
  if (!(next in LANGS) || next === lang) return;
  lang = next;
  remember();
  if (new URLSearchParams(location.search).has("lang")) history.replaceState(null, "", location.pathname);
  retranslate();
  for (const box of document.querySelectorAll(".langs")) mark(box);
  for (const listener of listeners) listener();
}
addEventListener("storage", (ev) => { if (ev.key === KEY) setLanguage(ev.newValue); }); // changed on another Bałtyk page

function mark(box) {
  for (const b of box.children) b.setAttribute("aria-pressed", b.dataset.lang === lang);
}

export function languageSwitch() {
  const box = document.createElement("span");
  box.className = "langs";
  box.setAttribute("role", "group");
  box.setAttribute("aria-label", "Język / Language / Idioma");
  for (const [code, name] of Object.entries(LANGS)) {
    const b = document.createElement("button");
    b.type = "button";
    b.textContent = code.toUpperCase();
    b.title = name;
    b.dataset.lang = code;
    b.addEventListener("click", () => setLanguage(code));
    box.append(b);
  }
  mark(box);
  return box;
}
