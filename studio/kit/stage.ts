// KIT · STAGE: light, air and lens. Mostly dark, one motivated source per place, rim light, haze, soft grain (references/look.md).
// Lights come from a FIXED pool (3 spots with shadow, 3 without, 6 points): describe them as cues with a time window and the stage hands them out per frame.
import * as THREE from "three";
import { EffectComposer } from "three/examples/jsm/postprocessing/EffectComposer.js";
import { Pass, FullScreenQuad } from "three/examples/jsm/postprocessing/Pass.js";
import { UnrealBloomPass } from "three/examples/jsm/postprocessing/UnrealBloomPass.js";
import { ShaderPass } from "three/examples/jsm/postprocessing/ShaderPass.js";
import { RoomEnvironment } from "three/examples/jsm/environments/RoomEnvironment.js";
import type { V3 } from "./figure";
import { ramp } from "./motion";
import type { Cam } from "./camera";
import { Mirrors } from "./mirror"; import { CALM, type Fx } from "./hook";

type Fn<T> = T | ((f: number) => T);
const val = <T,>(x: Fn<T>, f: number): T => (typeof x === "function" ? (x as (f: number) => T)(f) : x);
export type LightCue = { f0?: number; f1?: number; fade?: number; kind: "spot" | "point"; pos: Fn<V3>; to?: Fn<V3>; color: Fn<string>; power: Fn<number>; angle?: number; soft?: number; reach?: number; shadow?: boolean; beam?: number; beamLen?: number };
export type Air = { f: number; fog: string; density: number; sky: string; ground: string; hemi: number; env?: number; expo?: number; sat?: number; tint?: string; /** 0 soft … 1 hard black and white points */ contrast?: number };

const beamMat = (c: string) => new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, uniforms: { c: { value: new THREE.Color(c) }, k: { value: 1 } },
  vertexShader: "varying vec3 n,w;varying float t;void main(){t=uv.y;vec4 p=modelViewMatrix*vec4(position,1.);n=normalMatrix*normal;w=-p.xyz;gl_Position=projectionMatrix*p;}",
  fragmentShader: "uniform vec3 c;uniform float k;varying vec3 n,w;varying float t;void main(){float e=pow(abs(dot(normalize(n),normalize(w))),2.2);float near=smoothstep(.2,1.6,length(w));gl_FragColor=vec4(c*k*e*near*pow(t,2.2),1.);}" });

