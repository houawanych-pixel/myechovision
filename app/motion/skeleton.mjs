// Draws the character's real bones over (or instead of) its mesh, and tells which one was tapped.
import * as THREE from 'three';
import { label, SIDES } from './rig.mjs?v=1';
export const TINT = { body: '#5fd4ff', finger: '#ffc65c', twist: '#c08bff', still: '#7d86a3', pick: '#ff5d8f' };
const V = () => new THREE.Vector3(), orig = b => b.userData.name || b.name;
export class Bones {
  constructor(rig, driven) {
    this.rig = rig; this.links = []; const inside = new Set(rig.all); for (const b of rig.all) for (const c of b.children) if (inside.has(c)) this.links.push([b, c]);
    const role = new Map(); for (const [r, b] of Object.entries(rig.map)) role.set(b, label(r)); rig.spine.forEach((b, i) => role.set(b, i === rig.spine.length - 1 ? 'chest' : 'spine ' + (i + 1))); rig.neck.forEach((b, i) => role.set(b, rig.neck.length > 1 ? 'neck ' + (i + 1) : 'neck'));
    this.finger = new Set(); for (const s of SIDES) for (const [d, c] of Object.entries(rig.fingers[s] || {})) c.forEach((b, i) => { role.set(b, `${s} ${d} ${['knuckle', 'middle joint', 'tip'][i]}`); this.finger.add(b) });
    this.twist = new Set(rig.twist.map(t => t.bone)); rig.twist.forEach(t => role.set(t.bone, `${t.side} ${label(t.from).trim()} ${t.share ? 'joint filler' : 'twist'}`)); this.role = role; this.driven = driven;
    const g = new THREE.OctahedronGeometry(1, 0); g.translate(0, 0, 0); const p = g.attributes.position; for (let i = 0; i < p.count; i++) p.setXYZ(i, p.getX(i), p.getY(i) > .5 ? 1 : p.getY(i) < -.5 ? 0 : .16, p.getZ(i)); // a bone shape: fat near its start
    const mat = o => new THREE.MeshBasicMaterial({ transparent: true, opacity: o, depthTest: false }); this.mesh = new THREE.InstancedMesh(g, mat(.8), this.links.length); this.dots = new THREE.InstancedMesh(new THREE.SphereGeometry(1, 10, 8), mat(.95), rig.all.length); this.group = new THREE.Group(); this.group.add(this.mesh, this.dots); for (const m of [this.mesh, this.dots]) { m.frustumCulled = false; m.renderOrder = 9 } this.paint(); this.rest = new Map(rig.all.map(b => [b, b.quaternion.clone()]));
  }
  tint(b) { return b === this.picked ? TINT.pick : !this.driven.has(b) ? TINT.still : this.finger.has(b) ? TINT.finger : this.twist.has(b) ? TINT.twist : TINT.body }
  paint() { const c = new THREE.Color(); this.links.forEach(([b], i) => this.mesh.setColorAt(i, c.set(this.tint(b)))); this.rig.all.forEach((b, i) => this.dots.setColorAt(i, c.set(this.tint(b)))); this.mesh.instanceColor.needsUpdate = this.dots.instanceColor.needsUpdate = true }
  update() {
    const M = new THREE.Matrix4(), q = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0), P = this.at = new Map(this.rig.all.map(b => [b, b.getWorldPosition(V())]));
    this.links.forEach(([b, c], i) => { const a = P.get(b), d = P.get(c).clone().sub(a), l = d.length() || 1e-5, w = Math.min(.03, l * .13); q.setFromUnitVectors(up, d.divideScalar(l)); M.compose(a, q, new THREE.Vector3(w, l, w)); this.mesh.setMatrixAt(i, M) }); q.identity();
    this.rig.all.forEach((b, i) => { const r = b === this.picked ? .024 : this.finger.has(b) ? .006 : this.driven.has(b) ? .013 : .007; M.compose(P.get(b), q, new THREE.Vector3(r, r, r)); this.dots.setMatrixAt(i, M) }); this.mesh.instanceMatrix.needsUpdate = this.dots.instanceMatrix.needsUpdate = true;
  }
  // nearest joint to a tap, within reach of a fingertip
  hit(x, y, cam, w, h) { let best = null, d = 26; for (const [b, p] of this.at || []) { const s = p.clone().project(cam), k = Math.hypot((s.x + 1) / 2 * w - x, (1 - s.y) / 2 * h - y) + (this.driven.has(b) ? 0 : 14); if (k < d) { d = k; best = b } } return best }
  pick(b) { this.picked = b; this.paint() }
  // how far a bone turns across the clip, in degrees
  range(b, clip) { const t = clip.tracks.find(t => t.name === b.uuid + '.quaternion'); if (!t) return 0; const a = new THREE.Quaternion().fromArray(t.values, 0), q = new THREE.Quaternion(); let m = 0; for (let i = 4; i < t.values.length; i += 4) m = Math.max(m, a.angleTo(q.fromArray(t.values, i))); return m * 57.3 }
  tell(b, clip) { const r = this.role.get(b), now = this.rest.get(b).angleTo(b.quaternion) * 57.3; return { name: orig(b), role: r || 'extra bone', now, range: this.range(b, clip), driven: this.driven.has(b), under: b.parent?.isBone ? orig(b.parent) : null } }
}
