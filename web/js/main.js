/* Router: "#/" is the landing story; #/claims, #/claim/ID, #/results, #/rings, #/impact, #/attack are the app. Each page may return a cleanup. */
const screen = document.getElementById("screen");
let leave = null;
const PAGES = {
  claims: async () => (await import("./queue.js")).renderQueue(screen),
  claim: async (id) => { const c = window.VERICLAIM_DATA.claims.find((x) => x.claim_id === id);
    if (!c) { screen.textContent = `No claim ${id} in the data.`; return null; } return (await import("./claim.js")).renderClaim(screen, c); },
  results: async () => (await import("./results.js")).renderResults(screen),
  rings: async () => (await import("./rings.js")).renderRings(screen),
  impact: async () => (await import("./impact.js")).renderImpact(screen),
  attack: async () => (await import("./attack.js")).renderAttack(screen),
};
const landing = document.getElementById("landing");
async function route() {
  if (leave) { leave(); leave = null; }
  const [, page = "", id] = location.hash.split("/");
  const home = page === "" || page === "home";           // "#/" and an empty hash open the landing story
  document.body.classList.toggle("on-landing", home); landing.hidden = !home;
  if (home) { window.scrollTo(0, 0); const off = await (await import("./story/story.js")).mountStory(landing); leave = off; return; }
  const name = PAGES[page] ? page : "claims";
  screen.replaceChildren();
  document.querySelectorAll("[data-nav]").forEach((a) => { const on = a.dataset.nav === (name === "claim" ? "claims" : name); on ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current"); });
  const done = await PAGES[name](id);
  screen.classList.remove("enter"); void screen.offsetWidth; screen.classList.add("enter");   // fade the new page in
  if (typeof done === "function") leave = done;
  window.scrollTo(0, 0);
}
window.addEventListener("hashchange", route); route();
