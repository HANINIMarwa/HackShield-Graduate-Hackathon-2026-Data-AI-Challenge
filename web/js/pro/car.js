/* Premium 3D constat car (three.js, vendored): lit body with a soft contact shadow, clean materials and smooth camera
   moves. Each source paints the sides it names, in its fixed colour: form = navy arrow, photo = red, voice = azure
   dashed outline, estimate = amber. Only sides are drawn: the evidence holds only sides. Returns null without WebGL. */
import * as THREE from "three";
import { OrbitControls } from "three/addons/OrbitControls.js";
import { RoomEnvironment } from "three/addons/RoomEnvironment.js";

export const SIDES = ["left", "right", "front", "rear"];
export const COLORS = { declared: "#0b1b33", photo: "#e5484d", voice: "#2f6fed", estimate: "#f2a93b" };
const W = 1.9, L = 4.4, Y0 = 0.3, Y1 = 0.92;
const NORMAL = { left: [0, 0, -1], right: [0, 0, 1], front: [1, 0, 0], rear: [-1, 0, 0] };
const TARGET = new THREE.Vector3(0, 0.55, 0);
const HOME = new THREE.Vector3(6.0, 3.7, -5.8);   // three-quarter view from the front left; the right side's arrow shows beyond the roof
const reduce = () => window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

function frame(side, lift) {
  const n = new THREE.Vector3(...NORMAL[side]), lateral = side === "left" || side === "right";
  const pos = n.clone().multiplyScalar((lateral ? W : L) / 2 + lift).add(new THREE.Vector3(0, (Y0 + Y1) / 2, 0));
  return { n, w: lateral ? L - 0.7 : W - 0.3, h: Y1 - Y0, pos, rotY: { left: Math.PI, right: 0, front: Math.PI / 2, rear: -Math.PI / 2 }[side] };
}
function tex(draw, w = 512, h = 256) {
  const c = document.createElement("canvas"); c.width = w; c.height = h; draw(c.getContext("2d"), w, h);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t;
}
const rr = (g, x, y, w, h, r) => { g.beginPath(); g.roundRect(x, y, w, h, r); };
const patch = (color, kind) => tex((g, w, h) => {
  if (kind === "photo") {   // soft red wash with fine diagonal hatch
    rr(g, 10, 10, w - 20, h - 20, 40); g.fillStyle = color + "55"; g.fill();
    g.save(); g.clip(); g.strokeStyle = color + "aa"; g.lineWidth = 5;
    for (let i = -h; i < w + h; i += 22) { g.beginPath(); g.moveTo(i, h); g.lineTo(i + h, 0); g.stroke(); }
    g.restore(); rr(g, 10, 10, w - 20, h - 20, 40); g.strokeStyle = color; g.lineWidth = 8; g.stroke();
  } else if (kind === "estimate") {
    rr(g, 10, 10, w - 20, h - 20, 40); g.fillStyle = color + "66"; g.fill(); g.strokeStyle = color; g.lineWidth = 8; g.stroke();
  } else {   // voice: dashed outline, inset
    rr(g, 34, 34, w - 68, h - 68, 28); g.setLineDash([26, 18]); g.strokeStyle = color; g.lineWidth = 11; g.stroke();
  }
});
function pill(text, color) {
  const t = tex((g, w, h) => {
    g.font = '600 46px Geist, system-ui, sans-serif'; const tw = g.measureText(text).width, pw = tw + 70;
    rr(g, (w - pw) / 2, 22, pw, h - 44, 36); g.fillStyle = "#ffffff"; g.shadowColor = "rgba(11,27,51,.28)"; g.shadowBlur = 18; g.shadowOffsetY = 6; g.fill();
    g.shadowColor = "transparent"; g.fillStyle = color; g.beginPath(); g.arc((w - pw) / 2 + 36, h / 2, 11, 0, 7); g.fill();
    g.fillStyle = "#0b1b33"; g.textBaseline = "middle"; g.fillText(text, (w - pw) / 2 + 58, h / 2 + 2);
  }, 512, 128);
  const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: t, transparent: true, depthTest: false })); s.scale.set(1.9, 0.475, 1); s.renderOrder = 20; return s;
}

