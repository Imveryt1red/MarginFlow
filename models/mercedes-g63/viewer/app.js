import * as T from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

const $ = id => document.getElementById(id), stage = $('stage'), canvas = $('gl');
const SIZE = { 'viewer.glb': 16793116, 'g63.glb': 15429156 };          // bytes, for the progress bars
const calm = matchMedia('(prefers-reduced-motion:reduce)');

// colour of the paint, stage behind it in the light and the dark theme, metallic share, roughness, clear coat
const PAINT = {
  blue: ['Синий металлик', '#1c59a0', '#a9c8ef', '#0e2a52', .55, .3, 1], green: ['Тёмно-зелёный', '#1f4030', '#b5cda4', '#14291d', .5, .32, 1],
  red: ['Вишнёвый', '#8d0d18', '#f3b3a8', '#430d12', .45, .3, 1], copper: ['Медный', '#a84e17', '#f6c493', '#46230c', .6, .32, 1],
  sand: ['Песочный', '#b89d6c', '#eedcae', '#443819', .3, .4, 1], white: ['Белый', '#e4e4df', '#b9c2c0', '#39423f', 0, .35, 1],
  grey: ['Серый матовый', '#5a5e61', '#d4d1ca', '#2c2d2f', .6, .52, 0], black: ['Чёрный', '#070809', '#d6d6d4', '#1f2021', .1, .25, 1] };
const SKIN = { cognac: ['коньяк с чёрным', '#814f31', '#c3beb6'], red: ['красный с чёрным', '#7a1016', '#a51d22'], black: ['чёрный', '#1f1f22', '#8c8a86'], beige: ['бежевый с чёрным', '#b9a286', '#d8d0c3'] };
const WHEEL = { b: '22″ чёрные', r: 'с красным ободом', a: '20″ светлые' };
// camera, look-at point, zoom (1 = the whole car fits), inside?
const VIEW = {
  out: ['Снаружи', [-3.55, 1.55, 4.9], [0, .86, -1], 1], front: ['Спереди', [0, 1.02, 7.6], [0, .93, 0], 1.12], side: ['Сбоку', [9.5, 1.1, -1.42], [0, .95, -1.42], 1.02],
  rear: ['Сзади', [3.55, 1.6, -7.7], [0, 1.02, -2], .95], lamp: ['Фара', [.98, 1.02, 2.2], [.42, .87, .6], 1.35], tail: ['Фонарь', [1.45, 1.05, -5.2], [.55, .82, -3.7], 1.2],
  rim: ['Колесо', [2.6, .62, .75], [.9, .42, 0], 1.3], drive: ['За рулём', [.38, 1.44, -1.6], [.2, 1.2, -1.0], .4, 1], sofa: ['Задний ряд', [0, 1.52, -1.74], [.16, 1.12, -2.7], .36, 1] };
const DOORS = { door_FL: -68, door_FR: 68, door_RL: -68, door_RR: 68, tailgate: -95 };

const st = { paint: 'blue', skin: 'cognac', wheel: 'b', lights: true };
try { const s = JSON.parse(localStorage.g63 || '{}'); if (PAINT[s.paint]) st.paint = s.paint; if (SKIN[s.skin]) st.skin = s.skin; if (WHEEL[s.wheel]) st.wheel = s.wheel; } catch {}
const keep = () => { try { localStorage.g63 = JSON.stringify(st); } catch {} };

