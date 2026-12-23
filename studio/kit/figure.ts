// KIT · FIGURE: a faceless 3D person (egg head, no eyes or mouth) with real joints and real clothes. Emotion lives in the POSE.
// Built once (makeFigure), then posed every frame (fig.pose(p)) from a pure function of the frame. Units: metres; 1.80 m tall.
// The LOOK is chosen per story (material + palette), so no two films have the same people:
//   porcelain  glossy white doll     plaster  matte cast, sculpted hair     facet  low-poly, cut like a stone
//   glow       rim-lit outline on black (the hunted man on a radar)         shadow  black silhouette (the unknown)
import * as THREE from "three";
import { dressMetal } from "./metal";
export type V3 = [number, number, number];
export type Skin = "porcelain" | "plaster" | "facet" | "glow" | "shadow" | "metal";
export type Look = {
  skin?: Skin; tint?: string; /** metal only: badge, buckle, lamp */ accent?: string;                 // body material and its colour
  top?: string; topKind?: "shirt" | "jacket" | "hoodie" | "coat" | "suit"; inner?: string;
  legs?: string; shoes?: string; gloves?: string;
  hair?: { color: string; kind?: "short" | "long" | "bun" }; hat?: { kind: "police" | "cap" | "beanie" | "flat"; color: string };
  mask?: string; glasses?: string; backpack?: string; vest?: { color: string; text?: string; tex?: THREE.Texture }; belt?: string; headlamp?: boolean;
  height?: number; build?: number;            // 1 = 1.80 m; build 0.85 slim … 1.2 heavy
};
export type Foot = { p: V3; yaw?: number; pitch?: number };
export type Pose = {
  pos: V3; yaw: number;                       // ground point under the hips; yaw 0 looks at +z
  hip?: number;                               // hip height, default 0.93
  lean?: number; side?: number; twist?: number;   // chest: forward, sideways, turn (rad)
  bend?: number;                              // extra curl of the upper back (rad): grief, sneaking, looking down
  head?: { yaw?: number; pitch?: number; roll?: number };
  footL: Foot; footR: Foot;                   // world
  handL?: V3; handR?: V3;                     // world targets; when missing the arms hang
  curlL?: number; curlR?: number;             // fingers 0 open … 1 fist
  elbowOut?: number;                          // 0 elbows down/back, 1 elbows out
};
export type Figure = { g: THREE.Group; look: Look; pose: (p: Pose) => void; handL: THREE.Object3D; handR: THREE.Object3D; head: THREE.Object3D; chest: THREE.Object3D; visible: (v: boolean) => void };

const D = { hip: 0.93, thigh: 0.45, shin: 0.43, ankle: 0.085, hipX: 0.095, spine: 0.27, chest: 0.27, shX: 0.185, up: 0.295, fore: 0.265, neck: 0.085 };
const v = (a: V3) => new THREE.Vector3(...a), Y = new THREE.Vector3(0, 1, 0);

/** smooth surface of revolution through [radius, y] points, squashed in z */
const lathe = (pts: [number, number][], sz = 1, seg = 28) => {
  const c = new THREE.CatmullRomCurve3(pts.map(([r, y]) => new THREE.Vector3(r, y, 0)), false, "centripetal").getPoints(pts.length * 5).map((p) => new THREE.Vector2(Math.max(0, p.x), p.y));
  const g = new THREE.LatheGeometry(c, seg); g.scale(1, 1, sz); g.computeVertexNormals(); return g;
};
/** limb from 0 to len along +y with closed round ends */
const limb = (a: number, b: number, len: number, belly = 0, seg = 18) => lathe([[0, -a], [a * 0.72, -a * 0.7], [a, 0], [(a + b) / 2 + belly, len * 0.38], [b, len], [b * 0.72, len + b * 0.7], [0, len + b]], 1, seg);

