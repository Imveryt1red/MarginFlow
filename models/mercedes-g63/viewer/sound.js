// Sound of the car: real recordings (snd/*.mp3, cut by ../src/sounds.py, listed in takes.js), nothing is synthesised.
// The engine is a set of steady loops recorded at different speeds, on and off the gas. All of them run all the time, locked to the same
// crankshaft, and only their loudness changes. Starting up and blipping the throttle in the studio play one whole recording instead,
// and then the recording leads the tachometer.
import { V8, BEDS, SHOTS, ROLL, START, REV } from './takes.js';
export const rng = seed => () => { seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };

const LADDER = [0, 1].map(gas => V8.map((r, i) => i).filter(i => V8[i][2] === gas || V8[i][2] === null || (gas && V8[i][1] < 1000)));                       // under 1000 rpm there is one loop for both
export function weights(rpm, load) {                                            // two neighbours in speed times the two loads, equal power
  const p = V8.map(() => 0), add = (l, k) => {
    let i = 0; while (i < l.length - 2 && rpm > V8[l[i + 1]][1]) i++; const a = V8[l[i]][1], b = V8[l[i + 1]][1], x = Math.min(1, Math.max(0, Math.log(Math.max(rpm, 1) / a) / Math.log(b / a))), w = x * x * (3 - 2 * x);
    p[l[i]] += k * (1 - w); p[l[i + 1]] += k * w;
  };
  add(LADDER[0], 1 - load); add(LADDER[1], load); return p.map(Math.sqrt);
}
export const loud = (rpm, load) => (.30 + .62 * Math.min(1.05, rpm / 6500) ** .8) * (.5 + .5 * load) * Math.min(1, rpm / 420) ** 1.5;

/* ---------- a whole recording leads: where it is now, how fast the engine turns there, where to go next ---------- */
const at = (track, t) => { let i = 1; while (i < track.length - 1 && t > track[i][0]) i++; const [a, b] = [track[i - 1], track[i]]; return a[1] + (b[1] - a[1]) * Math.min(1, Math.max(0, (t - a[0]) / (b[0] - a[0]))); };
const find = (track, rpm, from, to) => { let best = from, d = 1e9; for (let t = from; t <= to; t += .01) { const e = Math.abs(at(track, t) - rpm); if (e < d) { d = e; best = t; } } return best; };
const CATCH = START[0][0], END = { start: 3.05, rev: 5.7 }, OUT = { start: .5, rev: 1.1 }, FALL = [3.2, 5.6], HELD = 3.4;                                     // seconds inside the files
export class Lead {
  constructor(name, pos = 0) { this.name = name; this.pos = pos; this.gas = false; }
  get rpm() { return this.name === 'rev' ? at(REV, this.pos) : this.pos < CATCH ? 0 : at(START, this.pos); }
  get share() { return Math.min(1, Math.max(0, (END[this.name] - this.pos) / OUT[this.name])); }                                                         // how much of the engine is still this recording
  // gas: the pedal in the studio. Returns null, 'end', or the next [recording, second]
  next(gas) {
    const press = gas && !this.gas, r = this.rpm, up = () => ['rev', r < 1500 ? find(REV, r, .08, .45) : find(REV, r, 1.06, 1.8)]; this.gas = gas; if (this.pos >= END[this.name]) return 'end';
    if (this.name === 'start') return gas && this.pos > 1.9 ? up() : null;
    if (gas) return (press && this.pos > FALL[0] + .05) || this.pos > HELD ? up() : null;
    return this.pos > .9 && this.pos < 1.3 || this.pos > 2.2 && this.pos < 2.75 ? ['rev', find(REV, r, ...FALL)] : null;                                 // let go: the blip ends as recorded, then the long fall to idle
  }
}