/* ---------- controls: they exist before the model arrives, the choices are applied once it does ---------- */
let car = null, view = 'out', spin = false;
const radio = (box, all, dot) => { $(box).innerHTML = Object.entries(all).map(([k, v]) => `<label class="${dot ? '' : 'pill'}"><input type="radio" name="${box}" id="${box}-${k}" value="${k}" ${st[box] === k ? 'checked' : ''} aria-label="${dot ? v[0] : v}"><span ${dot ? `style="--c:${v[1]}"` : ''}>${dot ? '' : v}</span></label>`).join(''); };
radio('paint', PAINT, 1); radio('skin', SKIN, 1); radio('wheel', WHEEL);
$('views').innerHTML = Object.entries(VIEW).map(([k, v]) => `<button type="button" id="v-${k}" aria-pressed="${k === view}">${v[0]}</button>`).join('');
$('acts').innerHTML = [['doors', 'Двери'], ['tailgate', 'Багажник'], ['lights', 'Свет'], ['spin', 'Вращение']].map(([k, n]) => `<button type="button" id="a-${k}" aria-pressed="${k === 'lights'}">${n}</button>`).join('');
const press = (id, on) => $(id).setAttribute('aria-pressed', on);
$('ui').addEventListener('submit', e => e.preventDefault());
$('ui').addEventListener('change', e => { if (e.target.name in st) { st[e.target.name] = e.target.value; keep(); apply(); } });
$('views').addEventListener('click', e => { const b = e.target.closest('button'); if (b) { go(b.id.slice(2)); b.scrollIntoView({ block: 'nearest', inline: 'nearest' }); } });
$('acts').addEventListener('click', e => {
  const k = e.target.closest('button')?.id.slice(2); if (!k) return;
  if (k === 'lights') { st.lights = !st.lights; press('a-lights', st.lights); apply(); }
  if (k === 'spin') { spin = !spin; press('a-spin', spin); if (spin && VIEW[view][4]) go('out'); draw(); }
  if (k === 'doors') { const open = !Object.keys(DOORS).some(d => d[0] === 'd' && ang[d].to); for (const d in DOORS) if (d[0] === 'd') swing(d, open); }
  if (k === 'tailgate') swing(k, !ang[k].to);
});
const ang = Object.fromEntries(Object.keys(DOORS).map(k => [k, { now: 0, to: 0 }]));
function swing(k, open) { ang[k].to = open ? DOORS[k] : 0; press('a-tailgate', !!ang.tailgate.to); press('a-doors', Object.keys(DOORS).some(d => d[0] === 'd' && ang[d].to)); draw(); }

function apply() {
  const p = PAINT[st.paint], s = SKIN[st.skin], root = document.documentElement.style;
  root.setProperty('--sl', p[2]); root.setProperty('--sd', p[3]); $('n-paint').textContent = p[0].toLowerCase(); $('n-skin').textContent = s[0];
  if (!car) return;
  const m = car.mat; m.paint.color.set(p[1]); m.paint.metalness = p[4]; m.paint.roughness = p[5]; m.paint.clearcoat = p[6];
  m.leather2.color.set(s[1]); m.stitch.color.set(s[2]); m.rim_lip.color.set(st.wheel === 'r' ? '#c01218' : '#c4c5c6'); m.rim_lip.metalness = st.wheel === 'r' ? .25 : 1;
  for (const [k, o] of car.wheels) o.visible = (st.wheel === 'a') === (k === 'A');
  const on = st.lights; m.led_white.emissiveIntensity = on ? 3 : 0; m.led_red.emissiveIntensity = on ? 1.5 : .04; m.led_red.color.set(on ? '#e01010' : '#5c0508'); m.ambient.emissiveIntensity = on ? 2.2 : 0;
  for (const g of car.glow) g.visible = on;
  studio(p[2]); draw();
}
apply();

/* ---------- renderer ---------- */
let R, cam, orb, scene, pm, envRT, tween = null, asked = false, last = 0;
const fail = t => { $('txt').textContent = t; $('bar').style.display = 'none'; };

function studio(floor) {                                                      // softboxes around the car, the floor takes the colour of the stage
  const s = new T.Scene(), box = (w, h, x, y, z, c, k) => { const m = new T.Mesh(new T.PlaneGeometry(w, h), new T.MeshBasicMaterial({ color: new T.Color(c).multiplyScalar(k), side: 2 })); m.position.set(x, y, z); m.lookAt(0, .8, 0); s.add(m); };
  const room = new T.Mesh(new T.SphereGeometry(30, 32, 16), new T.MeshBasicMaterial({ color: new T.Color('#b9bec4').multiplyScalar(.58), side: 1 })); s.add(room);
  const g = new T.Mesh(new T.CircleGeometry(29, 40), new T.MeshBasicMaterial({ color: new T.Color(floor).lerp(new T.Color('#fff'), .3).multiplyScalar(.68) })); g.rotation.x = -Math.PI / 2; g.position.y = -1; s.add(g);
  box(5.5, 13, 0, 9, 0, '#fff', 7); box(13, 2, -13, 5.4, 2, '#fff', 6); box(15, 1.6, 13, 4.6, -1, '#fff', 5); box(10, 1.8, 0, 5, 14, '#fff', 4); box(10, 1.8, 0, 5, -14, '#fff', 4); box(30, 1.1, -15, 1.6, 0, '#15171a', 1); box(30, 1.1, 15, 1.6, 0, '#15171a', 1); box(14, 1.1, 0, 1.6, 16, '#15171a', 1); box(14, 1.1, 0, 1.6, -16, '#15171a', 1);
  const rt = pm.fromScene(s, .015, .1, 60); s.traverse(o => { o.geometry?.dispose(); o.material?.dispose(); }); scene.environment = rt.texture; envRT?.dispose(); envRT = rt;
}

