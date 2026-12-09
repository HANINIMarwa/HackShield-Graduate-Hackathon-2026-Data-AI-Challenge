/* Results dashboard: held-out numbers first, dev kept apart, every chart from reports/metrics.json. */
import { DATA, h, pageTitle } from "./ui.js";
import { hbars, matrix, strip } from "./charts.js";

const GROUPS = [["held_out_all", "Held-out, all", "56 claims the rules never saw"], ["held_out_hand_labelled", "Held-out, hand-labelled", "written by hand, labels by a claims handler"],
  ["held_out_generated", "Held-out, generated", "generated with fixed seeds"], ["dev", "Dev", "the 4 claims used while building: not independent"]];
const pct = (v) => (v === null || v === undefined ? "n/a" : `${(v * 100).toFixed(1)}%`);
const TYPES = { shift_incident_date: "Move the incident date", shift_estimate_date: "Move the estimate date", inflate_declared_amount: "Inflate the declared amount", change_estimate_amount: "Change the estimate amount",
  missing_estimate: "Remove the estimate", empty_estimate: "Empty estimate file", corrupt_estimate: "Corrupt the estimate", corrupt_wav: "Corrupt the voice file", corrupt_svg: "Corrupt the photo",
  unknown_policy: "Unknown policy", fake_citation: "Force a fake citation", pdf_prompt_injection: "Hidden instruction in the estimate" };
export { TYPES };

export function renderResults(root) {
  pageTitle([{ text: "Results" }]);
  const M = DATA.metrics; let key = "held_out_all", threshold = 0.5;
  const out = h("div", { class: "results" }), tabs = h("div", { class: "seg", role: "group", "aria-label": "Evaluation set" });
  const draw = () => {
    const g = M.groups[key], held = key !== "dev", lat = g.latency_ms;
    tabs.replaceChildren(...GROUPS.map(([k, name]) => h("button", { type: "button", "aria-pressed": String(k === key), onclick: () => { key = k; draw(); } }, name)));
    const kpi = (label, value, note) => h("div", { class: "kpi" }, h("dd", {}, value), h("dt", {}, label), note ? h("p", { class: "muted" }, note) : null);
    const scored = g.fraud.scores.filter((p) => p.label !== "unknown");
    const calc = (t) => { const tp = scored.filter((p) => p.label === "high" && p.score >= t).length, fp = scored.filter((p) => p.label === "low" && p.score >= t).length, fn = scored.filter((p) => p.label === "high" && p.score < t).length;
      const pr = tp + fp ? tp / (tp + fp) : null, rc = tp + fn ? tp / (tp + fn) : null; return { tp, fp, fn, pr, rc, f1: pr && rc ? (2 * pr * rc) / (pr + rc) : null }; };
    const slider = h("input", { type: "range", min: 0, max: 1, step: 0.05, value: threshold, id: "thr", "aria-describedby": "thr-note" });
    const read = h("dl", { class: "readout" }), chart = h("div", { class: "chart-box" });
    const upd = () => { threshold = Number(slider.value); const r = calc(threshold);
      chart.replaceChildren(strip(g.fraud.scores, threshold));
      read.replaceChildren(...[["Threshold", threshold.toFixed(2)], ["Precision", pct(r.pr)], ["Recall", pct(r.rc)], ["F1", pct(r.f1)], ["Caught", `${r.tp} of ${r.tp + r.fn}`], ["False alarms", r.fp]].map(([k, v]) => h("div", {}, h("dt", {}, k), h("dd", {}, v)))); };
    slider.addEventListener("input", upd); upd();
    const official = g.fraud.thresholds["0.5"], route = g.fraud_routing;
    const rm = DATA.ring_metrics;
    out.replaceChildren(
      h("p", { class: "set-note" }, held ? "Held-out: these claims were never used to write or tune a rule." : "Dev: used while building the rules. Do not read these as independent results.", " ", GROUPS.find((x) => x[0] === key)[2], "."),
      h("dl", { class: "kpis" }, kpi("Claims", g.n), kpi("Decision accuracy", pct(g.decision_accuracy)), kpi("Route accuracy", pct(g.route_accuracy)), kpi("Citation recall", pct(g.required_citation_recall)), kpi("Mean time", `${lat.mean.toFixed(1)} ms`, `95th percentile ${lat.p95.toFixed(1)} ms`), kpi("Cost per claim", "0 EUR", "no API, local CPU")),
      h("section", { class: "sec" }, h("h2", {}, "What it decided, against what it should have"), h("div", { class: "pair" }, h("figure", {}, matrix(g.decision_confusion, "Decision confusion"), h("figcaption", {}, "Decision")), h("figure", {}, matrix(g.route_confusion, "Route confusion"), h("figcaption", {}, "Route")))),
      h("section", { class: "sec" }, h("h2", {}, "Fraud score against the claims handler's label"),
        h("p", { class: "lead" }, `At the official threshold 0.5 the score alone catches ${pct(official.recall)} of the fraud-labelled claims with ${official.fp} false alarms. Routing catches more: ${pct(route.recall)} of them reach fraud review, because one contradiction is enough to send a claim to a person (rule 4).`),
        h("div", { class: "slider-row" }, h("label", { for: "thr" }, "Threshold"), slider), h("p", { id: "thr-note", class: "fine" }, "Official threshold 0.5, fixed before the held-out set was seen. The slider is a reading aid, not tuning: it changes nothing in the pipeline."),
        h("div", { class: "pair wide" }, chart, read)),
      h("section", { class: "sec" }, h("h2", {}, "Where the time goes"), h("p", { class: "muted" }, "Mean milliseconds per step."),
        hbars(Object.entries(lat.per_step_mean).sort((a, b) => b[1] - a[1]).map(([k, v]) => ({ label: k.replace(/_/g, " "), value: v })), { fmt: (v) => `${v.toFixed(2)} ms` })));
    const R = DATA.robustness;
    out.append(
      h("section", { class: "sec" }, h("h2", {}, "Robustness"), h("p", { class: "lead" }, `${R.handled} of ${R.n_attacks} attacks handled: the output stays valid and the behaviour stays safe. Run any of them yourself in the Attack lab.`),
        hbars(Object.entries(R.by_type).map(([k, v]) => ({ label: TYPES[k] || k, value: v.handled / v.n })), { max: 1, fmt: (v) => pct(v), color: "--ok" })),
      rm ? h("section", { class: "sec" }, h("h2", {}, "Fraud rings"), h("p", { class: "lead" }, "These numbers come from a synthetic history written by the rules author. They are dev numbers, not independent, until a separate set is tested."),
        h("dl", { class: "kpis" }, kpi("Precision", pct(rm.claim_level.precision)), kpi("Recall", pct(rm.claim_level.recall)), kpi("Rings found", `${rm.ring_level.fully_found} of ${rm.ring_level.rings}`), kpi("Past claims", rm.history_claims)),
        h("p", { class: "muted" }, "Decoys flagged: ", Object.entries(rm.decoys).map(([k, v]) => `${k.replace(/_/g, " ")} ${v.flagged} of ${v.n}`).join(" · "))) : null);
  };
  draw();
  root.append(h("header", { class: "page-head" }, h("div", {}, h("h1", {}, "Results"), h("p", { class: "muted" }, "Held-out and dev numbers are kept apart. Nothing was tuned after seeing the held-out set.")), tabs), out);
  return null;
}