export class Stage {
  sh: THREE.SpotLight[] = []; sp: THREE.SpotLight[] = []; pt: THREE.PointLight[] = []; hemi = new THREE.HemisphereLight(); beams = new Map<LightCue, THREE.Mesh>(); dust: THREE.Points;
  mirrors: Mirrors; live: { pos: V3; to?: V3; color: THREE.Color; power: number }[] = []; comp: EffectComposer; lens: LensPass; grade: ShaderPass; bloom: UnrealBloomPass;
  constructor(public scene: THREE.Scene, public gl: THREE.WebGLRenderer, public cam: THREE.PerspectiveCamera, public cues: LightCue[], public air: Air[], w: number, h: number) {
    cam.layers.enable(3); gl.shadowMap.enabled = true; gl.shadowMap.type = THREE.PCFSoftShadowMap; gl.toneMapping = THREE.NoToneMapping;
    const spot = (s: boolean) => { const l = new THREE.SpotLight("#fff", 0, 0, 0.6, 0.6, 1.6); l.castShadow = s; if (s) { l.shadow.mapSize.set(1536, 1536); l.shadow.bias = -0.0006; l.shadow.normalBias = 0.015; l.shadow.radius = 5; l.shadow.camera.near = 0.15; l.shadow.camera.far = 40; } scene.add(l, l.target); return l; };
    for (let i = 0; i < 3; i++) { this.sh.push(spot(true)); this.sp.push(spot(false)); } for (let i = 0; i < 6; i++) { const p = new THREE.PointLight("#fff", 0, 0, 1.7); this.pt.push(p); scene.add(p); }
    scene.add(this.hemi); scene.fog = new THREE.FogExp2("#000", 0.03); const pm = new THREE.PMREMGenerator(gl); scene.environment = pm.fromScene(new RoomEnvironment(), 0.035).texture;
    this.mirrors = new Mirrors(scene, gl);
    // floating dust around the camera
    const N = 420, p = new Float32Array(N * 3); for (let i = 0; i < N * 3; i++) p[i] = (Math.abs(Math.sin(i * 127.1 + 11.7) * 43758.5) % 1) * 8; const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.BufferAttribute(p, 3));
    this.dust = new THREE.Points(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { c: { value: new THREE.Vector3() }, t: { value: 0 }, k: { value: 1 }, h: { value: h } }, vertexShader: "uniform vec3 c;uniform float t,h;varying float a;void main(){vec3 q=position+vec3(sin(t*.3+position.y*3.)*.2,t*.06,cos(t*.25+position.x*2.)*.2);q=mod(q-c+4.,8.)-4.+c;vec4 p=viewMatrix*vec4(q,1.);a=smoothstep(.4,1.2,-p.z)*smoothstep(4.,2.,-p.z);gl_PointSize=h*.0035/max(.3,-p.z)*1.6;gl_Position=projectionMatrix*p;}", fragmentShader: "uniform float k;varying float a;void main(){float d=length(gl_PointCoord-.5);gl_FragColor=vec4(vec3(.5,.5,.48)*a*k*smoothstep(.5,.0,d),1.);}" })); this.dust.frustumCulled = false; scene.add(this.dust);
    this.comp = new EffectComposer(gl, new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType })); this.comp.setPixelRatio(1); this.comp.setSize(w, h); this.lens = new LensPass(scene, cam, w, h); this.comp.addPass(this.lens); this.bloom = new UnrealBloomPass(new THREE.Vector2(w / 2, h / 2), 0.34, 0.55, 1.15); this.comp.addPass(this.bloom);
    this.grade = new ShaderPass({ uniforms: { tDiffuse: { value: null }, f: { value: 0 }, expo: { value: 1 }, sat: { value: 1 }, con: { value: 0 }, tint: { value: new THREE.Color("#fff") }, tear: { value: 0 }, split: { value: 0 }, zoom: { value: 0 }, flash: { value: 0 }, lit: { value: 1 }, mono: { value: 0 }, rew: { value: 0 } }, vertexShader: "varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,0.,1.);}",
      fragmentShader: `uniform sampler2D tDiffuse;uniform float f,expo,sat,con,tear,split,zoom,flash,lit,mono,rew;uniform vec3 tint;varying vec2 u;
      float h(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
      vec3 aces(vec3 x){return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.);}
      vec3 G(vec2 p,vec2 a){return vec3(texture2D(tDiffuse,p+a).r,texture2D(tDiffuse,p).g,texture2D(tDiffuse,p-a).b);}
      void main(){vec2 d=u-.5,p=u;float r=dot(d*vec2(.8,1.),d*vec2(.8,1.)),k=floor(f/2.);
      if(tear>.001){float n=5.+floor(h(vec2(k,3.))*22.),s=floor(u.y*n),q=h(vec2(s+1.,k+7.));if(q>.45)p.x+=(h(vec2(k+2.,s+5.))-.5)*tear*.42;float w=h(vec2(floor(u.y*7.)+floor(u.x*4.)*9.,k+1.));if(w>.9)p.y+=(w-.95)*tear*1.6;p=fract(p);}
      if(rew>.001){float y=fract(u.y*1.4+f*.13);p.x=fract(p.x+rew*(.012*sin(u.y*60.+f*2.)+.09*smoothstep(.86,1.,y)));}
      vec2 a=d*r*.006+vec2(split*.034,0.);vec3 c=G(p,a);
      if(zoom>.001){c=vec3(0.);for(int i=0;i<14;i++){c+=min(G(.5+(p-.5)*(1.-zoom*.3*float(i)/13.),a),vec3(4.));}c/=14.;}
      c*=expo*tint*(1.-r*.85);c=aces(c*.92);vec3 cs=pow(max(c,0.),vec3(1./2.2));cs=mix(cs,smoothstep(vec3(.03),vec3(.93),cs),con);c=pow(cs,vec3(2.2));float l=dot(c,vec3(.2126,.7152,.0722));c=mix(vec3(l),c,sat);if(mono>.001){float g=smoothstep(.12,.4,(c.r-c.b)/max(c.r,.02))*smoothstep(.32,.6,c.g/max(c.r,.02));c=mix(c,mix(vec3(l)*.72,c*1.12,g),mono);}c*=mix(1.,.72+.5*step(.5,fract(u.y*170.)),rew);c=(c*(1.+flash*.5)+vec3(1.,.6,.14)*flash*(.05+.75*l))*lit;c=mix(vec3(1.055)*pow(max(c,0.),vec3(1./2.4))-.055,c*12.92,step(c,vec3(.0031308)));
      c+=(h(floor(gl_FragCoord.xy/1.5)+mod(f,97.)*1.37)-.5)*.045*(1.-l*.6);gl_FragColor=vec4(c,1.);}` }); this.comp.addPass(this.grade);
  }
  update(f: number, c: Cam, fx: Fx = CALM) {
    const e = this.grade.uniforms; e.tear.value = fx.tear; e.split.value = fx.split; e.zoom.value = fx.zoom; e.flash.value = fx.flash; e.lit.value = fx.lit; e.mono.value = fx.mono; e.rew.value = fx.rewind;
    const used = { sh: 0, sp: 0, pt: 0 }, live: [LightCue, number][] = [];
    for (const q of this.cues) { const n = q.fade ?? 8, a = (q.f0 === undefined ? 1 : ramp(f, q.f0 - n, q.f0)) * (q.f1 === undefined ? 1 : 1 - ramp(f, q.f1, q.f1 + n)), P = a * val(q.power, f); if (q.beam) this.beam(q, f, P > 1e-3 ? a * q.beam * Math.min(1, P) : 0); if (P > 1e-3) live.push([q, P]); }
    this.live = live.map(([q, P]) => ({ pos: val(q.pos, f), to: q.to && val(q.to, f), color: new THREE.Color(val(q.color, f)), power: P }));
    for (const [q, P] of live) { const pos = val(q.pos, f); const l = q.kind === "point" ? this.pt[used.pt++] : q.shadow ? this.sh[used.sh++] : this.sp[used.sp++]; if (!l) throw new Error(`frame ${f}: too many ${q.kind}${q.shadow ? " shadow" : ""} lights at once (pool: 3 shadow spots, 3 spots, 6 points)`);
      l.position.set(...pos); l.color.set(val(q.color, f)); l.intensity = P * 4; l.distance = q.reach ?? 0; if (l instanceof THREE.SpotLight) { l.target.position.set(...val(q.to!, f)); l.target.updateMatrixWorld(); l.angle = q.angle ?? 0.6; l.penumbra = q.soft ?? 0.6; } }
    for (let i = used.sh; i < 3; i++) this.sh[i].intensity = 0; for (let i = used.sp; i < 3; i++) this.sp[i].intensity = 0; for (let i = used.pt; i < 6; i++) this.pt[i].intensity = 0;
    let i = 0; while (i < this.air.length - 1 && f >= this.air[i + 1].f) i++; const A = this.air[i], B = this.air[Math.min(i + 1, this.air.length - 1)], t = A === B ? 0 : ramp(f, A.f, B.f), m = (x: number, y: number) => x + (y - x) * t, col = (x: string, y: string) => new THREE.Color(x).lerp(new THREE.Color(y), t);
    const fog = this.scene.fog as THREE.FogExp2; fog.color.copy(col(A.fog, B.fog)); fog.density = m(A.density, B.density); this.scene.background = fog.color; this.hemi.color.copy(col(A.sky, B.sky)); this.hemi.groundColor.copy(col(A.ground, B.ground)); this.hemi.intensity = m(A.hemi, B.hemi); this.scene.environmentIntensity = m(A.env ?? 0.12, B.env ?? 0.12);
    const u = this.grade.uniforms; u.f.value = f; u.expo.value = m(A.expo ?? 1, B.expo ?? 1); u.sat.value = m(A.sat ?? 1.05, B.sat ?? 1.05); u.con.value = m(A.contrast ?? 0, B.contrast ?? 0); u.tint.value.copy(col(A.tint ?? "#fff", B.tint ?? "#fff")); this.lens.q.material.uniforms.focus.value = c.focus;
    const d = (this.dust.material as THREE.ShaderMaterial).uniforms; d.c.value.set(...c.pos); d.t.value = f / 30;
  }
  beam(q: LightCue, f: number, k: number) { let b = this.beams.get(q); const len = q.beamLen ?? 5; if (!b) { const g = new THREE.CylinderGeometry(0.03, Math.tan((q.angle ?? 0.6) * 0.85) * len, len, 40, 1, true); g.translate(0, -len / 2, 0); g.rotateX(-Math.PI / 2); b = new THREE.Mesh(g, beamMat(val(q.color, f))); b.renderOrder = 5; b.frustumCulled = false; this.scene.add(b); this.beams.set(q, b); }
    b.visible = k > 0.002; if (!b.visible) return; b.position.set(...val(q.pos, f)); b.lookAt(...val(q.to!, f)); const u = (b.material as THREE.ShaderMaterial).uniforms; u.k.value = k; u.c.value.set(val(q.color, f)); }
  render() { const v = [this.dust.visible, ...[...this.beams.values()].map((b) => b.visible)]; this.dust.visible = false; this.beams.forEach((b) => { b.visible = false; }); this.mirrors.update(this.live, this.hemi, this.cam); let i = 0; this.dust.visible = v[i++]; this.beams.forEach((b) => { b.visible = v[i++]; }); this.comp.render(); }
}