function boot() {
  R.toneMapping = T.NeutralToneMapping; R.setClearColor(0, 0); scene = new T.Scene(); pm = new T.PMREMGenerator(R);
  cam = new T.PerspectiveCamera(30, 1, .03, 80); orb = new OrbitControls(cam, canvas); orb.enableDamping = !calm.matches; orb.dampingFactor = .09; orb.enablePan = false; orb.addEventListener('change', draw);
  orb.addEventListener('start', () => { tween = null; });
  new ResizeObserver(size).observe(stage); place('out');
  canvas.addEventListener('keydown', e => {
    const a = { ArrowLeft: [1, 0], ArrowRight: [-1, 0], ArrowUp: [0, 1], ArrowDown: [0, -1] }[e.key]; if (a) { e.preventDefault(); orb.rotateLeft(a[0] * .12); orb.rotateUp(a[1] * .08); draw(); }
    if (e.key === '+' || e.key === '=') zoomBy(.9); if (e.key === '-') zoomBy(1 / .9);
  });
  canvas.addEventListener('wheel', e => { if (VIEW[view][4]) { e.preventDefault(); zoomBy(e.deltaY > 0 ? 1.06 : .94); } }, { passive: false });
  let dn = null; canvas.addEventListener('pointerdown', e => dn = [e.clientX, e.clientY, e.timeStamp]);
  canvas.addEventListener('pointerup', e => { if (dn && Math.hypot(e.clientX - dn[0], e.clientY - dn[1]) < 6 && e.timeStamp - dn[2] < 500) tap(e); dn = null; });
  load().catch(e => { console.error(e); fail('Не удалось загрузить модель. Обновите страницу, чтобы попробовать ещё раз.'); });
}
const inside = () => !!VIEW[view][4];
let zoom = 1, expo = 1;
function lens() {                                                              // same framing as the poster: the car always fits both ways
  const a = cam.aspect, t = Math.max(.2057, .3171 / a) / zoom; cam.fov = Math.min(inside() ? 88 : 75, 2 * Math.atan(t) * 180 / Math.PI); cam.updateProjectionMatrix(); draw();
}
function zoomBy(k) { if (inside()) { zoom = Math.min(1.4, Math.max(.3, zoom / k)); lens(); } else { cam.position.sub(orb.target).multiplyScalar(k).clampLength(orb.minDistance, orb.maxDistance).add(orb.target); draw(); } }
function size() { const w = stage.clientWidth, h = stage.clientHeight; if (!w || !h) return; R.setPixelRatio(Math.min(devicePixelRatio, w < 600 ? 1.75 : 2)); R.setSize(w, h, false); cam.aspect = w / h; lens(); paintFrame(); }
function limits() {
  const i = inside(); stage.dataset.v = i ? 'in' : ['out', 'front', 'side', 'rear'].includes(view) ? 'car' : 'near'; orb.enableZoom = !i; orb.rotateSpeed = i ? -.35 : .75; orb.minDistance = i ? 0 : ['out', 'front', 'side', 'rear'].includes(view) ? 3.1 : .75; orb.maxDistance = i ? 9 : 13; orb.minPolarAngle = i ? .6 : .12; orb.maxPolarAngle = i ? 2.4 : 1.56;
}
function place(k) { view = k; const v = VIEW[k], p = new T.Vector3(...v[1]), t = new T.Vector3(...v[2]); if (v[4]) t.sub(p).setLength(.02).add(p); cam.position.copy(p); orb.target.copy(t); zoom = v[3]; expo = v[4] ? 1.3 : 1; limits(); lens(); orb.update(); }
function go(k) {
  if (!R) return; for (const v in VIEW) press('v-' + v, v === k); if (VIEW[k][4] && spin) { spin = false; press('a-spin', false); }
  $('tip').textContent = VIEW[k][4] ? 'Тяните, чтобы осмотреться' : 'Тяните, чтобы повернуть, нажмите на дверь';
  if (calm.matches || !car) return place(k);
  const p0 = cam.position.clone(), t0 = orb.target.clone(), z0 = zoom, x0 = expo; if (inside()) t0.sub(p0).setLength(.8).add(p0);
  const v = VIEW[k], p1 = new T.Vector3(...v[1]), t1 = new T.Vector3(...v[2]); view = k; limits(); orb.minDistance = 0; orb.maxDistance = 50; orb.minPolarAngle = 0; orb.maxPolarAngle = Math.PI;
  // travel on an arc around the car, so that the camera never cuts through the body on its way from side to side
  const c = new T.Vector3(0, 1, -1.45), s0 = new T.Spherical().setFromVector3(p0.clone().sub(c)), s1 = new T.Spherical().setFromVector3(p1.clone().sub(c)); let d = s1.theta - s0.theta; d -= Math.round(d / (2 * Math.PI)) * 2 * Math.PI;
  tween = { t: 0, len: 1.1, f(u) { const e = u * u * (3 - 2 * u), q = new T.Spherical(s0.radius + (s1.radius - s0.radius) * e, s0.phi + (s1.phi - s0.phi) * e, s0.theta + d * e); cam.position.setFromSpherical(q).add(c); orb.target.lerpVectors(t0, t1, e); zoom = z0 + (v[3] - z0) * e; expo = x0 + ((v[4] ? 1.3 : 1) - x0) * e; lens(); if (u >= 1) place(k); } }; draw();
}
function draw() { if (!asked && R) { asked = true; requestAnimationFrame(tick); } }
function tick(now) {
  asked = false; const dt = Math.min(.12, (now - last) / 1000 || .016); last = now; let more = false;
  if (tween) { const w = tween; w.t = Math.min(1, w.t + dt / w.len); w.f(w.t); if (w.t >= 1) tween = null; more = true; }
  if (car) for (const k in ang) { const a = ang[k], d = a.to - a.now; if (!d) continue; a.now = calm.matches || Math.abs(d) < .15 ? a.to : a.now + d * (1 - Math.exp(-dt * 5.5)); car.piv[k].rotation.y = a.now * Math.PI / 180; more = true; }
  if (spin && !tween && !inside()) { orb.rotateLeft(dt * -.28); more = true; }
  orb.update(); paintFrame(); if (more) draw();
}
function paintFrame() { if (!R || !scene) return; R.toneMappingExposure = expo; if (!car) return;
  for (const g of car.glow) if (g.isSprite) { const u = g.userData; g.position.copy(cam.position).sub(u.p).normalize(); g.material.opacity = u.k * Math.max(0, Math.min(1, u.n.dot(g.position) * 1.6)); g.position.multiplyScalar(.3).add(u.p); }  // glare floats in front of the lamp and fades when the lamp looks away
  R.render(scene, cam); }

