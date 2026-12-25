// Puts a captured motion on any humanoid 3D character. Works from bone names used by Tripo, Mixamo, VRM, Unreal and Mesh2Motion rigs.
import * as THREE from 'three';
const V = () => new THREE.Vector3(), Q = () => new THREE.Quaternion();
const SIDE = { left: ['l', 'left'], right: ['r', 'right'] };
const PART = { Shoulder: ['shoulder', 'clavicle', 'collar'], UpperArm: ['upperarm', 'arm', 'uparm'], LowerArm: ['forearm', 'lowerarm', 'loarm'], Hand: ['hand', 'wrist'], UpperLeg: ['thigh', 'upleg', 'upperleg'], LowerLeg: ['calf', 'leg', 'lowerleg', 'shin'], Foot: ['foot', 'ankle'], Toes: ['toebase', 'toe', 'toes', 'ball'] };
const clean = n => n.toLowerCase().replace(/^mixamorig\d*/, '').replace(/^(def|bip\d*|j_bip_[clr]|cc_base|org)[-_ ]/, '').replace(/[^a-z0-9]/g, '');
export function findBones(root) {
  const all = [], by = {}; root.traverse(b => { if (b.isBone) { all.push(b); const k = clean(b.name); by[k] ??= b } });
  const M = {};
  for (const [s, tags] of Object.entries(SIDE)) for (const [p, words] of Object.entries(PART)) for (const w of words) { for (const t of tags) { const b = by[t + w] || by[w + t] || by[t + w + '01'] || by[w + '01' + t]; if (b) { M[s + p] ??= b; break } } if (M[s + p]) break }
  M.hips = by.hips || by.hip || by.pelvis; M.head = by.head; M.neck = by.neck || by.neck01 || by.necktwist01 || by.neck1;
  if (!M.hips && M.leftUpperLeg) { let p = M.leftUpperLeg.parent; if (p?.isBone) M.hips = p }
  if (M.hips) { const mid = []; let p = (M.leftShoulder || M.leftUpperArm)?.parent; while (p && p !== M.hips && p.isBone) { mid.unshift(p); p = p.parent } if (p === M.hips && mid.length) { M.chest = mid[mid.length - 1]; if (mid.length > 1) M.spine = mid[0]; else { M.spine = mid[0]; delete M.chest } } }
  const need = ['hips', 'leftUpperArm', 'leftLowerArm', 'rightUpperArm', 'rightLowerArm', 'leftUpperLeg', 'leftLowerLeg', 'leftFoot', 'rightUpperLeg', 'rightLowerLeg', 'rightFoot'];
  return { map: M, all, missing: need.filter(n => !M[n]) };
}
// m: a solved motion. root: the character as loaded. Returns an AnimationClip whose tracks point at the character's bones.
export function retarget(m, root, { inPlace = false } = {}) {
  const { map: M, all, missing } = findBones(root);
  if (!all.length) throw Error('This GLB has no skeleton. It needs to be a rigged character.');
  if (missing.length) throw Error('This character is missing bones the motion needs: ' + missing.slice(0, 4).map(x => x.replace(/([A-Z])/g, ' $1').toLowerCase()).join(', ') + '.');
  root.updateMatrixWorld(true);
  const wp = b => b.getWorldPosition(V()), wq = b => b.getWorldQuaternion(Q());
  // face +Z, like the motion
  const across = wp(M.leftUpperArm).sub(wp(M.rightUpperArm)); root.rotation.y += Math.atan2(across.z, across.x); root.updateMatrixWorld(true);
  const src = n => new THREE.Vector3(...m.rest[m.names.indexOf(n)]), qi = n => m.qn.indexOf(n), T0 = new Map(), P0 = new Map(); all.forEach(b => { T0.set(b, wq(b)); P0.set(b, wp(b)) });
  // line up the resting limbs, so a T-pose or A-pose character ends in the same pose as the motion
  const A = {}, line = (a, b) => Q().setFromUnitVectors(P0.get(M[b]).clone().sub(P0.get(M[a])).normalize(), src(b).sub(src(a)).normalize());
  for (const s of ['left', 'right']) { A[s + 'UpperArm'] = line(s + 'UpperArm', s + 'LowerArm'); if (M[s + 'Hand']) A[s + 'LowerArm'] = A[s + 'Hand'] = line(s + 'LowerArm', s + 'Hand'); else A[s + 'LowerArm'] = A[s + 'UpperArm']; A[s + 'UpperLeg'] = line(s + 'UpperLeg', s + 'LowerLeg'); A[s + 'LowerLeg'] = line(s + 'LowerLeg', s + 'Foot') }
  const role = new Map(Object.entries(M).filter(([n, b]) => b && qi(n) >= 0).map(([n, b]) => [b, n]));
  const order = []; root.traverse(b => { if (b.isBone && [...role.keys()].some(r => { let p = r; while (p) { if (p === b) return true; p = p.parent } })) order.push(b) });
  const N = m.q.length, qt = new Map([...role.keys()].map(b => [b, new Float32Array(N * 4)])), hp = new Float32Array(N * 3), par = wq(M.hips.parent), parInv = M.hips.parent.matrixWorld.clone().invert();
  const hs = m.names.indexOf('hips'), fl = m.names.indexOf('leftFoot'), fr = m.names.indexOf('rightFoot'), srcFoot = Math.min(m.rest[fl][1], m.rest[fr][1]), box = new THREE.Box3().setFromObject(root), floor = box.min.y;
  const h0 = P0.get(M.hips), ankle0 = Math.min(P0.get(M.leftFoot).y, P0.get(M.rightFoot).y), legT = h0.y - ankle0, legS = m.rest[hs][1] - srcFoot, k = legT / legS, first = m.pos[0][hs], W = new Map(), last = new Map();
  const off = new Map(all.map(b => [b, b.position.clone().multiply(b.parent.getWorldScale(V()))]));
  for (let f = 0; f < N; f++) {
    for (const b of order) {
      const pw = W.get(b.parent) || (b.parent.isBone ? T0.get(b.parent) : wq(b.parent)); let w;
      if (role.has(b)) { const n = role.get(b), s = m.q[f][qi(n)]; w = Q().set(s[0], s[1], s[2], s[3]); if (A[n]) w.multiply(A[n]); w.multiply(T0.get(b)); const l = pw.clone().invert().multiply(w), pv = last.get(b); if (pv && pv.dot(l) < 0) l.set(-l.x, -l.y, -l.z, -l.w); last.set(b, l); l.toArray(qt.get(b), f * 4) }
      else w = pw.clone().multiply(b.quaternion);
      W.set(b, w);
    }
    const p = m.pos[f][hs], y = new THREE.Vector3(inPlace ? h0.x : h0.x + (p[0] - first[0]) * k, 0, inPlace ? h0.z : h0.z + (p[2] - first[2]) * k);
    // keep the lower foot at the height the motion says, whatever the leg proportions
    const drop = foot => { let d = V(), b = foot; while (b !== M.hips) { d.add(off.get(b).clone().applyQuaternion(W.get(b.parent))); b = b.parent } return d.y };
    const want = Math.min(m.pos[f][fl][1], m.pos[f][fr][1]) - srcFoot; y.y = ankle0 + want * k - Math.min(drop(M.leftFoot), drop(M.rightFoot));
    y.applyMatrix4(parInv).toArray(hp, f * 3);
  }
  const times = Float32Array.from({ length: N }, (_, i) => i / m.fps), tracks = [new THREE.VectorKeyframeTrack(M.hips.uuid + '.position', times, hp)];
  for (const [b, a] of qt) tracks.push(new THREE.QuaternionKeyframeTrack(b.uuid + '.quaternion', times, a));
  return { clip: new THREE.AnimationClip('Captured motion', N / m.fps, tracks), floor, height: box.max.y - box.min.y };
}
