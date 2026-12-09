/* Claim file, pro direction: verdict and car side by side on top, the evidence trail and the counterfactual below. */
import { mountCar, COLORS, SIDES } from "./car.js";

const h = (tag, attrs = {}, ...kids) => {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) if (v !== null && v !== undefined && v !== false) k.startsWith("on") ? n.addEventListener(k.slice(2), v) : n.setAttribute(k, v === true ? "" : v);
  n.append(...kids.flat().filter((x) => x !== null && x !== undefined && x !== false)); return n;
};
const ROUTE = { automatic: "Automatic", human_review: "Human review", fraud_review: "Fraud review" };
const DECISION = { covered: "Covered", not_covered: "Not covered", undetermined: "Undetermined" };
const GLYPH = { covered: "M5 12.5l4.2 4.2L19 7", not_covered: "M6 6l12 12M18 6L6 18", undetermined: "M9.5 9a2.5 2.5 0 115 0c0 1.7-2.5 2-2.5 4M12 17v.5",
  automatic: "M5 12.5l4.2 4.2L19 7", human_review: "M12 12a3 3 0 100-6 3 3 0 000 6zM6 19c.6-3 3-4.5 6-4.5s5.4 1.5 6 4.5", fraud_review: "M12 4l9 16H3zM12 10v4M12 17v.5" };
const badge = (v, text) => h("span", { class: "badge", "data-v": v }, (() => { const s = document.createElementNS("http://www.w3.org/2000/svg", "svg"); s.setAttribute("viewBox", "0 0 24 24"); s.setAttribute("class", "glyph"); const p = document.createElementNS("http://www.w3.org/2000/svg", "path"); p.setAttribute("d", GLYPH[v]); s.append(p); return s; })(), text);

/* "front" + "left" -> "front-left"; the filler word "side" is dropped; one side alone -> "right side". */
export function sideWords(sides) {
  const set = SIDES.filter((s) => (sides || []).includes(s));
  const lateral = set.filter((s) => s === "left" || s === "right"), axial = set.filter((s) => s === "front" || s === "rear");
  const words = [...axial, ...lateral].join("-");
  return !words ? "a side" : set.length === 1 && lateral.length ? `${words} side` : words;
}
const short = (sides) => sideWords(sides).replace(/ side$/, "");

function sourcesOf(z) {
  const out = [];
  if (z.declared) out.push({ key: "declared", title: "Form", evidence: z.declared.evidence, sides: z.declared.sides });
  (z.photos || []).forEach((p) => p.damaged && out.push({ key: "photo", title: "Photo", evidence: p.evidence, sides: p.sides }));
  if (z.voice) out.push({ key: "voice", title: "Voice", evidence: z.voice.evidence, sides: z.voice.sides });
  if (z.estimate) out.push({ key: "estimate", title: "Estimate", evidence: z.estimate.evidence, sides: z.estimate.sides });
  return out.map((s) => ({ ...s, words: sideWords(s.sides), short: short(s.sides) }));
}
/* The summary: what the decision rests on, as short sentences with the evidence ids pulled out as chips. */
function bullets(decision) {
  const text = decision.explanation.replace(/^.*?Indicators are not proof of fraud\.\s*/, "");
  let found = text.split(/(?<=\.)\s+(?=[A-Z])/).filter((s) => /ev-/.test(s) && !/^Indicator, not proof/.test(s));
  const lateral = found.filter((s) => /different lateral side/.test(s));
  found = found.filter((s) => !lateral.includes(s) || s === lateral[0]);   // the car and the chips above already show every source
  const ring = found.find((s) => /ev-network-ring/.test(s));
  if (ring && found.indexOf(ring) > 2) found.splice(2, 1, found.splice(found.indexOf(ring), 1)[0]);
  return found.slice(0, 3).map((s) => {
    const ids = [...new Set(s.match(/ev-[a-z-]+/g) || [])];
    const clean = s.replace(/\s*\((?:ev-[a-z-]+[^)]*)\)/g, "").replace(/\s*Indicator, not proof\./, "").replace(/^Indicator:\s*/, "").replace(/_/g, " ").replace(/\s{2,}/g, " ");
    return { text: clean.charAt(0).toUpperCase() + clean.slice(1), ids };
  });
}
const verdict = (c, sources) => {
  const photo = sources.find((s) => s.key === "photo"), form = sources.find((s) => s.key === "declared");
  const ring = c.network && c.network.nodes.length > 1 ? `, and the claimant is linked to ${c.network.nodes.length - 1} past claims` : "";
  if (photo && form && photo.short !== form.short) return `Held for review: the form says ${form.short}, the photo shows ${photo.short}${ring}.`;
  return `${ROUTE[c.decision.route]}: ${c.decision.decision.replace("_", " ")} at fraud score ${c.decision.fraud_score.toFixed(2)}${ring}.`;
};

