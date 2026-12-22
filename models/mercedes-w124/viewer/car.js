/* The working parts of the W124 without any graphics: feed it time and pedals, read node angles, lamp levels and sound events.
   const car = new W124(rig); car.toggleKey(2); car.startStop(); each frame: car.step(dt); car.nodes(); car.lamps(); car.audio(); */
class W124 {
  constructor(rig) {
    this.rig = rig; this.on = () => {};                          // on(event) is called for clicks, the relay and the engine
    Object.assign(this, {key: 0, engine: 'off', t: 0, tOn: 0, tRun: 0, rpm: 0, gear: 'P', ratio: 0, speed: 0, throttle: 0, brake: 0, steer: 0, light: 0, high: false, fog: false, turn: 0, hazard: false, dome: false,
      temp: 40, fuel: .62, load: 0, blink: 0, lit: false, cut: 0, pose: {}, clock: null});
    for (const n in rig.gauges) this.pose[n] = n === 'Coolant' ? 40 : n === 'Economy' ? 1 : 0;
  }
  static curve(p, x) { if (x <= p[0][0]) return p[0][1]; for (let i = 1; i < p.length; i++) if (x <= p[i][0]) { const [a, b] = [p[i - 1], p[i]]; return a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0]); } return p[p.length - 1][1]; }
  get power() { return this.key >= 2; }
  get running() { return this.engine === 'run' || this.engine === 'start' && this.t > 1; }

  // ---- what the driver does
  setKey(k) { if (k === this.key) return; this.on('key'); if (k < 2) this.stop(); if (k >= 2 && this.key < 2) this.tOn = 0; this.key = k; }
  start() { if (this.engine === 'run' || this.engine === 'start') return; if (this.key < 2) this.setKey(2); if (this.gear !== 'P' && this.gear !== 'N') this.shift('P'); this.engine = 'start'; this.t = 0; this.on('start'); }
  stop() { if (this.engine === 'run' || this.engine === 'start') { this.engine = 'stop'; this.t = 0; this.from = this.rpm; this.on('stop'); } }
  startStop() { this.engine === 'run' || this.engine === 'start' ? this.setKey(0) : this.start(); }
  setLight(n, high = false) { if (n === this.light && high === this.high) return; this.on(n === this.light ? 'lever' : 'light'); this.light = n; this.high = high && n === 2; if (!n) this.fog = false; }
  setFog(v) { this.on('light'); this.fog = v; if (v && !this.light) this.light = 1; }
  setTurn(d) { this.on(d ? 'lever' : 'lever_back'); this.turn = d; this.blink = 0; if (d && !this.power) this.setKey(2); }
  setHazard(v) { this.on('button'); this.hazard = v; this.blink = 0; }
  setDome(v) { this.on('button'); this.dome = v; }
  shift(g) { if (g === this.gear) return; if (Math.abs(this.speed) > 1 && (g === 'P' || g === 'R')) return; this.on('lever'); this.gear = g; this.ratio = 0; }

  // ---- what happens then
  step(dt) {
    const E = this.rig.engine, C = W124.curve; this.t += dt; this.tOn += dt;
    const a = this.engine === 'run' ? this.throttle : 0; this.load += (a - this.load) * Math.min(1, dt * 9);
    if (this.engine === 'start') { this.rpm = C(E.start.rpm, this.t); if (this.t > E.start.rpm[E.start.rpm.length - 1][0] || this.t > 1.3 && this.throttle) { this.engine = 'run'; this.t = 0; } }
    else if (this.engine === 'stop') { const s = E.stop.rpm; this.rpm = C(s, this.t) * this.from / s[0][1]; if (this.t > s[s.length - 1][0]) { this.engine = 'off'; this.rpm = 0; } }
    this.tRun = this.running ? this.tRun + dt : 0;
    this.roll(dt, a);
    this.temp += ((this.engine === 'run' ? 86 : 40) - this.temp) * dt / (this.engine === 'run' ? 45 : 200);
    const I = this.rig.indicator, on = this.hazard || this.power && this.turn;         // relay: first flash comes at once
    if (on) { this.blink = (this.blink + dt) % I.period; const lit = this.blink < I.on; if (lit !== this.lit) { this.lit = lit; this.on(lit ? 'relay_on' : 'relay_off'); } }
    else if (this.lit) { this.lit = false; this.on('relay_off'); }
    // pointers lag behind what they show
    const p = this.power, r = this.running, now = this.clock || new Date(), h = now.getHours() % 12 + now.getMinutes() / 60, to = {
      Speed: [Math.abs(this.speed) * 3.6, .1], Rev: [this.power || this.engine !== 'off' ? this.rpm : 0, .07], Fuel: [p ? this.fuel : 0, .7], Coolant: [p ? this.temp : 40, .7], Oil: [r ? Math.min(3, 1.1 + this.rpm / 900) : 0, .35],
      Economy: [r ? .1 + .85 * this.load : 1, .2], Hour: [h, 0], Minute: [now.getMinutes() + now.getSeconds() / 60, 0]};
    for (const n in to) { const [v, lag] = to[n]; this.pose[n] += (v - this.pose[n]) * (lag ? 1 - Math.exp(-dt / lag) : 1); }
  }
  roll(dt, a) {                                                 // engine, four-speed automatic with converter, 1525 kg
    const E = this.rig.engine, R = this.rig.wheels.radius, G = [3.87, 2.25, 1.44, 1], F = 2.87, drive = this.gear === 'D' || this.gear === 'R', run = this.engine === 'run', v = Math.abs(this.speed);
    if (this.cut > 0) { this.cut -= dt; a = 0; }
    let force = 0;
    if (run && drive) {
      const g = this.gear === 'R' ? 5.59 : G[this.ratio], lock = v / (2 * Math.PI * R) * 60 * g * F, want = Math.max(lock, E.idle + a * 1500 * Math.max(0, 1 - lock / 3200));
      this.rpm += (want - this.rpm) * Math.min(1, dt * 7);
      if (this.gear === 'D') { if (lock > 1900 + a * 3800 && this.ratio < 3) this.ratio++; else if (lock < 950 + a * 1500 && this.ratio > 0 && v / (2 * Math.PI * R) * 60 * G[this.ratio - 1] * F < 1800 + a * 3600) this.ratio--; }
      const slip = Math.min(1, lock / Math.max(this.rpm, 1)), T = a * W124.curve(E.torque, this.rpm) + (v < 1.8 ? 26 : -22 * (1 - a) * slip);
      force = T * (1.5 - .5 * slip) * g * F / R * .8;
    } else if (run) {
      const to = a > .02 ? E.idle + a * (E.limit + 700 - E.idle) : E.idle; this.rpm += Math.max(-3400, Math.min(7200 * a + 900, (to - this.rpm) * 4.2)) * dt;
      if (this.rpm > E.limit) { this.rpm = E.limit; this.cut = .07; }
    }
    if (run) this.rpm = Math.max(this.rpm, E.idle - 25 + 6 * Math.sin(this.tRun * 2.3));
    const drag = .5 * 1.2 * .31 * 2.05 * v * v + (v > .02 ? 1525 * 9.81 * .013 : 0) + this.brake * 1525 * 7.5 + (this.gear === 'P' ? 9e4 : 0), s = this.gear === 'R' ? -1 : 1;
    const dv = (force - drag) / 1525 * dt; this.speed = s * Math.max(0, v + dv); if (this.speed === 0) this.speed = 0;
  }

  // ---- what to show: degrees per node, 0..1 per lamp
  nodes() {
    const c = this.rig.controls, o = {}, pos = (n, k) => { o[c[n].node] = c[n].positions[k]; };
    for (const n in this.rig.gauges) o[this.rig.gauges[n].node] = W124.curve(this.rig.gauges[n].points, this.pose[n]);
    pos('IgnitionKey', this.engine === 'start' && this.t < .8 ? 'start' : String(this.key)); pos('LightKnob', ['off', 'side', 'low'][this.light]);
    pos('ComboLever', this.turn < 0 ? 'left' : this.turn > 0 ? 'right' : 'off'); pos('HighBeam', this.high ? 'on' : 'off'); pos('Hazard', this.hazard ? 'on' : 'off');
    [o[c.Selector.node], o[c.Selector.side]] = c.Selector.positions[this.gear];
    o[c.Brake.node] = c.Brake.pressed * this.brake; o[c.Accelerator.node] = c.Accelerator.pressed * this.throttle; o[c.SteeringWheel.node] = this.steer;
    return o;
  }
  lamps() {
    const p = this.power, r = this.running, L = this.light, l = this.lit, test = p && this.tRun < .6, left = l && (this.hazard || this.turn < 0), right = l && (this.hazard || this.turn > 0), b = v => v ? 1 : 0;
    return {
      main: L === 2 ? this.high ? 1 : .5 : 0, side: b(L), fog: b(this.fog), fog_rear: b(this.fog), tail: b(L), brake: b(this.brake), reverse: b(p && this.gear === 'R'), turn_l: b(left), turn_r: b(right), dome: b(this.dome),
      cluster: L ? 1 : p ? .5 : 0, switches: b(L), radio: b(this.key), radio_led: b(this.key), hazard: b(l && this.hazard), tell_turn_l: b(left && (p || this.hazard)), tell_turn_r: b(right && (p || this.hazard)), tell_high_beam: b(this.high),
      tell_battery: b(p && !r), tell_oil: b(test), tell_coolant: b(test), tell_washer: b(test), tell_bulb: b(test), tell_brake_pad: b(test), tell_brake: b(test), tell_abs: b(p && this.tRun < 1.4), tell_srs: b(p && this.tOn < 4)};
  }
  /* Loudness and pitch of every engine loop. The recordings overlap between their speeds; the loaded ones come in with the throttle. */
  audio() {
    const q = this.rig.engine.loops, x = Math.log(Math.max(this.rpm, 300)), base = this.engine === 'run' ? Math.min(1, .35 + this.t * 1.5) : this.engine === 'start' ? Math.max(0, Math.min(1, (this.t - 2.6) / 1.5)) : 0;
    const steps = [...new Set(q.map(s => s.clip.replace('_load', '')))].map(n => Math.log(q.find(s => s.clip === n).rpm));
    return q.map(s => {
      const i = steps.findIndex((_, k) => s.clip.startsWith(q.filter(z => !z.load)[k].clip)), lo = steps[i - 1], hi = steps[i + 1], c = steps[i];
      let w = x < c ? lo === undefined ? 1 : Math.max(0, (x - lo) / (c - lo)) : hi === undefined ? 1 : Math.max(0, (hi - x) / (hi - c));
      const alone = !q.some(z => z.load !== s.load && z.clip.replace('_load', '') === s.clip.replace('_load', '')); if (!alone) w *= s.load ? this.load : 1 - this.load;
      return {clip: s.clip, gain: Math.sqrt(w) * base * (.55 + .45 * Math.min(1, this.rpm / 4500)) * (.75 + .25 * this.load), rate: this.rpm / s.rpm};
    });
  }
}