export async function mountCar(container, sources, onPick) {
  let renderer;
  try {
    if (document.fonts && document.fonts.load) await document.fonts.load('600 46px Geist');
    renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true });
  } catch (e) { return null; }
  const free = [], scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(32, 1, 0.1, 80);
  camera.position.copy(HOME);
  renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.05;
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFShadowMap;
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture; free.push(pmrem);
  const sun = new THREE.DirectionalLight(0xffffff, 1.6); sun.position.set(-3, 7, 4); sun.castShadow = true;
  sun.shadow.mapSize.set(1024, 1024); Object.assign(sun.shadow.camera, { left: -5, right: 5, top: 5, bottom: -5, near: 1, far: 20 }); sun.shadow.radius = 6;
  scene.add(sun);
  const ground = new THREE.Mesh(new THREE.CircleGeometry(9, 64), new THREE.ShadowMaterial({ opacity: 0.2 }));
  ground.rotation.x = -Math.PI / 2; ground.receiveShadow = true; scene.add(ground);
  const rings = new THREE.Mesh(new THREE.RingGeometry(3.3, 3.33, 96), new THREE.MeshBasicMaterial({ color: 0xc5d0e0, transparent: true, opacity: 0.8 }));
  rings.rotation.x = -Math.PI / 2; rings.position.y = 0.002; scene.add(rings);

  const paint = new THREE.MeshPhysicalMaterial({ color: 0xe9eef6, metalness: 0.35, roughness: 0.28, clearcoat: 1, clearcoatRoughness: 0.12 });
  const glass = new THREE.MeshPhysicalMaterial({ color: 0x1a2740, metalness: 0.1, roughness: 0.08, clearcoat: 1 });
  const tyre = new THREE.MeshStandardMaterial({ color: 0x141b29, roughness: 0.8 }), rim = new THREE.MeshStandardMaterial({ color: 0xaab5c6, metalness: 0.9, roughness: 0.25 });
  const body = new THREE.Shape(); body.moveTo(-2.2, 0.28);
  body.lineTo(-2.2, 0.72); body.quadraticCurveTo(-2.18, 0.92, -1.8, 0.95); body.lineTo(1.65, 0.95); body.quadraticCurveTo(2.15, 0.92, 2.2, 0.7); body.lineTo(2.2, 0.28); body.closePath();
  const bodyGeo = new THREE.ExtrudeGeometry(body, { depth: W - 0.16, bevelEnabled: true, bevelSize: 0.08, bevelThickness: 0.08, bevelSegments: 6, curveSegments: 12 });
  bodyGeo.translate(0, 0, -(W - 0.16) / 2);
  const cab = new THREE.Shape(); cab.moveTo(-1.15, 0.9); cab.quadraticCurveTo(-0.8, 1.5, -0.35, 1.5); cab.lineTo(0.55, 1.5); cab.quadraticCurveTo(1.0, 1.45, 1.4, 0.9); cab.closePath();
  const cabGeo = new THREE.ExtrudeGeometry(cab, { depth: W - 0.5, bevelEnabled: true, bevelSize: 0.06, bevelThickness: 0.06, bevelSegments: 5 });
  cabGeo.translate(0, 0, -(W - 0.5) / 2);
  const car = new THREE.Group();
  const bodyMesh = new THREE.Mesh(bodyGeo, paint), cabMesh = new THREE.Mesh(cabGeo, glass);
  bodyMesh.castShadow = cabMesh.castShadow = true; car.add(bodyMesh, cabMesh);
  const roof = new THREE.Mesh(new THREE.BoxGeometry(1.15, 0.05, W - 0.6), paint); roof.position.set(0.1, 1.54, 0); roof.castShadow = true; car.add(roof);
  const wheelGeo = new THREE.CylinderGeometry(0.4, 0.4, 0.3, 40), rimGeo = new THREE.CylinderGeometry(0.24, 0.24, 0.32, 24);
  for (const x of [-1.38, 1.38]) for (const z of [-1, 1]) {
    const grp = new THREE.Group(); grp.rotation.x = Math.PI / 2; grp.position.set(x, 0.4, z * (W / 2 - 0.1));
    const t = new THREE.Mesh(wheelGeo, tyre), r = new THREE.Mesh(rimGeo, rim); t.castShadow = true; grp.add(t, r); car.add(grp);
  }
  scene.add(car); free.push(bodyGeo, cabGeo, wheelGeo, rimGeo, paint, glass, tyre, rim, roof.geometry);

  const hit = [], fade = [];
  const add = (obj, evidence) => { obj.userData.evidence = evidence; obj.traverse((o) => { o.userData.evidence = evidence; }); hit.push(obj); scene.add(obj); };
  const mat = (map, base = 1) => { const m = new THREE.MeshBasicMaterial({ map, transparent: true, depthWrite: false, opacity: base, toneMapped: false }); fade.push([m, base]); free.push(m, map); return m; };
  for (const s of sources) for (const side of s.sides.filter((x) => SIDES.includes(x))) {
    const f = frame(side, s.key === "voice" ? 0.12 : s.key === "photo" ? 0.1 : 0.09);
    if (s.key === "declared") {
      const dir = f.n.clone().multiplyScalar(-1), len = 1.9, grp = new THREE.Group(), m = new THREE.MeshStandardMaterial({ color: COLORS.declared, roughness: 0.4 });
      const shaft = new THREE.Mesh(new THREE.CylinderGeometry(0.1, 0.1, len - 0.55, 18), m), head = new THREE.Mesh(new THREE.ConeGeometry(0.3, 0.6, 28), m);
      shaft.position.y = (len - 0.55) / 2; head.position.y = len - 0.3; grp.add(shaft, head); free.push(m, shaft.geometry, head.geometry);
      const from = f.pos.clone().addScaledVector(f.n, 2.3).add(new THREE.Vector3(0, 1.45, 0));   // starts above the roof line so it is seen from any side
      const aim = f.pos.clone().addScaledVector(f.n, 0.12), way = aim.clone().sub(from).normalize();
      grp.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), way);
      grp.position.copy(aim).addScaledVector(way, -len);
      const label = pill(`Form: ${side}`, COLORS.declared); label.position.copy(from).add(new THREE.Vector3(0, 0.45, 0)).addScaledVector(f.n, 0.2);
      fade.push([label.material, 1]); const whole = new THREE.Group(); whole.add(grp, label); add(whole, s.evidence);
    } else {
      const geo = new THREE.PlaneGeometry(f.w, f.h); free.push(geo);
      const mesh = new THREE.Mesh(geo, mat(patch(COLORS[s.key], s.key), 1)); mesh.position.copy(f.pos); mesh.rotation.y = f.rotY; mesh.renderOrder = { estimate: 2, photo: 3, voice: 4 }[s.key]; add(mesh, s.evidence);
    }
  }
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  const canvas = renderer.domElement; canvas.style.cssText = "display:block;width:100%;height:100%;touch-action:none;cursor:grab";
  canvas.setAttribute("role", "img");
  canvas.setAttribute("aria-label", "Car in 3D. " + sources.map((s) => `${s.title}: ${s.words}`).join(". ") + ". The chips beside the car say the same in words.");
  container.append(canvas);
  const controls = new OrbitControls(camera, canvas);
  Object.assign(controls, { enableDamping: !reduce(), dampingFactor: 0.09, minDistance: 5, maxDistance: 20, maxPolarAngle: Math.PI / 2 - 0.06, enablePan: false });
  controls.target.copy(TARGET);

  let queued = false, tween = null, disposed = false, fit = 1, timers = [];
  const home = () => TARGET.clone().add(HOME.clone().sub(TARGET).multiplyScalar(fit));
  const request = () => { if (!queued && !disposed) { queued = true; requestAnimationFrame(tick); } };
  function tick(now) {
    queued = false; if (disposed) return;
    if (tween) {
      const k = Math.min(1, (now - tween.t0) / tween.ms), e = 1 - Math.pow(1 - k, 3);
      const a = tween.from, b = tween.to, ra = Math.hypot(a.x, a.z), rb = Math.hypot(b.x, b.z);
      let d = Math.atan2(b.z, b.x) - Math.atan2(a.z, a.x); d = Math.atan2(Math.sin(d), Math.cos(d));
      const ang = Math.atan2(a.z, a.x) + d * e, r = ra + (rb - ra) * e;
      camera.position.set(Math.cos(ang) * r, a.y + (b.y - a.y) * e, Math.sin(ang) * r);
      if (k >= 1) tween = null;
    }
    const moving = controls.update(); renderer.render(scene, camera); if (tween || moving) request();
  }
  const flyTo = (to) => { const t = to.clone().sub(TARGET); t.y = to.y; if (reduce()) { camera.position.copy(to); request(); return; } tween = { from: camera.position.clone(), to, t0: performance.now(), ms: 900 }; request(); };
  controls.addEventListener("change", request);
  const resize = () => {
    const w = container.clientWidth || 600, h = container.clientHeight || 400;
    renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix();
    const next = Math.max(1, 1.55 / camera.aspect); if (next !== fit) { camera.position.sub(TARGET).multiplyScalar(next / fit).add(TARGET); fit = next; } request();
  };
  const observer = new ResizeObserver(resize); observer.observe(container); resize();
  const ray = new THREE.Raycaster(), pointer = new THREE.Vector2(); let down = null;
  canvas.addEventListener("pointerdown", (e) => { down = [e.clientX, e.clientY]; stopTour(); });
  canvas.addEventListener("pointerup", (e) => {
    if (!down || Math.hypot(e.clientX - down[0], e.clientY - down[1]) > 4) return;
    const r = canvas.getBoundingClientRect(); pointer.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
    ray.setFromCamera(pointer, camera); const found = ray.intersectObjects(hit, true)[0];
    if (found && found.object.userData.evidence && onPick) onPick(found.object.userData.evidence);
  });
  container.tabIndex = 0; container.setAttribute("aria-label", "3D car: arrow keys turn it, plus and minus zoom, 0 resets the view");
  container.addEventListener("keydown", (e) => {
    const step = { ArrowLeft: 0.2, ArrowRight: -0.2 }[e.key];
    if (step) { camera.position.sub(TARGET).applyAxisAngle(new THREE.Vector3(0, 1, 0), step).add(TARGET); request(); e.preventDefault(); }
    if (e.key === "+" || e.key === "-") { camera.position.sub(TARGET).multiplyScalar(e.key === "+" ? 0.9 : 1.1).add(TARGET); request(); }
    if (e.key === "0") flyTo(home());
  });
  function highlight(id) {
    const known = hit.some((o) => o.userData.evidence === id);
    for (const [m, base] of fade) m.opacity = base;
    if (known) {
      for (const o of hit) if (o.userData.evidence !== id) o.traverse((x) => { if (x.material && x.material.opacity !== undefined) x.material.opacity = 0.14; });
      const sides = sources.filter((s) => s.evidence === id).flatMap((s) => s.sides).filter((x) => SIDES.includes(x));
      if (sides.length) {
        const d = sides.reduce((a, s) => a.add(new THREE.Vector3(...NORMAL[s])), new THREE.Vector3()).normalize();
        flyTo(TARGET.clone().add(new THREE.Vector3(d.x * 7.6 * fit, 3.6 * fit, d.z * 7.6 * fit)));
      }
    }
    request();
  }
  const stopTour = () => { timers.forEach(clearTimeout); timers = []; };
  function tour(onStep, done) {
    stopTour(); const order = sources.filter((s) => s.sides.some((x) => SIDES.includes(x)));
    order.forEach((s, i) => timers.push(setTimeout(() => { highlight(s.evidence); onStep && onStep(s.evidence); }, i * 2100)));
    timers.push(setTimeout(() => { highlight(null); flyTo(home()); onStep && onStep(null); done && done(); }, order.length * 2100));
  }
  return { highlight, tour, stopTour, reset: () => { stopTour(); highlight(null); flyTo(home()); },
    dispose() { disposed = true; stopTour(); observer.disconnect(); controls.dispose(); free.forEach((d) => d.dispose && d.dispose()); renderer.dispose(); canvas.remove(); } };
}