/** woven cloth: a small tileable normal-ish bump drawn once */
let weave: THREE.Texture | null = null;
const cloth = () => { if (weave) return weave; const c = document.createElement("canvas"); c.width = c.height = 64; const x = c.getContext("2d")!; const im = x.createImageData(64, 64);
  for (let j = 0; j < 64; j++) for (let i = 0; i < 64; i++) { const k = 128 + 60 * Math.sin((i + j) * Math.PI / 4) * 0.6 + 40 * Math.sin((i - j) * Math.PI / 8); im.data.set([k, k, k, 255], (j * 64 + i) * 4); }
  x.putImageData(im, 0, 0); weave = new THREE.CanvasTexture(c); weave.wrapS = weave.wrapT = THREE.RepeatWrapping; weave.repeat.set(30, 24); return weave; };
export const fabric = (color: string, rough = 0.86) => new THREE.MeshStandardMaterial({ color, roughness: rough, bumpMap: cloth(), bumpScale: 0.35 });

export const skinMat = (k: Skin, tint?: string): THREE.Material => {
  if (k === "plaster") return new THREE.MeshStandardMaterial({ color: tint ?? "#d9d5cd", roughness: 0.92 });
  if (k === "facet") return new THREE.MeshPhysicalMaterial({ color: tint ?? "#cfe4f2", roughness: 0.18, metalness: 0.05, clearcoat: 0.6, flatShading: true });
  if (k === "shadow") return new THREE.MeshStandardMaterial({ color: tint ?? "#0b0c10", roughness: 0.55 });
  if (k === "glow") { const m = new THREE.ShaderMaterial({ uniforms: { c: { value: new THREE.Color(tint ?? "#ff2a22") } },
    vertexShader: "varying vec3 n,w;void main(){vec4 p=modelViewMatrix*vec4(position,1.);n=normalMatrix*normal;w=-p.xyz;gl_Position=projectionMatrix*p;}",
    fragmentShader: "uniform vec3 c;varying vec3 n,w;void main(){float f=pow(1.-abs(dot(normalize(n),normalize(w))),2.4);gl_FragColor=vec4(c*(0.015+f*2.6),1.);}" }); return m; }
  return new THREE.MeshPhysicalMaterial({ color: tint ?? "#e9e7e3", roughness: 0.32, clearcoat: 0.7, clearcoatRoughness: 0.22 });
};

const ik = (a: THREE.Vector3, t: THREE.Vector3, l1: number, l2: number, pole: THREE.Vector3) => {
  const d = t.clone().sub(a); let L = d.length(); const max = (l1 + l2) * 0.998; if (L > max) { d.multiplyScalar(max / L); L = max; } if (L < 0.08) { d.set(0, -0.08, 0); L = 0.08; }
  const u = d.clone().normalize(), c = THREE.MathUtils.clamp((l1 * l1 + L * L - l2 * l2) / (2 * l1 * L), -1, 1), q = pole.clone().addScaledVector(u, -pole.dot(u)).normalize();
  return { mid: a.clone().addScaledVector(u, l1 * c).addScaledVector(q, l1 * Math.sqrt(1 - c * c)), end: a.clone().add(d) };
};
const aim = (o: THREE.Object3D, a: THREE.Vector3, b: THREE.Vector3) => { o.position.copy(a); o.quaternion.setFromUnitVectors(Y, b.clone().sub(a).normalize()); };

/** like aim, but with a fixed front: z turns towards `ref`, so sleeves, knees and palms never spin around their own axis */
const face = (o: THREE.Object3D, a: THREE.Vector3, b: THREE.Vector3, ref: THREE.Vector3) => { const y = b.clone().sub(a).normalize(), z = ref.clone().addScaledVector(y, -ref.dot(y)); if (z.lengthSq() < 1e-8) z.set(0, 1, 0).addScaledVector(y, -y.y); z.normalize(); o.position.copy(a); o.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(new THREE.Vector3().crossVectors(y, z), y, z)); };

