// Working parts of the Mercedes-Benz W124 for Unity: key, engine with sound, instruments, lamps, indicators, automatic gearbox.
// Reads w124-rig.json, the same table the web viewer uses. Works with Built-in, URP and HDRP materials.
// Menu "Tools > Mercedes W124 > Make prefab" (Editor/W124Import.cs) fills all fields for you.
using System;
using System.Collections.Generic;
using UnityEngine;

namespace W124
{
    public enum Gear { P, R, N, D }
    public enum LightSwitch { Off, Side, Low }
    public enum EngineState { Off, Starting, Running, Stopping }

    [DisallowMultipleComponent, AddComponentMenu("Vehicles/Mercedes W124")]
    public class W124Car : MonoBehaviour
    {
        [Header("Files next to the model")]
        [Tooltip("w124-rig.json")] public TextAsset rig;
        public AudioClip[] clips = new AudioClip[0];

        [Header("Driver")]
        [Range(0, 1)] public float throttle;
        [Range(0, 1)] public float brake;
        [Range(-540, 540)] public float steering;
        [Tooltip("E engine, I instruments, L light, K high beam, F fog, Z/C indicators, X hazard, O cabin lamp, W/S pedals, A/D steering, B horn, 1-4 gears P R N D. Switch off when the game has its own input.")]
        public bool keyboard = true;
        [Tooltip("On: the script works out speed itself. Off: the game writes Speed (m/s) from its own physics.")]
        public bool ownSpeed = true;

        [Header("Look and sound")]
        public bool createLights = true;
        [Range(0, 2)] public float glow = 1f;
        [Range(0, 1)] public float volume = 1f;
        [Tooltip("Listener sits in the cabin: the engine sounds muffled.")]
        public bool cabinSound;

        public int Key { get; private set; }
        public EngineState Engine { get; private set; }
        public float Rpm { get; private set; }
        public float Speed { get; set; }
        public Gear Gear { get; private set; }
        public LightSwitch Light { get; private set; }
        public bool HighBeam { get; private set; }
        public bool Fog { get; private set; }
        public int Turn { get; private set; }                  // -1 left, 0, 1 right
        public bool Hazard { get; private set; }
        public bool Dome { get; private set; }
        public bool Power => Key >= 2;
        public bool Running => Engine == EngineState.Running || Engine == EngineState.Starting && time > 1f;
        /// <summary>key, light, lever, lever_back, button, relay_on, relay_off, start, stop</summary>
        public event Action<string> Happened;

        // ---- what the driver does
        public void SetKey(int k)
        {
            k = Mathf.Clamp(k, 0, 2); if (k == Key) return;
            Say("key"); if (k < 2) StopEngine(); if (k >= 2 && Key < 2) sinceOn = 0; Key = k;
        }
        public void StartEngine()
        {
            if (Engine == EngineState.Running || Engine == EngineState.Starting) return;
            if (Key < 2) SetKey(2); if (Gear != Gear.P && Gear != Gear.N) Shift(Gear.N);
            Engine = EngineState.Starting; time = 0; Say("start");
        }
        public void StopEngine()
        {
            if (Engine != EngineState.Running && Engine != EngineState.Starting) return;
            Engine = EngineState.Stopping; time = 0; stopFrom = Rpm; Say("stop");
        }
        public void ToggleEngine() { if (Engine == EngineState.Running || Engine == EngineState.Starting) SetKey(0); else StartEngine(); }
        public void SetLight(LightSwitch v, bool high = false)
        {
            high &= v == LightSwitch.Low; if (v == Light && high == HighBeam) return;
            Say(v == Light ? "lever" : "light"); Light = v; HighBeam = high; if (v == LightSwitch.Off) Fog = false;
        }
        public void SetFog(bool v) { Say("light"); Fog = v; if (v && Light == LightSwitch.Off) Light = LightSwitch.Side; }
        public void SetTurn(int d) { d = Math.Sign(d); if (d == Turn) return; Say(d != 0 ? "lever" : "lever_back"); Turn = d; blink = 0; }
        public void SetHazard(bool v) { if (v == Hazard) return; Say("button"); Hazard = v; blink = 0; }
        public void SetDome(bool v) { if (v == Dome) return; Say("button"); Dome = v; }
        public void Shift(Gear g) { if (g == Gear || Mathf.Abs(Speed) > 1f && (g == Gear.P || g == Gear.R)) return; Say("lever"); Gear = g; ratio = 0; }
        public void Horn(bool v) { if (horn == null) return; if (v && !horn.isPlaying) horn.Play(); else if (!v) horn.Stop(); }

