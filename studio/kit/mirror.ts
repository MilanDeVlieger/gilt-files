// KIT · MIRROR: what the metal reflects. Around every visible metal person the real set is photographed in all directions, each frame. Lamps are
// invisible to a camera, so each burning lamp also gets a bright card that ONLY the mirror sees (layer 2): turn a lamp and the shine travels with it.
import * as THREE from "three";
type Live = { pos: number[]; to?: number[]; color: THREE.Color; power: number };
export class Mirrors {
  static size = 256; probes: { t: THREE.WebGLCubeRenderTarget; c: THREE.CubeCamera }[] = []; cards: THREE.Mesh[] = []; dome: THREE.Mesh;
  constructor(private scene: THREE.Scene, private gl: THREE.WebGLRenderer) {
    for (let i = 0; i < 12; i++) { const m = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ side: THREE.DoubleSide, fog: false })); m.layers.set(2); m.visible = false; m.userData.card = true; scene.add(m); this.cards.push(m); }
    this.dome = new THREE.Mesh(new THREE.SphereGeometry(70, 32, 16), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, uniforms: { a: { value: new THREE.Color() }, b: { value: new THREE.Color() } }, vertexShader: "varying vec3 p;void main(){p=normalize(position);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}", fragmentShader: "uniform vec3 a,b;varying vec3 p;void main(){float h=smoothstep(-.05,.5,p.y);gl_FragColor=vec4(mix(b,a,h)+a*1.6*exp(-pow(p.y/.07,2.)),1.);}" })); this.dome.layers.set(2); this.dome.renderOrder = -10; scene.add(this.dome);
  }
  update(live: Live[], hemi: THREE.HemisphereLight, cam: THREE.Camera) {
    const L: THREE.Object3D[] = []; this.scene.traverseVisible((o) => { if (o.userData.mirror) L.push(o); }); const p = new THREE.Vector3(), q = new THREE.Vector3(), fr = new THREE.Frustum().setFromProjectionMatrix(new THREE.Matrix4().multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse)); if (!L.length) return;
    this.cards.forEach((c, i) => { const l = live[i]; c.visible = !!l; if (!l) return; const s = l.to ? 0.55 : 0.28; c.position.set(l.pos[0], l.pos[1], l.pos[2]); if (l.to) c.lookAt(l.to[0], l.to[1], l.to[2]); c.scale.set(l.to ? s * 1.7 : s, s, 1); (c.material as THREE.MeshBasicMaterial).color.copy(l.color).multiplyScalar(Math.min(14, 1.1 * l.power + 1)); });
    const u = (this.dome.material as THREE.ShaderMaterial).uniforms; u.a.value.copy(hemi.color).multiplyScalar(hemi.intensity * 0.55); u.b.value.copy(hemi.groundColor).multiplyScalar(hemi.intensity * 0.35); this.scene.updateMatrixWorld();
    const sm = this.gl.shadowMap, au = sm.autoUpdate; let n = 0; for (const o of L) { const m = o.userData.mirror as { mats: THREE.MeshStandardMaterial[]; at: THREE.Object3D }; m.at.getWorldPosition(p); if (!fr.intersectsSphere(new THREE.Sphere(p, 1.1)) || p.distanceTo(cam.getWorldPosition(q)) > 30) continue;
      let r = this.probes[n]; if (!r) { const t = new THREE.WebGLCubeRenderTarget(Mirrors.size, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter }), c = new THREE.CubeCamera(0.12, 90, t); c.layers.enable(2); r = this.probes[n] = { t, c }; } n++;
      this.dome.position.copy(p); r.c.position.copy(p); r.c.position.y += 0.18; r.c.updateMatrixWorld(); o.visible = false; if (n > 1) sm.autoUpdate = false; r.c.update(this.gl, this.scene); o.visible = true;
      // lamps that point at a card facing away still show: cards are double sided
      for (const x of m.mats) { if (x.envMap !== r.t.texture) { const first = !x.envMap; x.envMap = r.t.texture; if (first) x.needsUpdate = true; } x.envMapIntensity = 1.15; } }
    sm.autoUpdate = au; for (const c of this.cards) c.visible = false; }
}
