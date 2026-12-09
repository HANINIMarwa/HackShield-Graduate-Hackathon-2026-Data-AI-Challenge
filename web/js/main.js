/* Router of the VeriClaim front-end. Pages are added here as they are built. */
import { DATA, el, sheet, runLeave } from "./util.js";
import { renderQueue } from "./queue.js";
import { renderClaim } from "./claim.js";

const screen = document.getElementById("screen");

async function render(hash) {
  if (!DATA) return { view: sheet(el("h1", { text: "No data" }), el("p", { text: "Run python scripts/export_web_data.py from the repository root, then reload this page." })), tab: "" };
  if (hash.startsWith("#/claim/")) return { view: renderClaim(decodeURIComponent(hash.slice(8))), tab: "claims", title: decodeURIComponent(hash.slice(8)) };
  return { view: renderQueue(), tab: "claims", title: "claim queue" };
}

async function route() {
  const hash = location.hash || "#/claims";
  runLeave();
  const { view, tab, title } = await render(hash);
  document.querySelectorAll(".tabs a").forEach((a) => (a.dataset.tab === tab ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current")));
  screen.replaceChildren(view);
  document.title = `VeriClaim – ${title || "claims"}`;
  window.scrollTo(0, 0);
  screen.focus({ preventScroll: true });
}
if ("scrollRestoration" in history) history.scrollRestoration = "manual";
window.addEventListener("hashchange", route);
route();
