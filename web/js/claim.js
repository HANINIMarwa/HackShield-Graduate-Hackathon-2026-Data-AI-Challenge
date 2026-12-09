/* The claim file: decision, where each source puts the damage, the evidence trail, media, ring, counterfactual, letter. */
import { DATA, el, svgEl, stamp, meter, eur, human, field, sheet, onLeave } from "./util.js";
import { constat2d, sourceList, sourcesOf, disagreements } from "./constat2d.js";
import { trail } from "./trail.js";

function counterfactual(cf) {
  if (!cf) return el("p", { text: "No counterfactual for this claim." });
  const parts = [el("h3", { text: "What would change this decision" }), el("p", { class: "ink", text: cf.sentence })];
  if (cf.edits && cf.edits.length) {
    parts.push(el("table", { class: "edits" },
      el("thead", {}, el("tr", {}, ["Evidence", "Now", "Would need"].map((h) => el("th", { scope: "col", text: h })))),
      el("tbody", {}, cf.edits.map((e) => el("tr", {}, el("td", { text: e.evidence_id }), el("td", { text: String(e.old) }), el("td", { text: String(e.new) }))))));
  }
  if (cf.new_decision) {
    parts.push(el("p", {}, "Then: ", stamp(cf.new_decision.decision, "Decision"), " ", stamp(cf.new_decision.route, "Route"),
      cf.new_decision.eligible_amount_eur !== null ? ` ${eur(cf.new_decision.eligible_amount_eur)}` : ""));
  }
  return el("div", { class: "copy canary" }, parts);
}

function knownLimits() {
  return el("details", { class: "copy pink" }, el("summary", { text: `Known limits of this prototype (${DATA.known_limits.length})` }),
    el("ul", {}, DATA.known_limits.map((t) => el("li", { text: t }))));
}

function ringGraph(net) {
  const n = net.nodes.length, size = 360, cx = size / 2, cy = size / 2, r = 125;
  const pos = new Map(net.nodes.map((node, i) => {
    const a = (2 * Math.PI * i) / n - Math.PI / 2;
    return [node.id, { x: cx + r * Math.cos(a), y: cy + r * Math.sin(a) }];
  }));
  const svg = svgEl("svg", { viewBox: `0 0 ${size} ${size}`, class: "ring-graph", role: "img", "aria-labelledby": "ring-title ring-desc" });
  const title = svgEl("title", { id: "ring-title" }); title.textContent = "Linked past claims";
  const desc = svgEl("desc", { id: "ring-desc" }); desc.textContent = `${n} claims linked pairwise by shared identifier types. Listed beside the drawing.`;
  svg.append(title, desc);
  for (const e of net.edges) {
    const a = pos.get(e.a), b = pos.get(e.b);
    svg.append(svgEl("line", { x1: a.x, y1: a.y, x2: b.x, y2: b.y, class: "ring-edge" }));
  }
  for (const node of net.nodes) {
    const p = pos.get(node.id);
    svg.append(svgEl("circle", { cx: p.x, cy: p.y, r: 9, class: node.focus ? "ring-node focus" : "ring-node" }));
    const label = svgEl("text", { x: p.x, y: p.y + (p.y < cy ? -15 : 24), "text-anchor": "middle", class: "ring-label" });
    label.textContent = node.id;
    svg.append(label);
  }
  return svg;
}

function ringSection(net) {
  if (!net) return null;
  return el("div", {},
    el("h2", { text: "Linked past claims" }),
    el("p", { class: "muted" }, "Past claims of the insurer linked to this one pairwise by at least two shared identifier types, one of them strong (bank account, witness or plate). ",
      "An indicator, not proof. Identifiers are pseudonymised: only their types are shown. The claim being decided is in red."),
    el("div", { class: "ring-box" }, ringGraph(net),
      el("ul", { class: "ring-list" }, net.edges.map((e) => el("li", { text: `${e.a} and ${e.b}: ${e.types.map(human).join(", ")}` })))));
}

function householdNote(h) {
  if (!h) return null;
  return el("p", { class: "household copy canary" }, el("strong", { text: "Household context, no fraud score. " }), h.text);
}

function mediaSection(c) {
  const m = c.media || { photos: [], voice: null };
  if (!m.photos.length && !m.voice) return null;
  const parts = [el("h2", { text: "Photo and voice statement" })];
  parts.push(el("div", { class: "media" },
    m.photos.map((p) => el("figure", {}, el("img", { src: `data/${p.file}`, alt: `Damage drawing: ${p.caption}` }), el("figcaption", { text: p.caption }))),
    m.voice ? el("div", {},
      el("p", { class: "muted small", text: `Transcript by engine "${m.voice.engine}". The transcript is evidence, never a decision.` }),
      el("p", { class: "transcript", text: m.voice.transcript }),
      m.voice.file ? el("audio", { controls: true, preload: "none", src: `data/${m.voice.file}`, "aria-label": "Voice statement" }) : null) : null));
  return el("div", {}, parts);
}

