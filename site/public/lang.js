// Every language has its own address: /cookerroom/ (Polish), en/ and pt/. The choice is shared with the other Bałtyk
// pages: ?lang= in the address, then the saved "baltyk_lang", then the language of the browser.
(() => {
  const here = document.documentElement.dataset.lang;
  const LANGS = ["pl", "en", "pt"];
  const save = (lang) => { try { localStorage.setItem("baltyk_lang", lang); } catch { /* storage blocked */ } };
  const saved = () => { try { return localStorage.getItem("baltyk_lang"); } catch { return null; } };
  const base = here === "pl" ? "./" : "../";

  let lang = new URLSearchParams(location.search).get("lang");
  if (!LANGS.includes(lang) && here !== "pl") lang = here; // an address with a language in it means that language
  if (!LANGS.includes(lang)) lang = saved();
  if (!LANGS.includes(lang)) {
    const browser = navigator.language || "pl";
    lang = browser.startsWith("pt") ? "pt" : browser.startsWith("en") ? "en" : "pl";
    // search engines read each address as it is, and find the other languages by their links
    if (/bot|crawl|spider|slurp|facebookexternalhit|lighthouse/i.test(navigator.userAgent)) lang = here;
  }
  if (lang !== here) {
    save(lang);
    location.replace(base + (lang === "pl" ? "" : lang + "/") + location.hash);
    return;
  }
  save(here);
  if (location.search.includes("lang=")) history.replaceState(null, "", location.pathname + location.hash);
  document.addEventListener("click", (ev) => {
    const link = ev.target.closest("[data-set]");
    if (link) save(link.dataset.set);
  });
  addEventListener("pageshow", (ev) => { if (ev.persisted) save(here); });
})();
