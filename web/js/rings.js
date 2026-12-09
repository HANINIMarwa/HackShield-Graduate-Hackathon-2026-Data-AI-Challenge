/* Fraud-ring explorer: the 200 past claims plus the demo claim in 3D. Rings sit inside a glowing volume, garages are
   hubs (context only), decoys can be switched on to see why they are not flagged. Positions are precomputed (seeded). */
import * as THREE from "three";
import { OrbitControls } from "three/addons/OrbitControls.js";
import { RoomEnvironment } from "three/addons/RoomEnvironment.js";
import { h, pageTitle } from "./ui.js";

const NET = window.VERICLAIM_NETWORK;
const TYPE_NAME = { bank_account: "bank account", phone: "phone", plate: "plate", witness: "witness", address: "address" };
const reduce = () => window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
const css = (n) => getComputedStyle(document.documentElement).getPropertyValue(n).trim();

export async function renderRings(root) {
  pageTitle([{ text: "Rings" }]);
  const byId = new Map(NET.nodes.map((n) => [n.id, n])), links = new Map(NET.nodes.map((n) => [n.id, []]));
  NET.edges.forEach((e) => { links.get(e.a).push(e); links.get(e.b).push(e); });
  let showDecoys = false, selected = null, three = null;
  const panel = h("aside", { class: "ring-panel", "aria-live": "polite" }), stage = h("div", { class: "ring-stage" });
  const info = (n) => {
    const ls = links.get(n.id), kinds = (k) => ls.filter((e) => e.kind === k);
    const why = n.flagged ? "Flagged: it is in a group of at least 3 claims where every pair shares 2 identifier types, one of them strong." :
      n.decoy ? NET.decoys[n.decoy].why : n.garage ? "Uses a busy garage. A shared garage alone is context and adds nothing to the fraud score." : "No ring link.";
    panel.replaceChildren(h("h2", { class: "mono" }, n.id), h("p", { class: "muted" }, `Filed ${n.date}`),
      h("p", { class: n.flagged ? "flag on" : "flag" }, n.flagged ? "Ring indicator" : "Not flagged"), h("p", {}, why),
      ls.length ? h("ul", { class: "ring-list" }, ls.map((e) => h("li", {}, h("button", { type: "button", class: "mono linkbtn", onclick: () => pick(e.a === n.id ? e.b : e.a) }, e.a === n.id ? e.b : e.a),
        h("span", { class: "muted" }, `${e.types.map((t) => TYPE_NAME[t]).join(", ")} · ${e.kind === "ring" ? "ring link" : e.kind === "household" ? "household, context" : "single, context"}`)))) : h("p", { class: "muted" }, "Shares nothing with another claim."),
      h("p", { class: "fine" }, "Indicator, not proof. Identifiers are pseudonymised: only their types are shown."));
  };
  const pick = (id) => { selected = id; info(byId.get(id)); three && three.focus(id); };
  const overview = () => panel.replaceChildren(h("h2", {}, "Linked claims"), h("p", { class: "muted" }, `${NET.nodes.length} claims, ${NET.nodes.filter((n) => n.flagged).length} in a ring. Click a claim in the 3D view, or pick a group.`),
    h("div", { class: "group-list" }, Object.entries(NET.rings).map(([k, ids]) => h("button", { type: "button", class: "group", onclick: () => three && three.group(ids) }, h("b", {}, k.replace("RING-", "Ring ")), h("span", { class: "muted" }, `${ids.length} claims${k === "RING-A" ? ", includes the demo claim" : ""}`)))),
    h("p", { class: "fine" }, "Ring and decoy labels are dev ground truth written by the rules author, not an independent test."));
  overview();
  const decoyBox = h("input", { type: "checkbox", id: "decoys", onchange: (e) => { showDecoys = e.target.checked; three && three.decoys(showDecoys); decoyList.hidden = !showDecoys; } });
  const decoyList = h("div", { class: "decoy-list", hidden: true }, Object.entries(NET.decoys).map(([k, d]) => h("button", { type: "button", class: "group", onclick: () => three && three.group(d.claims) }, h("b", {}, d.title), h("span", { class: "muted" }, d.why))));
  const reset = h("button", { type: "button", class: "btn ghost", onclick: () => { selected = null; overview(); three && three.reset(); } }, "Reset view");
  root.append(h("header", { class: "page-head" }, h("div", {}, h("h1", {}, "Fraud rings"), h("p", { class: "muted" }, "A ring is 3 or more claims where every pair shares at least two identifier types, one of them strong (bank account, witness or plate). Labels come from a synthetic dev history: dev labels, not independent. Drag to turn, scroll to zoom."))),
    h("div", { class: "rings" }, h("section", { class: "stage" }, stage, h("div", { class: "stage-bar" }, h("div", { class: "legend" },
      h("span", { class: "key" }, h("i", { style: `background:${css("--risk")}` }), "In a ring"), h("span", { class: "key" }, h("i", { style: `background:${css("--azure")}` }), "Demo claim"), h("span", { class: "key" }, h("i", { style: "background:#9aa8bd" }), "Other claim"), h("span", { class: "key" }, h("i", { style: `background:${css("--src-estimate")}; border-radius:2px` }), "Garage, context")),
      h("div", { class: "stage-actions" }, h("label", { class: "toggle", for: "decoys" }, decoyBox, "Show decoys"), reset))),
      h("div", { class: "ring-side" }, panel, decoyList)));
  three = await mount(stage, byId, pick);
  if (!three) stage.replaceChildren(h("p", { class: "muted pad" }, "3D is not available in this browser. The groups on the right list the same claims."));
  return () => three && three.dispose();
}