/** draws the scene, then depth of field (near and far blur) and contact shading from the depth buffer */
class LensPass extends Pass {
  rt: THREE.WebGLRenderTarget; q: FullScreenQuad & { material: THREE.ShaderMaterial };
  constructor(private s: THREE.Scene, private c: THREE.PerspectiveCamera, w: number, h: number) { super(); this.rt = new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, samples: 4, depthTexture: new THREE.DepthTexture(w, h, THREE.UnsignedIntType) });
    this.q = new FullScreenQuad(new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, uniforms: { t: { value: this.rt.texture }, z: { value: this.rt.depthTexture }, n: { value: 0.1 }, fa: { value: 100 }, focus: { value: 3 }, res: { value: new THREE.Vector2(w, h) }, fv: { value: 1 } }, vertexShader: "varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,0.,1.);}",
      fragmentShader: `uniform sampler2D t,z;uniform float n,fa,focus,fv;uniform vec2 res;varying vec2 u;
      vec3 X(vec2 p){vec3 c=texture2D(t,p).rgb;return vec3(c.r>=0.&&c.r<200.?c.r:0.,c.g>=0.&&c.g<200.?c.g:0.,c.b>=0.&&c.b<200.?c.b:0.);} // drops NaN pixels: bloom would smear one into a black block
      float D(vec2 p){float d=texture2D(z,p).x*2.-1.;return 2.*n*fa/(fa+n-d*(fa-n));}
      float C(float d){float k=(d-focus)/max(d,.05);return clamp(abs(k)-.1,0.,1.)*(k<0.?1.25:.62);}
      float h(vec2 p){return fract(52.9829189*fract(dot(p,vec2(.06711056,.00583715))));}
      void main(){float d=D(u),R=res.y*.0085,c0=C(d),j=h(gl_FragCoord.xy)*6.283;vec3 a=X(u);float w=1.;
      for(int i=0;i<30;i++){float r=sqrt((float(i)+.5)/30.),an=float(i)*2.39996+j;vec2 o=vec2(cos(an),sin(an))*r*R/res;float e=D(u+o),c=C(e);float cc=e>d?min(c,c0*1.0):c;float k=smoothstep(r-.12,r+.12,cc);a+=min(X(u+o),vec3(6.))*k;w+=k;}a/=w;
      float o=0.,rad=.22*fv/max(d,.3);for(int i=0;i<12;i++){float r=(float(i)+.5)/12.,an=float(i)*2.39996+j;vec2 q=vec2(cos(an)*res.y/res.x,sin(an))*r*rad;float e=d-D(u+q);o+=smoothstep(.012,.06,e)*(1.-smoothstep(.2,.45,e));}
      a*=1.-.62*smoothstep(.18,1.,o/12.)*(1.-smoothstep(9.,16.,d));gl_FragColor=vec4(a,1.);}` })) as FullScreenQuad & { material: THREE.ShaderMaterial }; }
  setSize(w: number, h: number) { this.rt.setSize(w, h); this.q.material.uniforms.res.value.set(w, h); }
  render(gl: THREE.WebGLRenderer, write: THREE.WebGLRenderTarget) { gl.setRenderTarget(this.rt); gl.clear(); gl.render(this.s, this.c); const u = this.q.material.uniforms; u.n.value = this.c.near; u.fa.value = this.c.far; u.fv.value = 0.5 / Math.tan((this.c.fov * Math.PI) / 360); gl.setRenderTarget(this.renderToScreen ? null : write); this.q.render(gl); }
}
