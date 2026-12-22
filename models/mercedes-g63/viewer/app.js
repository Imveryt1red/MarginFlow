import * as T from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { Sound } from './sound.js';
import { CREDITS } from './takes.js';
import { car as newCar, step, start, stop, BASE, R as RADIUS } from './drive.js';
import { World } from './world.js';
import { dash as newDash } from './dash.js';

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

const st = { paint: 'blue', skin: 'cognac', wheel: 'b', lights: true, mute: false };
try { const s = JSON.parse(localStorage.g63 || '{}'); if (PAINT[s.paint]) st.paint = s.paint; if (SKIN[s.skin]) st.skin = s.skin; if (WHEEL[s.wheel]) st.wheel = s.wheel; st.mute = s.mute === true; } catch {}
const keep = () => { try { localStorage.g63 = JSON.stringify(st); } catch {} };

/* ---------- controls: they exist before the model arrives, the choices are applied once it does ---------- */
let car = null, view = 'out', spin = false, mode = 'studio';
const snd = new Sound(), me = newCar(), dials = newDash(); snd.on = !st.mute;
const radio = (box, all, dot) => { $(box).innerHTML = Object.entries(all).map(([k, v]) => `<label class="${dot ? '' : 'pill'}"><input type="radio" name="${box}" id="${box}-${k}" value="${k}" ${st[box] === k ? 'checked' : ''} aria-label="${dot ? v[0] : v}"><span ${dot ? `style="--c:${v[1]}"` : ''}>${dot ? '' : v}</span></label>`).join(''); };
radio('paint', PAINT, 1); radio('skin', SKIN, 1); radio('wheel', WHEEL);
$('views').innerHTML = Object.entries(VIEW).map(([k, v]) => `<button type="button" id="v-${k}" aria-pressed="${k === view}">${v[0]}</button>`).join('');
$('acts').innerHTML = [['doors', 'Двери'], ['tailgate', 'Багажник'], ['lights', 'Свет'], ['spin', 'Вращение']].map(([k, n]) => `<button type="button" id="a-${k}" aria-pressed="${k === 'lights'}">${n}</button>`).join('');
$('credits').append(...CREDITS.map(([what, title, who, lic, id]) => { const li = document.createElement('li'), b = document.createElement('b'), a = document.createElement('a'); b.textContent = what[0].toUpperCase() + what.slice(1); a.textContent = title; a.href = `https://freesound.org/s/${id}/`; a.target = '_blank'; a.rel = 'noopener'; li.append(b, a, `, ${who}, ${lic.replaceAll(" ", "\u00a0")}`); return li; }));
const press = (id, on) => $(id).setAttribute('aria-pressed', on);
$('ui').addEventListener('submit', e => e.preventDefault());
$('ui').addEventListener('change', e => { if (e.target.name in st) { st[e.target.name] = e.target.value; keep(); apply(); } });
$('views').addEventListener('click', e => { const b = e.target.closest('button'); if (b) { go(b.id.slice(2)); b.scrollIntoView({ block: 'nearest', inline: 'nearest' }); } });
$('acts').addEventListener('click', e => {
  const k = e.target.closest('button')?.id.slice(2); if (!k) return; snd.wake();
  if (k === 'lights') flip();
  if (k === 'spin') { spin = !spin; press('a-spin', spin); if (spin && VIEW[view][4]) go('out'); draw(); }
  if (k === 'doors') { const open = !Object.keys(DOORS).some(d => d[0] === 'd' && ang[d].to); Object.keys(DOORS).filter(d => d[0] === 'd').forEach((d, i) => swing(d, open, i * (open ? .09 : .13))); }
  if (k === 'tailgate') swing(k, !ang[k].to);
});
const flip = () => { st.lights = !st.lights; press('a-lights', st.lights); apply(); };
const ang = Object.fromEntries(Object.keys(DOORS).map(k => [k, { now: 0, to: 0, v: 0, wait: 0 }]));
function swing(k, open, wait = 0) {
  const a = ang[k], to = open ? DOORS[k] : 0; if (a.to === to) return; a.to = to; a.v = 0; a.rang = false; a.wait = calm.matches ? 0 : wait; if (open && Math.abs(a.now) < 4) heard(k, k === 'tailgate' ? 'gateOpen' : 'doorOpen', 1, a.wait);
  press('a-tailgate', !!ang.tailgate.to); press('a-doors', Object.keys(DOORS).some(d => d[0] === 'd' && ang[d].to)); draw();
}
const cabin = () => mode === 'drive' ? cams[camNo] === 'cabin' : inside();
const close = () => cabin() ? 1 : Math.min(1, Math.max(.3, 5.5 / cam.position.distanceTo(MID)));                                  // loudness by distance
function heard(k, name, rate, at = 0) {                                       // a door is heard from its side and from its distance
  if (!car) return; const p = car.piv[k].getWorldPosition(new T.Vector3()).applyMatrix4(cam.matrixWorldInverse); snd.play(name, close(), { rate: rate * (.97 + Math.random() * .06), at, dry: cabin(), pan: Math.max(-.7, Math.min(.7, p.x / (Math.abs(p.z) + 1.5))) });
}

