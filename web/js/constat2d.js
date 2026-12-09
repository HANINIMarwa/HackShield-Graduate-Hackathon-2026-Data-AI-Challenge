/* The constat diagram: a car seen from above (front at the top). Each source marks the sides it names:
   form = typed arrow, photo = red hatch, voice = dashed blue outline, estimate = canary patch.
   Marks never rely on colour alone. This flat drawing is also the fallback and the text alternative of the 3D view. */
import { el, svgEl, human } from "./util.js";

const BODY = { x: 125, y: 70, w: 130, h: 320 };
const BODY_RECT = { x: BODY.x, y: BODY.y, width: BODY.w, height: BODY.h, rx: 46 };
const REGION = {  // where each side lies on the body
  left: { x: BODY.x, y: BODY.y, w: 38, h: BODY.h },
  right: { x: BODY.x + BODY.w - 38, y: BODY.y, w: 38, h: BODY.h },
  front: { x: BODY.x, y: BODY.y, w: BODY.w, h: 74 },
  rear: { x: BODY.x, y: BODY.y + BODY.h - 74, w: BODY.w, h: 74 },
};
const ARROW = {  // from outside toward the body, and where the typed label goes
  left: { from: [12, 230], to: [116, 230], label: [12, 214], anchor: "start" },
  right: { from: [368, 230], to: [264, 230], label: [368, 214], anchor: "end" },
  front: { from: [190, 14], to: [190, 62], label: [206, 30], anchor: "start" },
  rear: { from: [190, 446], to: [190, 398], label: [206, 438], anchor: "start" },
};
export const SIDE_NAMES = ["left", "right", "front", "rear"];
const real = (sides) => (sides || []).filter((s) => SIDE_NAMES.includes(s));

/* Sources in reading order, with the sides each names. */
export function sourcesOf(zones) {
  const out = [];
  if (zones.declared) out.push({ key: "declared", title: "Form says", sides: zones.declared.sides, evidence: zones.declared.evidence, text: "the impact is on" });
  zones.photos.forEach((p) => out.push({ key: "photo", title: "Photo shows", sides: p.damaged ? p.sides : [], evidence: p.evidence,
    text: p.damaged ? "damage on" : "no damage visible" }));
  if (zones.voice) out.push({ key: "voice", title: "Voice says", sides: zones.voice.sides, evidence: zones.voice.evidence, text: "the impact is on" });
  if (zones.estimate) out.push({ key: "estimate", title: "Estimate zone", sides: zones.estimate.sides, evidence: zones.estimate.evidence, text: "repair on" });
  return out;
}
const sideText = (sides) => (sides.length ? sides.map((s) => (s === "side" ? "a side (not stated which)" : s)).join(" and ") : "");

/* Do two sources name opposite sides on the same axis? */
export function disagreements(sources) {
  const found = [];
  for (const axis of [["left", "right"], ["front", "rear"]]) {
    const named = sources.map((s) => ({ s, hit: s.sides.filter((x) => axis.includes(x)) })).filter((x) => x.hit.length);
    for (let i = 0; i < named.length; i++) for (let j = i + 1; j < named.length; j++) {
      if (!named[i].hit.some((x) => named[j].hit.includes(x))) {
        found.push(`${named[i].s.title.toLowerCase()} ${named[i].hit.join(" and ")}, ${named[j].s.title.toLowerCase()} ${named[j].hit.join(" and ")}`);
      }
    }
  }
  return found;
}

