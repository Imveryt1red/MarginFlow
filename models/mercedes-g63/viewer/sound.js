// Every sound of the car is computed here from formulas, there are no recordings.
// The first half is pure maths (also used by ../src/sounds.mjs to write WAV files), the class at the end plays it in the browser.

const TAU = Math.PI * 2;
export const rng = seed => () => { seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
const gauss = r => Math.sqrt(-2 * Math.log(1 - r())) * Math.cos(TAU * r());

/* ---------- small filters, all run in place ---------- */
function biquad(x, sr, type, f, q = .707, db = 0) {
  const w = TAU * Math.min(f, sr * .45) / sr, c = Math.cos(w), al = Math.sin(w) / 2 / q, A = 10 ** (db / 40); let b0, b1, b2, a0, a1, a2;
  if (type === 'lp') { b1 = 1 - c; b0 = b2 = b1 / 2; a0 = 1 + al; a1 = -2 * c; a2 = 1 - al; }
  else if (type === 'hp') { b1 = -1 - c; b0 = b2 = -b1 / 2; a0 = 1 + al; a1 = -2 * c; a2 = 1 - al; }
  else if (type === 'bp') { b0 = al; b1 = 0; b2 = -al; a0 = 1 + al; a1 = -2 * c; a2 = 1 - al; }
  else { b0 = 1 + al * A; b1 = -2 * c; b2 = 1 - al * A; a0 = 1 + al / A; a1 = -2 * c; a2 = 1 - al / A; }     // peak
  b0 /= a0; b1 /= a0; b2 /= a0; a1 /= a0; a2 /= a0; let x1 = 0, x2 = 0, y1 = 0, y2 = 0;
  for (let i = 0; i < x.length; i++) { const v = x[i], y = b0 * v + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2; x2 = x1; x1 = v; y2 = y1; y1 = y; x[i] = y; }
  return x;
}
function pipe(x, delay, back) { let lp = 0; for (let i = delay; i < x.length; i++) { lp += (x[i - delay] - lp) * .45; x[i] -= back * lp; } return x; }      // open exhaust pipe: the wave returns inverted
const twice = x => { const y = new Float32Array(x.length * 2); y.set(x); y.set(x, x.length); return y; };                                                        // a second lap settles the filters, so the loop has no seam
function level(chs, rms, peak = .97) {
  let e = 0, n = 0; for (const c of chs) for (const v of c) { e += v * v; n++; } const g = rms / Math.sqrt(e / n + 1e-20);
  for (const c of chs) for (let i = 0; i < c.length; i++) c[i] = peak * Math.tanh(c[i] * g / peak); return chs;
}

/* ---------- engine: cross-plane V8, one loop for one speed and one load ---------- */
export const RPM = [650, 1000, 1500, 2200, 3100, 4200, 5500, 6900];
const BANK = [0, 1, 0, 0, 1, 0, 1, 1];                                          // firing order 1-5-4-2-6-3-7-8: the sides fire unevenly, that makes the burble
const CYL = [1, .88, 1.1, .94, 1.05, .9, 1.12, .97], LATE = [0, .5, .9, .2, .7, 1.1, .35, .8];     // cylinders differ in strength and in the way to the turbine, ms
export function engineLoop(rpm, load, sr = 44100) {
  const r = rng(rpm * 7 + (load > .5 ? 1 : 0)), cycles = Math.max(10, Math.round(2.1 * rpm / 120)), N = Math.round(cycles * 120 / rpm * sr), perDeg = N / (cycles * 720), hi = Math.min(1, rpm / 6500), idle = Math.max(0, 1 - (rpm - 650) / 900);
  const bank = [new Float32Array(N), new Float32Array(N)], hiss = [new Float32Array(N), new Float32Array(N)], tick = new Float32Array(N);
  const rise = perDeg * (load > .5 ? 7 : 10) * .5 + sr * .00022, jt = 1.5 + idle * 1.8, ja = (load > .5 ? .10 : .15) + idle * .04;
  for (let c = 0; c < cycles; c++) for (let k = 0; k < 8; k++) {
    const b = BANK[k], amp = CYL[k] * (1 + ja * gauss(r)), at = Math.round((c * 720 + k * 90 + jt * gauss(r)) * perDeg + LATE[k] * sr / 1000 + N) % N, len = Math.round(perDeg * 230);
    for (let i = 0; i < len; i++) {
      const u = i / rise, blow = u * Math.exp(1 - u), push = Math.sin(Math.PI * i / len), j = (at + i) % N;
      bank[b][j] += amp * (blow + (load > .5 ? .30 : .16) * push); hiss[b][j] += amp * (Math.exp(-i / (perDeg * 34)) * Math.min(1, u) + .18 * push);
    }
    for (let i = 0; i < 90; i++) tick[(at + 400 + i) % N] += Math.exp(-i / 14) * (r() * 2 - 1) * (.6 + r());                                                     // injectors and valves
  }
  const noise = [0, 1].map(() => { const n = new Float32Array(N); for (let i = 0; i < N; i++) n[i] = gauss(r); return n; });
  const side = bank.map((x, b) => {
    const y = new Float32Array(N); let p = x[N - 1]; const air = load > .5 ? .34 + .30 * hi : .24 + .14 * hi;
    for (let i = 0; i < N; i++) { y[i] = (x[i] - p) * rise * .9 + x[i] * .35 + noise[b][i] * hiss[b][i] * air; p = x[i]; }
    return pipe(biquad(twice(y), sr, 'lp', 900 + 2600 * hi * (load > .5 ? 1 : .6), .6), Math.round(sr * (b ? .0112 : .0101)), .5);
  });
  const M = N * 2, out = [0, 1].map(s => {
    const a = side[s], o = side[1 - s], d = Math.round(sr * .0013), y = new Float32Array(M); for (let i = 0; i < M; i++) y[i] = a[i] + .55 * o[(i - d + M) % M];
    biquad(y, sr, 'hp', 30); biquad(y, sr, 'pk', 72, 1.1, 5); biquad(y, sr, 'pk', 138, 1.4, 4); biquad(y, sr, 'pk', 265, 1.6, load > .5 ? 5 : 2); biquad(y, sr, 'pk', 390, 2, -4); biquad(y, sr, 'pk', 640, 1.1, load > .5 ? 1 + 1.5 * hi : -1); biquad(y, sr, 'pk', 1150, .8, -4); biquad(y, sr, 'pk', 3200, .7, load > .5 ? 6 : 4);
    return y;
  });
  let e = 0; for (let i = N; i < M; i++) e += out[0][i] ** 2; const g = (load > .5 ? 1.5 : .9) / Math.sqrt(e / N);
  const wash = twice(noise[0]), ticks = twice(tick); biquad(wash, sr, 'bp', 1500 + 2200 * hi, .35); biquad(ticks, sr, 'bp', 4600, .8);
  const res = out.map((y, s) => {
    for (let i = 0; i < M; i++) y[i] = Math.tanh(y[i] * g + .12) - .12;                                                                                          // steep wave fronts rasp
    biquad(y, sr, 'lp', (load > .5 ? 3400 : 2100) + 4200 * hi, .5); biquad(y, sr, 'hp', 28);
    const w = (load > .5 ? .10 : .055) + .09 * hi, t = .16 * idle + .04; for (let i = 0; i < M; i++) y[i] += wash[(i + s * 977) % M] * w + ticks[i] * t; return y.slice(N);
  });
  return level(res, .2);
}
// two neighbouring speeds and two loads are mixed; every loop starts at the same crank angle, so they stay in step
export function weights(rpm, load) {
  const w = new Float32Array(RPM.length * 2); let i = 0; while (i < RPM.length - 2 && rpm > RPM[i + 1]) i++;
  const f = Math.min(1, Math.max(0, Math.log(rpm / RPM[i]) / Math.log(RPM[i + 1] / RPM[i]))), on = Math.min(1, Math.max(0, load)), up = Math.sqrt(on), dn = Math.sqrt(1 - on);
  w[i * 2] = (1 - f) * dn; w[i * 2 + 1] = (1 - f) * up; w[i * 2 + 2] = f * dn; w[i * 2 + 3] = f * up; return w;
}
export const loud = (rpm, load) => (.30 + .62 * Math.min(1.05, rpm / 6500) ** .8) * (.5 + .5 * load) * Math.min(1, rpm / 420) ** 1.5;

/* ---------- single sounds ---------- */
function clip(sr, dur, parts, seed = 1) {                                       // parts: ring [t, amp, decay, freq, freq end] and dust [t, amp, decay, band, q, attack]
  const y = new Float32Array(Math.round(sr * dur)), r = rng(seed);
  for (const [t, a, d, f, f1 = f] of parts.ring || []) { let ph = r() * .6, n0 = Math.round(t * sr); for (let i = n0; i < y.length; i++) { const s = (i - n0) / sr, e = Math.exp(-s / d); if (e < 1e-4) break; ph += TAU * (f1 + (f - f1) * Math.exp(-s / d * 2)) / sr; y[i] += a * e * Math.min(1, s * 2500) * Math.sin(ph); } }
  for (const [t, a, d, f, q = .7, at = .0005] of parts.dust || []) { const n0 = Math.round(t * sr), z = new Float32Array(Math.min(y.length - n0, Math.round(sr * (at + d * 9)))); for (let i = 0; i < z.length; i++) { const s = i / sr; z[i] = gauss(r) * Math.min(1, s / at) * Math.exp(-Math.max(0, s - at) / d); } biquad(z, sr, 'bp', f, q); for (let i = 0; i < z.length; i++) y[n0 + i] += z[i] * a * 2; }
  return y;
}
const peak = (y, p) => { let m = 0; for (const v of y) m = Math.max(m, Math.abs(v)); for (let i = 0; i < y.length; i++) y[i] *= p / m; const n = Math.min(400, y.length >> 2); for (let i = 0; i < n; i++) y[y.length - 1 - i] *= i / n; return [y]; };
const latch = (t, a, k = 1) => ({ ring: [[t, .30 * a, .016, 940 * k], [t, .34 * a, .013, 1720 * k], [t + .001, .28 * a, .010, 2680 * k], [t + .001, .16 * a, .007, 3950 * k], [t, .10 * a, .005, 5300 * k]], dust: [[t, .50 * a, .006, 2900 * k, .6], [t, .22 * a, .012, 900 * k, .8]] });
const all = (...p) => ({ ring: p.flatMap(q => q.ring || []), dust: p.flatMap(q => q.dust || []) });
export const FX = {
  doorOpen: sr => peak(clip(sr, .55, all(latch(0, .28, 1.35), latch(.052, .85, .92), { ring: [[.054, .5, .030, 172, 150], [.054, .25, .024, 330]], dust: [[.10, .05, .10, 420, .7, .08], [.054, .25, .02, 500, .7]] }), 11), .5),
  doorClose: sr => peak(clip(sr, .75, all(latch(0, .8, 1), latch(.036, .62, 1.09), { ring: [[.006, 1.0, .060, 112, 72], [.006, .85, .050, 158, 140], [.008, .60, .042, 233], [.008, .42, .034, 356], [.010, .24, .028, 540]], dust: [[.004, 1.1, .024, 320, .6], [.012, .16, .085, 700, .5]] }), 12), .9),
  gateClose: sr => peak(clip(sr, .95, all(latch(0, .7, .82), latch(.047, .7, .9), { ring: [[.006, 1.2, .085, 92, 56], [.006, .95, .070, 124, 112], [.008, .65, .060, 188], [.009, .45, .050, 301], [.012, .26, .080, 437], [.03, .08, .11, 1310]], dust: [[.004, .8, .032, 210, .6], [.012, .22, .12, 520, .5]] }), 13), .95),
  lock: sr => peak(clip(sr, .3, all(latch(0, .7, 1.1), latch(.017, .5, .97), latch(.030, .55, 1.2), { ring: [[.002, .5, .022, 190, 160], [.031, .35, .02, 220]] }), 14), .5),
  tickOn: sr => peak(clip(sr, .08, { ring: [[0, .5, .0045, 1880], [0, .35, .003, 3350], [0, .3, .009, 640]], dust: [[0, .4, .0022, 4200, .7]] }, 15), .30),
  tickOff: sr => peak(clip(sr, .08, { ring: [[0, .5, .0045, 1500], [0, .3, .003, 2720], [0, .3, .010, 520]], dust: [[0, .3, .0022, 3300, .7]] }, 16), .24),
  cone: sr => peak(clip(sr, .35, { ring: [[0, .8, .035, 210, 150], [0, .4, .028, 430], [.001, .2, .02, 760], [.07, .25, .03, 240]], dust: [[0, .5, .012, 800, .6], [.07, .25, .02, 900, .6], [.13, .12, .02, 1000, .6]] }, 17), .6),
  ...Object.fromEntries([1, 2, 3, 4].map(k => ['pop' + k, sr => { const r = rng(50 + k), f = 130 + r() * 70; return peak(clip(sr, .3, { ring: [[0, .9, .026, f * 1.6, f], [0, .5, .018, f * 2.7]], dust: [[0, 1.3, .010, 520 + r() * 500, .5], [.004, .6, .035, 280, .6], [0, .5, .005, 2200, .6]] }, 20 + k), .8); }])),
  stop: sr => peak(clip(sr, .8, { ring: [0, .085, .185, .31, .47].map((t, i) => [t, .8 - i * .15, .04, 60 - i * 5, 38]), dust: [[.0, .10, .25, 300, .5]] }, 18), .4),
  starter(sr) {                                                                 // the pinion whines against the ring gear and slows down at every compression
    const T = .92, y = new Float32Array(Math.round(sr * T)), r = rng(19); let ph = 0, chuff = 0; const br = new Float32Array(y.length), low = new Float32Array(y.length);
    for (let i = 0; i < y.length; i++) { const t = i / sr, run = Math.min(1, Math.max(0, (t - .05) / .07)) * Math.min(1, Math.max(0, (T - t) / .10)), sq = Math.abs(Math.sin(Math.PI * 15.5 * t)) ** .7, f = 545 * (.80 + .24 * sq) * (.55 + .45 * Math.min(1, (t - .03) / .12)); ph += TAU * f / sr; const e = run * (.55 + .45 * sq); y[i] = e * (.30 * Math.sin(ph) + .24 * Math.sin(2 * ph + .4) + .16 * Math.sin(3 * ph + 1) + .10 * Math.sin(5 * ph)); br[i] = gauss(r) * e; chuff = (1 - sq) ** 2; low[i] = gauss(r) * run * chuff + run * chuff * .5; }
    biquad(br, sr, 'bp', 2600, .5); biquad(low, sr, 'lp', 170, .8); const k = clip(sr, T, all(latch(.0, .5, .8), latch(T - .09, .3, .9), { ring: [[.03, .5, .03, 120, 90]] }), 9); biquad(y, sr, 'lp', 3800); for (let i = 0; i < y.length; i++) y[i] = y[i] * .8 + br[i] * .5 + low[i] * 1.3 + k[i] * .7; return peak(y, .55);
  },
};
function noiseLoop(sr, dur, seed, shape) { const n = Math.round(sr * dur), r = rng(seed), x = new Float32Array(n); for (let i = 0; i < n; i++) x[i] = gauss(r); const y = twice(x); shape(y); return level([y.slice(n)], .2); }
export const LOOPS = {
  road: sr => noiseLoop(sr, 2.3, 31, y => { biquad(y, sr, 'lp', 420, .6); biquad(y, sr, 'pk', 95, 1, 8); biquad(y, sr, 'hp', 40); }),
  wind: sr => noiseLoop(sr, 2.9, 32, y => { biquad(y, sr, 'bp', 700, .35); biquad(y, sr, 'lp', 2600, .6); }),
  skid: sr => noiseLoop(sr, 1.7, 33, y => { const p = [[760, 26, 1], [1130, 30, .8], [1490, 32, .5], [420, 3, .25]].map(([f, q, a]) => [biquad(y.slice(), sr, 'bp', f, q), a * Math.sqrt(q)]); for (let i = 0; i < y.length; i++) y[i] = Math.tanh(p.reduce((s, [z, a]) => s + z[i] * a, 0) * .8); }),
};

/* ---------- the long part of the maths runs in a worker: this same file, loaded there ---------- */
const JOBS = [...Object.keys(LOOPS).map(k => [k]), ...RPM.flatMap(r => [[r, 0], [r, 1]])], work = ([a, b]) => b === undefined ? LOOPS[a](44100) : engineLoop(a, b);
if (typeof WorkerGlobalScope !== 'undefined') self.onmessage = () => { for (const [i, j] of JOBS.entries()) { const y = work(j); self.postMessage([i, y], y.map(c => c.buffer)); } };
async function cook() {
  const got = [], rest = () => new Promise(r => setTimeout(r, 0));
  try {
    await new Promise((ok, no) => {
      const w = new Worker(new URL('sound.js', import.meta.url), { type: 'module' }); let t = setTimeout(() => no(Error('silent worker')), 4000);
      w.onerror = e => { e.preventDefault?.(); clearTimeout(t); no(Error('no worker')); }; w.onmessage = e => { clearTimeout(t); got[e.data[0]] = e.data[1]; if (e.data[0] === JOBS.length - 1) { w.terminate(); ok(); } }; w.postMessage(0);
    });
  } catch { for (const [i, j] of JOBS.entries()) if (!got[i]) { got[i] = work(j); await rest(); } }      // no worker here: the same in small steps on the page
  return got;
}

/* ---------- player ---------- */
export class Sound {
  constructor() { this.ctx = null; this.on = true; this.buf = {}; this.v8 = this.loops = null; this.crackle = this.was = 0; }
  cook() { return this.raw ??= cook(); }
  // browsers allow audio only after a click, so the graph is built on the first one
  wake() {
    if (!this.on) return; if (this.ctx) { if (this.ctx.state !== 'running') this.ctx.resume().catch(() => {}); return; }
    const A = self.AudioContext || self.webkitAudioContext; if (!A) { this.on = false; return; } const c = this.ctx = new A(), g = (v, to) => { const n = c.createGain(); n.gain.value = v; n.connect(to); return n; };
    this.lim = c.createDynamicsCompressor(); this.lim.threshold.value = -9; this.lim.ratio.value = 8; this.lim.attack.value = .004; this.lim.release.value = .16; this.lim.connect(c.destination); this.master = g(.9, this.lim);
    this.wall = c.createBiquadFilter(); this.wall.type = 'lowpass'; this.wall.frequency.value = 18000; this.wall.Q.value = .4; this.wall.connect(this.master);
    this.eng = g(0, this.wall); this.out = g(1, this.wall); this.dry = g(1, this.master); this.filled = this.fill();
  }
  put(chs) { const b = this.ctx.createBuffer(chs.length, chs[0].length, 44100); chs.forEach((x, i) => b.copyToChannel(x, i)); return b; }
  async fill() {                                                                // short sounds are ready within the click, the engine as soon as it is computed
    for (const k in FX) this.buf[k] = this.put(FX[k](44100)); const raw = await this.cook(), t = this.ctx.currentTime + .05, n = Object.keys(LOOPS);
    this.loops = Object.fromEntries(n.map((k, i) => [k, this.loop(this.put(raw[i]), this.wall, t)])); this.v8 = raw.slice(n.length).map((y, i) => Object.assign(this.loop(this.put(y), this.eng, t), { rpm: RPM[i >> 1] }));
  }
  get ready() { return !this.on || !this.ctx || !!this.v8; }
  loop(b, to, at) { const s = this.ctx.createBufferSource(), g = this.ctx.createGain(); s.buffer = b; s.loop = true; g.gain.value = 0; s.connect(g).connect(to); s.start(at); return { s, g }; }
  play(name, vol = 1, { rate = 1, at = 0, dry = false, pan = 0 } = {}) {
    if (!this.on || !this.ctx || !this.buf[name]) return; const c = this.ctx, s = c.createBufferSource(), g = c.createGain(); s.buffer = this.buf[name]; s.playbackRate.value = rate; g.gain.value = vol; let n = s.connect(g);
    if (pan && c.createStereoPanner) { const p = c.createStereoPanner(); p.pan.value = pan; n = n.connect(p); } n.connect(dry ? this.dry : this.out); s.start(c.currentTime + at);
  }
  sleep(m) { if (m) this.ctx?.suspend().catch(() => {}); else if (this.ctx) this.wake(); }
  mute(m) { this.on = !m; this.sleep(m); if (!m) this.wake(); }
  // called every frame with the state of the car; near: 0..1 loudness by distance, shut: 0..1 how closed the cabin around the listener is
  frame({ rpm, load, speed = 0, skid = 0, near = 1, shut = 0 }) {
    const c = this.ctx; if (!c || !this.on || c.state !== 'running') return; const t = c.currentTime, dt = Math.min(.2, t - (this.last || 0)); this.last = t; const to = (p, v, k = .025) => p.setTargetAtTime(v, t, k);
    to(this.wall.frequency, 18000 * (700 / 18000) ** shut, .08);
    if (this.v8) { const w = weights(Math.max(rpm, 60), load); for (let i = 0; i < w.length; i++) { const v = this.v8[i]; to(v.s.playbackRate, Math.max(60, rpm) / v.rpm); to(v.g.gain, w[i]); } to(this.eng.gain, rpm < 40 ? 0 : loud(rpm, load) * near * (1 + .5 * shut) * 1.5); }
    if (this.loops) { const v = Math.abs(speed), l = this.loops; to(l.road.g.gain, Math.min(1, v / 45) * .55 * near); to(l.road.s.playbackRate, .6 + v / 60); to(l.wind.g.gain, Math.min(1, v / 60) ** 2 * .5); to(l.wind.s.playbackRate, .7 + v / 90); to(l.skid.g.gain, Math.min(1, skid) ** 1.3 * .5 * near, .04); to(l.skid.s.playbackRate, .85 + .25 * Math.min(1, skid)); }
    if (this.was > .55 && load < .15 && rpm > 2600) this.crackle = t + .35 + rpm / 9000; if (load > .2) this.crackle = 0; this.was = load > .55 ? 1 : load < .15 ? 0 : this.was;       // lifting off: unburnt fuel pops in the pipes
    if (t < this.crackle && Math.random() < 1 - Math.exp(-13 * dt)) this.play('pop' + (1 + Math.random() * 4 | 0), (.12 + .4 * Math.random() ** 2) * near, { rate: .8 + .5 * Math.random(), pan: Math.random() * .6 - .3 });
  }
}