/* ---------- engine and turn signals ---------- */
let turn = '', lit = false, beat = 0, since = 0, revs = 0, waiting = false;
async function ignite(on) {
  if (!car || on === (me.on === 'run' || me.on === 'crank' || waiting)) return;
  if (!on) { stop(me); snd.drop(.04); } else {
    snd.wake(); if (!snd.ready) { waiting = true; label(); await Promise.race([snd.filled, new Promise(r => setTimeout(r, 6000))]); waiting = false; }
    snd.start(); start(me);
  }
  label(); draw();
}
const label = () => { const on = waiting || me.on === 'run' || me.on === 'crank'; $('a-engine').textContent = on ? 'Заглушить' : 'Завести'; press('a-engine', on); };
function signal(k) {                                                          // left, right, both; the same key again switches off
  snd.wake(); const old = turn; turn = turn === k ? '' : k; since = me.h; if (!old) { beat = 0; lit = false; } if (!turn && lit) { lit = false; snd.play('tickOff', cabin() ? .7 : .4, { dry: true }); }
  for (const [id, v] of [['a-left', 'left'], ['a-right', 'right'], ['a-hazard', 'both'], ['d-left', 'left'], ['d-right', 'right']]) press(id, turn === v); draw();
}
const hush = on => { st.mute = on; keep(); snd.mute(on); press('a-snd', !on); press('d-snd', !on); again(); };
const hold = (el, set) => {                                                   // a pedal: works while it is held, by mouse, finger or keyboard
  const up = () => { el.classList.remove('dn'); set(0); }; el.addEventListener('pointerdown', e => { e.preventDefault(); try { el.setPointerCapture(e.pointerId); } catch {} el.classList.add('dn'); set(1); });
  for (const t of ['pointerup', 'pointercancel', 'lostpointercapture', 'blur']) el.addEventListener(t, up); el.addEventListener('contextmenu', e => e.preventDefault());
  el.addEventListener('keydown', e => { if (e.code === 'Space' || e.code === 'Enter') { e.preventDefault(); set(1); } }); el.addEventListener('keyup', up);
};
$('a-engine').onclick = () => ignite(!(me.on === 'run' || me.on === 'crank' || waiting)); hold($('a-gas'), v => { revs = v; if (v) { ignite(true); draw(); } });
for (const [id, k] of [['a-left', 'left'], ['a-right', 'right'], ['a-hazard', 'both'], ['d-left', 'left'], ['d-right', 'right']]) $(id).onclick = () => signal(k);
$('a-snd').onclick = $('d-snd').onclick = () => hush(!st.mute); press('a-snd', !st.mute); press('d-snd', !st.mute);

function apply() {
  const p = PAINT[st.paint], s = SKIN[st.skin], root = document.documentElement.style;
  root.setProperty('--sl', p[2]); root.setProperty('--sd', p[3]); $('n-paint').textContent = p[0].toLowerCase(); $('n-skin').textContent = s[0];
  if (!car) return;
  const m = car.mat; m.paint.color.set(p[1]); m.paint.metalness = p[4]; m.paint.roughness = p[5]; m.paint.clearcoat = p[6];
  m.leather2.color.set(s[1]); m.stitch.color.set(s[2]); m.rim_lip.color.set(st.wheel === 'r' ? '#c01218' : '#c4c5c6'); m.rim_lip.metalness = st.wheel === 'r' ? .25 : 1;
  for (const [k, o] of car.wheels) o.visible = (st.wheel === 'a') === (k === 'A');
  const on = st.lights; m.led_white.emissiveIntensity = on ? 3 : 0; m.ambient.emissiveIntensity = on ? 2.2 : 0;
  studio(p[2]); tone(); draw();
}
apply();