export function swatch(kind) {
  const svg = svgEl("svg", { class: "swatch", viewBox: "0 0 38 26", "aria-hidden": "true" });
  svg.append(svgEl("defs", {}, svgEl("pattern", { id: "hatch-key", width: 6, height: 6, patternUnits: "userSpaceOnUse", patternTransform: "rotate(45)" },
    svgEl("rect", { width: 6, height: 6, fill: "#fff" }), svgEl("line", { x1: 0, y1: 0, x2: 0, y2: 6, stroke: "#b3261e", "stroke-width": 2.5 }))));
  svg.append(svgEl("rect", { x: 1, y: 1, width: 36, height: 24, fill: "#fff", stroke: "#cdd8e6" }));
  if (kind === "declared") svg.append(svgEl("path", { d: "M5 13h24M23 7l7 6-7 6", fill: "none", stroke: "#1e1e1e", "stroke-width": 3 }));
  if (kind === "photo") svg.append(svgEl("rect", { x: 4, y: 4, width: 30, height: 18, fill: "url(#hatch-key)", stroke: "#b3261e", "stroke-width": 1.5 }));
  if (kind === "voice") svg.append(svgEl("rect", { x: 4, y: 4, width: 30, height: 18, fill: "none", stroke: "#2340a0", "stroke-width": 3, "stroke-dasharray": "6 4" }));
  if (kind === "estimate") svg.append(svgEl("rect", { x: 4, y: 4, width: 30, height: 18, fill: "#f5e6a3", stroke: "#8a7a2e", "stroke-width": 1 }));
  return svg;
}

/* Returns the <svg> and a function that lights up the marks of one evidence id. */
export function constat2d(zones, onPick) {
  const sources = sourcesOf(zones);
  const svg = svgEl("svg", { viewBox: "0 0 380 460", role: "img", "aria-labelledby": "constat-title constat-desc" });
  const title = svgEl("title", { id: "constat-title" }); title.textContent = "Car seen from above, front at the top";
  const desc = svgEl("desc", { id: "constat-desc" });
  desc.textContent = sources.map((s) => `${s.title} ${s.text} ${sideText(s.sides)}`.trim()).join(". ") + ".";
  svg.append(title, desc);
  svg.append(svgEl("defs", {},
    svgEl("pattern", { id: "hatch-red", width: 7, height: 7, patternUnits: "userSpaceOnUse", patternTransform: "rotate(45)" },
      svgEl("rect", { width: 7, height: 7, fill: "#fff" }), svgEl("line", { x1: 0, y1: 0, x2: 0, y2: 7, stroke: "#b3261e", "stroke-width": 3 })),
    svgEl("clipPath", { id: "body-clip" }, svgEl("rect", BODY_RECT))));

  const wheel = (x, y) => svgEl("rect", { x, y, width: 14, height: 46, rx: 4, fill: "#1e1e1e" });
  svg.append(wheel(BODY.x - 9, BODY.y + 38), wheel(BODY.x + BODY.w - 5, BODY.y + 38), wheel(BODY.x - 9, BODY.y + BODY.h - 84), wheel(BODY.x + BODY.w - 5, BODY.y + BODY.h - 84));
  svg.append(svgEl("rect", { ...BODY_RECT, fill: "#fff", stroke: "#2340a0", "stroke-width": 2.5 }));

  const marks = svgEl("g", { "clip-path": "url(#body-clip)" });
  const over = svgEl("g");
  const hit = [];
  const draw = (source) => {
    for (const side of real(source.sides)) {
      const r = REGION[side];
      const common = { x: r.x, y: r.y, width: r.w, height: r.h, "data-evidence": source.evidence, class: "zone" };
      if (source.key === "estimate") marks.append(svgEl("rect", { ...common, fill: "#f5e6a3", "fill-opacity": 0.95 }));
      if (source.key === "photo") marks.append(svgEl("rect", { ...common, fill: "url(#hatch-red)", "fill-opacity": 0.9 }));
      if (source.key === "voice") over.append(svgEl("rect", { ...common, x: r.x + 4, y: r.y + 4, width: r.w - 8, height: r.h - 8, fill: "none",
        stroke: "#2340a0", "stroke-width": 3, "stroke-dasharray": "8 5" }));
      if (source.key === "declared") {
        const a = ARROW[side];
        const g = svgEl("g", { class: "zone", "data-evidence": source.evidence },
          svgEl("path", { d: `M${a.from[0]},${a.from[1]} L${a.to[0]},${a.to[1]}`, stroke: "#1e1e1e", "stroke-width": 4, fill: "none" }),
          svgEl("path", { d: arrowHead(a.from, a.to), fill: "#1e1e1e" }));
        const label = svgEl("text", { x: a.label[0], y: a.label[1], "text-anchor": a.anchor, "font-family": "Courier Prime, monospace", "font-size": 13, "font-weight": 700, fill: "#1e1e1e" });
        label.textContent = `Form: ${side}`;
        g.append(label);
        over.append(g);
      }
    }
  };
  ["estimate", "photo", "voice", "declared"].forEach((key) => sources.filter((s) => s.key === key).forEach(draw));
  svg.append(marks);
  // windscreen, rear window and roof in ballpoint lines, on top of the marks
  svg.append(svgEl("path", { d: `M${BODY.x + 18},${BODY.y + 88} Q${BODY.x + BODY.w / 2},${BODY.y + 70} ${BODY.x + BODY.w - 18},${BODY.y + 88} L${BODY.x + BODY.w - 24},${BODY.y + 124} L${BODY.x + 24},${BODY.y + 124} Z`,
    fill: "none", stroke: "#2340a0", "stroke-width": 1.5 }));
  svg.append(svgEl("rect", { x: BODY.x + 24, y: BODY.y + 150, width: BODY.w - 48, height: 70, rx: 8, fill: "none", stroke: "#9fb0d8", "stroke-width": 1.5 }));
  svg.append(svgEl("path", { d: `M${BODY.x + 24},${BODY.y + BODY.h - 124} L${BODY.x + BODY.w - 24},${BODY.y + BODY.h - 124} L${BODY.x + BODY.w - 18},${BODY.y + BODY.h - 90} Q${BODY.x + BODY.w / 2},${BODY.y + BODY.h - 72} ${BODY.x + 18},${BODY.y + BODY.h - 90} Z`,
    fill: "none", stroke: "#2340a0", "stroke-width": 1.5 }));
  svg.append(over);
  [["front", 190, 58], ["rear", 190, 412]].forEach(([t, x, y]) => {
    const label = svgEl("text", { x, y, "text-anchor": "middle", "font-size": 11, fill: "#5a6670", "font-family": "Public Sans, sans-serif" }); label.textContent = t; svg.append(label);
  });
  svg.querySelectorAll(".zone").forEach((z) => z.addEventListener("click", () => onPick && onPick(z.getAttribute("data-evidence"))));

  function highlight(evidenceId) {
    const zonesEls = [...svg.querySelectorAll(".zone")];
    const known = zonesEls.some((z) => z.getAttribute("data-evidence") === evidenceId);  // another evidence: leave the marks as they are
    zonesEls.forEach((z) => {
      const lit = z.getAttribute("data-evidence") === evidenceId;
      z.classList.toggle("lit", lit);
      z.style.opacity = !known || lit ? "1" : "0.3";
    });
  }
  return { svg, highlight };
}

