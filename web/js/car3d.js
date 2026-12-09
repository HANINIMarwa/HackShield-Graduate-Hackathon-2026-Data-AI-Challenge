/* The constat diagram in 3D (three.js, vendored). A schematic car in ballpoint linework on paper; each source marks the
   sides it names: form = typed arrow, photo = red hatch, voice = dashed blue outline, estimate = canary patch.
   It shows sides only, because the evidence holds only sides. Loaded on demand; the flat diagram is the fallback. */
import * as THREE from "three";
import { OrbitControls } from "three/addons/OrbitControls.js";
import { sourcesOf, SIDE_NAMES } from "./constat2d.js";

const W = 1.9, L = 4.4;                      // car width and length; the front points to +x, the right side to +z
const FLANK = { y0: 0.27, y1: 0.87 };         // the band of the body the marks sit on
const NORMAL = { left: [0, 0, -1], right: [0, 0, 1], front: [1, 0, 0], rear: [-1, 0, 0] };
const HOME = new THREE.Vector3(5.6, 3.4, 5.2);
const TARGET = new THREE.Vector3(0, 0.7, 0);
const INK = 0x2340a0, TYPED = 0x1e1e1e, RED = 0xb3261e, CANARY = 0xf5e6a3, PAPER = 0xeef2f4;
const reduce = () => window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

function hatchTexture() {
  const c = document.createElement("canvas"); c.width = c.height = 64;
  const g = c.getContext("2d");
  g.fillStyle = "rgba(255,255,255,0.88)"; g.fillRect(0, 0, 64, 64);
  g.strokeStyle = "#b3261e"; g.lineWidth = 7;
  for (let i = -64; i < 128; i += 16) { g.beginPath(); g.moveTo(i, 64); g.lineTo(i + 64, 0); g.stroke(); }
  const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace;
  return t;
}
function labelSprite(text) {
  const c = document.createElement("canvas"); c.width = 360; c.height = 72;
  const g = c.getContext("2d");
  g.font = 'bold 40px "Courier Prime", Consolas, monospace'; g.fillStyle = "#1e1e1e"; g.textBaseline = "middle"; g.fillText(text, 6, 38);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace;
  const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: t, transparent: true, depthTest: false }));
  s.scale.set(1.5, 0.3, 1); s.center.set(0.5, 0); s.renderOrder = 10;
  return s;
}

/* The flank of one side as a local frame: size of the panel and how to place it on the car. */
function panel(side, lift) {
  const n = new THREE.Vector3(...NORMAL[side]);
  const lateral = side === "left" || side === "right";
  const width = lateral ? L - 0.4 : W - 0.2, height = FLANK.y1 - FLANK.y0;
  const half = lateral ? W / 2 : L / 2;
  const pos = n.clone().multiplyScalar(half + lift).add(new THREE.Vector3(0, (FLANK.y0 + FLANK.y1) / 2, 0));
  const rotY = { left: Math.PI, right: 0, front: Math.PI / 2, rear: -Math.PI / 2 }[side];
  return { n, width, height, pos, rotY };
}

function buildCar(scene, disposables) {
  const shape = new THREE.Shape();
  [[-2.2, 0.25], [-2.2, 0.85], [-1.5, 0.95], [-0.95, 1.45], [0.75, 1.45], [1.45, 0.95], [2.2, 0.85], [2.2, 0.25]]
    .forEach(([x, y], i) => (i ? shape.lineTo(x, y) : shape.moveTo(x, y)));
  const body = new THREE.ExtrudeGeometry(shape, { depth: W, bevelEnabled: false });
  body.translate(0, 0, -W / 2);
  const fill = new THREE.MeshBasicMaterial({ color: 0xffffff, polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 1 });
  const lines = new THREE.LineSegments(new THREE.EdgesGeometry(body, 20), new THREE.LineBasicMaterial({ color: INK }));
  const wheelGeo = new THREE.CylinderGeometry(0.38, 0.38, 0.26, 20), wheelMat = new THREE.MeshBasicMaterial({ color: TYPED });
  const group = new THREE.Group();
  group.add(new THREE.Mesh(body, fill), lines);
  for (const x of [-1.4, 1.4]) for (const z of [-1, 1]) {
    const w = new THREE.Mesh(wheelGeo, wheelMat); w.rotation.x = Math.PI / 2; w.position.set(x, 0.38, z * (W / 2 - 0.02)); group.add(w);
  }
  const windows = (z) => {   // side windows in ballpoint lines
    const g = new THREE.BufferGeometry().setFromPoints([[-0.85, 0.98], [-0.45, 1.38], [0.7, 1.38], [1.2, 0.98]].map(([x, y]) => new THREE.Vector3(x, y, z)));
    disposables.push(g); return new THREE.Line(g, new THREE.LineBasicMaterial({ color: INK }));
  };
  group.add(windows(W / 2 + 0.004), windows(-W / 2 - 0.004));
  scene.add(group);
  const grid = new THREE.GridHelper(14, 28, 0xcdd8e6, 0xdde5ec); scene.add(grid);
  disposables.push(body, wheelGeo, wheelMat, fill, grid.geometry, grid.material, lines.geometry, lines.material);
}