/* ---------- renderer ---------- */
let R, cam, orb, scene, pm, envRT, tween = null, asked = false, dirty = false, last = 0, world, qual = 1;
const MID = new T.Vector3(0, 1, -1.45);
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
  orb.addEventListener('start', () => { tween = null; }); world = new World(scene);
  new ResizeObserver(size).observe(stage); place('out');
  canvas.addEventListener('keydown', e => {
    if (mode === 'drive') return;
    const a = { ArrowLeft: [1, 0], ArrowRight: [-1, 0], ArrowUp: [0, 1], ArrowDown: [0, -1] }[e.key]; if (a) { e.preventDefault(); orb.rotateLeft(a[0] * .12); orb.rotateUp(a[1] * .08); draw(); }
    if (e.key === '+' || e.key === '=') zoomBy(.9); if (e.key === '-') zoomBy(1 / .9);
  });
  canvas.addEventListener('wheel', e => { if (mode === 'studio' && VIEW[view][4]) { e.preventDefault(); zoomBy(e.deltaY > 0 ? 1.06 : .94); } }, { passive: false });
  let dn = null; canvas.addEventListener('pointerdown', e => dn = [e.clientX, e.clientY, e.timeStamp]);
  canvas.addEventListener('pointerup', e => { if (dn && mode === 'studio' && Math.hypot(e.clientX - dn[0], e.clientY - dn[1]) < 6 && e.timeStamp - dn[2] < 500) tap(e); dn = null; });
  load().catch(e => { console.error(e); fail('Не удалось загрузить модель. Обновите страницу, чтобы попробовать ещё раз.'); });
}
const inside = () => !!VIEW[view][4];
let zoom = 1, expo = 1;
function lens() {
  if (mode === 'drive') return;                                               // same framing as the poster: the car always fits both ways
  const a = cam.aspect, t = Math.max(.2057, .3171 / a) / zoom; cam.fov = Math.min(inside() ? 88 : 75, 2 * Math.atan(t) * 180 / Math.PI); cam.updateProjectionMatrix(); draw();
}
function zoomBy(k) { if (inside()) { zoom = Math.min(1.4, Math.max(.3, zoom / k)); lens(); } else { cam.position.sub(orb.target).multiplyScalar(k).clampLength(orb.minDistance, orb.maxDistance).add(orb.target); draw(); } }
function size() { const w = stage.clientWidth, h = stage.clientHeight; if (!w || !h) return; R.setPixelRatio(Math.min(devicePixelRatio, w < 600 ? 1.75 : 2) * qual); R.setSize(w, h, false); cam.aspect = w / h; lens(); if (mode === 'drive') follow(0); paintFrame(); }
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
function draw() { dirty = true; again(); }
let gone = 0;                                                                    // time since the last frame, not shortened: the relay keeps its beat on a slow device too
function again() { if (!asked && R) { asked = true; requestAnimationFrame(tick); } }
function tick(now) {
  asked = false; gone = Math.min(.6, (now - last) / 1000 || .016); const dt = Math.min(.12, gone); last = now; let more = false, show = dirty; dirty = false;
  if (tween) { const w = tween; w.t = Math.min(1, w.t + dt / w.len); w.f(w.t); if (w.t >= 1) tween = null; more = show = true; }
  if (car) {
    for (const k in ang) {
      const a = ang[k], d = a.to - a.now; if (!d) continue; more = show = true; if (a.wait > 0) { a.wait -= dt; continue; }
      if (calm.matches) a.now = a.to; else if (a.to) a.now = Math.abs(d) < .15 ? a.to : a.now + d * (1 - Math.exp(-dt * 5.5));
      else { a.v += (k === 'tailgate' ? 190 : 270) * dt; a.now -= Math.sign(a.now) * Math.min(Math.abs(a.now), (35 + a.v) * dt); }     // a push, then it falls shut
      if (!a.to && !a.rang && Math.abs(a.now) <= (35 + a.v) * .09) { a.rang = true; heard(k, k === 'tailgate' ? 'gateClose' : 'doorClose', 1); }     // in the recordings the slam comes .09 s after the first touch car.piv[k].rotation.y = a.now * Math.PI / 180;
    }
    if (live(dt, now)) { more = true; show ||= mode === 'drive' || car.shown || inside(); }
  }
  if (spin && !tween && !inside()) { orb.rotateLeft(dt * -.28); more = show = true; }
  if (mode === 'studio') orb.update(); if (show || dirty) paintFrame(); if (more) again();
}
const camL = new T.Vector3();
function paintFrame() { if (!R || !scene) return; R.toneMappingExposure = expo; if (!car) return;
  car.rig.updateMatrixWorld(); car.rig.worldToLocal(camL.copy(cam.position)); const lamp = { head: st.lights ? 1 : 0, tail: Math.max(st.lights ? 1 : 0, car.stop ? 2.1 : 0), left: car.on.x, right: car.on.y };
  for (const g of car.glow) if (g.isSprite) { const u = g.userData, k = lamp[u.w]; g.visible = k > .02; if (!g.visible) continue; g.position.copy(camL).sub(u.p).normalize(); g.material.opacity = Math.min(1, u.k * k * Math.max(0, Math.min(1, u.n.dot(g.position) * 1.6))); g.position.multiplyScalar(.3).add(u.p); } else g.visible = st.lights && mode === 'studio';  // glare floats in front of the lamp and fades when the lamp looks away
  R.render(scene, cam); }