export function renderClaim(id) {
  const c = DATA.claims.find((x) => x.claim_id === id);
  if (!c) return sheet(el("h1", { text: "Claim not found" }), el("p", {}, `No claim ${id} in this export. `, el("a", { href: "#/claims", text: "Back to the claim queue" }), "."));
  const d = c.decision, store = c.evidence_store;
  const signals = d.fraud_signals.length ? d.fraud_signals : ["No fraud indicator."];
  const issues = store.consistency ? store.consistency.issues : [];

  const view = { flat: null, car: null };   // the two drawings of the same marks
  const t = trail(c, (evidenceId) => { view.flat.highlight(evidenceId); if (view.car) view.car.highlight(evidenceId); sources.press(evidenceId); });
  const pick = (evidenceId) => t.selectEvidence(evidenceId);
  view.flat = constat2d(c.zones, pick);
  const sources = sourceList(c.zones, pick);
  const disagree = disagreements(sourcesOf(c.zones)).length > 0;
  const hasZones = c.zones.declared || c.zones.photos.length || c.zones.voice || c.zones.estimate;
  let sourcesBlock = null;
  if (hasZones) {
    const stage = el("div", { class: "stage", "aria-live": "polite" });
    const flatBox = el("div", { class: "flat" }, view.flat.svg);
    const tabs = [["3d", "3D view"], ["flat", "Flat diagram"]].map(([key, label]) =>
      el("button", { type: "button", "aria-pressed": "false", onclick: () => show(key) }, label));
    const compare = el("button", { type: "button", class: "plain compare", onclick: playTour }, "Compare sources");
    const reset = el("button", { type: "button", class: "plain", onclick: () => view.car && view.car.reset() }, "Reset view");
    function playTour() { if (view.car) { show("3d"); view.car.tour((id) => { view.flat.highlight(id); sources.press(id); }); } }
    function show(key) {
      tabs.forEach((b, i) => b.setAttribute("aria-pressed", String(["3d", "flat"][i] === key)));
      stage.dataset.mode = key; reset.hidden = compare.hidden = key !== "3d";
    }
    const note = el("p", { class: "small muted figure-note", text: "Drag to turn the car, scroll to zoom. Only sides are drawn: the evidence does not hold the exact spot. Photos are SVG drawings, a stand-in for real photos." });
    const car = el("div", { class: "car3d", "data-ready": "false" });
    stage.append(car, flatBox);
    show("flat");
    import("./car3d.js").then((m) => m.mountCar3d(car, c.zones, pick)).then((mounted) => {
      if (!mounted) return;
      view.car = mounted; onLeave(() => mounted.dispose());
      car.dataset.ready = "true"; show("3d");
      if (disagree && !window.matchMedia("(prefers-reduced-motion: reduce)").matches) setTimeout(playTour, 700);   // the one moment of motion
    }).catch(() => { /* WebGL or modules unavailable: the flat diagram stays */ });
    sourcesBlock = el("div", {},
      el("h2", { text: "Where each source puts the damage" }),
      el("p", { class: "muted" }, "Front of the car to the right in 3D, at the top in the flat diagram. Select a mark or a source to read its evidence."),
      el("div", { class: "constat" },
        el("div", {}, el("div", { class: "view-tabs", role: "group", "aria-label": "Drawing" }, ...tabs, compare, reset), el("figure", { class: "constat-figure" }, stage), note),
        el("div", {}, sources.list, sources.verdict)));
  }

  const node = sheet(
    el("p", { class: "small crumbs" }, el("a", { href: "#/claims", text: "Claim queue" }), ` / ${c.claim_id}`),
    el("h1", { text: c.claim_id }),
    el("div", { class: "stamp-row" }, stamp(d.decision, "Decision"), stamp(d.route, "Route")),
    el("div", { class: "fields" },
      field("Fraud indicator", meter(d.fraud_score)),
      field("Eligible amount", eur(d.eligible_amount_eur)),
      field("Confidence", d.confidence === null ? "–" : d.confidence.toFixed(2)),
      field("Needs a person", d.needs_human_review ? "Yes" : "No"),
      field("Processing time", c.timings_ms && c.timings_ms.total !== undefined ? `${c.timings_ms.total.toFixed(1)} ms` : "–")),
    el("p", { class: "explanation", text: d.explanation }),
    sourcesBlock,
    el("h2", { text: "Evidence trail" }),
    el("p", { class: "muted" }, "Every citation of the decision, the rule that used it, and the line of the document it comes from. Select a citation to read it."),
    ...t.nodes,
    mediaSection(c),
    ringSection(c.network),
    householdNote(c.household),
    el("div", { class: "columns" },
      el("div", {},
        el("h3", { text: "Fraud indicators (not proof of fraud)" }),
        el("ul", { class: "signals" }, signals.map((s) => el("li", { text: s }))),
        issues.length ? el("h3", { style: "margin-top:1.25rem", text: `Consistency: ${store.consistency.status}` }) : null,
        issues.length ? el("ul", { class: "signals" }, issues.map((s) => el("li", { text: s }))) : null,
        d.errors && d.errors.length ? el("h3", { style: "margin-top:1.25rem", text: "Error states" }) : null,
        d.errors && d.errors.length ? el("ul", { class: "signals" }, d.errors.map((e) => el("li", { text: `${e.step}: ${e.state}${e.detail ? `, ${e.detail}` : ""}` }))) : null),
      counterfactual(c.counterfactual)),
    el("h2", { text: "Letter draft" }),
    el("p", { class: "muted small", text: "Drafted from the decision and its citations. A person checks and sends it." }),
    el("pre", { class: "letter", text: c.letter }),
    el("h2", { text: "Limits" }),
    knownLimits());
  node.classList.add("triplicate");
  return node;
}
