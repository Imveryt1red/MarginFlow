// The flat world of the driving mode. Everything is drawn in the colour of the paint, like a paper model.
// One square of 400 m repeats without end. The car stays near the origin and the world moves under it, so far trips lose no precision.
import * as T from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { rng } from './sound.js';
import { BASE } from './drive.js';
export const CELL = 400, PAD = { x: 115, z: 115, r: 75 };
const wrap = v => v - CELL * Math.round(v / CELL), mix = (a, b, k) => new T.Color(a).lerpColors(srgb(a), srgb(b), k), srgb = c => { const o = new T.Color(c).getRGB({}, T.SRGBColorSpace); return { r: o.r, g: o.g, b: o.b }; };
const lin = c => new T.Color().setRGB(c.r, c.g, c.b, T.SRGBColorSpace), v3 = c => new T.Vector3(c.r, c.g, c.b);

// vertex colours carry the light, so that the props need no lamps
function shade(g, f = () => 1) { g = g.index ? g.toNonIndexed() : g; g.computeVertexNormals(); const n = g.attributes.normal, p = g.attributes.position, c = new Float32Array(n.count * 3); for (let i = 0; i < n.count; i++) { const l = (.72 + .22 * n.getY(i) + .10 * n.getZ(i) - .08 * n.getX(i)) * f(p.getY(i)); c.fill(l, i * 3, i * 3 + 3); } g.setAttribute('color', new T.BufferAttribute(c, 3)); g.deleteAttribute('uv'); return g; }
const tint = (g, c) => { const a = g.attributes.color, k = new T.Color(c); for (let i = 0; i < a.count; i++) a.setXYZ(i, a.getX(i) * k.r, a.getY(i) * k.g, a.getZ(i) * k.b); return g; };