function arrowHead([x1, y1], [x2, y2]) {
  const a = Math.atan2(y2 - y1, x2 - x1), s = 11;
  const p = (ang) => `${x2 - s * Math.cos(a + ang)},${y2 - s * Math.sin(a + ang)}`;
  return `M${x2},${y2} L${p(0.5)} L${p(-0.5)} Z`;
}

/* The list of sources next to the drawing: one button per source, with what it says, so no colour is needed. */
export function sourceList(zones, onPick) {
  const sources = sourcesOf(zones);
  const buttons = new Map();
  const list = el("ul", { class: "sources" }, sources.map((s) => {
    const says = s.sides.length ? `${s.text} ${sideText(s.sides)}` : s.text;
    const button = el("button", { type: "button", "aria-pressed": "false", onclick: () => onPick(s.evidence) },
      swatch(s.key), el("span", { class: "what", text: s.title }),
      el("span", { class: "says", text: `${says}  (${s.evidence})` }));
    buttons.set(s.evidence, button);
    return el("li", {}, button);
  }));
  const diff = disagreements(sources);
  const verdict = sources.length < 2
    ? el("p", { class: "verdict agree", text: "Only one source names a side, so there is nothing to compare." })
    : diff.length
      ? el("p", { class: "verdict", role: "note" }, el("strong", { text: "These sources disagree: " }), `${diff.join("; ")}.`)
      : el("p", { class: "verdict agree", text: "No source contradicts another on the sides they name." });
  const press = (id) => buttons.forEach((b, key) => b.setAttribute("aria-pressed", String(key === id)));
  return { list, verdict, press };
}
