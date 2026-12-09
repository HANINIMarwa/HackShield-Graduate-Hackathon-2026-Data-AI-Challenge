/* The evidence trail: decision -> rule -> evidence -> the line of the document it comes from (with its neighbours). */
import { el, svgEl, human } from "./util.js";

export function trail(c, onSelect) {
  const chains = c.graph.chains;
  const box = el("div", { class: "trail drawing", role: "group", "aria-label": "Evidence trail from the decision to the source lines" });
  const svg = svgEl("svg", { "aria-hidden": "true" });
  const detail = el("div", { class: "chain-detail", "aria-live": "polite" });
  const rowSpan = `1 / span ${chains.length}`;
  const decision = el("div", { class: "node decision", style: `grid-row:${rowSpan}` }, human(c.decision.decision), el("br"),
    el("span", { class: "small", text: human(c.decision.route) }));
  const rule = el("div", { class: "node rule", style: `grid-row:${rowSpan}` }, `Rule ${c.rule.id}: ${c.rule.name}`);
  box.append(svg, decision, rule);

  const items = chains.map((ch, i) => {
    const ev = ch.evidence;
    const kind = ch.citation.startsWith("C-") ? "contract clause" : `${ev.source_type} evidence`;
    const button = el("button", { class: "node evidence", type: "button", style: `grid-row:${i + 1}`, "aria-pressed": "false" },
      el("span", { class: "id", text: ch.citation }), el("span", { class: "kind", text: kind }));
    const src = ch.source;
    const source = el("div", { class: `node source${src.found ? "" : " missing"}`, style: `grid-row:${i + 1}` },
      el("span", { class: "where", text: src.found ? `${src.file}, line ${src.line_no}` : (src.ref || "no source line") }),
      src.found ? src.text : "Source file known, line not located");
    box.append(button, source);
    return { ch, button, source };
  });

  function excerpt(src) {
    if (!src.found || !src.context) return null;
    return el("div", { class: "excerpt", role: "group", "aria-label": `${src.file} around line ${src.line_no}` },
      src.context.map((l) => el("div", { class: l.line_no === src.line_no ? "hit" : null },
        el("span", { class: "no", text: l.line_no }), el("span", { text: l.text }))));
  }
  function show(ev, src) {
    detail.replaceChildren(...[
      el("strong", { class: "typed", text: ev.evidence_id }), ` (confidence ${Number(ev.confidence).toFixed(2)}): `,
      el("span", { class: "says", text: ev.claim }),
      el("span", { class: "small muted", text: ` Source reference ${ev.source_ref || "none"}.` }),
      src ? excerpt(src) : null].filter(Boolean));
  }
  function select(index) {
    items.forEach((it, i) => it.button.setAttribute("aria-pressed", String(i === index)));
    svg.querySelectorAll("path").forEach((p) => p.classList.toggle("on", p.dataset.i === "rule" || p.dataset.i === String(index)));
    const { ch } = items[index];
    show(ch.evidence, ch.source);
    if (onSelect) onSelect(ch.evidence.evidence_id);
  }
  /* an evidence that is not cited (a mark on the car, for instance) is shown without a source line */
  function selectEvidence(id) {
    const index = items.findIndex((it) => it.ch.evidence.evidence_id === id);
    if (index >= 0) return select(index);
    const ev = c.evidence_store.evidences.find((e) => e.evidence_id === id);
    items.forEach((it) => it.button.setAttribute("aria-pressed", "false"));
    svg.querySelectorAll("path").forEach((p) => p.classList.remove("on"));
    if (ev) show(ev, null);
    if (onSelect) onSelect(id);
  }
  items.forEach((it, i) => it.button.addEventListener("click", () => select(i)));

  function draw() {
    svg.replaceChildren();
    const base = box.getBoundingClientRect();
    const right = (n) => { const r = n.getBoundingClientRect(); return [r.right - base.left, r.top + r.height / 2 - base.top]; };
    const left = (n) => { const r = n.getBoundingClientRect(); return [r.left - base.left, r.top + r.height / 2 - base.top]; };
    const curve = (a, b, i) => {
      const mx = (a[0] + b[0]) / 2;
      const p = svgEl("path", { d: `M${a[0]},${a[1]} C${mx},${a[1]} ${mx},${b[1]} ${b[0]},${b[1]}`, "data-i": i });
      svg.append(p);
      p.style.setProperty("--len", Math.ceil(p.getTotalLength ? p.getTotalLength() : 600));
    };
    curve(right(decision), left(rule), "rule");
    items.forEach((it, i) => { curve(right(rule), left(it.button), i); curve(right(it.button), left(it.source), i); });
  }
  const current = () => items.findIndex((it) => it.button.getAttribute("aria-pressed") === "true");
  requestAnimationFrame(() => { draw(); select(0); });
  const onResize = () => { const i = current(); draw(); if (i >= 0) select(i); };
  if (window.__trailResize) window.removeEventListener("resize", window.__trailResize);
  window.__trailResize = onResize;
  window.addEventListener("resize", onResize);
  setTimeout(() => box.classList.remove("drawing"), 1200);
  return { nodes: [box, detail], selectEvidence };
}