/* Marks: every pickable mesh carries `userData.evidence`. */
function buildMarks(scene, sources, disposables) {
  const hit = [];
  const mark = (obj, evidence, material) => { obj.userData.evidence = evidence; obj.traverse((o) => { o.userData.evidence = evidence; if (o.material) o.userData.mat = o.material; }); hit.push(obj); return obj; };
  const hatch = hatchTexture(); disposables.push(hatch);
  const fade = [];   // [material, base opacity]
  const mat = (params, base) => { const m = new THREE.MeshBasicMaterial({ transparent: true, side: THREE.DoubleSide, depthWrite: false, ...params }); fade.push([m, base]); disposables.push(m); return m; };

  for (const s of sources) {
    for (const side of s.sides.filter((x) => SIDE_NAMES.includes(x))) {
      const f = panel(side, s.key === "voice" ? 0.03 : s.key === "photo" ? 0.018 : 0.01);
      const geo = new THREE.PlaneGeometry(f.width, f.height); disposables.push(geo);
      if (s.key === "estimate" || s.key === "photo") {
        const material = s.key === "estimate" ? mat({ color: CANARY, opacity: 0.9 }, 0.9) : mat({ map: hatch, opacity: 1 }, 1);
        if (s.key === "photo") hatch.repeat.set(Math.max(1, f.width * 0.9), Math.max(1, f.height * 1.4));
        const m = new THREE.Mesh(geo, material); m.position.copy(f.pos); m.rotation.y = f.rotY; scene.add(mark(m, s.evidence));
      }
      if (s.key === "voice") {   // a dashed outline made of thin strips
        const g = new THREE.Group(); g.position.copy(f.pos); g.rotation.y = f.rotY;
        const strip = new THREE.PlaneGeometry(1, 0.035); disposables.push(strip);
        const m = mat({ color: INK, opacity: 1 }, 1);
        const edge = (len, cx, cy, rot) => {
          for (let t = -len / 2 + 0.07; t < len / 2 - 0.07; t += 0.28) {
            const d = new THREE.Mesh(strip, m); d.scale.x = 0.17; d.rotation.z = rot;
            d.position.set(cx + (rot ? 0 : t), cy + (rot ? t : 0), 0); g.add(d);
          }
        };
        const hw = f.width / 2 - 0.05, hh = f.height / 2 - 0.04;
        edge(2 * hw, 0, hh, 0); edge(2 * hw, 0, -hh, 0); edge(2 * hh, -hw, 0, Math.PI / 2); edge(2 * hh, hw, 0, Math.PI / 2);
        scene.add(mark(g, s.evidence));
      }
      if (s.key === "declared") {   // typed arrow from outside, pointing at the side, with its label
        const dir = f.n.clone().multiplyScalar(-1), len = 1.5;
        const g = new THREE.Group();
        const m = mat({ color: TYPED, opacity: 1 }, 1);
        const shaft = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.05, len - 0.3, 10), m); shaft.position.y = (len - 0.3) / 2;
        const head = new THREE.Mesh(new THREE.ConeGeometry(0.17, 0.34, 14), m); head.position.y = len - 0.15;
        disposables.push(shaft.geometry, head.geometry);
        g.add(shaft, head);
        g.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), dir);
        g.position.copy(f.pos).addScaledVector(f.n, 0.06 + len);
        g.position.sub(dir.clone().multiplyScalar(len));
        g.position.copy(f.pos).addScaledVector(f.n, len + 0.06);
        const label = labelSprite(`Form: ${side}`); label.position.copy(f.pos).addScaledVector(f.n, len + 0.15); label.position.y += 0.3;
        label.material.opacity = 1; fade.push([label.material, 1]);
        const whole = new THREE.Group(); whole.add(g, label);
        scene.add(mark(whole, s.evidence));
      }
    }
  }
  return { hit, fade };
}