/* ---------- the car alive: engine, signals, springs, wheels ---------- */
const SIDE = { mid: { value: new T.Vector3(0, 1, -1.45) }, left: { value: new T.Vector3(1, 0, 0) }, turn: { value: new T.Vector2() } }, UP = new T.Vector3(0, 1, 0), RIM = new T.Vector3(0, .42, -.907).normalize();
const body = { pitch: 0, roll: 0, vp: 0, vr: 0 }, near = (a, b, r, dt) => a + (b - a) * (1 - Math.exp(-r * dt)); let rollF = 0, rollR = 0, dashAt = 0, slow = 0, frames = 0;
function live(dt, now) {                                                        // one step of time; false when nothing goes on
  const drv = mode === 'drive', busy = drv || me.on !== 'off' || turn || car.on.x + car.on.y > .02 || Math.abs(body.vp) + Math.abs(body.vr) > .002; if (!busy) { if (!car.idle) { car.idle = true; snd.frame({ rpm: 0, load: 0 }); paintDash(); } return false; } car.idle = false;
  const i = drv ? controls(dt) : { gas: revs, brake: 0, steer: 0, hand: false }, was = me.on, old = me.rpm, ev = step(me, { ...i, drive: drv && me.on === 'run' }, dt); if (me.on !== was) label();
  // while a whole recording of an engine plays, the tachometer follows it; driving off returns to the loops
  if (!drv && revs && me.on === 'run' && !me.gear) snd.blip(); if (drv && me.on === 'run' && (me.load > .3 && me.age > .4 || Math.abs(me.v) > 2)) snd.drop(); const led = snd.follow(!drv && revs > 0, dt); if (led && me.on === 'crank') Object.assign(me, { on: 'run', age: 0 }); if (led && me.on === 'run') me.rpm = near(old, led, 30, dt);
  // signals
  if (turn) {
    beat += gone; const on = beat % .68 < .34; if (on !== lit) { lit = on; snd.play(on ? 'tickOn' : 'tickOff', cabin() ? .7 : .4, { dry: true }); }
    const d = Math.atan2(Math.sin(me.h - since), Math.cos(me.h - since)); if (drv && turn !== 'both' && (turn === 'left' ? d : -d) > .6 && Math.abs(i.steer) < .1) signal(turn);      // switches itself off after the bend
  } else lit = false;
  const L = lit && turn !== 'right' ? 1 : 0, Q = lit && turn !== 'left' ? 1 : 0, o = car.on; o.set(near(o.x, L, 38, dt), near(o.y, Q, 38, dt)); SIDE.turn.value.copy(o).multiplyScalar(1.7);
  // springs of the body and the twist of the engine
  const buzz = calm.matches || me.on === 'off' ? 0 : me.on === 'crank' ? .0016 * Math.sin(now * .085) : me.on === 'run' ? .0004 * Math.sin(now * .068) * Math.max(0, 1 - me.rpm / 3000) : 0, twist = calm.matches || me.gear ? 0 : Math.max(-.004, Math.min(.009, (me.rpm - old) / dt * 1.1e-6));
  const p0 = body.pitch, r0 = body.roll; for (let n = 0; n < 4; n++) { const h = dt / 4; body.vp += ((-me.ax * .0034 - body.pitch) * 95 - body.vp * 11) * h; body.vr += ((me.ay * .0044 + twist - body.roll) * 95 - body.vr * 11) * h; body.pitch += body.vp * h; body.roll += body.vr * h; }
  const sp = car.sprung; sp.rotation.set(body.pitch, 0, body.roll + buzz); sp.position.set(0, .55, -1.45).applyEuler(sp.rotation).negate(); sp.position.y += .55; sp.position.z -= 1.45; car.shown = Math.abs(body.pitch - p0) + Math.abs(body.roll - r0) + Math.abs(buzz) * .5 > .00012 || turn || o.x + o.y > .02;
  if (drv) {
    const hit = world.step(me, dt), v = Math.hypot(me.v, me.w), q = cabin() ? 1 : .9; if (hit.bump) { snd.play('bump', Math.min(1, .35 + hit.bump / 14)); body.vp += .10; } if (hit.cone) snd.play('cone', Math.min(1, .25 + hit.cone / 18) * q, { rate: .9 + Math.random() * .25 });
    if (ev.shift > 0 && me.load > .5 && me.rpm > 3500) snd.play('pop', .2 * q);
    car.rig.rotation.y = me.h; car.rig.position.set(BASE * Math.sin(me.h), 0, BASE * Math.cos(me.h) - BASE); SIDE.mid.value.set(0, 1, -1.45).applyAxisAngle(UP, me.h).add(car.rig.position); SIDE.left.value.set(1, 0, 0).applyAxisAngle(UP, me.h);
    const t = Math.tan(me.steer), k = .827 / BASE, w = me.v * dt / RADIUS; rollF += w; rollR += i.hand && v > .5 ? 0 : w + (i.gas > .8 && me.v < 14 && me.skid > .08 ? 9 * dt : 0);
    for (const [n, hub] of Object.entries(car.hub)) if (n[0] === 'F') hub.quaternion.setFromAxisAngle(UP, Math.atan(t / (1 + (n[1] === 'L' ? -t : t) * k))).multiply(hub.userData.q); for (const [n, s] of Object.entries(car.spin)) s.rotation.x = (n[0] === 'F' ? rollF : rollR) * (n[1] === 'L' ? 1 : -1);     // the right hubs are turned by half a circle
    car.rim.quaternion.setFromAxisAngle(RIM, me.steer * 14.5);
    car.stop = me.brake > .05 && me.on === 'run'; const u = world.u, dk = world.dark; u.uLamp.value.set(st.lights ? dk ? .95 : .10 : 0, car.stop ? dk ? .55 : .3 : st.lights ? dk ? .16 : .04 : 0, dk ? .8 : .45); u.uTurn.value.copy(o); follow(dt); hud();
    // a slow device gets fewer pixels instead of fewer frames
    slow += dt; if (++frames === 40) { if (slow / 40 > .031 && qual > .5 && !window.g63.fixed) { qual = Math.max(.5, qual * .8); size(); } slow = frames = 0; }
  } else car.stop = false;
  red(); if (now - dashAt > (cabin() ? 40 : 500)) { dashAt = now; paintDash(); }
  snd.frame({ rpm: me.rpm, load: me.load, on: me.on, speed: Math.hypot(me.v, me.w), skid: me.skid, near: close(), shut: cabin() ? 1 - .3 * Math.min(2, Object.values(ang).filter(a => a.now).length) : 0 }); return true;
}
function red() { const m = car.mat.led_red, on = car.stop ? 5 : st.lights ? 1.5 : .04; if (m.emissiveIntensity === on) return; m.emissiveIntensity = on; m.color.set(on > 1 ? '#e01010' : '#5c0508'); }
const gear = () => me.gear < 0 ? 'R' : me.gear === 0 ? 'P' : 'D' + me.gear;
function paintDash() { dials.draw({ kmh: Math.abs(me.v) * 3.6, rpm: me.rpm, gear: gear(), left: lit && turn !== 'right', right: lit && turn !== 'left', boost: me.on === 'run' ? me.boost * 1.3 * me.load : 0, on: me.on !== 'off' }); car.dash.needsUpdate = true; if (inside()) dirty = true; }
function tone() {                                                             // the world takes the colour of the page
  const t = document.documentElement.dataset.theme, dark = t ? t === 'dark' : matchMedia('(prefers-color-scheme:dark)').matches; world?.theme(PAINT[st.paint][dark ? 3 : 2], dark); if (car) { red(); draw(); }
}
matchMedia('(prefers-color-scheme:dark)').addEventListener('change', tone); new MutationObserver(tone).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });

