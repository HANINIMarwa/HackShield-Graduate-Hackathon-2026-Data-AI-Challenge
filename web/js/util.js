/* Small helpers shared by every page. Text is always inserted as text, never parsed as HTML. */
export const DATA = window.VERICLAIM_DATA;

export function el(tag, attrs, ...children) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === null || v === undefined || v === false) continue;
    if (k === "class") node.className = v;
    else if (k === "text") node.textContent = v;
    else if (k.startsWith("on")) node.addEventListener(k.slice(2), v);
    else node.setAttribute(k, v === true ? "" : v);
  }
  for (const child of children.flat()) {
    if (child === null || child === undefined || child === false) continue;
    node.append(child instanceof Node ? child : document.createTextNode(String(child)));
  }
  return node;
}
export function svgEl(tag, attrs, ...children) {
  const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [k, v] of Object.entries(attrs || {})) node.setAttribute(k, v);
  for (const child of children.flat()) if (child) node.append(child);
  return node;
}
export const pct = (v) => (v === null || v === undefined ? "n/a" : `${(v * 100).toFixed(1)} %`);
export const eur = (v) => (v === null || v === undefined ? "–" : `${Number(v).toLocaleString("en-GB")} EUR`);
export const human = (s) => String(s).replace(/_/g, " ");

/* The status vocabulary: a small drawn glyph next to a word. No emoji. */
const GLYPHS = {
  covered: ["M3 8.5l3.2 3.2L13 4.5"],
  not_covered: ["M4 4l8 8", "M12 4l-8 8"],
  undetermined: ["M5.6 6.2a2.4 2.4 0 1 1 3.5 2.1c-.7.4-1.1.9-1.1 1.7", "M8 12.6v.1"],
  automatic: ["M2.5 8h10", "M9.5 4.5L13 8l-3.5 3.5"],
  human_review: ["M8 7.4a2.3 2.3 0 1 0 0-4.6 2.3 2.3 0 0 0 0 4.6z", "M3.4 13.4c.4-2.9 2.1-4.3 4.6-4.3s4.2 1.4 4.6 4.3"],
  fraud_review: ["M4 14V2.5", "M4 3h8l-2 2.9L12 8.8H4"],
};
export function glyph(name) {
  return svgEl("svg", { class: "glyph", viewBox: "0 0 16 16", "aria-hidden": "true" },
    (GLYPHS[name] || []).map((d) => svgEl("path", { d })));
}
export function stamp(value, kind) {
  return el("span", { class: "stamp", "data-v": value, title: `${kind}: ${human(value)}` }, glyph(value), human(value));
}
export function meter(score) {
  if (score === null || score === undefined) return el("span", { class: "muted", text: "–" });
  return el("span", { class: `meter${score >= 0.5 ? " high" : ""}`, title: "Fraud indicator score, 0 to 1; the line marks the 0.5 threshold" },
    el("span", { class: "track" }, el("span", { class: "fill", style: `width:${Math.min(score, 1) * 100}%` })),
    el("span", { text: score.toFixed(2) }));
}
export function field(label, value) {
  return el("div", { class: "field" }, el("span", { class: "label", text: label }), el("span", { class: "value" }, value));
}
export const sheet = (...children) => el("section", { class: "sheet" }, ...children);

/* One line saying why a claim sits where it does, built only from what the decision cites. */
export function why(c) {
  const ids = c.decision.citations;
  const has = (p) => ids.some((i) => i.startsWith(p));
  const parts = [];
  if (ids.includes("ev-network-ring")) parts.push("ring of linked claims");
  if (has("ev-photo-")) parts.push("photo disagrees");
  if (has("ev-audio-")) parts.push("voice disagrees");
  if (ids.includes("ev-form-amount") || ids.includes("ev-pdf-estimate-amount") && c.decision.fraud_score >= 0.4) parts.push("amounts differ");
  if (ids.includes("ev-pdf-estimate-date") && c.decision.route === "fraud_review") parts.push("estimate date");
  if (has("ev-validation-")) parts.push("file problem");
  if (c.decision.route === "automatic") return c.decision.decision === "covered" ? `covered, ${eur(c.decision.eligible_amount_eur)}` : `rule ${c.rule.id}, not covered`;
  return parts.length ? parts.join(", ") : `rule ${c.rule.id}`;
}

/* Things a page must release when the user leaves it (a WebGL context, for instance). */
const leaving = [];
export const onLeave = (fn) => leaving.push(fn);
export function runLeave() { while (leaving.length) { try { leaving.pop()(); } catch (e) { /* a cleanup must never block navigation */ } } }