        // ---- inside
        sealed class Node { public Transform t; public Quaternion q; public Vector3 p; }
        sealed class Slot { public Material m; public Color own, sum; }
        sealed class Lamp { public string name; public List<Slot> slots = new List<Slot>(); public Color color; public bool ownColor; public float strength; }
        sealed class Loop { public AudioSource s; public float rpm; public bool load; public int step; }

        Json table; Json controls; Json engine;
        readonly Dictionary<string, Node> nodes = new Dictionary<string, Node>();
        readonly Dictionary<string, Vector2[]> gauges = new Dictionary<string, Vector2[]>();
        readonly Dictionary<string, float> shown = new Dictionary<string, float>(), level = new Dictionary<string, float>();
        readonly List<Lamp> lamps = new List<Lamp>(); readonly List<Slot> slots = new List<Slot>();
        readonly List<Loop> loops = new List<Loop>(); readonly List<float> steps = new List<float>();
        readonly Dictionary<string, List<UnityEngine.Light>> beams = new Dictionary<string, List<UnityEngine.Light>>();
        readonly List<Node> wheels = new List<Node>();
        Vector2[] startCurve, stopCurve, torque; float idle, limit, radius, period, onTime;
        AudioSource shot, engineShot, horn;
        float time, sinceOn, running, stopFrom, load, blink, temperature = 40, fuel = .62f, cut, roll; int ratio; bool lit;
        static readonly int EmissionColor = Shader.PropertyToID("_EmissionColor"), EmissiveColor = Shader.PropertyToID("_EmissiveColor"), BaseColor = Shader.PropertyToID("_BaseColor"), MainColor = Shader.PropertyToID("_Color");
        static readonly float[] Ratios = { 3.87f, 2.25f, 1.44f, 1f }; const float Final = 2.87f, Mass = 1525f;

        void Awake()
        {
            if (rig == null) { Debug.LogError("W124: put w124-rig.json into the field Rig.", this); enabled = false; return; }
            table = Json.Parse(rig.text); controls = table["controls"]; engine = table["engine"];
            idle = engine["idle"].F; limit = engine["limit"].F; torque = Curve(engine["torque"]); startCurve = Curve(engine["start"]["rpm"]); stopCurve = Curve(engine["stop"]["rpm"]);
            radius = table["wheels"]["radius"].F; period = table["indicator"]["period"].F; onTime = table["indicator"]["on"].F;
            var all = new Dictionary<string, Transform>(); foreach (var t in GetComponentsInChildren<Transform>(true)) if (!all.ContainsKey(t.name)) all.Add(t.name, t);
            foreach (var kv in all) if (kv.Key.StartsWith("mov_")) nodes[kv.Key] = Keep(kv.Value);
            foreach (var w in table["wheels"]["nodes"].List) if (all.TryGetValue(w.S, out var t)) wheels.Add(Keep(t));
            foreach (var g in table["gauges"].Map) { gauges[g.Key] = Curve(g.Value["points"]); shown[g.Key] = g.Key == "Coolant" ? 40 : g.Key == "Economy" ? 1 : 0; }
            if (nodes.Count == 0) Debug.LogError("W124: the model has no mov_ nodes. Add this component to the root of the imported FBX.", this);
            Axes(all); FindLamps(); if (createLights) MakeLights(all); MakeSound(); Show();
        }

        static Node Keep(Transform t) => new Node { t = t, q = t.localRotation, p = t.localPosition };
        static Vector2[] Curve(Json j) { var a = new Vector2[j.List.Count]; for (int i = 0; i < a.Length; i++) a[i] = new Vector2(j.List[i][0].F, j.List[i][1].F); return a; }
        static float At(Vector2[] c, float x)
        {
            if (x <= c[0].x) return c[0].y;
            for (int i = 1; i < c.Length; i++) if (x <= c[i].x) return Mathf.Lerp(c[i - 1].y, c[i].y, Mathf.InverseLerp(c[i - 1].x, c[i].x, x));
            return c[c.Length - 1].y;
        }