/* ---------- model ---------- */
async function bytes(name, say) {
  const r = await fetch(name); if (!r.ok) throw Error(name + ' ' + r.status); if (!r.body) return new Uint8Array(await r.arrayBuffer());
  const rd = r.body.getReader(), parts = []; let n = 0; for (;;) { const { done, value } = await rd.read(); if (done) break; parts.push(value); n += value.length; say(n, SIZE[name]); }
  const a = new Uint8Array(n); let o = 0; for (const p of parts) { a.set(p, o); o += p.length; } return a;
}
const mb = n => (n / 1e6).toFixed(1).replace('.', ',');

function patch(m, ao) {
  const clear = /^(glass|lens)/.test(m.name); if (!ao && !clear) return;
  if (clear) { Object.assign(m, { transparent: true, depthWrite: false, blending: T.CustomBlending, blendSrc: T.OneFactor, blendDst: T.OneMinusSrcAlphaFactor, blendEquation: T.AddEquation, side: m.name === 'lens_red' ? T.DoubleSide : T.FrontSide }); }
  m.customProgramCacheKey = () => (ao ? 'ao' : '') + (clear ? 'clear' : '');
  m.onBeforeCompile = s => {
    if (ao) {                                                                   // baked occlusion of the vertices darkens the light of the studio
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute float _ao; varying float vAo;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvAo=_ao;');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vAo;').replace('#include <aomap_fragment>', `float ao=mix(.10,1.,clamp(vAo,0.,1.)); reflectedLight.indirectDiffuse*=ao; reflectedLight.directDiffuse*=vAo*vAo; reflectedLight.directSpecular*=vAo*vAo;
        reflectedLight.indirectSpecular*=computeSpecularOcclusion(saturate(dot(geometryNormal,geometryViewDir)),ao,material.roughness);
        #ifdef USE_CLEARCOAT
        clearcoatSpecularIndirect*=mix(ao,1.,.25); clearcoatSpecularDirect*=vAo*vAo;
        #endif`);
    }
    if (clear) {                                                                // the inner faces of the glass look into the dark cabin, so they mirror little of the studio
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying float vOut;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvOut=step(0.,dot(mat3(modelMatrix)*normal,(modelMatrix*vec4(position,1.)).xyz-vec3(0.,1.,-1.45)));');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vOut;').replace('#include <opaque_fragment>', 'totalSpecular*=mix(.12,1.,vOut); float kr=max(totalSpecular.r,max(totalSpecular.g,totalSpecular.b)); gl_FragColor=vec4(totalDiffuse*diffuseColor.a+totalSpecular+totalEmissiveRadiance, min(1.,diffuseColor.a+kr*.6));').replace('#include <colorspace_fragment>', '#include <colorspace_fragment>\n gl_FragColor.a=min(1.,max(gl_FragColor.a,max(gl_FragColor.r,max(gl_FragColor.g,gl_FragColor.b))));'); }
  };
}
function glowTex(stops) { const c = document.createElement('canvas'); c.width = c.height = 128; const x = c.getContext('2d'), g = x.createRadialGradient(64, 64, 0, 64, 64, 64); stops.forEach((a, i) => g.addColorStop(i / (stops.length - 1), `rgba(255,255,255,${a})`)); x.fillStyle = g; x.fillRect(0, 0, 128, 128); return new T.CanvasTexture(c); }

