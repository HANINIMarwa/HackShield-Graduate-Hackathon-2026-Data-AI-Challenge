/* Router for the pro front-end: #/claim/ID (this step), the other pages follow. */
import { renderClaim } from "./claim.js";

const screen = document.getElementById("screen"), crumbs = document.getElementById("crumbs");
let leave = null;
async function route() {
  if (leave) { leave(); leave = null; }
  const [, page, id] = location.hash.split("/");
  screen.replaceChildren();
  if (page === "claim" && id) {
    const claim = window.VERICLAIM_DATA.claims.find((c) => c.claim_id === id);
    crumbs.innerHTML = `<a href="#/claims">Claims</a><span>/</span><span>${id}</span>`;
    if (claim) leave = await renderClaim(screen, claim);
    else screen.textContent = `No claim ${id} in the data.`;
  } else {
    location.hash = "#/claim/CLM-DEMO-RING";
  }
}
window.addEventListener("hashchange", route); route();