export function makeFigure(look: Look = {}): Figure {
  const L = look, k = L.skin ?? "porcelain", all = k === "glow" || k === "shadow", g = new THREE.Group(), S = L.height ?? 1, B = L.build ?? 1; g.scale.setScalar(S);
  const metal = k === "metal", skin = skinMat(k, metal ? undefined : L.tint), fa = (c: string | undefined, r?: number) => (all || !c ? skin : k === "facet" ? new THREE.MeshPhysicalMaterial({ color: c, roughness: 0.3, clearcoat: 0.4, flatShading: true }) : fabric(c, r));
  const top = fa(L.top), legs = fa(L.legs), shoe = all ? skin : new THREE.MeshStandardMaterial({ color: L.shoes ?? "#17181c", roughness: 0.5 }), glove = L.gloves && !all ? new THREE.MeshStandardMaterial({ color: metal ? "#fff" : L.gloves, roughness: 0.6 }) : skin;
  const seg = k === "facet" ? 7 : 28, sl = k === "facet" ? 6 : 18, add = (geo: THREE.BufferGeometry, m: THREE.Material, p: THREE.Object3D) => { const me = new THREE.Mesh(geo, m); me.castShadow = me.receiveShadow = true; p.add(me); return me; };
  const node = () => { const o = new THREE.Group(); g.add(o); return o; }, dressed = !!L.top, coat = L.topKind === "coat", puff = dressed ? (L.topKind === "hoodie" || L.topKind === "jacket" ? 1.13 : 1.06) : 1;
  const pel = node(), ch = node(), hd = node(), arm = [0, 1].map(() => ({ u: node(), f: node(), h: node() })), leg = [0, 1].map(() => ({ t: node(), s: node(), f: node() })), seams: THREE.Object3D[] = []; let after = () => {}, rest = false;
  if (!metal) {
  // pelvis, chest
  add(lathe([[0, -0.1], [0.1 * B, -0.085], [0.152 * B, -0.02], [0.15 * B, 0.06], [0.132 * B, 0.15], [0.135 * B, 0.24], [0, 0.27]], 0.74, seg), L.legs ? legs : skin, pel);
  const chest: [number, number][] = [[0, -0.16], [0.13 * B, -0.15], [0.137 * B, -0.05], [0.152 * B, 0.07], [0.178 * B, 0.17], [0.172 * B, 0.235], [0.118 * B, 0.285], [0.062, 0.31], [0, 0.32]];
  add(lathe(chest.map(([r, y]) => [r * puff, y]), 0.68, seg), dressed ? top : skin, ch);
  if (dressed) {
    // the hem hangs over the pelvis: jacket short, coat to the knees
    const hem = add(lathe(coat ? [[0.15 * B * puff, 0.27], [0.166 * B, 0.08], [0.178 * B, -0.15], [0.205 * B, -0.46], [0.198 * B, -0.47]] : [[0.142 * B * puff, 0.27], [0.156 * B * puff, 0.06], [0.163 * B * puff, -0.05], [0.158 * B * puff, -0.085], [0.142 * B, -0.085]], 0.78, seg), top, pel); (hem.material as THREE.Material).side = THREE.DoubleSide;
    const dark = all ? skin : new THREE.MeshStandardMaterial({ color: new THREE.Color(L.top!).multiplyScalar(0.55), roughness: 0.8 });
    if (L.topKind !== "shirt" && L.topKind !== undefined) { // front opening + collar
      if (L.inner) { const s = new THREE.Shape(); { const N = 12; for (let i = 0; i <= N; i++) { const y = 0.285 - (0.21 * i) / N; (i ? s.lineTo : s.moveTo).call(s, -0.006 - 0.056 * (1 - i / N), y); } for (let i = N; i >= 0; i--) s.lineTo(0.006 + 0.056 * (1 - i / N), 0.285 - (0.21 * i) / N); } const q = add(new THREE.ShapeGeometry(s, 1), fa(L.inner), ch); { const a = q.geometry.attributes.position; for (let i = 0; i < a.count; i++) { const y = a.getY(i), P: [number, number][] = [[0.06, 0.151], [0.12, 0.167], [0.17, 0.178], [0.235, 0.172], [0.285, 0.12], [0.31, 0.062]]; let n = 0; while (n < 4 && y > P[n + 1][0]) n++; const R = P[n][1] + ((P[n + 1][1] - P[n][1]) * (y - P[n][0])) / (P[n + 1][0] - P[n][0]), x = a.getX(i) / (R * puff); a.setZ(i, R * B * puff * 0.68 * Math.sqrt(Math.max(0, 1 - x * x)) + 0.02); } q.geometry.computeVertexNormals(); } (q.material as THREE.Material).side = THREE.DoubleSide; }
      const zip = add(new THREE.BoxGeometry(0.008, 0.36, 0.006), dark, ch); zip.position.set(0, 0.03, 0.108 * B * puff); zip.rotation.x = 0.07;
    }
    const col = add(new THREE.TorusGeometry(0.07, L.topKind === "hoodie" ? 0.036 : 0.018, 8, 22), L.topKind === "hoodie" ? top : dark, ch); col.rotation.x = Math.PI / 2 - 0.25; col.position.set(0, 0.29, L.topKind === "hoodie" ? -0.025 : 0.0); if (L.topKind === "hoodie") col.scale.set(1.25, 1.35, 1);
  }
  if (L.belt && !all) { const b = add(lathe([[0.158 * B, 0], [0.164 * B, 0.02], [0.158 * B, 0.045]], 0.78, seg), new THREE.MeshStandardMaterial({ color: L.belt, roughness: 0.5 }), pel); b.position.y = -0.03; for (const x of [-0.13, 0.12]) { const q = add(new THREE.BoxGeometry(0.05, 0.09, 0.05), b.material as THREE.Material, pel); q.position.set(x * B, -0.03, 0.07); } }
  if (L.vest && !all) { const m = new THREE.MeshStandardMaterial({ color: L.vest.color, roughness: 0.75 }), ve = add(lathe([[0.15 * B, -0.1], [0.166 * B, 0.03], [0.194 * B, 0.15], [0.19 * B, 0.225], [0.13 * B, 0.27]].map(([r, y]) => [r * puff, y]) as [number, number][], 0.74, seg), m, ch); m.side = THREE.DoubleSide; void ve;
    if (L.vest.text) for (const s of [1, -1]) { const t = add(new THREE.PlaneGeometry(0.23, 0.07), new THREE.MeshStandardMaterial({ map: textTex(L.vest.text), transparent: true, roughness: 0.4, emissive: "#ffffff", emissiveIntensity: 0.25, emissiveMap: textTex(L.vest.text) }), ch); t.castShadow = false; t.position.set(0, 0.14, s * 0.147 * B * puff); if (s < 0) t.rotation.y = Math.PI; } }
  if (L.backpack && !all) { const m = fabric(L.backpack), q = add(new THREE.CapsuleGeometry(0.115, 0.2, 6, 14), m, ch); q.scale.set(1.15, 1, 0.75); q.position.set(0, 0.06, -0.19 * B); for (const x of [-1, 1]) { const s = add(new THREE.TorusGeometry(0.12, 0.014, 6, 16, Math.PI), m, ch); s.rotation.set(0, Math.PI / 2, 0); s.rotation.order = "YXZ"; s.position.set(x * 0.1, 0.16, -0.01); } }
  // neck + egg head (centre at y = 0.13)
  add(limb(0.05, 0.046, 0.09, 0, sl), L.mask ? fa(L.mask) : skin, hd).position.y = -0.05;
  const egg = lathe([[0, -0.002], [0.034, 0.004], [0.062, 0.04], [0.082, 0.1], [0.087, 0.155], [0.074, 0.212], [0.04, 0.245], [0, 0.254]], 1.16, k === "facet" ? 7 : 32); add(egg, L.mask ? fa(L.mask) : skin, hd).position.z = 0.012;
  if (L.mask && !all) { const e = add(new THREE.SphereGeometry(0.089, 24, 8, Math.PI * 0.18, Math.PI * 0.64, 1.28, 0.3), skin, hd); e.position.set(0, 0.125, 0.016); e.scale.set(1.0, 0.9, 1.16); }
  if (L.hair && !all) { const m = new THREE.MeshStandardMaterial({ color: L.hair.color, roughness: 0.62, flatShading: k === "facet" }), h = add(new THREE.SphereGeometry(0.096, k === "facet" ? 8 : 32, 18, 0, Math.PI * 2, 0, 1.72), m, hd); // tilted cap: high on the forehead, low at the nape; sculpted ridges
    const p = h.geometry.attributes.position; for (let i = 0; i < p.count; i++) { const a = Math.atan2(p.getX(i), p.getZ(i)), r = 1 + 0.035 * Math.sin(a * 9 + p.getY(i) * 60) * (p.getY(i) < 0.085 ? 1 : 0); p.setXYZ(i, p.getX(i) * r, p.getY(i) * r, p.getZ(i) * r); } h.geometry.computeVertexNormals(); h.position.set(0, 0.158, -0.004); h.rotation.x = -0.55; h.scale.set(1, 1.06, 1.17);
    if (L.hair.kind === "long") { const q = add(new THREE.CapsuleGeometry(0.075, 0.14, 6, 16), m, hd); q.scale.set(1.1, 1, 0.55); q.position.set(0, 0.05, -0.075); } if (L.hair.kind === "bun") add(new THREE.SphereGeometry(0.04, 16, 12), m, hd).position.set(0, 0.2, -0.115); }
  if (L.hat && !all) { const m = fabric(L.hat.color, 0.7), blk = new THREE.MeshStandardMaterial({ color: "#0c0d11", roughness: 0.25 });
    if (L.hat.kind === "police") { add(lathe([[0.094, 0], [0.096, 0.045], [0.135, 0.085], [0.128, 0.1], [0, 0.112]], 1.08, 30), m, hd).position.set(0, 0.178, 0); const b = add(new THREE.CylinderGeometry(0.097, 0.097, 0.022, 30, 1, true), blk, hd); b.position.set(0, 0.19, 0); b.scale.z = 1.08; const vis = add(new THREE.CylinderGeometry(0.1, 0.112, 0.008, 24, 1, false, -1.1, 2.2), blk, hd); vis.position.set(0, 0.178, 0.045); vis.rotation.x = 0.3; add(new THREE.CylinderGeometry(0.02, 0.02, 0.006, 6), new THREE.MeshStandardMaterial({ color: "#cfd6e4", metalness: 0.9, roughness: 0.3 }), hd).position.set(0, 0.235, 0.123); hd.children[hd.children.length - 1].rotation.x = Math.PI / 2 - 0.35; }
    else { const h = add(new THREE.SphereGeometry(0.099, 28, 14, 0, Math.PI * 2, 0, L.hat.kind === "beanie" ? 1.62 : 1.5), m, hd); h.position.set(0, 0.165, 0.003); h.rotation.x = -0.16; h.scale.set(1, L.hat.kind === "flat" ? 0.72 : 1.05, 1.17); if (L.hat.kind === "beanie") { const r = add(new THREE.TorusGeometry(0.097, 0.014, 8, 28), m, hd); r.rotation.x = Math.PI / 2 - 0.16; r.position.set(0, 0.16, 0.002); r.scale.y = 1.17; } else { const vis = add(new THREE.CylinderGeometry(0.095, 0.095, 0.009, 24, 1, false, -1.25, 2.5), m, hd); vis.position.set(0, 0.18, L.hat.kind === "flat" ? 0.05 : 0.085); vis.rotation.x = 0.16; } } }
  if (L.glasses && !all) { const m = new THREE.MeshStandardMaterial({ color: L.glasses, roughness: 0.3, metalness: 0.4 }); for (const x of [-1, 1]) { const t = add(new THREE.TorusGeometry(0.026, 0.0042, 8, 24), m, hd); t.position.set(x * 0.034, 0.142, 0.112); t.rotation.y = x * 0.22; const s = add(new THREE.CylinderGeometry(0.003, 0.003, 0.11, 6), m, hd); s.rotation.x = Math.PI / 2; s.position.set(x * 0.083, 0.148, 0.055); } }
  if (L.headlamp && !all) { const r = add(new THREE.TorusGeometry(0.094, 0.006, 6, 28), new THREE.MeshStandardMaterial({ color: "#222" }), hd); r.rotation.x = Math.PI / 2; r.position.y = 0.19; r.scale.y = 1.17; add(new THREE.SphereGeometry(0.018, 14, 10), new THREE.MeshBasicMaterial({ color: new THREE.Color(8, 7.4, 6) }), hd).position.set(0, 0.192, 0.115); }
  // limbs
  const sp = dressed ? puff * 1.05 : 1;
  arm.forEach((a, i) => { const w = (r: number) => r * (dressed ? sp : 1) * (0.7 + 0.3 * B);
    add(limb(w(0.056), w(0.044), D.up, 0.004, sl), dressed ? top : skin, a.u); const short = L.topKind === "shirt"; add(limb(w(0.0445), short ? 0.029 : w(0.034), D.fore - (short || !dressed ? 0 : 0.012), 0.003, sl), dressed && !short ? top : skin, a.f);
    if (dressed && !short) { const c = add(new THREE.CylinderGeometry(w(0.0365), w(0.0365), 0.022, 18), top, a.f); c.position.y = D.fore - 0.02; } else if (short) { const c = add(new THREE.CylinderGeometry(w(0.05), w(0.047), 0.03, 18), top, a.u); c.position.y = D.up - 0.03; }
    // hand: palm + four fingers + thumb, all hinged so a fist really closes
    const pm = add(new THREE.BoxGeometry(0.066, 0.076, 0.026, 3, 3, 2), glove, a.h); { const p = pm.geometry.attributes.position, q = new THREE.Vector3(); for (let n = 0; n < p.count; n++) { q.fromBufferAttribute(p, n); const e = q.clone().divide(new THREE.Vector3(0.033, 0.038, 0.013)), s = Math.max(Math.abs(e.x), Math.abs(e.y), Math.abs(e.z)) / Math.max(1e-6, e.length()); p.setXYZ(n, q.x * (0.55 + 0.45 * s) * 1.1, q.y * (0.6 + 0.4 * s) * 1.1, q.z * (0.6 + 0.4 * s) * 1.2); } pm.geometry.computeVertexNormals(); } pm.position.y = 0.04;
    const fg = new THREE.Group(); fg.name = "fingers"; a.h.add(fg); for (let n = 0; n < 4; n++) { const r = new THREE.Group(); r.position.set((n - 1.5) * 0.0165, 0.074, 0); const f1 = add(new THREE.CapsuleGeometry(0.0088, 0.03, 4, 8), glove, r); f1.position.y = 0.016; const r2 = new THREE.Group(); r2.position.y = 0.036; const f2 = add(new THREE.CapsuleGeometry(0.0078, 0.026, 4, 8), glove, r2); f2.position.y = 0.012; r.add(r2); fg.add(r); }
    const th = add(new THREE.CapsuleGeometry(0.0105, 0.034, 4, 8), glove, a.h); th.position.set(i ? 0.038 : -0.038, 0.042, 0.012); th.rotation.set(0.5, 0, i ? -0.65 : 0.65); });
  leg.forEach((l) => { const w = (r: number) => r * (L.legs ? 1.1 : 1) * (0.6 + 0.4 * B); add(limb(w(0.079), w(0.054), D.thigh, 0.006, sl), L.legs ? legs : skin, l.t); add(limb(w(0.0545), w(L.legs ? 0.044 : 0.034), D.shin - (L.legs ? 0.03 : 0), 0.006, sl), L.legs ? legs : skin, l.s);
    const s = add(new THREE.SphereGeometry(0.05, 20, 14), shoe, l.f); { const p = s.geometry.attributes.position; for (let i = 0; i < p.count; i++) { let x = p.getX(i), y = p.getY(i), z = p.getZ(i); z = z * 2.75 + 0.052; y = y * (z > 0.06 ? 0.72 : 1.1) - (z > 0.06 ? 0.012 : 0); x *= 0.88 + 0.12 * Math.sin(z * 14); p.setXYZ(i, x, Math.max(y, -0.045), z); } s.geometry.computeVertexNormals(); } s.position.y = -0.04;
    if (!all) { const so = add(new THREE.BoxGeometry(0.076, 0.016, 0.235), new THREE.MeshStandardMaterial({ color: "#0b0b0d", roughness: 0.8 }), l.f); so.position.set(0, -0.078, 0.052); } });
  // visible joint seams on a naked doll
  if (!dressed && k === "porcelain") { const m = new THREE.MeshStandardMaterial({ color: "#6d6b69", roughness: 0.6 }); for (const a of arm) { const t = add(new THREE.TorusGeometry(0.046, 0.0022, 6, 24), m, a.f); t.rotation.x = Math.PI / 2; seams.push(t); } }
  }

  const pose = (p: Pose) => {
    const inv = 1 / S, W = (a: V3) => v(a).sub(o).applyAxisAngle(Y, -p.yaw).multiplyScalar(inv), o = v(p.pos); g.position.copy(o); g.rotation.set(0, p.yaw, 0);
    const lean = p.lean ?? 0, hip0 = p.hip ?? D.hip, hipY = hip0 + (metal && !rest ? 0.04 * THREE.MathUtils.smoothstep(hip0, 0.84, 0.91) : 0), H = new THREE.Vector3(0, hipY, 0), qp = new THREE.Quaternion().setFromEuler(new THREE.Euler(lean * 0.45, (p.twist ?? 0) * -0.35, (p.side ?? 0) * 0.5)); pel.position.copy(H); pel.quaternion.copy(qp);
    const wa = new THREE.Vector3(0, D.spine - 0.03, 0).applyQuaternion(qp).add(H), qc = new THREE.Quaternion().setFromEuler(new THREE.Euler(lean + (p.bend ?? 0), p.twist ?? 0, p.side ?? 0, "YXZ")); ch.position.copy(wa); ch.quaternion.copy(qc);
    const nk = new THREE.Vector3(0, D.chest + 0.055, 0).applyQuaternion(qc).add(wa); hd.position.copy(nk); hd.quaternion.copy(new THREE.Quaternion().setFromEuler(new THREE.Euler((lean + (p.bend ?? 0)) * 0.45, (p.twist ?? 0) * 0.5, 0, "YXZ"))).multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(p.head?.pitch ?? 0, p.head?.yaw ?? 0, p.head?.roll ?? 0, "YXZ")));
    for (const i of [0, 1]) { const sx = i ? -1 : 1, F = i ? p.footR : p.footL, hj = new THREE.Vector3(sx * D.hipX * B, -0.03, 0).applyQuaternion(qp).add(H), fy = (F.yaw ?? p.yaw) - p.yaw, an = W(F.p), pit = F.pitch ?? 0; an.y += D.ankle;
      an.add(new THREE.Vector3(0, Math.max(0, Math.sin(pit)) * 0.12, -Math.max(0, Math.sin(pit)) * 0.03).applyAxisAngle(Y, fy)); const s = ik(hj, an, D.thigh, D.shin, new THREE.Vector3(Math.sin(fy) * 0.6 + sx * 0.1, 0.05, 1)); if (metal) { const fr = new THREE.Vector3(Math.sin(fy) * 0.5, 0.3, 1); face(leg[i].t, hj, s.mid, fr); face(leg[i].s, s.mid, s.end, fr); } else { aim(leg[i].t, hj, s.mid); aim(leg[i].s, s.mid, s.end); } leg[i].f.position.copy(s.end); leg[i].f.rotation.set(pit, fy, 0, "YXZ");
      const sh = new THREE.Vector3(sx * D.shX * (0.7 + 0.3 * B), 0.215, 0).applyQuaternion(qc).add(wa), ht = i ? p.handR : p.handL, tg = ht ? W(ht) : sh.clone().add(new THREE.Vector3(sx * 0.07, -0.53, 0.06).applyAxisAngle(Y, (p.twist ?? 0) * 0.6)), eo = p.elbowOut ?? 0.25;
      const e = ik(sh, tg, D.up, D.fore, new THREE.Vector3(sx * (0.25 + eo), -0.55, -0.75).applyAxisAngle(Y, p.twist ?? 0)); arm[i].h.position.copy(e.end); if (metal) { const inn = sh.clone().add(e.end).multiplyScalar(0.5).sub(e.mid).multiplyScalar(12).add(new THREE.Vector3(0, 0.12, 0.4).applyQuaternion(qc)); face(arm[i].u, sh, e.mid, inn); face(arm[i].f, e.mid, e.end, inn); face(arm[i].h, e.end, e.end.clone().multiplyScalar(2).sub(e.mid), new THREE.Vector3(-sx, 0, -0.6)); } else { aim(arm[i].u, sh, e.mid); aim(arm[i].f, e.mid, e.end); arm[i].h.quaternion.copy(arm[i].f.quaternion); }
      const cu = (i ? p.curlR : p.curlL) ?? 0.35; (arm[i].h.getObjectByName("fingers") as THREE.Group).children.forEach((r) => { r.rotation.x = cu * 1.55; r.children[1].rotation.x = cu * 1.7; const t = r.children[1].getObjectByName("tip"); if (t) t.rotation.x = cu * 1.1; }); }
    after();
  };
  if (metal) { // sculpted in one rest pose, then bent by the bones
    arm.forEach((a) => { const q = new THREE.Group(); q.name = "fingers"; a.h.add(q); }); const s0 = g.scale.x; rest = true; pose({ pos: [0, 0, 0], yaw: 0, footL: { p: [0.115 * s0, 0, 0] }, footR: { p: [-0.115 * s0, 0, 0] }, handL: [0.68 * s0, 1.03 * s0, 0.01], handR: [-0.68 * s0, 1.03 * s0, 0.01] }); arm.forEach((a) => a.h.clear()); after = dressMetal({ g, pel, ch, hd, arm, leg }, L.vest?.text ? { ...L, vest: { ...L.vest, tex: textTex(L.vest.text) } } : L, B).update; after(); rest = false; }
  return { g, look, pose, handL: arm[0].h, handR: arm[1].h, head: hd, chest: ch, visible: (b) => { g.visible = b; } };
}
const texts = new Map<string, THREE.Texture>();
export function textTex(t: string, color = "#fff", w = 512, h = 156, font = "800 120px Montserrat, Arial Black, Arial", bg?: string) { const key = [t, color, w, h, font, bg].join("|"); let q = texts.get(key); if (q) return q; const c = document.createElement("canvas"); c.width = w; c.height = h; const x = c.getContext("2d")!; if (bg) { x.fillStyle = bg; x.fillRect(0, 0, w, h); } x.fillStyle = color; x.font = font; x.textAlign = "center"; x.textBaseline = "middle"; const L = t.split("\n"); const s = Math.min(1, (w * 0.92) / Math.max(...L.map((l) => x.measureText(l).width))); x.translate(w / 2, h / 2); x.scale(s, s); L.forEach((l, i) => x.fillText(l, 0, ((i - (L.length - 1) / 2) * h) / L.length / s)); q = new THREE.CanvasTexture(c); q.colorSpace = THREE.SRGBColorSpace; q.anisotropy = 8; texts.set(key, q); return q; }