/* ---------- driving ---------- */
const cams = ['chase', 'cabin', 'wheel'], keys = new Set(), pad = { gas: 0, brake: 0, steer: 0, hand: 0 }, look = { x: 0, y: 0, t: 0, id: null }, feet = { gas: 0, brake: 0 }; let camNo = 0, camH = 0;
const KEY = { KeyW: 'gas', ArrowUp: 'gas', KeyS: 'brake', ArrowDown: 'brake', KeyA: 'left', ArrowLeft: 'left', KeyD: 'right', ArrowRight: 'right', Space: 'hand' }, TAP = { KeyQ: () => signal('left'), KeyE: () => signal('right'), KeyF: () => signal('both'), KeyC: () => nextCam(), KeyL: () => flip(), KeyM: () => hush(!st.mute), Escape: () => leave() };
function controls(dt) {
  const k = n => keys.has(n) ? 1 : 0; feet.gas = near(feet.gas, Math.max(pad.gas, k('gas')), 9, dt); feet.brake = near(feet.brake, Math.max(pad.brake, k('brake')), 12, dt); const c = v => v < .02 ? 0 : v > .98 ? 1 : v;
  return { gas: c(feet.gas), brake: c(feet.brake), steer: Math.max(-1, Math.min(1, k('left') - k('right') + pad.steer)), hand: !!(pad.hand || k('hand')) };
}
const nextCam = () => { camNo = (camNo + 1) % cams.length; look.x = look.y = 0; camH = me.h; follow(0); draw(); };
const v1 = new T.Vector3(), v2 = new T.Vector3();
function follow(dt) {                                                           // three cameras: behind the car, driver, front wheel
  const a = cam.aspect, wide = (deg, h) => Math.max(deg, Math.min(78, 2 * Math.atan(Math.tan(h * Math.PI / 360) / a) * 180 / Math.PI)), v = Math.abs(me.v), k = cams[camNo]; expo = k === 'cabin' ? 1.3 : 1;
  if (look.id === null && (look.t += dt) > 1.6 && v > 2) { look.x = near(look.x, 0, 3, dt); look.y = near(look.y, 0, 3, dt); }
  if (k === 'chase') {
    camH += Math.atan2(Math.sin(me.h - camH), Math.cos(me.h - camH)) * (1 - Math.exp(-dt * 3.4)); const h = camH + look.x, e = Math.min(1.3, Math.max(.03, .17 + look.y)), d = (a < 1 ? 8.8 : 7.6) + (calm.matches ? 0 : Math.min(1.8, v * .035)) + me.ax * (calm.matches ? 0 : .06);
    car.rig.localToWorld(v1.set(0, 1.12, -1.35)); cam.position.set(v1.x - Math.sin(h) * Math.cos(e) * d, v1.y + Math.sin(e) * d, v1.z - Math.cos(h) * Math.cos(e) * d); cam.near = .2; cam.fov = wide(36, 30) + (calm.matches ? 0 : Math.min(7, v * .11));
  } else if (k === 'cabin') {
    car.rig.localToWorld(cam.position.set(.38, 1.46, -1.62)); const h = me.h + look.x, e = -.11 - look.y; v1.set(Math.sin(h) * Math.cos(e), Math.sin(e), Math.cos(h) * Math.cos(e)).add(cam.position); cam.near = .03; cam.fov = wide(56, 48);
  } else { v2.set(a < 1 ? .72 : 1.0, .55, a < 1 ? .3 : .9).sub(v1.set(a < 1 ? 2.35 : 2.05, .72, -2.5)).applyAxisAngle(UP, look.x); car.rig.localToWorld(cam.position.copy(v1)); v2.y -= look.y * 2; v1.add(v2); car.rig.localToWorld(v1); cam.near = .1; cam.fov = wide(44, 40); }
  cam.far = 700; cam.lookAt(v1); cam.updateProjectionMatrix(); cam.updateMatrixWorld();
}
let seen = ''; function hud() {
  const kmh = Math.round(Math.abs(me.v) * 3.6), g = gear(), s = kmh + g; if (s !== seen) { seen = s; $('d-v').textContent = kmh; $('d-g').textContent = g; }
  if (Math.abs(me.v) > 6) stage.classList.add('knows');
  $('d-rpm').style.transform = `scaleX(${Math.min(1, me.rpm / 7000).toFixed(3)})`; $('d-rpm').classList.toggle('hot', me.rpm > 6400); $('d-left').classList.toggle('lit', lit && turn !== 'right'); $('d-right').classList.toggle('lit', lit && turn !== 'left');
}
function park() { Object.assign(me, { x: -3.6, z: 18, h: 0, v: 0, w: 0, yaw: 0, steer: 0, ax: 0, ay: 0, skid: 0, brake: 0, gear: 0, still: 0 }); Object.assign(pad, { gas: 0, brake: 0, steer: 0, hand: 0 }); keys.clear(); feet.gas = feet.brake = 0; }
function ride() {
  if (!car || mode === 'drive') return; snd.wake(); mode = 'drive'; tween = null; spin = false; press('a-spin', false); revs = 0; orb.enabled = false; Object.keys(DOORS).forEach((d, i) => swing(d, false, i * .08));
  park(); camNo = 0; camH = 0; look.x = look.y = 0; qual = 1; slow = frames = 0; world.reset(); world.show(true); stage.classList.remove('knows'); tone(); document.querySelector('main').classList.add('drive'); stage.dataset.v = 'drive'; canvas.setAttribute('aria-label', 'Поездка. W и S газ и тормоз, A и D руль, пробел ручник'); seen = ''; hud(); size(); canvas.focus({ preventScroll: true });
  snd.play('lock', .8); ignite(true); draw();
}
function leave() {
  if (mode !== 'drive') return; mode = 'studio'; park(); me.x = me.z = 0; rollF = rollR = 0; body.pitch = body.roll = body.vp = body.vr = 0; car.stop = false; car.rig.position.set(0, 0, 0); car.rig.rotation.y = 0; SIDE.mid.value.set(0, 1, -1.45); SIDE.left.value.set(1, 0, 0); car.rim.quaternion.identity();
  for (const h of Object.values(car.hub)) h.quaternion.copy(h.userData.q); for (const s of Object.values(car.spin)) s.rotation.x = 0; world.show(false); document.querySelector('main').classList.remove('drive'); canvas.setAttribute('aria-label', 'Машина. Стрелки вращают, плюс и минус приближают');
  orb.enabled = true; cam.near = .03; cam.far = 80; qual = 1; place('out'); for (const v in VIEW) press('v-' + v, v === 'out'); red(); size(); $('go').focus({ preventScroll: true }); draw();
}
$('go').onclick = ride; $('d-exit').onclick = leave; $('d-cam').onclick = nextCam;
$('hud').addEventListener('click', e => { if (e.detail && mode === 'drive') canvas.focus({ preventScroll: true }); });         // the space bar stays the hand brake after a click
addEventListener('keydown', e => {
  if (mode !== 'drive' || e.ctrlKey || e.metaKey || e.altKey) return; const k = KEY[e.code], onButton = e.target.closest?.('button'); if (e.code === 'Space' && onButton) return;
  if (k) { e.preventDefault(); keys.add(k); snd.wake(); } else if (TAP[e.code] && !e.repeat) { e.preventDefault(); TAP[e.code](); }
});
addEventListener('keyup', e => { if (KEY[e.code]) keys.delete(KEY[e.code]); }); const drop = () => { keys.clear(); pad.gas = pad.brake = pad.steer = pad.hand = revs = 0; }; addEventListener('blur', drop);
document.addEventListener('visibilitychange', () => { drop(); snd.sleep(document.hidden || st.mute); last = performance.now(); if (!document.hidden) again(); });
hold($('d-gas'), v => { pad.gas = v; }); hold($('d-brake'), v => { pad.brake = v; }); hold($('d-hand'), v => { pad.hand = v; });
{
  const el = $('d-steer'), knob = el.firstElementChild; let id = null; const set = v => { pad.steer = -v; knob.style.transform = `translateX(${v * (el.clientWidth - knob.offsetWidth) / 2}px)`; };
  const at = e => { const b = el.getBoundingClientRect(), v = (e.clientX - b.left - b.width / 2) / (b.width / 2 - knob.offsetWidth * .5); set(Math.sign(v) * Math.min(1, Math.abs(v)) ** 1.35); };
  el.addEventListener('pointerdown', e => { e.preventDefault(); id = e.pointerId; try { el.setPointerCapture(id); } catch {} at(e); }); el.addEventListener('pointermove', e => { if (e.pointerId === id) at(e); });
  for (const t of ['pointerup', 'pointercancel', 'lostpointercapture']) el.addEventListener(t, e => { if (e.pointerId === id) { id = null; set(0); } }); el.addEventListener('contextmenu', e => e.preventDefault());
}
let from = null; canvas.addEventListener('pointerdown', e => { if (mode === 'drive' && look.id === null) { look.id = e.pointerId; from = [e.clientX, e.clientY, look.x, look.y]; try { canvas.setPointerCapture(e.pointerId); } catch {} } });
canvas.addEventListener('pointermove', e => { if (mode === 'drive' && e.pointerId === look.id) { const k = cabin() ? .0045 : -.007; look.x = from[2] + (e.clientX - from[0]) * k; look.y = Math.max(-1, Math.min(1, from[3] + (e.clientY - from[1]) * .004)); } });
for (const t of ['pointerup', 'pointercancel']) canvas.addEventListener(t, e => { if (e.pointerId === look.id) { look.id = null; look.t = 0; } });