        void FindLamps()
        {
            var by = new Dictionary<string, List<Slot>>();                       // own copies of the lamp materials, so two cars do not share their lights
            var want = new HashSet<string>(); foreach (var l in table["lamps"].Map) foreach (var m in l.Value["materials"].List) want.Add(m.S);
            var made = new Dictionary<Material, Material>();
            foreach (var r in GetComponentsInChildren<Renderer>(true))
            {
                var ms = r.sharedMaterials; bool changed = false;
                for (int i = 0; i < ms.Length; i++)
                {
                    if (ms[i] == null) continue; string n = ms[i].name.Replace(" (Instance)", ""); if (!want.Contains(n)) continue;
                    if (!made.TryGetValue(ms[i], out var copy))
                    {
                        copy = new Material(ms[i]) { name = n }; made[ms[i]] = copy; copy.EnableKeyword("_EMISSION");
                        var s = new Slot { m = copy, own = (copy.HasProperty(BaseColor) ? copy.GetColor(BaseColor) : copy.HasProperty(MainColor) ? copy.GetColor(MainColor) : Color.white).linear };
                        slots.Add(s); if (!by.TryGetValue(n, out var list)) by[n] = list = new List<Slot>(); list.Add(s);
                    }
                    ms[i] = copy; changed = true;
                }
                if (changed) r.sharedMaterials = ms;
            }
            foreach (var l in table["lamps"].Map)
            {
                var c = l.Value["color"]; var lamp = new Lamp { name = l.Key, strength = l.Value["strength"].F, ownColor = c.IsNull }; if (!c.IsNull) lamp.color = new Color(c[0].F, c[1].F, c[2].F);
                foreach (var m in l.Value["materials"].List) if (by.TryGetValue(m.S, out var list)) lamp.slots.AddRange(list);
                lamps.Add(lamp);
            }
        }

        void MakeLights(Dictionary<string, Transform> all)
        {
            void Make(string node, string lamp, bool spot, float range, float power, float angle, bool front)
            {
                if (!all.TryGetValue(node, out var at)) return; var g = new GameObject(node + "_source"); g.transform.SetParent(transform, false); g.transform.position = at.position;
                Vector3 u = transform.TransformDirection(up), d = transform.TransformDirection(front ? ahead : -ahead); g.transform.rotation = Quaternion.LookRotation(d - u * (spot ? .07f : .3f), u); g.transform.position += d * .06f * size;
                var l = g.AddComponent<UnityEngine.Light>(); l.type = spot ? LightType.Spot : LightType.Point; l.range = range; l.spotAngle = angle; l.intensity = power; l.enabled = false; l.shadows = LightShadows.None;
                var c = table["lamps"][lamp]["color"]; l.color = new Color(c[0].F, c[1].F, c[2].F).gamma; if (!beams.TryGetValue(lamp, out var list)) beams[lamp] = list = new List<UnityEngine.Light>(); list.Add(l);
            }
            foreach (var s in new[] { "L", "R" })
            {
                Make("light_Head" + s, "main", true, 60, 3f, 62, true); Make("light_Fog" + s, "fog", true, 18, 1.6f, 95, true); string turn = s == "L" ? "turn_l" : "turn_r";
                Make("light_TurnFront" + s, turn, false, 3, 1f, 0, true); Make("light_TurnRear" + s, turn, false, 3, 1f, 0, false); Make("light_Brake" + s, "brake", false, 3.5f, 1.2f, 0, false); Make("light_Reverse" + s, "reverse", true, 8, 1.2f, 110, false);
            }
        }
        // axes and size of the car from its wheels, whatever the importer did with them
        void Axes(Dictionary<string, Transform> all)
        {
            if (!all.TryGetValue("grp_wheel_FL", out var fl) || !all.TryGetValue("grp_wheel_RL", out var rl) || !all.TryGetValue("grp_wheel_FR", out var fr)) return;
            var a = fl.position - rl.position; ahead = transform.InverseTransformDirection(a.normalized); up = transform.InverseTransformDirection(Vector3.Cross(a, fr.position - fl.position).normalized); size = a.magnitude / 2.831f;
        }
        Vector3 ahead = Vector3.forward, up = Vector3.up; float size = 1;

