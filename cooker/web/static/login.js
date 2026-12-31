import { languageSwitch, onLanguage, setText, tr } from "./i18n.js";
import { baltykUrl } from "./util.js";

function translated() {
  document.title = tr("Sign in · Cooker Room Song Analyzer");
  document.getElementById("baltyk").href = baltykUrl();
}
for (const node of document.querySelectorAll("[data-tr]")) setText(node, node.textContent);
document.body.append(languageSwitch());
onLanguage(translated);
translated();

const form = document.getElementById("form");
form.addEventListener("submit", async (ev) => {
  ev.preventDefault();
  const problem = document.getElementById("problem");
  setText(problem, "");
  try {
    const response = await fetch("login", {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-Cooker": "1" },
      body: JSON.stringify({ password: document.getElementById("password").value }),
    });
    if (response.ok) return location.reload();
    setText(problem, (await response.json()).detail || "Sign-in failed.");
  } catch {
    setText(problem, "The server cannot be reached.");
  }
});