/* ---------- model ---------- */
async function bytes(name, say) {
  const r = await fetch(name); if (!r.ok) throw Error(name + ' ' + r.status); if (!r.body) return new Uint8Array(await r.arrayBuffer());
  const rd = r.body.getReader(), parts = []; let n = 0; for (;;) { const { done, value } = await rd.read(); if (done) break; parts.push(value); n += value.length; say(n, SIZE[name]); }
  const a = new Uint8Array(n); let o = 0; for (const p of parts) { a.set(p, o); o += p.length; } return a;
}
const mb = n => (n / 1e6).toFixed(1).replace('.', ',');

function patch(m, ao) {
  const clear = /^(glass|lens)/.test(m.name), amber = /amber/.test(m.name); if (!ao && !clear && !amber) return;
  if (clear) { Object.assign(m, { transparent: true, depthWrite: false, blending: T.CustomBlending, blendSrc: T.OneFactor, blendDst: T.OneMinusSrcAlphaFactor, blendEquation: T.AddEquation, side: m.name === 'lens_red' ? T.DoubleSide : T.FrontSide }); }
  m.customProgramCacheKey = () => (ao ? 'ao' : '') + (clear ? 'clear' : '') + (amber ? 'amber' : '');
  m.onBeforeCompile = s => {
    if (clear || amber) { Object.assign(s.uniforms, { uMid: SIDE.mid, uLeft: SIDE.left, uTurn: SIDE.turn }); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nuniform vec3 uMid,uLeft; uniform vec2 uTurn; varying float vTurn;'); }
    if (amber) {                                                                // turn signals: one material, the side is told by the position
      s.vertexShader = s.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\nvTurn=dot((modelMatrix*vec4(position,1.)).xyz-uMid,uLeft)>0.?uTurn.x:uTurn.y;');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vTurn;').replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ntotalEmissiveRadiance+=vec3(1.,.20,.0)*vTurn; diffuseColor.rgb*=1.-.28*vTurn;');
    }
    if (ao) {                                                                   // baked occlusion of the vertices darkens the light of the studio
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute float _ao; varying float vAo;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvAo=_ao;');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vAo;').replace('#include <aomap_fragment>', `float ao=mix(.10,1.,clamp(vAo,0.,1.)); reflectedLight.indirectDiffuse*=ao; reflectedLight.directDiffuse*=vAo*vAo; reflectedLight.directSpecular*=vAo*vAo;
        reflectedLight.indirectSpecular*=computeSpecularOcclusion(saturate(dot(geometryNormal,geometryViewDir)),ao,material.roughness);
        #ifdef USE_CLEARCOAT
        clearcoatSpecularIndirect*=mix(ao,1.,.25); clearcoatSpecularDirect*=vAo*vAo;
        #endif`);
    }
    if (clear) {                                                                // the inner faces of the glass look into the dark cabin, so they mirror little of the studio
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying float vOut;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvOut=step(0.,dot(mat3(modelMatrix)*normal,(modelMatrix*vec4(position,1.)).xyz-uMid));');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vOut;').replace('#include <opaque_fragment>', 'totalSpecular*=mix(.12,1.,vOut); float kr=max(totalSpecular.r,max(totalSpecular.g,totalSpecular.b)); gl_FragColor=vec4(totalDiffuse*diffuseColor.a+totalSpecular+totalEmissiveRadiance, min(1.,diffuseColor.a+kr*.6));').replace('#include <colorspace_fragment>', '#include <colorspace_fragment>\n gl_FragColor.a=min(1.,max(gl_FragColor.a,max(gl_FragColor.r,max(gl_FragColor.g,gl_FragColor.b))));'); }
  };
}
function glowTex(stops) { const c = document.createElement('canvas'); c.width = c.height = 128; const x = c.getContext('2d'), g = x.createRadialGradient(64, 64, 0, 64, 64, 64); stops.forEach((a, i) => g.addColorStop(i / (stops.length - 1), `rgba(255,255,255,${a})`)); x.fillStyle = g; x.fillRect(0, 0, 128, 128); return new T.CanvasTexture(c); }