/* ---------- player ---------- */
export class Sound {
  constructor() { this.ctx = null; this.on = true; this.buf = {}; this.v8 = this.beds = this.led = null; this.crackle = this.was = 0; this.halted = true; this.took = {}; }
  // the files can be fetched and decoded before the first click, short ones go first
  cook() { return this.raw ??= this.load().catch(e => { console.warn('sound', e); this.raw = null; }); }
  async load() {
    const O = self.OfflineAudioContext || self.webkitOfflineAudioContext, d = new O(1, 1, 48000), one = async n => { if (this.buf[n]) return; const r = await fetch(`snd/${n}.mp3`); if (!r.ok) throw Error(n + ' ' + r.status); const b = await r.arrayBuffer(); this.buf[n] = await new Promise((ok, no) => d.decodeAudioData(b, ok, no)); };
    await Promise.all(Object.values(SHOTS).flat().map(one)); await Promise.all([...V8.map(r => r[0]), ...Object.keys(BEDS)].map(one)); return true;
  }
  // browsers allow audio only after a click, so the graph is built on the first one
  wake() {
    if (!this.on) return; if (this.ctx) { if (this.ctx.state !== 'running') this.ctx.resume().catch(() => {}); if (!this.v8 && !this.raw) this.filled = this.fill(); return; }
    const A = self.AudioContext || self.webkitAudioContext; if (!A) { this.on = false; return; } const c = this.ctx = new A(), two = n => { n.channelCount = 2; n.channelCountMode = 'explicit'; return n; }, g = (v, to) => { const n = two(c.createGain()); n.gain.value = v; n.connect(to); return n; };      // always stereo: a filter clicks when a panned sound makes it switch from one channel to two
    this.lim = c.createDynamicsCompressor(); this.lim.threshold.value = -9; this.lim.ratio.value = 8; this.lim.attack.value = .001; this.lim.release.value = .16; this.lim.connect(g(.84, c.destination)); this.master = g(.85, this.lim);
    this.wall = two(c.createBiquadFilter()); this.wall.type = 'lowpass'; this.wall.frequency.value = 18000; this.wall.Q.value = .4; this.wall.connect(this.master);
    this.eng = g(0, this.wall); this.out = g(1, this.wall); this.dry = g(1, this.master); this.filled = this.fill();
  }
  async fill() {
    if (!await this.cook() || this.v8) return; const t = this.ctx.currentTime + .05;
    this.beds = Object.fromEntries(Object.entries(BEDS).map(([k, len]) => [k, this.loop(k, len, k === 'road' ? this.dry : this.wall, t)])); this.v8 = V8.map(([k, rpm, , len]) => Object.assign(this.loop(k, len, this.eng, t, 650 / rpm), { rpm }));
  }
  get ready() { return !this.on || !this.ctx || !!this.v8; }
  loop(name, len, to, t, rate = 1) { const s = this.ctx.createBufferSource(), g = this.ctx.createGain(); s.buffer = this.buf[name]; s.loop = true; s.loopStart = ROLL; s.loopEnd = ROLL + len; s.playbackRate.value = rate; g.gain.value = 0; s.connect(g).connect(to); s.start(t, ROLL); return { s, g }; }
  play(name, vol = 1, { rate = 1, at = 0, dry = false, pan = 0 } = {}) {
    if (!this.on || !this.ctx) return; const all = SHOTS[name]; let i = Math.random() * all.length | 0; if (i === this.took[name]) i = (i + 1) % all.length; this.took[name] = i; if (!this.buf[all[i]]) return;     // never the same take twice in a row
    const c = this.ctx, s = c.createBufferSource(), g = c.createGain(); s.buffer = this.buf[all[i]]; s.playbackRate.value = rate; g.gain.value = vol; let n = s.connect(g);
    if (pan && c.createStereoPanner) { const p = c.createStereoPanner(); p.pan.value = pan; n = n.connect(p); } n.connect(dry ? this.dry : this.out); s.start(c.currentTime + at);
  }
  sleep(m) { if (m) { this.mum(0); this.ctx?.suspend().catch(() => {}); } else if (this.ctx) this.wake(); }
  mute(m) { this.on = !m; this.sleep(m); if (!m) this.wake(); }