        void MakeSound()
        {
            AudioSource Source(string n, AudioClip c, bool loop) { var g = new GameObject("sound_" + n); g.transform.SetParent(transform, false); var s = g.AddComponent<AudioSource>(); s.clip = c; s.loop = loop; s.playOnAwake = false; s.spatialBlend = 1; s.minDistance = 3; s.maxDistance = 80; s.dopplerLevel = .4f; return s; }
            shot = Source("switches", null, false); shot.minDistance = 1; shot.maxDistance = 12; engineShot = Source("engine", null, false); horn = Source("horn", Clip("horn"), true); horn.volume = .8f;
            foreach (var l in engine["loops"].List)
            {
                float rpm = l["rpm"].F; bool ld = l["load"].F > .5f; var c = Clip(l["clip"].S); if (c == null) continue;
                if (!ld) steps.Add(Mathf.Log(rpm)); var s = Source(l["clip"].S, c, true); s.volume = 0; loops.Add(new Loop { s = s, rpm = rpm, load = ld, step = steps.Count - 1 });
            }
        }
        AudioClip Clip(string n) { foreach (var c in clips) if (c != null && c.name == n) return c; return null; }

        void Say(string e)
        {
            Happened?.Invoke(e); string f = e == "key" ? "switch_key" : e == "light" ? "switch_light" : e == "lever" ? "switch_lever" : e == "lever_back" ? "switch_lever_back" : e == "button" ? "switch_button" : e == "start" ? "engine_start" : e == "stop" ? "engine_stop" : e;
            var c = Clip(f); if (c == null || shot == null) return;
            if (e == "start" || e == "stop") { engineShot.Stop(); engineShot.clip = c; engineShot.volume = volume * (e == "start" ? 1f : .6f); engineShot.Play(); } else shot.PlayOneShot(c, volume);
        }

        void Update()
        {
#if ENABLE_LEGACY_INPUT_MANAGER
            if (keyboard) Keys();
#endif
            for (float left = Mathf.Min(Time.deltaTime, .25f); left > 1e-4f; left -= .02f) Step(Mathf.Min(.02f, left));
            Show(); Sound();
        }

#if ENABLE_LEGACY_INPUT_MANAGER
        void Keys()
        {
            if (Input.GetKeyDown(KeyCode.E)) ToggleEngine(); if (Input.GetKeyDown(KeyCode.I)) SetKey(Key >= 2 ? 0 : 2);
            if (Input.GetKeyDown(KeyCode.L)) SetLight((LightSwitch)(((int)Light + 1) % 3)); if (Input.GetKeyDown(KeyCode.K)) SetLight(LightSwitch.Low, !HighBeam); if (Input.GetKeyDown(KeyCode.F)) SetFog(!Fog);
            if (Input.GetKeyDown(KeyCode.Z)) SetTurn(Turn < 0 ? 0 : -1); if (Input.GetKeyDown(KeyCode.C)) SetTurn(Turn > 0 ? 0 : 1); if (Input.GetKeyDown(KeyCode.X)) SetHazard(!Hazard); if (Input.GetKeyDown(KeyCode.O)) SetDome(!Dome);
            if (Input.GetKeyDown(KeyCode.Alpha1)) Shift(Gear.P); if (Input.GetKeyDown(KeyCode.Alpha2)) Shift(Gear.R); if (Input.GetKeyDown(KeyCode.Alpha3)) Shift(Gear.N); if (Input.GetKeyDown(KeyCode.Alpha4)) Shift(Gear.D);
            throttle = Mathf.MoveTowards(throttle, Input.GetKey(KeyCode.W) ? 1 : 0, Time.deltaTime * 4); brake = Mathf.MoveTowards(brake, Input.GetKey(KeyCode.S) ? 1 : 0, Time.deltaTime * 6);
            steering = Mathf.MoveTowards(steering, (Input.GetKey(KeyCode.D) ? 540 : 0) - (Input.GetKey(KeyCode.A) ? 540 : 0), Time.deltaTime * 500); Horn(Input.GetKey(KeyCode.B));
        }
#endif

