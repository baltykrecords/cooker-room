// The language is shared with the other Bałtyk pages: ?lang= first, then the saved "baltyk_lang", then the browser.
const LANGS = ["pl", "en", "pt"];
const DESCRIPTION = {
  pl: "Podziemny klub na Robloxie, urządzony w piecu przemysłowym.",
  en: "An underground club on Roblox, built inside an industrial oven.",
  pt: "Uma balada subterrânea no Roblox, dentro de um forno industrial.",
};
const root = document.documentElement;

function pick() {
  const asked = new URLSearchParams(location.search).get("lang");
  if (LANGS.includes(asked)) return asked;
  try {
    const saved = localStorage.getItem("baltyk_lang");
    if (LANGS.includes(saved)) return saved;
  } catch { /* storage blocked */ }
  const browser = navigator.language || "pl";
  return browser.startsWith("pt") ? "pt" : browser.startsWith("en") ? "en" : "pl";
}

function show(lang) {
  root.dataset.lang = lang;
  root.lang = lang === "pt" ? "pt-BR" : lang;
  try { localStorage.setItem("baltyk_lang", lang); } catch { /* storage blocked: the link below still carries it */ }
  if (!document.body) return;
  document.querySelector('meta[name="description"]').content = DESCRIPTION[lang];
  document.querySelector(".baltyk").href = `/?lang=${lang}`;
  for (const img of document.querySelectorAll("img[data-pl]")) img.alt = img.dataset[lang];
  for (const b of document.querySelectorAll("[data-set]")) b.setAttribute("aria-pressed", b.dataset.set === lang);
}

show(pick());
document.addEventListener("DOMContentLoaded", () => {
  show(root.dataset.lang);
  for (const b of document.querySelectorAll("[data-set]")) b.addEventListener("click", () => {
    show(b.dataset.set);
    if (new URLSearchParams(location.search).has("lang")) history.replaceState(null, "", location.pathname + location.hash);
  });
});
// back button, or the language changed on another Bałtyk page in a second tab
addEventListener("pageshow", (ev) => { if (ev.persisted) show(pick()); });
addEventListener("storage", (ev) => { if (ev.key === "baltyk_lang" && LANGS.includes(ev.newValue)) show(ev.newValue); });
