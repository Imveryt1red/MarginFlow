// The car as a physical model, no graphics here: engine, nine-speed gearbox, tyres. Units: metres, seconds, radians.
// The car looks along +z, its left side is +x. h is the heading, v the speed forward, w the speed to the left.
export const GEARS = [5.35, 3.24, 2.25, 1.64, 1.21, 1, .86, .72, .60], FINAL = 3.45, R = .397, BASE = 2.89, MASS = 2650, IDLE = 650, TOP = 220 / 3.6, LOCK = .52;
const NM = [[0, 0], [400, 260], [1000, 430], [1500, 660], [2000, 790], [2500, 850], [3500, 850], [4500, 815], [5500, 745], [6000, 684], [6800, 540], [7200, 0]];
const torque = n => { let i = 1; while (i < NM.length - 1 && n > NM[i][0]) i++; const [a, b] = [NM[i - 1], NM[i]]; return Math.max(0, b[1] + (a[1] - b[1]) * (b[0] - n) / (b[0] - a[0])); };
const mix = (a, b, k) => a + (b - a) * k, clamp = (x, a, b) => Math.min(b, Math.max(a, x)), near = (a, b, r, dt) => a + (b - a) * (1 - Math.exp(-r * dt));

export const car = () => ({ on: 'off', age: 0, rpm: 0, load: 0, boost: 0, cut: 0, x: 0, z: 0, h: 0, v: 0, w: 0, yaw: 0, steer: 0, gear: 0, shift: 0, hold: 0, still: 0, ax: 0, ay: 0, skid: 0, roll: 0, brake: 0 });
export function start(s) { if (s.on === 'off' || s.on === 'stop') { s.on = 'crank'; s.age = 0; } }
export function stop(s) { if (s.on === 'run' || s.on === 'crank') { s.on = 'stop'; s.age = 0; } }