const GROUND = `precision highp float; varying vec2 vP; uniform vec2 uOff; uniform vec3 uGround,uRoad,uMark; uniform mat3 uCar; uniform vec3 uLamp; uniform vec2 uTurn;
float bar(float d,float w,float a){return clamp((w-abs(d))/a+.5,0.,1.)*min(1.,2.*w/a);}
float hash(vec2 p){p=mod(p,4096.);p=fract(p*vec2(.1031,.1030));p+=dot(p,p.yx+33.33);return fract((p.x+p.y)*p.x);}
float noise(vec2 p){vec2 i=floor(p),f=p-i;f=f*f*(3.-2.*f);return mix(mix(hash(i),hash(i+vec2(1.,0.)),f.x),mix(hash(i+vec2(0.,1.)),hash(i+1.),f.x),f.y)-.5;}
void main(){
  vec2 w=vP+uOff,p=mod(w+200.,400.)-200.,a=max(fwidth(vP),vec2(1e-4)); float r=length(vP-vec2(0.,-1.5)),m=max(a.x,a.y);
  vec2 q=abs(p),g=abs(fract(w/10.-.5)-.5)*10.; vec2 c=p-vec2(${PAD.x}.,${PAD.z}.); float box=max(abs(c.x),abs(c.y));
  float way=max(clamp((7.5-q.x)/a.x+.5,0.,1.),clamp((7.5-q.y)/a.y+.5,0.,1.)), arm=step(0.,p.x)*step(p.x,45.)*clamp((4.5-abs(p.y-115.))/a.y+.5,0.,1.), pad=clamp((${PAD.r}.-box)/m+.5,0.,1.), road=max(max(way,arm),pad);
  float far=1.-smoothstep(60.,190.,r); vec3 col=mix(uGround,uMark,.16*max(bar(g.x,.05,a.x),bar(g.y,.05,a.y))*far);
  float grain=noise(w*vec2(23.,17.))*(1.-smoothstep(.02,.07,m))+noise(w*vec2(5.1,4.3))*.6*(1.-smoothstep(.08,.25,m))+noise(w*vec2(.43,.37))*.8; col+=grain*.016; vec3 as=uRoad+grain*.040; col=mix(col,as,road);
  float cross=step(q.x,12.5)*step(q.y,12.5), mk=0.;
  mk=max(mk,(bar(q.x-7.05,.08,a.x)*step(12.5,q.y)+bar(q.y-7.05,.08,a.y)*step(12.5,q.x))*(1.-arm*step(4.4,p.x)));
  mk=max(mk,(bar(p.x,.09,a.x)*step(fract(p.y/10.),.4)*step(12.5,q.y)+bar(p.y,.09,a.y)*step(fract(p.x/10.),.4)*step(12.5,q.x)));
  mk=max(mk,step(abs(q.y-10.6),1.4)*step(q.x,6.7)*step(fract(p.x/1.1+.25),.5)+step(abs(q.x-10.6),1.4)*step(q.y,6.7)*step(fract(p.y/1.1+.25),.5));
  float cr=length(c); mk=max(mk,pad*max(bar(box-73.,.1,m),max(bar(cr-14.,.09,m),max(bar(cr-34.,.09,m),bar(cr-60.,.09,m)*step(.5,fract(atan(c.y,c.x)*12.))))));
  col=mix(col,uMark,clamp(mk,0.,1.)*.86);
  vec3 lc=uCar*vec3(vP,1.); vec3 li=vec3(0.);
  if(uLamp.x>0.||uLamp.y>0.||uTurn.x+uTurn.y>0.)for(int i=0;i<2;i++){float s=i==0?1.:-1.; vec2 d=lc.xy-vec2(s*.65,.8); float l=length(d),t=atan(d.x-s*.02*d.y,max(d.y,.001));
    li+=vec3(1.,.97,.88)*uLamp.x*step(0.,d.y)*exp(-t*t*7.)*smoothstep(.2,5.,l)*exp(-l/19.)*1.5; vec2 b=lc.xy-vec2(s*.72,-4.4); li+=vec3(1.,.07,.05)*uLamp.y*exp(-dot(b,b)*.35);
    float k=i==0?uTurn.x:uTurn.y; vec2 e=lc.xy-vec2(s*1.25,.9),f=lc.xy-vec2(s*1.05,-4.2); li+=vec3(1.,.42,.03)*k*(exp(-dot(e,e)*.9)+exp(-dot(f,f)*.9))*uLamp.z;}
  col+=li*(.25+col); float al=1.-smoothstep(120.,330.,r); gl_FragColor=vec4(min(col,1.)*al,al);
}`;