        void Step(float dt)
        {
            time += dt; sinceOn += dt; float a = Engine == EngineState.Running ? throttle : 0; load = Mathf.Lerp(load, a, dt * 9);
            if (Engine == EngineState.Starting) { Rpm = At(startCurve, time); if (time > startCurve[startCurve.Length - 1].x || time > 1.3f && throttle > 0) { Engine = EngineState.Running; time = 0; } }
            else if (Engine == EngineState.Stopping) { Rpm = At(stopCurve, time) * stopFrom / stopCurve[0].y; if (time > stopCurve[stopCurve.Length - 1].x) { Engine = EngineState.Off; Rpm = 0; } }
            running = Running ? running + dt : 0; Drive(dt, a); bool warm = Engine == EngineState.Running; temperature += ((warm ? 86 : 40) - temperature) * dt / (warm ? 45 : 200);
            if (Hazard || Power && Turn != 0) { blink = (blink + dt) % period; bool on = blink < onTime; if (on != lit) { lit = on; Say(on ? "relay_on" : "relay_off"); } } else if (lit) { lit = false; Say("relay_off"); }
            var now = DateTime.Now;
            Lag("Speed", Mathf.Abs(Speed) * 3.6f, .1f, dt); Lag("Rev", Rpm, .07f, dt); Lag("Fuel", Power ? fuel : 0, .7f, dt); Lag("Coolant", Power ? temperature : 40, .7f, dt); Lag("Oil", Running ? Mathf.Min(3, 1.1f + Rpm / 900) : 0, .35f, dt);
            Lag("Economy", Running ? .1f + .85f * load : 1, .2f, dt); shown["Hour"] = now.Hour % 12 + now.Minute / 60f; shown["Minute"] = now.Minute + now.Second / 60f;
        }
        void Lag(string n, float to, float t, float dt) { shown[n] += (to - shown[n]) * (1 - Mathf.Exp(-dt / t)); }

        void Drive(float dt, float a)                                           // engine, converter and four-speed automatic
        {
            float v = Mathf.Abs(Speed), force = 0; bool run = Engine == EngineState.Running, drive = Gear == Gear.D || Gear == Gear.R; if (cut > 0) { cut -= dt; a = 0; }
            float wheel = v / (2 * Mathf.PI * radius) * 60 * Final;
            if (run && drive)
            {
                float g = Gear == Gear.R ? 5.59f : Ratios[ratio], locked = wheel * g, want = Mathf.Max(locked, idle + a * 1500 * Mathf.Max(0, 1 - locked / 3200)); Rpm = Mathf.Lerp(Rpm, want, dt * 7);
                if (Gear == Gear.D) { if (locked > 1900 + a * 3800 && ratio < 3) ratio++; else if (locked < 950 + a * 1500 && ratio > 0 && wheel * Ratios[ratio - 1] < 1800 + a * 3600) ratio--; }
                float slip = Mathf.Min(1, locked / Mathf.Max(Rpm, 1)), t = a * At(torque, Rpm) + (v < 1.8f ? 26 : -22 * (1 - a) * slip); force = t * (1.5f - .5f * slip) * g * Final / radius * .8f;
            }
            else if (run)
            {
                float to = a > .02f ? idle + a * (limit + 700 - idle) : idle; Rpm += Mathf.Clamp((to - Rpm) * 4.2f, -3400, 7200 * a + 900) * dt; if (Rpm > limit) { Rpm = limit; cut = .07f; }
            }
            if (run) Rpm = Mathf.Max(Rpm, idle - 25 + 6 * Mathf.Sin(running * 2.3f));
            if (ownSpeed) { float drag = .5f * 1.2f * .31f * 2.05f * v * v + (v > .02f ? Mass * 9.81f * .013f : 0) + brake * Mass * 7.5f + (Gear == Gear.P ? 9e4f : 0); Speed = (Gear == Gear.R ? -1 : 1) * Mathf.Max(0, v + (force - drag) / Mass * dt); }
            roll += Speed / radius * dt * Mathf.Rad2Deg; roll %= 360;
        }

