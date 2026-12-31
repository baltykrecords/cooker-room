// The controls of the panels, and the dialogs.
import { el, fmt, lightness, parseTime } from "./util.js";

export const button = (text, onclick, props = {}) => el("button", { type: "button", text, onclick, ...props, class: [props.class, props.primary && "primary"].filter(Boolean).join(" ") || undefined });

export function select(options, value, onchange, props = {}) {
  const box = el("select", props, options.map(([v, label, raw]) => el("option", { value: String(v), [raw ? "raw" : "text"]: label })));
  box.value = String(value);
  if (onchange) box.addEventListener("change", () => onchange(options.find(([v]) => String(v) === box.value)[0]));
  return box;
}

export function check(text, value, onchange, props = {}) {
  const input = el("input", { type: "checkbox", checked: !!value });
  input.addEventListener("change", () => onchange(input.checked, input));
  return el("label", { class: "check", ...props }, input, el("span", { text }));
}

export function slider(value, lo, hi, step, onRelease) {
  const shown = (v) => String(Math.round(v * 1000) / 1000);
  const input = el("input", { type: "range", min: lo, max: hi, step, value });
  const label = el("span", { class: "value", text: shown(value) });
  input.addEventListener("input", () => { label.textContent = shown(Number(input.value)); });
  input.addEventListener("change", () => onRelease(Math.round(Number(input.value) * 1000) / 1000));
  return el("div", { class: "slider" }, input, label);
}

export function number(value, lo, hi, step, decimals, onchange) {
  const input = el("input", { type: "number", min: lo, max: hi, step, value: Number(value).toFixed(decimals) });
  input.addEventListener("change", () => {
    const v = Math.min(hi, Math.max(lo, Number(input.value)));
    if (input.value === "" || Number.isNaN(v)) input.value = Number(value).toFixed(decimals);
    else if (Math.abs(v - value) > 1e-6) onchange(v);
  });
  return input;
}

export function timeEdit(ms, onchange) {
  const input = el("input", { type: "text", value: fmt(ms), class: "time" });
  input.addEventListener("change", () => {
    const v = parseTime(input.value);
    if (v === null) input.value = fmt(ms);
    else if (v !== ms) onchange(v);
  });
  return input;
}

export function colorButton(color, onchange, empty = "default", props = {}) {
  const picker = el("input", { type: "color", class: "picker", value: (color || "#FF6A00").toLowerCase(), tabIndex: -1 });
  picker.addEventListener("change", () => onchange(picker.value.toUpperCase()));
  const face = button(props.blank ? "" : color || empty, () => picker.click(), { class: "colour", title: props.title || "Choose a colour" });
  if (color) {
    face.style.background = color;
    face.style.color = lightness(color) > 120 ? "#000" : "#f4e6d0";
  }
  return el("span", { class: "colourbox" }, face, picker);
}

export function form(rows) {
  return el("div", { class: "form" }, rows.filter(Boolean).map((row) =>
    Array.isArray(row) ? [el("div", { class: "label", text: row[0] }), el("div", { class: "field" }, row[1])] : el("div", { class: "wide" }, row)));
}

export const group = (title, ...children) => el("fieldset", {}, el("legend", { text: title }), ...children);
export const note = (text) => el("p", { class: "note", text });
export const row = (...children) => el("div", { class: "row" }, ...children);

// A dialog that resolves with the value of the button pressed (null for Esc).
export function dialog({ title, content, buttons, className }) {
  return new Promise((resolve) => {
    const box = el("dialog", { class: className || "" });
    const close = (value) => { box.close(); box.remove(); resolve(value); };
    const row_ = el("div", { class: "row end" }, buttons.map((b) => button(b.text, () => {
      if (b.check && !b.check()) return;
      close(b.value);
    }, { primary: b.primary })));
    box.append(el("h2", { text: title }), ...[content].flat(), row_);
    box.addEventListener("cancel", (ev) => { ev.preventDefault(); close(null); });
    document.body.append(box);
    box.showModal();
    (box.querySelector("input") || row_.querySelector(".primary") || row_.querySelector("button")).focus();
  });
}

export const confirm = (title, content, yes = "Yes", no = "No", defaultNo = false) =>
  dialog({ title, content, buttons: [{ text: no, value: false, primary: defaultNo }, { text: yes, value: true, primary: !defaultNo }] });

export const alert = (title, text) => dialog({ title, content: el("p", { text }), buttons: [{ text: "OK", value: true, primary: true }] });