  // start(): the whole start-up; blip(): the pedal in the studio; drop(): back to the loops
  start() { this.lead('start', 0, .004); }
  blip() { if (!this.led) this.lead('rev', .06, .05); }
  drop(fade = .12) { this.mum(fade); this.led = null; }
  mum(fade) { const l = this.led; if (!l?.s) return; const t = this.ctx.currentTime; l.g.gain.cancelScheduledValues(t); l.g.gain.setTargetAtTime(0, t, fade / 3 + .001); l.s.stop(t + fade * 2 + .01); l.s = null; }
  lead(name, pos, fade = .07) {
    const gas = this.led?.gas; this.mum(fade); const l = this.led = new Lead(name, pos), c = this.ctx, b = this.buf[name]; l.gas = !!gas; if (!this.on || !c || c.state !== 'running' || !b) return;
    l.s = c.createBufferSource(); l.g = c.createGain(); l.s.buffer = b; l.s.connect(l.g).connect(this.out); l.g.gain.setValueAtTime(0, c.currentTime); l.g.gain.setTargetAtTime(this.vol ?? .95, c.currentTime, fade / 3); l.s.start(c.currentTime, pos); l.t = c.currentTime;
  }
  // engine speed of the recording that leads, 0 when none does. The clock of the audio is used, so the needle and the sound agree
  follow(gas, dt) {
    const l = this.led; if (!l) return 0; if (l.s && this.ctx.state === 'running') { l.pos += this.ctx.currentTime - l.t; l.t = this.ctx.currentTime; } else l.pos += dt;
    const n = l.next(gas); if (n === 'end') { const r = l.rpm; this.drop(.05); return r; } if (n) this.lead(...n); return this.led.rpm;
  }
  // called every frame with the state of the car; near: 0..1 loudness by distance, shut: 0..1 how closed the cabin around the listener is
  frame({ rpm, load, on = '', speed = 0, skid = 0, near = 1, shut = 0 }) {
    const c = this.ctx; if (on === 'run' || on === 'crank') this.halted = false; if (!c || !this.on || c.state !== 'running') return; const t = c.currentTime, dt = Math.min(.2, t - (this.last || 0)); this.last = t; const to = (p, v, k = .025) => p.setTargetAtTime(v, t, k);
    to(this.wall.frequency, 18000 * (700 / 18000) ** shut, .08); const l = this.led, k = this.vol = near * (1 + .15 * shut) * .95; if (l?.s && t - l.t0 > .1) to(l.g.gain, k); if (l) l.t0 ??= t;
    if (on === 'stop' && !this.halted && rpm < 880) { this.halted = true; this.play('stop', .5 * k); }                                                  // the last turns are a recording too
    if (this.v8) { const w = weights(Math.max(rpm, 60), load), run = on === 'run' || (on === 'stop' && !this.halted); for (let i = 0; i < w.length; i++) { const v = this.v8[i]; to(v.s.playbackRate, Math.max(300, rpm) / v.rpm); to(v.g.gain, w[i]); } to(this.eng.gain, run ? loud(rpm, load) * near * (1.5 - .2 * shut) * (l?.s ? Math.sqrt(1 - l.share) : 1) : 0, l?.s ? .05 : .025); }
    if (this.beds) { const v = Math.abs(speed), b = this.beds; to(b.road.g.gain, Math.min(1, v / 45) * (.28 * near + .4 * shut)); to(b.road.s.playbackRate, .6 + v / 60); to(b.wind.g.gain, Math.min(1, v / 60) ** 2 * .6); to(b.wind.s.playbackRate, .75 + v / 120); to(b.skid.g.gain, Math.min(1, skid) ** 1.3 * .5 * near, .04); to(b.skid.s.playbackRate, .85 + .25 * Math.min(1, skid)); }
    if (l) { this.was = this.crackle = 0; return; }                                                                                                        // the recording has pops of its own
    if (this.was > .55 && load < .15 && rpm > 2600) this.crackle = t + .35 + rpm / 9000; if (load > .2) this.crackle = 0; this.was = load > .55 ? 1 : load < .15 ? 0 : this.was;       // lifting off: unburnt fuel pops in the pipes
    if (t < this.crackle && Math.random() < 1 - Math.exp(-13 * dt)) this.play('pop', (.14 + .45 * Math.random() ** 2) * near, { rate: .8 + .4 * Math.random(), pan: Math.random() * .6 - .3 });
  }
}
