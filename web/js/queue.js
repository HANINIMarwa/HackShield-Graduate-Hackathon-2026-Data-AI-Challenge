/* The claim queue: a ledger of case files, the ones waiting for a person first. */
import { DATA, el, stamp, meter, eur, why, sheet, human } from "./util.js";

const FILTERS = [["all", "All"], ["fraud_review", "Fraud review"], ["human_review", "Human review"], ["automatic", "Automatic"]];

export function renderQueue() {
  const claims = [...DATA.claims].sort((a, b) => Number(b.decision.route !== "automatic") - Number(a.decision.route !== "automatic")
    || b.decision.fraud_score - a.decision.fraud_score);
  const waiting = claims.filter((c) => c.decision.route !== "automatic").length;
  const list = el("ol", { class: "ledger", "aria-label": "Claims" });
  const buttons = [];
  let current = "all";

  function fill() {
    const shown = claims.filter((c) => current === "all" || c.decision.route === current);
    list.replaceChildren(...shown.map((c, i) => el("li", {},
      el("a", { href: `#/claim/${encodeURIComponent(c.claim_id)}` },
        el("span", { class: "rowno", text: i + 1 }),
        el("span", { class: "id", text: c.claim_id }),
        el("span", { class: "stamps" }, stamp(c.decision.decision, "Decision"), stamp(c.decision.route, "Route")),
        meter(c.decision.fraud_score),
        el("span", { class: "why", text: why(c) })))));
    if (!shown.length) list.replaceChildren(el("li", {}, el("p", { class: "notice", text: `No claim has the route ${human(current)}. Choose All to see every claim.` })));
    buttons.forEach(([key, b]) => b.setAttribute("aria-pressed", String(key === current)));
  }
  const bar = el("ul", { class: "filters", "aria-label": "Filter by route" }, FILTERS.map(([key, label]) => {
    const b = el("button", { type: "button", "aria-pressed": "false", onclick: () => { current = key; fill(); } }, label);
    buttons.push([key, b]);
    return el("li", {}, b);
  }));
  fill();
  return sheet(
    el("div", { class: "queue-head" }, el("h1", { text: "Claim queue" })),
    el("p", { class: "tally", text: `${waiting} of ${claims.length} claims wait for a person.` }),
    bar,
    el("div", { class: "ledger-head", "aria-hidden": "true" }, el("span"), el("span", { text: "Claim" }), el("span", { text: "Decision and route" }),
      el("span", { text: "Fraud indicator" }), el("span", { text: "Why it sits here" })),
    list);
}