/* Mount the 3D view in `container`. Returns null when WebGL is not available (the caller shows the flat diagram). */
export async function mountCar3d(container, zones, onPick) {
  let renderer;
  try {
    if (document.fonts && document.fonts.load) await document.fonts.load('bold 40px "Courier Prime"');
    renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
  } catch (e) { return null; }
  const sources = sourcesOf(zones), disposables = [];
  const scene = new THREE.Scene(); scene.background = new THREE.Color(PAPER);
  const camera = new THREE.PerspectiveCamera(36, 1, 0.1, 60); camera.position.copy(HOME);
  buildCar(scene, disposables);
  const { hit, fade } = buildMarks(scene, sources, disposables);

  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  const canvas = renderer.domElement;
  canvas.setAttribute("role", "img");
  canvas.setAttribute("aria-label", "Car seen in 3D. " + sources.map((s) => `${s.title} ${s.text} ${s.sides.join(" and ")}`.trim()).join(". ") + ". The list beside the drawing says the same in words.");
  canvas.style.cssText = "display:block;width:100%;height:100%;touch-action:none";
  container.append(canvas);
  const controls = new OrbitControls(camera, canvas);
  controls.target.copy(TARGET); controls.enableDamping = !reduce(); controls.dampingFactor = 0.12; controls.minDistance = 4.5; controls.maxDistance = 22;
  controls.maxPolarAngle = Math.PI / 2 - 0.05; controls.enablePan = false;

  let queued = false, tween = null, disposed = false, fit = 1;   // fit > 1 backs the camera off in a narrow box
  const home = () => TARGET.clone().add(HOME.clone().sub(TARGET).multiplyScalar(fit));
  const request = () => { if (!queued && !disposed) { queued = true; requestAnimationFrame(frame); } };
  function frame(now) {
    queued = false;
    if (disposed) return;
    if (tween) {
      const k = Math.min(1, (now - tween.t0) / tween.ms), e = k * k * (3 - 2 * k);
      camera.position.lerpVectors(tween.from, tween.to, e);
      if (k >= 1) tween = null;
    }
    const moving = controls.update();
    renderer.render(scene, camera);
    if (tween || moving) request();
  }
  const flyTo = (to) => {
    if (reduce()) { camera.position.copy(to); request(); return; }
    tween = { from: camera.position.clone(), to, t0: performance.now(), ms: 650 }; request();
  };
  controls.addEventListener("change", request);

  const resize = () => {
    const w = container.clientWidth || 400, h = container.clientHeight || 320;
    renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix();
    const next = Math.max(1, 1.5 / camera.aspect);
    if (next !== fit) { camera.position.sub(TARGET).multiplyScalar(next / fit).add(TARGET); fit = next; }
    request();
  };
  const observer = new ResizeObserver(resize); observer.observe(container); resize();

  const ray = new THREE.Raycaster(), pointer = new THREE.Vector2();
  let down = null;
  canvas.addEventListener("pointerdown", (e) => { down = [e.clientX, e.clientY]; });
  canvas.addEventListener("pointerup", (e) => {
    if (!down || Math.hypot(e.clientX - down[0], e.clientY - down[1]) > 4) return;   // a drag is not a click
    const r = canvas.getBoundingClientRect();
    pointer.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
    ray.setFromCamera(pointer, camera);
    const found = ray.intersectObjects(hit, true)[0];
    if (found && found.object.userData.evidence && onPick) onPick(found.object.userData.evidence);
  });
  container.tabIndex = 0;
  container.setAttribute("aria-label", "3D car: arrow keys turn it, plus and minus zoom, 0 resets the view");
  container.addEventListener("keydown", (e) => {
    const step = { ArrowLeft: 0.2, ArrowRight: -0.2 }[e.key];
    if (step) {
      const p = camera.position.clone().sub(TARGET).applyAxisAngle(new THREE.Vector3(0, 1, 0), step);
      camera.position.copy(TARGET).add(p); request(); e.preventDefault();
    }
    if (e.key === "+" || e.key === "-") { camera.position.sub(TARGET).multiplyScalar(e.key === "+" ? 0.9 : 1.1).add(TARGET); request(); }
    if (e.key === "0") flyTo(home());
  });

  function highlight(evidenceId) {
    const known = hit.some((o) => o.userData.evidence === evidenceId);
    for (const [m, base] of fade) m.opacity = base;
    if (known) {
      for (const obj of hit) if (obj.userData.evidence !== evidenceId) obj.traverse((o) => { if (o.material && o.material.opacity !== undefined) o.material.opacity = 0.18; });
      const sides = sources.filter((s) => s.evidence === evidenceId).flatMap((s) => s.sides).filter((x) => SIDE_NAMES.includes(x));
      if (sides.length) {
        const dir = sides.reduce((a, s) => a.add(new THREE.Vector3(...NORMAL[s])), new THREE.Vector3()).normalize();
        flyTo(TARGET.clone().add(new THREE.Vector3(dir.x * 6.2 * fit, 3.0 * fit, dir.z * 6.2 * fit)));
      }
    }
    request();
  }
  /* A short tour: the camera goes to each source in turn, so the disagreement is seen side by side in time. */
  let timers = [];
  const stopTour = () => { timers.forEach(clearTimeout); timers = []; };
  canvas.addEventListener("pointerdown", stopTour);
  function tour(onStep, done) {
    stopTour();
    const steps = [];
    for (const s of sources) {
      const side = s.sides.find((x) => SIDE_NAMES.includes(x));
      if (side && !steps.some((x) => x.side === side && x.key === s.key)) steps.push({ evidence: s.evidence, side, key: s.key });
    }
    const unique = steps.filter((s, i) => steps.findIndex((x) => x.side === s.side) === i || s.key === "photo" || s.key === "declared");
    unique.forEach((step, i) => timers.push(setTimeout(() => { highlight(step.evidence); if (onStep) onStep(step.evidence); }, i * 1800)));
    timers.push(setTimeout(() => { highlight(null); flyTo(home()); if (onStep) onStep(null); if (done) done(); }, unique.length * 1800));
  }
  return {
    highlight, tour, stopTour, reset: () => { stopTour(); flyTo(home()); },
    dispose() {
      disposed = true; stopTour(); observer.disconnect(); controls.dispose();
      disposables.forEach((d) => d.dispose && d.dispose()); renderer.dispose(); canvas.remove();
    },
  };
}