        // ---- showing it
        // Unity mirrors X on import. A turn about X lies in the YZ plane, so the angles of the table hold as they are; a shift along X changes its sign.
        void Turned(string node, float deg) { if (nodes.TryGetValue(node, out var n)) n.t.localRotation = n.q * Quaternion.AngleAxis(deg, Vector3.right); }
        void Pos(string control, string key) { var c = controls[control]; Turned(c["node"].S, c["positions"][key].F); }

        void Show()
        {
            foreach (var g in table["gauges"].Map) Turned(g.Value["node"].S, At(gauges[g.Key], shown[g.Key]));
            Pos("IgnitionKey", Engine == EngineState.Starting && time < .8f ? "start" : Key.ToString()); Pos("LightKnob", Light == LightSwitch.Off ? "off" : Light == LightSwitch.Side ? "side" : "low");
            Pos("ComboLever", Turn < 0 ? "left" : Turn > 0 ? "right" : "off"); Pos("HighBeam", HighBeam ? "on" : "off"); Pos("Hazard", Hazard ? "on" : "off");
            if (nodes.TryGetValue("mov_LightKnob", out var knob)) { knob.t.localPosition = knob.p; if (Fog) knob.t.position += knob.t.right * controls["LightKnob"]["pull"].F * size; }
            var s = controls["Selector"]; var p = s["positions"][Gear.ToString()]; Turned(s["node"].S, p[0].F); Turned(s["side"].S, p[1].F);
            Turned("mov_PedalBrake", controls["Brake"]["pressed"].F * brake); Turned("mov_PedalAccelerator", controls["Accelerator"]["pressed"].F * throttle); Turned("mov_SteeringWheel", steering);
            foreach (var w in wheels) { var q = w.q; if (w.t.name.EndsWith("FL") || w.t.name.EndsWith("FR")) q = Quaternion.AngleAxis(steering / 14, w.t.parent.InverseTransformDirection(transform.TransformDirection(up))) * q; w.t.localRotation = q * Quaternion.AngleAxis(roll, Vector3.right); }
            Lamps();
        }

        void Lamps()
        {
            float B(bool v) => v ? 1 : 0; bool p = Power, r = Running, l = lit, L = Light != LightSwitch.Off, test = p && running < .6f, left = l && (Hazard || Turn < 0), right = l && (Hazard || Turn > 0);
            level["main"] = Light == LightSwitch.Low ? HighBeam ? 1 : .5f : 0; level["side"] = level["tail"] = level["switches"] = B(L); level["fog"] = level["fog_rear"] = B(Fog); level["brake"] = B(brake > .02f); level["reverse"] = B(p && Gear == Gear.R);
            level["turn_l"] = level["tell_turn_l"] = B(left); level["turn_r"] = level["tell_turn_r"] = B(right); level["dome"] = B(Dome); level["cluster"] = L ? 1 : p ? .5f : 0; level["radio"] = level["radio_led"] = B(Key > 0); level["hazard"] = B(l && Hazard); level["tell_high_beam"] = B(HighBeam);
            level["tell_battery"] = B(p && !r); foreach (var n in new[] { "tell_oil", "tell_coolant", "tell_washer", "tell_bulb", "tell_brake_pad", "tell_brake" }) level[n] = B(test); level["tell_abs"] = B(p && running < 1.4f); level["tell_srs"] = B(p && sinceOn < 4);
            foreach (var s in slots) s.sum = Color.black;
            foreach (var lamp in lamps)
            {
                float v = level.TryGetValue(lamp.name, out var x) ? x * lamp.strength * glow : 0; if (v <= 0) continue;
                foreach (var s in lamp.slots) { var c = (lamp.ownColor ? s.own : lamp.color) * v; s.sum = new Color(Mathf.Max(s.sum.r, c.r), Mathf.Max(s.sum.g, c.g), Mathf.Max(s.sum.b, c.b)); }
            }
            foreach (var s in slots) { if (s.m.HasProperty(EmissionColor)) s.m.SetColor(EmissionColor, s.sum); if (s.m.HasProperty(EmissiveColor)) s.m.SetColor(EmissiveColor, s.sum * 300f); }      // HDRP counts in nits
            foreach (var b in beams) { bool on = level.TryGetValue(b.Key, out var v) && v > 0; foreach (var q in b.Value) { q.enabled = on; if (b.Key == "main") { q.range = HighBeam ? 110 : 60; q.spotAngle = HighBeam ? 48 : 62; } } }
        }