async function load() {
  const data = await bytes('viewer.glb', (n, all) => { $('txt').textContent = `Загружаю модель: ${mb(n)} из ${mb(all)} МБ`; $('bar').style.setProperty('--p', Math.min(100, n / all * 100) + '%'); });
  $('txt').textContent = 'Собираю машину'; await new Promise(r => setTimeout(r, 30));
  const cib = self.createImageBitmap; self.createImageBitmap = undefined;       // the page may not fetch blob: links, plain images are allowed
  let g; try { g = await new GLTFLoader().parseAsync(data.buffer, ''); } finally { self.createImageBitmap = cib; }
  const c = { mat: {}, wheels: [], piv: {}, glow: [], hub: {}, spin: {}, root: g.scene, rig: new T.Group(), sprung: new T.Group(), on: new T.Vector2(), stop: false, idle: true }, seen = new Set();
  g.scene.traverse(o => {
    if (/^wheel[AB]_/.test(o.name)) c.wheels.push([o.name[5], o]); if (o.name in DOORS) c.piv[o.name] = o; if (/^(hub|spin)_..$/.test(o.name)) { c[o.name.split('_')[0]][o.name.slice(-2)] = o; o.userData.q = o.quaternion.clone(); } if (o.name === 'steering') c.rim = o;
    if (o.isMesh) { const m = o.material; c.mat[m.name] = m; m.fog = false; if (!seen.has(m)) { seen.add(m); patch(m, !!o.geometry.attributes._ao); } if (/^(glass|lens)/.test(m.name)) o.renderOrder = m.name === 'glass_tint' ? 2 : 3; }
  });
  c.mat.tyre.color.set('#2b2c2e'); c.mat.rim_dark.color.set('#44464a'); c.mat.glass.opacity = .1; c.mat.lens.opacity = .06; c.mat.glass_tint.opacity = .7;
  scene.add(c.rig); c.rig.add(g.scene); const own = g.scene.getObjectByName('body'); own.parent.add(c.sprung); for (const o of [own, c.rim, ...Object.values(c.piv)]) c.sprung.add(o);     // what stands on the springs
  c.dash = c.mat.dials.emissiveMap; c.dash.image = dials.canvas; c.dash.needsUpdate = true;
  const key = new T.DirectionalLight('#fff', 1.1); key.position.set(-4, 7, 5); scene.add(key);
  const tl = await new T.TextureLoader().loadAsync('shadow.png'), sh = new T.Mesh(new T.PlaneGeometry(8, 9.4), new T.MeshBasicMaterial({ map: tl, color: 0, transparent: true, depthWrite: false, toneMapped: false, fog: false, opacity: .82 }));
  sh.rotation.x = -Math.PI / 2; sh.position.set(0, .002, -1.5); sh.renderOrder = -1; c.rig.add(sh);
  const pool = glowTex([1, .93, .75, .5, .27, .1, 0]), add = { map: glowTex([1, .42, .2, .1, .04, 0]), transparent: true, depthWrite: false, toneMapped: false, fog: false, blending: T.CustomBlending, blendSrc: T.SrcAlphaFactor, blendDst: T.OneFactor, blendSrcAlpha: T.ZeroFactor, blendDstAlpha: T.OneFactor };
  for (const x of [-1, 1]) {
    const a = new T.Sprite(new T.SpriteMaterial({ ...add, color: '#dfeaff' })); a.userData = { w: 'head', p: new T.Vector3(x * .645, .906, .68), n: new T.Vector3(x * .25, 0, 1).normalize(), k: .42 }; a.scale.setScalar(.7);
    const b = new T.Sprite(new T.SpriteMaterial({ ...add, color: '#ff2415' })); b.userData = { w: 'tail', p: new T.Vector3(x * .735, .763, -3.76), n: new T.Vector3(x * .25, 0, -1).normalize(), k: .34 }; b.scale.set(.75, .5, 1);
    const p = new T.Mesh(new T.PlaneGeometry(2.6, 5.2), new T.MeshBasicMaterial({ ...add, map: pool, color: '#dbe6ff', opacity: .15 })); p.rotation.x = -Math.PI / 2; p.position.set(x * .75, .006, 3.4); c.glow.push(a, b, p); c.rig.add(a, b, p);
    for (const [y, z, n, k, s] of [[1.13, .47, [x * .5, .25, 1], 1, .6], [.763, -3.76, [x * .4, 0, -1], .8, .6]]) { const t = new T.Sprite(new T.SpriteMaterial({ map: add.map, color: '#ff7a08', transparent: true, depthWrite: false, toneMapped: false, fog: false })); t.userData = { w: x > 0 ? 'left' : 'right', p: new T.Vector3(x * (z > 0 ? .712 : .775), y, z), n: new T.Vector3(...n).normalize(), k }; t.scale.setScalar(s); c.glow.push(t); c.rig.add(t); }
  }
  car = c; window.g63 = { scene, cam, orb, go, place, swing, st, apply, ang, me, snd, world, car, ride, leave, signal, ignite, nextCam, keys, pad, body, fixed: false, get mode() { return mode; }, get turn() { return turn; } }; paintDash(); apply(); size();
  if (R.compileAsync) await R.compileAsync(scene, cam); paintFrame(); stage.classList.add('on'); for (const id of ['go', 'a-engine', 'a-gas']) $(id).disabled = false; draw(); setTimeout(() => snd.cook(), 400);
}

const ray = new T.Raycaster(), box = new T.Box3();
function tap(e) {
  if (!car) return; const r = canvas.getBoundingClientRect(); ray.setFromCamera(new T.Vector2((e.clientX - r.left) / r.width * 2 - 1, 1 - (e.clientY - r.top) / r.height * 2), cam);
  if (!Object.values(car.piv).some(p => ray.ray.intersectsBox(box.setFromObject(p)))) return;                         // cheap test first
  const vis = []; car.root.traverseVisible(o => o.isMesh && vis.push(o)); let o = ray.intersectObjects(vis, false)[0]?.object; while (o && !(o.name in DOORS)) o = o.parent; if (o) { snd.wake(); swing(o.name, !ang[o.name].to); }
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
