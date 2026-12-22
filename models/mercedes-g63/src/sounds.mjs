// Writes the sounds of the viewer as WAV files: node sounds.mjs [out_dir] [loops]
// With the word loops it also writes the seamless engine loops (eight speeds, with and without load) for use in games.
import { writeFileSync, mkdirSync } from 'node:fs';
import { FX, RPM, engineLoop, weights, loud } from '../viewer/sound.js';
import { car, step, start, stop } from '../viewer/drive.js';
const SR = 44100, out = process.argv[2] || '../sounds'; mkdirSync(out, { recursive: true });

function wav(name, chs) {
  const n = chs[0].length, k = chs.length, b = Buffer.alloc(44 + n * k * 2); b.write('RIFF', 0); b.writeUInt32LE(36 + n * k * 2, 4); b.write('WAVEfmt ', 8); b.writeUInt32LE(16, 16); b.writeUInt16LE(1, 20); b.writeUInt16LE(k, 22); b.writeUInt32LE(SR, 24); b.writeUInt32LE(SR * k * 2, 28); b.writeUInt16LE(k * 2, 32); b.writeUInt16LE(16, 34); b.write('data', 36); b.writeUInt32LE(n * k * 2, 40);
  for (let i = 0; i < n; i++) for (let c = 0; c < k; c++) b.writeInt16LE(Math.round(Math.max(-1, Math.min(1, chs[c][i])) * 32767), 44 + (i * k + c) * 2); writeFileSync(`${out}/${name}.wav`, b);
}
const loops = RPM.flatMap(r => [0, 1].map(l => engineLoop(r, l)));

// plays the car model through the same loops as the page does
function ride(name, dur, input, first) {
  const s = car(), n = Math.round(dur * SR), y = [new Float32Array(n), new Float32Array(n)], ph = loops.map(() => 0), w = new Float32Array(loops.length); let g = 0, was = 0, pops = 0, seed = 7; const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647;
  const add = (f, at, v) => { const x = FX[f](SR)[0]; for (let i = 0; i < x.length && at + i < n; i++) for (const c of y) c[at + i] += x[i] * v; };
  if (first) { s.on = 'run'; s.rpm = 650; s.age = 9; } else { start(s); add('starter', 0, .9); }
  const B = 256;
  for (let i = 0; i < n; i += B) {
    const t = i / SR, ev = step(s, input(t, s) || {}, B / SR); if (ev.shift > 0 && s.load > .5) add('pop2', i, .25); if (s.on === 'stop' && !s.said) { s.said = 1; add('stop', i, .8); }
    if (was > .55 && s.load < .15 && s.rpm > 2600) pops = t + .35 + s.rpm / 9000; if (s.load > .2) pops = 0; was = s.load > .55 ? 1 : s.load < .15 ? 0 : was; if (t < pops && rnd() < .08) add('pop' + (1 + rnd() * 4 | 0), i, .12 + .4 * rnd() ** 2);
    const W = weights(Math.max(s.rpm, 60), s.load), G = s.rpm < 40 ? 0 : loud(s.rpm, s.load) * 1.5;
    for (let j = i; j < Math.min(n, i + B); j++) { g += (G - g) * .0009; for (let k = 0; k < loops.length; k++) { w[k] += (W[k] - w[k]) * .0009; const L = loops[k], N = L[0].length; ph[k] += s.rpm / RPM[k >> 1]; if (ph[k] >= N) ph[k] -= N; if (w[k] < 1e-4) continue; const a = ph[k] | 0, f = ph[k] - a, b = (a + 1) % N; for (let c = 0; c < 2; c++) y[c][j] += (L[c][a] * (1 - f) + L[c][b] * f) * w[k] * g; } }
  }
  for (const c of y) { for (let i = 0; i < n; i++) c[i] = .98 * Math.tanh(c[i] / .98); for (let i = 0; i < 2000; i++) c[n - 1 - i] *= i / 2000; } wav(name, y);
}
const join = (dur, list) => { const y = new Float32Array(Math.round(dur * SR)); for (const [f, at, v = 1] of list) { const x = FX[f](SR)[0], o = Math.round(at * SR); for (let i = 0; i < x.length && o + i < y.length; i++) y[o + i] += x[i] * v; } return [y]; };

ride('engine_start', 5, () => ({}));
ride('engine_rev', 7.5, t => ({ gas: t > .4 && t < .85 ? 1 : t > 2 && t < 2.9 ? 1 : t > 4.3 && t < 4.7 ? .7 : 0 }), 1);
ride('engine_stop', 2.4, (t, s) => { if (t > .8 && s.on === 'run') stop(s); }, 1);
ride('drive_off', 11, t => ({ drive: true, gas: t > .5 && t < 7.6 ? 1 : 0, brake: t > 9 ? .8 : 0 }), 1);
wav('door_open', FX.doorOpen(SR)); wav('door_close', FX.doorClose(SR)); wav('tailgate_close', FX.gateClose(SR)); wav('door_lock', FX.lock(SR));
wav('indicator', join(3.5, [0, 1, 2, 3, 4].flatMap(k => [['tickOn', .05 + k * .7], ['tickOff', .4 + k * .7]])));
if (process.argv[3] === 'loops') for (const [i, r] of RPM.entries()) { wav(`loop_${r}_coast`, loops[i * 2]); wav(`loop_${r}_load`, loops[i * 2 + 1]); }
