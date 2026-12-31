// Small helpers. Text from songs, files and users only ever goes into textContent, never into HTML.
import { language, put, setText, textNode } from "./i18n.js";

export function el(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props || {})) {
    if (value === undefined || value === null) continue;
    if (key === "class") node.className = value;
    else if (key === "text") setText(node, value);
    else if (key === "raw") node.textContent = value; // names and texts of the user: never translated
    else if (["title", "placeholder", "aria-label"].includes(key)) put(node, key, value);
    else if (key === "style") node.style.cssText = value;
    else if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else if (key === "dataset") Object.assign(node.dataset, value);
    else if (key in node) node[key] = value;
    else node.setAttribute(key, value);
  }
  node.append(...children.flat(Infinity).filter((c) => c !== null && c !== undefined && c !== false)
    .map((c) => (typeof c === "string" ? textNode(c) : c)));
  return node;
}

export function fmt(ms) {
  ms = Math.max(0, Math.round(ms));
  const two = (v) => String(v).padStart(2, "0");
  return `${two(Math.floor(ms / 3600000))}:${two(Math.floor(ms / 60000) % 60)}:${two(Math.floor(ms / 1000) % 60)}.${String(ms % 1000).padStart(3, "0")}`;
}

// '00:01:23.450', '1:23.45' or plain seconds -> milliseconds, or null
export function parseTime(text) {
  const parts = String(text).trim().replaceAll(",", ".").split(":");
  if (parts.length > 3 || !parts.every((p) => /^\d+(\.\d*)?$/.test(p))) return null;
  return Math.round(parts.reduce((total, p) => total * 60 + Number(p), 0) * 1000);
}

export function rgba(hex, alpha) {
  const n = parseInt(hex.slice(1), 16);
  return `rgba(${(n >> 16) & 255},${(n >> 8) & 255},${n & 255},${Math.max(0, Math.min(1, alpha))})`;
}

export function lightness(hex) {
  const n = parseInt(hex.slice(1), 16), c = [(n >> 16) & 255, (n >> 8) & 255, n & 255];
  return (Math.max(...c) + Math.min(...c)) / 2;
}

// Make the canvas as sharp as the screen and return [context, width, height] in CSS pixels.
export function fitCanvas(canvas) {
  const ratio = window.devicePixelRatio || 1;
  const width = canvas.clientWidth, height = canvas.clientHeight;
  if (canvas.width !== Math.round(width * ratio) || canvas.height !== Math.round(height * ratio)) {
    canvas.width = Math.round(width * ratio);
    canvas.height = Math.round(height * ratio);
  }
  const context = canvas.getContext("2d");
  context.setTransform(ratio, 0, 0, ratio, 0, 0);
  context.textAlign = "start";
  context.textBaseline = "alphabetic";
  return [context, width, height];
}

export function download(name, text) {
  const link = el("a", { href: URL.createObjectURL(new Blob([text], { type: "application/octet-stream" })), download: name });
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(link.href), 10000);
}

export function chooseFile(accept) {
  return new Promise((resolve) => {
    const input = el("input", { type: "file", accept, style: "display:none" });
    const done = (file) => { input.remove(); resolve(file); };
    input.addEventListener("change", () => done(input.files[0] || null));
    input.addEventListener("cancel", () => done(null));
    document.body.append(input);
    input.click();
  });
}

// Bałtyk Records, in the language chosen on its pages
export const baltykUrl = () => `https://baltykrecords.duckdns.org/?lang=${language()}`;