async function mount(container, byId, onPick) {
  let renderer;
  try { if (document.fonts && document.fonts.load) await document.fonts.load('600 46px Geist'); renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true }); } catch (e) { return null; }
  const free = [], scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(40, 1, 0.1, 200), HOME = new THREE.Vector3(7.5, 5, 8.5), CENTER = new THREE.Vector3(0, 0, 0);
  camera.position.copy(HOME);
  renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  const pm = new THREE.PMREMGenerator(renderer); scene.environment = pm.fromScene(new RoomEnvironment(), 0.04).texture; free.push(pm);
  const key = new THREE.DirectionalLight(0xffffff, 1.2); key.position.set(4, 8, 6); scene.add(key);

  const sphere = new THREE.SphereGeometry(1, 20, 14); free.push(sphere);
  const mat = (c, r = 0.35) => { const m = new THREE.MeshPhysicalMaterial({ color: c, roughness: r, clearcoat: 0.6, transparent: true }); free.push(m); return m; };
  const M = { other: mat(0xaebbd0), ring: mat(0xe5484d, 0.25), demo: mat(0x2f6fed, 0.2), decoy: mat(0xf2a93b, 0.3) };
  const mesh = new Map(), group = new THREE.Group(); scene.add(group);
  for (const n of NET.nodes) {
    const m = new THREE.Mesh(sphere, n.focus ? M.demo : n.flagged ? M.ring : M.other);
    m.position.set(n.x, n.y, n.z); m.scale.setScalar(n.focus ? 0.34 : n.flagged ? 0.26 : 0.15); m.userData = { id: n.id, base: m.scale.x, mat: m.material }; mesh.set(n.id, m); group.add(m);
  }
  const lineMat = { ring: new THREE.LineBasicMaterial({ color: 0xe5484d, transparent: true, opacity: 0.9 }), household: new THREE.LineBasicMaterial({ color: 0xf2a93b, transparent: true, opacity: 0.0 }), single: new THREE.LineBasicMaterial({ color: 0x9aa8bd, transparent: true, opacity: 0.0 }), hub: new THREE.LineBasicMaterial({ color: 0xb9c4d6, transparent: true, opacity: 0.12 }) };
  free.push(...Object.values(lineMat));
  const seg = (kind, pairs) => { const pts = pairs.flatMap(([a, b]) => [a, b]); const g = new THREE.BufferGeometry().setFromPoints(pts); free.push(g); const l = new THREE.LineSegments(g, lineMat[kind]); group.add(l); return l; };
  const P = (id) => new THREE.Vector3(byId.get(id).x, byId.get(id).y, byId.get(id).z);
  for (const kind of ["ring", "household", "single"]) seg(kind, NET.edges.filter((e) => e.kind === kind).map((e) => [P(e.a), P(e.b)]));
  seg("hub", NET.hubs.flatMap((hub) => hub.members.map((id) => [new THREE.Vector3(hub.x, hub.y, hub.z), P(id)])));
  for (const hub of NET.hubs) {   // a garage is a small amber octahedron with a label
    const o = new THREE.Mesh(new THREE.OctahedronGeometry(0.28), mat(0xf2a93b, 0.3)); o.position.set(hub.x, hub.y, hub.z); group.add(o); free.push(o.geometry);
    const c = document.createElement("canvas"); c.width = 384; c.height = 96; const g = c.getContext("2d");
    g.font = '600 38px Geist, system-ui, sans-serif'; const w = g.measureText(`${hub.label} · context`).width + 44; g.fillStyle = "rgba(255,255,255,.94)"; g.beginPath(); g.roundRect(4, 14, w, 64, 32); g.fill();
    g.fillStyle = "#0b1b33"; g.textBaseline = "middle"; g.fillText(`${hub.label} · context`, 26, 47);
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; free.push(t); const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: t, transparent: true, depthTest: false, opacity: 0.0 })); sp.scale.set(1.9, 0.48, 1); sp.position.set(hub.x, hub.y + 0.55, hub.z); sp.renderOrder = 5; sp.userData.hubLabel = true; group.add(sp);
  }
  const volumes = [];   // each ring sits in a soft glowing volume
  for (const [name, ids] of Object.entries(NET.rings)) {
    const pts = ids.map(P), c = pts.reduce((a, p) => a.add(p), new THREE.Vector3()).multiplyScalar(1 / pts.length), r = Math.max(...pts.map((p) => p.distanceTo(c))) + 0.45;
    const v = new THREE.Mesh(new THREE.SphereGeometry(r, 40, 28), new THREE.MeshPhysicalMaterial({ color: 0xe5484d, transparent: true, opacity: 0.1, roughness: 0.15, depthWrite: false })); v.position.copy(c);
    const edge = new THREE.Mesh(new THREE.SphereGeometry(r, 40, 28), new THREE.MeshBasicMaterial({ color: 0xe5484d, wireframe: true, transparent: true, opacity: 0.1 })); edge.position.copy(c);
    group.add(v, edge); volumes.push(v, edge); free.push(v.geometry, v.material, edge.geometry, edge.material);
  }
  const canvas = renderer.domElement; canvas.style.cssText = "display:block;width:100%;height:100%;touch-action:none;cursor:grab"; container.append(canvas);
  canvas.setAttribute("role", "img"); canvas.setAttribute("aria-label", `3D map of ${NET.nodes.length} claims. ${Object.entries(NET.rings).map(([k, v]) => `${k.replace("RING-", "Ring ")}: ${v.length} claims`).join(". ")}. The groups beside the map list the same claims.`);
  const controls = new OrbitControls(camera, canvas); Object.assign(controls, { enableDamping: !reduce(), dampingFactor: 0.08, minDistance: 3, maxDistance: 40, enablePan: true }); controls.target.copy(CENTER);
  let queued = false, tween = null, disposed = false, selectedMesh = null;
  const request = () => { if (!queued && !disposed) { queued = true; requestAnimationFrame(tick); } };
  function tick(now) {
    queued = false; if (disposed) return;
    if (tween) { const k = Math.min(1, (now - tween.t0) / tween.ms), e = 1 - Math.pow(1 - k, 3); camera.position.lerpVectors(tween.p0, tween.p1, e); controls.target.lerpVectors(tween.c0, tween.c1, e); if (k >= 1) tween = null; }
    const moving = controls.update(); renderer.render(scene, camera); if (tween || moving) request();
  }
  const fly = (to, target) => { if (reduce()) { camera.position.copy(to); controls.target.copy(target); request(); return; } tween = { p0: camera.position.clone(), p1: to, c0: controls.target.clone(), c1: target.clone(), t0: performance.now(), ms: 900 }; request(); };
  controls.addEventListener("change", request);
  const resize = () => { const w = container.clientWidth || 700, hh = container.clientHeight || 500; renderer.setSize(w, hh, false); camera.aspect = w / hh; camera.updateProjectionMatrix(); request(); };
  const ro = new ResizeObserver(resize); ro.observe(container); resize();
  const ray = new THREE.Raycaster(); ray.params.Points = { threshold: 0.2 }; const pointer = new THREE.Vector2(); let down = null;
  canvas.addEventListener("pointerdown", (e) => { down = [e.clientX, e.clientY]; });
  canvas.addEventListener("pointerup", (e) => {
    if (!down || Math.hypot(e.clientX - down[0], e.clientY - down[1]) > 4) return; const r = canvas.getBoundingClientRect();
    pointer.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1); ray.setFromCamera(pointer, camera);
    const hit = ray.intersectObjects([...mesh.values()], false)[0]; if (hit) onPick(hit.object.userData.id);
  });
  const centre = (ids) => ids.map(P).reduce((a, p) => a.add(p), new THREE.Vector3()).multiplyScalar(1 / ids.length);
  const radius = (ids, c) => Math.max(1.2, ...ids.map((id) => P(id).distanceTo(c)));
  const emphasise = (ids) => { const on = ids ? new Set(ids) : null; mesh.forEach((m, id) => { const dim = on && !on.has(id); m.material.opacity = dim ? 0.18 : 1; m.scale.setScalar(m.userData.base * (on && on.has(id) ? 1.35 : 1)); }); request(); };
  return {
    focus(id) { const c = P(id); emphasise([id, ...NET.edges.filter((e) => e.a === id || e.b === id).flatMap((e) => [e.a, e.b])]); fly(c.clone().add(new THREE.Vector3(3.2, 2.2, 3.4)), c); },
    group(ids) { const c = centre(ids), r = radius(ids, c); emphasise(ids); fly(c.clone().add(new THREE.Vector3(1.1, 0.7, 1.2).normalize().multiplyScalar(r * 3.4 + 2)), c); },
    decoys(on) {
      const ids = new Set(Object.values(NET.decoys).flatMap((d) => d.claims));
      mesh.forEach((m, id) => { if (ids.has(id) && !byId.get(id).flagged) m.material = on ? M.decoy : m.userData.mat; });
      lineMat.household.opacity = lineMat.single.opacity = on ? 0.85 : 0; lineMat.hub.opacity = on ? 0.4 : 0.12;
      group.children.forEach((o) => { if (o.userData.hubLabel) o.material.opacity = on ? 1 : 0; }); request();
    },
    reset() { emphasise(null); fly(HOME.clone(), CENTER); },
    dispose() { disposed = true; ro.disconnect(); controls.dispose(); free.forEach((d) => d.dispose && d.dispose()); renderer.dispose(); canvas.remove(); },
  };
}