export class World {
  constructor(scene) {
    const g = this.root = new T.Group(), tile = this.tile = new T.Group(), r = rng(5); g.visible = false; scene.add(g); g.add(tile); this.scene = scene;
    this.u = { uOff: { value: new T.Vector2() }, uGround: { value: new T.Vector3() }, uRoad: { value: new T.Vector3() }, uMark: { value: new T.Vector3() }, uCar: { value: new T.Matrix3() }, uLamp: { value: new T.Vector3() }, uTurn: { value: new T.Vector2() } };
    const floor = new T.Mesh(new T.PlaneGeometry(1400, 1400).rotateX(-Math.PI / 2), new T.ShaderMaterial({ uniforms: this.u, depthWrite: false, toneMapped: false, vertexShader: 'varying vec2 vP; void main(){vP=position.xz; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fragmentShader: GROUND.replace('precision highp float; ', '') }));
    floor.renderOrder = -10; floor.frustumCulled = false; g.add(floor);

    // trees and lamp posts: [x, z, radius of the trunk]
    const trees = [], posts = []; while (trees.length < 130) { const x = (r() - .5) * CELL, z = (r() - .5) * CELL, m = Math.min(Math.abs(x), Math.abs(z)); if (m < 15 || Math.max(Math.abs(x - PAD.x), Math.abs(z - PAD.z)) < PAD.r + 7 || (Math.abs(z - PAD.z) < 9 && x > 0 && x < 60) || trees.some(t => Math.hypot(t[0] - x, t[1] - z) < 6)) continue; trees.push([x, z, .30, .75 + r() * .75, r() * 6.28]); }
    for (let k = -175; k <= 175; k += 50) for (const s of [-1, 1]) { if (s < 0 || Math.abs(k - PAD.z) > 12) posts.push([s * 9.6, k, .12, 1, s > 0 ? 0 : Math.PI]); posts.push([k, s * 9.6, .12, 1, s > 0 ? -Math.PI / 2 : Math.PI / 2]); }
    this.solid = [...trees, ...posts];
    const blob = (x, y, z, s, d) => { const q = new T.IcosahedronGeometry(1, 1); q.scale(s, s * d, s).translate(x, y, z); return shade(q, h => .80 + .20 * Math.min(1, Math.max(0, (h - 1.6) / 3.4))); };
    const crown = mergeGeometries([blob(0, 3.6, 0, 1.7, 1.12), blob(.9, 2.9, .5, 1.1, .95), blob(-.8, 3.0, -.5, 1.15, .95)]), trunk = shade(new T.CylinderGeometry(.12, .2, 2.6, 7).translate(0, 1.3, 0)), dot = shade(new T.CircleGeometry(2.1, 18).rotateX(-Math.PI / 2).translate(.25, .012, -.2));
    const post = mergeGeometries([shade(new T.CylinderGeometry(.05, .09, 7, 8).translate(0, 3.5, 0)), shade(new T.BoxGeometry(2.1, .07, .09).translate(-1, 6.96, 0)), shade(new T.CylinderGeometry(.17, .2, .5, 8).translate(0, .25, 0))]), head = shade(new T.BoxGeometry(.75, .06, .26).translate(-1.9, 6.9, 0));
    const mat = this.mat = Object.fromEntries(['crown', 'trunk', 'dot', 'post', 'head'].map(k => [k, new T.MeshBasicMaterial({ vertexColors: true, toneMapped: false })]));
    const nine = (list, geo, m) => { const im = new T.InstancedMesh(geo, m, list.length * 9), M = new T.Matrix4(), q = new T.Quaternion(), up = new T.Vector3(0, 1, 0); let n = 0; for (const [x, z, , s, a] of list) for (let i = -1; i < 2; i++) for (let j = -1; j < 2; j++) im.setMatrixAt(n++, M.compose(new T.Vector3(x + i * CELL, 0, z + j * CELL), q.setFromAxisAngle(up, a), new T.Vector3(s, s, s))); im.frustumCulled = false; tile.add(im); };
    nine(trees, crown, mat.crown); nine(trees, trunk, mat.trunk); nine(trees, dot, mat.dot); nine(posts, post, mat.post); nine(posts, head, mat.head);

    // cones: a slalom right ahead of the start and a circle on the wide pad
    this.cones = [...Array.from({ length: 9 }, (_, i) => [-3.6, 48 + i * 15]), ...Array.from({ length: 12 }, (_, i) => [PAD.x + 14 * Math.cos(i * Math.PI / 6), PAD.z + 14 * Math.sin(i * Math.PI / 6)])].map(([x, z]) => ({ x0: x, z0: z }));
    const co = mergeGeometries([tint(shade(new T.CylinderGeometry(.095, .15, .2, 16, 1, true).translate(0, .15, 0)), '#ff5a14'), tint(shade(new T.CylinderGeometry(.062, .095, .12, 16, 1, true).translate(0, .31, 0)), '#ffffff'), tint(shade(new T.CylinderGeometry(.025, .062, .13, 16).translate(0, .435, 0)), '#ff5a14'), tint(shade(new T.BoxGeometry(.38, .05, .38).translate(0, .025, 0)), '#d8430a')]);
    this.im = new T.InstancedMesh(co, new T.MeshBasicMaterial({ vertexColors: true, toneMapped: false }), this.cones.length); this.im.frustumCulled = false; g.add(this.im);

    // rubber on the road: a ring of short strips behind the rear wheels
    const N = this.N = 900, idx = new Uint16Array(N * 6); for (let i = 0; i < N; i++) idx.set([0, 2, 1, 1, 2, 3].map(v => v + i * 4), i * 6);
    const sk = this.sk = new T.BufferGeometry(); sk.setIndex(new T.BufferAttribute(idx, 1)); sk.setAttribute('position', new T.BufferAttribute(new Float32Array(N * 12), 3)); sk.setAttribute('color', new T.BufferAttribute(new Float32Array(N * 16), 4));
    this.rubber = new T.Mesh(sk, new T.MeshBasicMaterial({ vertexColors: true, transparent: true, depthWrite: false, toneMapped: false, side: 2 })); this.rubber.frustumCulled = false; this.rubber.renderOrder = -2; g.add(this.rubber); this.reset();
  }
  theme(stage, dark) {
    const u = this.u, c = (o, k) => lin(mix(stage, o, k)); u.uGround.value.copy(v3(mix(stage, dark ? '#000' : '#fff', dark ? .30 : .16))); u.uRoad.value.copy(v3(mix(stage, dark ? '#05070a' : '#23272c', dark ? .62 : .66))); u.uMark.value.copy(v3(mix(stage, '#fff', dark ? .62 : .9)));
    const m = this.mat; m.crown.color.copy(c(dark ? '#fff' : '#0b1a12', dark ? .20 : .30)); m.trunk.color.copy(c(dark ? '#fff' : '#14100c', dark ? .10 : .62)); m.dot.color.copy(c('#000', dark ? .46 : .10)); m.post.color.copy(c(dark ? '#fff' : '#15181c', dark ? .34 : .70)); m.head.color.set(dark ? '#fff3d0' : '#ffffff');
    this.scene.fog = this.root.visible ? new T.Fog(stage, 120, 330) : null; this.dark = dark;
  }
  show(on) { this.root.visible = on; if (!on) this.scene.fog = null; }
  reset() { for (const c of this.cones) Object.assign(c, { x: c.x0, y: 0, z: c.z0, vx: 0, vy: 0, vz: 0, a: 0, w: 0, ax: 1, az: 0, hit: false }); this.sk.attributes.position.array.fill(0); this.sk.attributes.position.needsUpdate = true; this.n = 0; this.prev = null; }

  // moves the world under the car; returns { bump, cone }: speeds of the hits, for the sound
  step(s, dt) {
    const ev = { bump: 0, cone: 0 }, sh = Math.sin(s.h), ch = Math.cos(s.h), local = (x, z) => { const dx = wrap(x - s.x), dz = wrap(z - s.z); return [dx * ch - dz * sh, dx * sh + dz * ch, dx, dz]; };
    for (const o of this.solid) { const [a, b] = local(o[0], o[1]); if (Math.abs(a) < .98 + o[2] && b > -1.02 - o[2] && b < 3.72 + o[2] && this.safe) { ev.bump = Math.max(.5, Math.hypot(s.v, s.w)); Object.assign(s, this.safe); s.v *= -.22; s.w *= -.2; s.yaw = 0; return this.place(s, ev); } }
    this.safe = { x: s.x, z: s.z, h: s.h };
    for (const c of this.cones) {
      const [a, b, dx, dz] = local(c.x, c.z), v = Math.hypot(s.v, s.w); if (c.hit && Math.hypot(dx, dz) > 170) Object.assign(c, { x: c.x0, y: 0, z: c.z0, vx: 0, vy: 0, vz: 0, a: 0, w: 0, hit: false });
      if (Math.abs(a) < 1.08 && b > -1.12 && b < 3.84 && c.y < 1.2) {
        const vx = s.v * sh + s.w * ch - s.yaw * -dz, vz = s.v * ch - s.w * sh - s.yaw * dx, side = a / 1.08; const k = 1.05 + Math.random() * .3;
        if (v > .3 && Math.hypot(c.vx - vx, c.vz - vz) > .5) { if (!c.hit || Math.hypot(c.vx, c.vz) < v * .5) ev.cone = Math.max(ev.cone, v); c.vx = vx * k + side * ch * (1 + v * .12); c.vz = vz * k - side * sh * (1 + v * .12); c.vy = Math.min(5, .8 + v * .16 * (.6 + Math.random() * .6)); c.w = 3 + v * .5; const l = Math.hypot(c.vx, c.vz) || 1; c.ax = c.vz / l; c.az = -c.vx / l; c.hit = true; }
        const out = Math.abs(a) < 1.08 && b < 3.4 && b > -.8 ? (1.09 - Math.abs(a)) * Math.sign(a || 1) : 0, fw = out ? 0 : b > 1 ? 3.85 - b : -1.13 - b; c.x += out * ch + fw * sh; c.z += -out * sh + fw * ch;                     // never inside the body
      }
      if (c.hit) {
        c.x += c.vx * dt; c.z += c.vz * dt; c.vy -= 9.81 * dt; c.y += c.vy * dt; c.a += c.w * dt;
        if (c.y < 0) { c.y = 0; if (c.vy < -1.2) { c.vy *= -.35; c.w *= .6; } else { c.vy = 0; const lie = 1.31, t = Math.round((c.a - lie) / (2 * Math.PI)) * 2 * Math.PI + lie; c.w = 0; c.a += (t - c.a) * (1 - Math.exp(-9 * dt)); } const f = Math.exp(-3.2 * dt); c.vx *= f; c.vz *= f; }
      }
    }
    // tyre marks
    const at = x => [s.x + x * ch, s.z - x * sh]; if (s.skid > .16 && Math.hypot(s.v, s.w) > 1) {
      const now = [at(.83), at(-.83)]; if (!this.prev) this.prev = now; else if (Math.hypot(now[0][0] - this.prev[0][0], now[0][1] - this.prev[0][1]) > .22) {
        const P = this.sk.attributes.position, C = this.sk.attributes.color, dir = Math.atan2(now[0][0] - this.prev[0][0], now[0][1] - this.prev[0][1]), wx = Math.cos(dir) * .13, wz = -Math.sin(dir) * .13, al = Math.min(.62, s.skid * .9) * (this.dark ? 1.25 : .9);
        for (const i of [0, 1]) { const n = this.n % this.N, [x0, z0] = this.prev[i], [x1, z1] = now[i]; P.array.set([x0 - wx, .004, z0 - wz, x0 + wx, .004, z0 + wz, x1 - wx, .004, z1 - wz, x1 + wx, .004, z1 + wz], n * 12); for (let j = 0; j < 4; j++) C.array.set([0, 0, 0, Math.min(1, al)], n * 16 + j * 4); this.n++; }
        P.needsUpdate = C.needsUpdate = true; this.prev = now;
      }
    } else this.prev = null;
    return this.place(s, ev);
  }
  place(s, ev) {
    const x = wrap(s.x), z = wrap(s.z); this.tile.position.set(-x, 0, -z - BASE); this.rubber.position.set(-s.x, 0, -s.z - BASE); this.u.uOff.value.set(x, z + BASE);
    const sh = Math.sin(s.h), ch = Math.cos(s.h); this.u.uCar.value.set(ch, -sh, -sh * BASE, sh, ch, ch * BASE - BASE, 0, 0, 1);       // scene to car: x to the left, z ahead of the front axle
    const M = this.M ??= new T.Matrix4(), q = this.q ??= new T.Quaternion(), one = this.one ??= new T.Vector3(1, 1, 1), ax = this.a3 ??= new T.Vector3(), p = this.p3 ??= new T.Vector3();
    this.cones.forEach((c, i) => { const l = Math.sin(Math.min(Math.PI, c.a % Math.PI)) * .13; this.im.setMatrixAt(i, M.compose(p.set(wrap(c.x - s.x), c.y + (c.hit ? Math.max(0, l) : 0), wrap(c.z - s.z) - BASE), q.setFromAxisAngle(ax.set(c.ax, 0, c.az), c.a), one)); }); this.im.instanceMatrix.needsUpdate = true;
    return ev;
  }
}