        void Sound()
        {
            float x = Mathf.Log(Mathf.Max(Rpm, 300)), fade = Engine == EngineState.Running ? Mathf.Min(1, .35f + time * 1.5f) : Engine == EngineState.Starting ? Mathf.Clamp01((time - 2.6f) / 1.5f) : 0, loud = fade * (.55f + .45f * Mathf.Min(1, Rpm / 4500)) * (.75f + .25f * load) * volume;
            foreach (var l in loops)
            {
                float c = steps[l.step], w = x < c ? l.step == 0 ? 1 : Mathf.Max(0, (x - steps[l.step - 1]) / (c - steps[l.step - 1])) : l.step == steps.Count - 1 ? 1 : Mathf.Max(0, (steps[l.step + 1] - x) / (steps[l.step + 1] - c));
                bool pair = false; foreach (var o in loops) pair |= o != l && o.step == l.step; if (pair) w *= l.load ? load : 1 - load;
                l.s.volume = Mathf.Sqrt(w) * loud; l.s.pitch = Mathf.Clamp(Rpm / l.rpm, .2f, 3); if (l.s.volume > .001f && !l.s.isPlaying) l.s.Play(); else if (l.s.volume <= .001f && l.s.isPlaying) l.s.Stop();
                Muffle(l.s);
            }
            Muffle(engineShot);
        }
        void Muffle(AudioSource s) { var f = s.GetComponent<AudioLowPassFilter>(); if (f == null) { if (!cabinSound) return; f = s.gameObject.AddComponent<AudioLowPassFilter>(); } f.enabled = cabinSound; f.cutoffFrequency = 950; }

        void OnDestroy() { foreach (var s in slots) if (s.m != null) Destroy(s.m); }
    }

    /// <summary>Small JSON reader: Unity's own cannot read dictionaries.</summary>
    public sealed class Json
    {
        public Dictionary<string, Json> Map; public List<Json> List; public string S; public float F; public bool IsNull;
        public Json this[string k] => Map[k]; public Json this[int i] => List[i];
        public static Json Parse(string s) { int i = 0; return Read(s, ref i); }
        static void Skip(string s, ref int i) { while (i < s.Length && (char.IsWhiteSpace(s[i]) || s[i] == ',' || s[i] == ':')) i++; }
        static Json Read(string s, ref int i)
        {
            Skip(s, ref i); char c = s[i];
            if (c == '{') { var m = new Dictionary<string, Json>(); i++; for (Skip(s, ref i); s[i] != '}'; Skip(s, ref i)) { var k = Text(s, ref i); m[k] = Read(s, ref i); } i++; return new Json { Map = m }; }
            if (c == '[') { var l = new List<Json>(); i++; for (Skip(s, ref i); s[i] != ']'; Skip(s, ref i)) l.Add(Read(s, ref i)); i++; return new Json { List = l }; }
            if (c == '"') return new Json { S = Text(s, ref i) };
            int a = i; while (i < s.Length && ",]} \r\n\t".IndexOf(s[i]) < 0) i++; var w = s.Substring(a, i - a);
            if (w == "null") return new Json { IsNull = true }; if (w == "true" || w == "false") return new Json { F = w == "true" ? 1 : 0, S = w };
            return new Json { F = float.Parse(w, System.Globalization.CultureInfo.InvariantCulture), S = w };
        }
        static string Text(string s, ref int i)
        {
            var b = new System.Text.StringBuilder(); for (i++; s[i] != '"'; i++) if (s[i] != '\\') b.Append(s[i]); else { i++; if (s[i] == 'u') { b.Append((char)Convert.ToInt32(s.Substring(i + 1, 4), 16)); i += 4; } else b.Append(s[i] == 'n' ? '\n' : s[i] == 't' ? '\t' : s[i]); }
            i++; return b.ToString();
        }
    }
}