/* The audio is fetched as a blob so its length shows whatever the static server (plain http.server has no byte ranges). */
function voice(file) {
  const audio = h("audio", { controls: true, preload: "metadata", "aria-label": "Voice statement" });
  fetch(`data/${file}`).then((r) => r.blob()).then((b) => { audio.src = URL.createObjectURL(b); }).catch(() => { audio.src = `data/${file}`; });
  return audio;
}

export async function renderClaim(root, c) {
  const d = c.decision, sources = sourcesOf(c.zones), byId = new Map(c.graph.chains.map((x) => [x.citation, x]));
  let car = null, selected = null;
  const rows = new Map(), chips = new Set();
  const select = (id) => {
    selected = selected === id ? null : id;
    chips.forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.id === selected)));
    rows.forEach((r, k) => r.toggleAttribute("data-open", k === selected));
    car && car.highlight(selected);
    if (selected && rows.get(selected)) rows.get(selected).scrollIntoView({ block: "nearest", behavior: "smooth" });
  };
  const chip = (id, kind) => { const b = h("button", { class: "chip", type: "button", "data-id": id, "data-kind": kind || "", "aria-pressed": "false", onclick: () => select(id) }, id); chips.add(b); return b; };
  const kindOf = (id) => (sources.find((s) => s.evidence === id) || {}).key;

  const head = h("header", { class: "claim-head" },
    h("div", {}, h("h1", {}, c.claim_id), h("p", { class: "muted" }, "Auto policy, collision damage")),
    h("div", { class: "head-status" }, badge(d.decision, DECISION[d.decision]), badge(d.route, ROUTE[d.route]),
      h("span", { class: "meter" + (d.fraud_score >= 0.5 ? " high" : "") }, h("span", { class: "visually-hidden" }, "Fraud score"), `${d.fraud_score.toFixed(2)}`,
        h("span", { class: "track", role: "img", "aria-label": `Fraud score ${d.fraud_score.toFixed(2)} of 1, threshold 0.5` }, h("span", { class: "fill", style: `width:${d.fraud_score * 100}%` })))));

  const disagree = h("p", { class: "disagree", "aria-label": "What each source says" },
    sources.map((s) => h("span", { class: "src", "data-kind": s.key }, h("i"), `${s.title}: `, h("b", {}, s.short))));
  const summary = h("section", { class: "panel summary" },
    h("h2", { class: "verdict" }, verdict(c, sources)),
    disagree,
    h("ul", { class: "why" }, bullets(d).map((b) => h("li", {}, h("span", {}, b.text), h("span", { class: "ids" }, b.ids.map((id) => chip(id, kindOf(id))))))),
    h("p", { class: "fine" }, "Fraud indicators, not proof. A person decides.")); 

  const stage = h("div", { class: "stage-canvas" });
  const tourBtn = h("button", { type: "button", class: "btn", onclick: () => { car && car.tour((id) => { chips.forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.id === id))); }); } }, "Compare sources");
  const resetBtn = h("button", { type: "button", class: "btn ghost", onclick: () => { selected = null; select(null); car && car.reset(); } }, "Reset view");
  const stagePanel = h("section", { class: "panel stage" }, stage,
    h("div", { class: "stage-bar" }, h("p", { class: "muted" }, "Drag to turn the car. Only sides are drawn: the evidence holds no exact spot."), h("div", { class: "stage-actions" }, tourBtn, resetBtn)));

  const trailRows = d.citations.map((id) => {
    const x = byId.get(id), src = x && x.source, ev = x && x.evidence, isClause = id.startsWith("C-");
    const media = ev && ev.source_type === "audio" ? voice(c.media.voice.file) : null;
    const photo = src && src.thumbnail ? h("img", { class: "thumb", src: `data/${src.thumbnail}`, alt: "Photo of the damage", width: 72, height: 54 }) : null;
    const row = h("li", { class: "trail-row", "data-kind": kindOf(id) || (isClause ? "clause" : "other") },
      h("button", { type: "button", class: "trail-main", onclick: () => select(id) },
        h("span", { class: "mono id" }, id), h("span", { class: "claim-text" }, isClause ? (src && src.text ? src.text.replace(/^## /, "") : id) : ev ? ev.claim : id)),
      h("div", { class: "trail-detail" }, photo,
        h("div", {}, src && src.found ? h("p", { class: "mono source" }, `${src.file}${src.line_no ? `:${src.line_no}` : ""}`) : null,
          src && src.found ? h("p", { class: "quote" }, src.text) : null, media)));
    rows.set(id, row); return row;
  });
  const trail = h("section", { class: "panel trail" }, h("h2", {}, "Evidence trail"), h("p", { class: "muted" }, "Each citation, down to the line it comes from."), h("ol", { class: "trail-list" }, trailRows));

  const cf = c.counterfactual, tried = cf.tried || [];
  const counter = h("section", { class: "panel counter" }, h("h2", {}, "What would change this?"), h("p", { class: "cf-sentence" }, cf.sentence),
    tried.length ? h("table", { class: "cf-table" }, h("caption", { class: "visually-hidden" }, "Effect of each single fix on the fraud score"),
      h("thead", {}, h("tr", {}, h("th", {}, "Fix"), h("th", {}, "Score"), h("th", {}, "Route"))),
      h("tbody", {}, tried.map((t) => h("tr", {}, h("td", {}, h("span", { class: "mono" }, t.evidence_id)), h("td", { class: "num" }, `${d.fraud_score.toFixed(2)} to ${t.fraud_score_after.toFixed(2)}`), h("td", {}, ROUTE[t.route_after]))),
        cf.all_fixes ? h("tr", { class: "all" }, h("td", {}, "All fixes together"), h("td", { class: "num" }, `${d.fraud_score.toFixed(2)} to ${cf.all_fixes.fraud_score_after.toFixed(2)}`), h("td", {}, ROUTE[cf.all_fixes.route_after])) : null)) : null);

  const net = c.network;
  const ring = net && net.nodes.length > 1 ? h("section", { class: "panel ring" }, h("h2", {}, "Linked past claims"),
    h("p", { class: "muted" }, `${net.nodes.length - 1} past claims share a bank account and a phone with this one. Indicator, not proof.`),
    h("ul", { class: "ring-list" }, net.nodes.filter((n) => !n.focus).map((n) => h("li", {}, h("span", { class: "mono" }, n.id), h("span", { class: "muted" }, "bank account, phone"))))) : null;

  root.append(head, h("div", { class: "hero" }, summary, stagePanel), h("div", { class: "lower" }, trail, h("div", { class: "side-col" }, counter, ring)));
  car = await mountCar(stage, sources, select);
  if (!car) { stage.replaceChildren(h("p", { class: "muted pad" }, "3D is not available in this browser. The sources above say the same in words.")); tourBtn.hidden = resetBtn.hidden = true; }
  else if (!window.matchMedia("(prefers-reduced-motion: reduce)").matches && new Set(sources.map((s) => s.short)).size > 1) setTimeout(() => car && car.tour((id) => chips.forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.id === id)))), 900);
  return () => car && car.dispose();
}