// inp: gas, brake 0..1, steer -1..1 (left is plus), hand, drive (false: the gearbox stays in park). Returns what happened: shift +1 / -1
export function step(s, inp, dt) {
  let left = Math.min(dt, .25); const ev = { shift: 0 }; while (left > 1e-6) { const d = Math.min(left, 1 / 120); one(s, inp, d, ev); left -= d; } return ev;
}
function one(s, { gas = 0, brake = 0, steer = 0, hand = false, drive = false }, dt, ev) {
  s.age += dt;
  // gear: 0 park, -1 reverse, 1..9. In reverse the pedals swap, as in most games
  if (!drive) { if (Math.abs(s.v) < .3) s.gear = 0; else { gas = 0; brake = Math.max(brake, .6); } }
  else {
    s.still = Math.abs(s.v) < .6 ? s.still + dt : 0; if (s.gear === 0) s.gear = 1;
    if (s.gear > 0 && brake > .1 && gas < .1 && s.still > .3) s.gear = -1; else if (s.gear < 0 && gas > .1 && brake < .1 && s.v > -.6) s.gear = 1;
    if (s.gear < 0) [gas, brake] = [brake, gas];
  }
  const run = s.on === 'run', ratio = (s.gear < 0 ? -4.8 : s.gear > 0 ? GEARS[s.gear - 1] : 0) * FINAL, wheel = s.v / R * 9.549 * ratio;

  // engine
  let nm = 0; s.cut = Math.max(0, s.cut - dt); s.shift = Math.max(0, s.shift - dt); s.hold = Math.max(0, s.hold - dt);
  if (s.on === 'crank') { s.rpm = 215 + 45 * Math.sin(s.age * 97); s.load = 0; if (s.age > .78) { s.on = 'run'; s.age = 0; s.rpm = 420; } }
  else if (s.on === 'stop') { s.rpm = Math.max(0, s.rpm - (500 + s.rpm * 1.6) * dt); s.load = near(s.load, 0, 9, dt); if (s.rpm <= 0) s.on = 'off'; }
  else if (run) {
    const flare = 1150 * Math.exp(-Math.max(0, s.age - .35) / .55) * Math.min(1, s.age * 5) + 260 * Math.exp(-s.age / 5), idle = IDLE + flare;
    if (s.rpm > 6850) s.cut = .055; const open = s.cut > 0 || s.shift > 0 ? 0 : gas; s.boost = near(s.boost, open > .05 ? clamp((s.rpm - 900) / 1100, .45, 1) : 0, open > .05 ? 5 : 9, dt);
    s.load = near(s.load, Math.max(open, s.age < .5 ? .75 * (1 - s.age * 2) : 0), 16, dt);
    if (s.gear === 0) { s.rpm += (open * torque(s.rpm) * 10.5 - (s.rpm > idle ? 420 + s.rpm * .62 : 0) + (s.rpm < idle ? (idle - s.rpm) * 9 : 0)) * dt; s.rpm = Math.max(s.rpm, 300); }
    else {
      const slip = idle + gas * 1750 * s.boost, want = Math.max(wheel, wheel < slip ? slip : 0); s.rpm = near(s.rpm, clamp(want, IDLE * .9, 7100), s.shift > 0 ? 17 : 14, dt);
      nm = open * torque(s.rpm) * (.30 + .70 * s.boost) * (1 + .75 * clamp(1 - wheel / Math.max(600, s.rpm), 0, 1)) - (wheel > idle ? (1 - gas) ** 5 * (40 + wheel * .022) : 0) + (gas + brake < .05 && Math.abs(s.v) < 1.6 ? 55 : 0);
    }
  }
  if (s.gear > 0 && run && !s.shift && !s.hold) {
    const up = mix(1900, 6500, gas ** 1.4), down = mix(1050, 3500, gas ** 1.6);
    if (wheel > up && s.gear < 9) { s.gear++; s.shift = .16; s.hold = .55; ev.shift = 1; } else if (wheel < down && s.gear > 1 && wheel * GEARS[s.gear - 2] / GEARS[s.gear - 1] < Math.min(6200, up * .92)) { s.gear--; s.shift = .10; s.hold = .35; ev.shift = -1; }
  }

  // tyres and air
  const G = 9.81, moving = Math.sign(s.v) * Math.min(1, Math.abs(s.v) * 4); let push = nm * ratio * .90 / R / MASS; const spin = Math.max(0, Math.abs(push) - .66 * G); push = clamp(push, -.66 * G, .66 * G);
  if (s.v > TOP - 1 && push > 0) push *= clamp(TOP - s.v, 0, 1); if (s.v < -8 && push < 0) push *= clamp(9 + s.v, 0, 1); s.brake = brake;
  const slow = (brake * 1.03 * G + (hand ? .42 * G : 0) + .13 + (s.gear === 0 && !drive ? 2 : 0)) * moving + .00037 * s.v * Math.abs(s.v), a = push - slow, v0 = s.v; s.v += a * dt; if (v0 * s.v < 0 && Math.abs(push) < .5) s.v = 0; if (Math.abs(s.v) < .02 && brake > .1 && Math.abs(push) < 1) s.v = 0;

  // steering: the faster, the less lock; the tyres give up at 0.85 g
  const sp = Math.abs(s.v), lock = LOCK / (1 + (sp / 15) ** 1.7), aim = clamp(steer, -1, 1) * lock; s.steer += clamp(aim - s.steer, -1.5 * dt, 1.5 * dt);
  const grip = (hand && sp > 3 ? .42 : .86) * G; let yaw = s.v * Math.tan(s.steer) / BASE * (hand && sp > 3 ? 1.7 : 1); const most = (hand ? 1.5 : 1) * .86 * G / Math.max(1, sp); yaw = clamp(yaw, -most, most); s.yaw = near(s.yaw, yaw, 7, dt);
  const d = s.yaw * dt, v = s.v, w = s.w; s.h += d; s.v = v * Math.cos(d) + w * Math.sin(d); s.w = w * Math.cos(d) - v * Math.sin(d); s.w -= clamp(s.w * 14, -grip, grip) * dt; if (sp < .05) s.w *= .9;
  s.x += (s.v * Math.sin(s.h) + s.w * Math.cos(s.h)) * dt; s.z += (s.v * Math.cos(s.h) - s.w * Math.sin(s.h)) * dt; s.roll += s.v * dt / R;
  s.ax = near(s.ax, a, 10, dt); s.ay = near(s.ay, s.yaw * s.v, 10, dt);
  s.skid = near(s.skid, clamp((Math.abs(s.w) - .75) / 3.2, 0, 1) + (brake > .92 && sp > 8 ? .22 : 0) + (sp < 14 ? clamp(spin / 14, 0, .45) : 0) + (Math.abs(s.ay) > 7.9 ? .2 : 0), 14, dt);
}