async function load() {
  const data = await bytes('viewer.glb', (n, all) => { $('txt').textContent = `Загружаю модель: ${mb(n)} из ${mb(all)} МБ`; $('bar').style.setProperty('--p', Math.min(100, n / all * 100) + '%'); });
  $('txt').textContent = 'Собираю машину'; await new Promise(r => setTimeout(r, 30));
  const cib = self.createImageBitmap; self.createImageBitmap = undefined;       // the page may not fetch blob: links, plain images are allowed
  let g; try { g = await new GLTFLoader().parseAsync(data.buffer, ''); } finally { self.createImageBitmap = cib; }
  const c = { mat: {}, wheels: [], piv: {}, glow: [], root: g.scene }, seen = new Set();
  g.scene.traverse(o => {
    if (/^wheel[AB]_/.test(o.name)) c.wheels.push([o.name[5], o]); if (o.name in DOORS) c.piv[o.name] = o;
    if (o.isMesh) { const m = o.material; c.mat[m.name] = m; if (!seen.has(m)) { seen.add(m); patch(m, !!o.geometry.attributes._ao); } if (/^(glass|lens)/.test(m.name)) o.renderOrder = m.name === 'glass_tint' ? 2 : 3; }
  });
  c.mat.tyre.color.set('#2b2c2e'); c.mat.rim_dark.color.set('#44464a'); c.mat.glass.opacity = .1; c.mat.lens.opacity = .06; c.mat.glass_tint.opacity = .7;
  scene.add(g.scene); const key = new T.DirectionalLight('#fff', 1.1); key.position.set(-4, 7, 5); scene.add(key);
  const tl = await new T.TextureLoader().loadAsync('shadow.png'), sh = new T.Mesh(new T.PlaneGeometry(8, 9.4), new T.MeshBasicMaterial({ map: tl, color: 0, transparent: true, depthWrite: false, toneMapped: false, opacity: .82 }));
  sh.rotation.x = -Math.PI / 2; sh.position.set(0, .002, -1.5); sh.renderOrder = -1; scene.add(sh);
  const pool = glowTex([1, .93, .75, .5, .27, .1, 0]), add = { map: glowTex([1, .42, .2, .1, .04, 0]), transparent: true, depthWrite: false, toneMapped: false, blending: T.CustomBlending, blendSrc: T.SrcAlphaFactor, blendDst: T.OneFactor, blendSrcAlpha: T.ZeroFactor, blendDstAlpha: T.OneFactor };
  for (const x of [-1, 1]) {
    const a = new T.Sprite(new T.SpriteMaterial({ ...add, color: '#dfeaff' })); a.userData = { p: new T.Vector3(x * .645, .906, .68), n: new T.Vector3(x * .25, 0, 1).normalize(), k: .42 }; a.scale.setScalar(.7);
    const b = new T.Sprite(new T.SpriteMaterial({ ...add, color: '#ff2415' })); b.userData = { p: new T.Vector3(x * .735, .763, -3.76), n: new T.Vector3(x * .25, 0, -1).normalize(), k: .34 }; b.scale.set(.75, .5, 1);
    const p = new T.Mesh(new T.PlaneGeometry(2.6, 5.2), new T.MeshBasicMaterial({ ...add, map: pool, color: '#dbe6ff', opacity: .15 })); p.rotation.x = -Math.PI / 2; p.position.set(x * .75, .006, 3.4); c.glow.push(a, b, p); scene.add(a, b, p);
  }
  car = c; window.g63 = { scene, cam, orb, go, place, swing, st, apply, ang }; apply(); size();
  if (R.compileAsync) await R.compileAsync(scene, cam); paintFrame(); stage.classList.add('on'); draw();
}

const ray = new T.Raycaster(), box = new T.Box3();
function tap(e) {
  if (!car) return; const r = canvas.getBoundingClientRect(); ray.setFromCamera(new T.Vector2((e.clientX - r.left) / r.width * 2 - 1, 1 - (e.clientY - r.top) / r.height * 2), cam);
  if (!Object.values(car.piv).some(p => ray.ray.intersectsBox(box.setFromObject(p)))) return;                         // cheap test first
  const vis = []; car.root.traverseVisible(o => o.isMesh && vis.push(o)); let o = ray.intersectObjects(vis, false)[0]?.object; while (o && !(o.name in DOORS)) o = o.parent; if (o) swing(o.name, !ang[o.name].to);
}

/* ---------- download: GLB packed in a plain (uncompressed) zip, since pages may save zip but not glb ---------- */
function zip(name, d) {
  const tb = new Uint32Array(256).map((_, n) => { for (let k = 0; k < 8; k++) n = n & 1 ? 0xEDB88320 ^ n >>> 1 : n >>> 1; return n >>> 0; }); let crc = -1; for (let i = 0; i < d.length; i++) crc = tb[(crc ^ d[i]) & 255] ^ crc >>> 8; crc = ~crc >>> 0;
  const nm = new TextEncoder().encode(name), rec = (sig, len, mid) => { const v = new DataView(new ArrayBuffer(len)); v.setUint32(0, sig, true); mid(v); return new Uint8Array(v.buffer); };
  const common = (v, o) => { v.setUint16(o, 20, true); v.setUint16(o + 8, 0x5D96, true); v.setUint32(o + 10, crc, true); v.setUint32(o + 14, d.length, true); v.setUint32(o + 18, d.length, true); v.setUint16(o + 22, nm.length, true); };
  const a = rec(0x04034b50, 30, v => common(v, 4)), b = rec(0x02014b50, 46, v => { v.setUint16(4, 20, true); common(v, 6); });
  const z = rec(0x06054b50, 22, v => { v.setUint16(8, 1, true); v.setUint16(10, 1, true); v.setUint32(12, 46 + nm.length, true); v.setUint32(16, 30 + nm.length + d.length, true); });
  return new Blob([a, nm, d, b, nm, z], { type: 'application/zip' });
}
window.g63zip = zip;
(async () => {
  const dl = await window.claude?.use?.('downloads'); if (!dl) return; const b = $('save'), msg = t => { $('msg').textContent = t; }; b.classList.add('ok'); let file = null;
  b.onclick = async () => {
    b.disabled = true;
    try { file ??= zip('g63.glb', await bytes('g63.glb', (n, all) => msg(`Готовлю файл: ${mb(n)} из ${mb(all)} МБ`))); msg(''); await dl.save({ filename: 'g63.zip', data: file }); msg('Файл сохранён.'); }
    catch (e) { console.warn(e); msg(e?.code === 'declined' ? '' : e?.code === 'rate_limited' ? 'Подождите немного и попробуйте снова.' : 'Не получилось сохранить файл.'); }
    b.disabled = false;
  };
})();

try {
  R = new T.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: 'high-performance' });
  boot();
} catch (e) { console.error(e); fail('Браузер не смог включить 3D-графику. Откройте страницу в другом браузере или на другом устройстве.'); }
