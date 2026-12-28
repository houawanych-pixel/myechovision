// Puts a captured motion on any humanoid character, basic or detailed. Only turns bones that exist; adds none and changes no mesh.
import * as THREE from 'three';
import { inspect, label, SIDES, FINGERS } from './rig.mjs?v=1';
const V = () => new THREE.Vector3(), Q = () => new THREE.Quaternion(), X = (a, b) => V().crossVectors(a, b), clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const between = (a, b) => Q().setFromUnitVectors(a.clone().normalize(), b.clone().normalize());
// how much of q turns around axis (unit), in radians
const twistOf = (q, ax) => { const d = q.x * ax.x + q.y * ax.y + q.z * ax.z; let a = 2 * Math.atan2(d, q.w); if (a > Math.PI) a -= 2 * Math.PI; if (a < -Math.PI) a += 2 * Math.PI; return a };
// curl of each finger joint in degrees: knuckle, middle, tip. The thumb folds across the palm.
export const HANDS = { open: { finger: [0, 4, 3], thumb: [0, 2, 2], spread: 5 }, relaxed: { finger: [16, 26, 14], thumb: [8, 12, 12], spread: 2 }, fist: { finger: [82, 98, 62], thumb: [34, 38, 46], spread: 0 }, grip: { finger: [52, 66, 38], thumb: [26, 24, 26], spread: 0 } };

// finger curls from the 21 tracked hand points, over the whole clip. null when the hand was not seen well enough.
export function handTrack(frames, side, W, H, fps, every = 1) {
  const key = side === 'left' ? 'Left' : 'Right', CH = { thumb: [0, 1, 2, 3, 4], index: [0, 5, 6, 7, 8], middle: [0, 9, 10, 11, 12], ring: [0, 13, 14, 15, 16], pinky: [0, 17, 18, 19, 20] }, N = frames.length, seen = [];
  const raw = frames.map((f, i) => { const h = f?.[key]; if (!h) return null; const cw = f.box[2], ch = f.box[3], P = h.map(p => new THREE.Vector3(p[0] * cw, p[1] * ch, p[2] * cw)), size = P[0].distanceTo(P[9]), body = Math.hypot((f.pose[11][0] - f.pose[23][0]) * cw, (f.pose[11][1] - f.pose[23][1]) * ch); if (size < 9 || size > body * .75) return null; // too small to read, or not a hand
    seen.push(i); const o = {}; for (const [d, c] of Object.entries(CH)) { const a = [1, 2, 3].map(k => { const u = P[c[k]].clone().sub(P[c[k - 1]]), v = P[c[k + 1]].clone().sub(P[c[k]]); return u.angleTo(v) * 57.2958 }); o[d] = d === 'thumb' ? [clamp(a[0] - 20, 0, 45), clamp(a[1], 0, 60), clamp(a[2], 0, 75)] : [clamp(a[0] - 12, 0, 92), clamp(a[1], 0, 110), clamp(a[2], 0, 75)] } return o });
  const share = seen.length / N * every; if (share < .35 || seen.length < 6) return { share, curls: null };
  // fill the gaps, then smooth: fingers are the noisiest thing the camera sees
  const val = (d, j) => { const v = new Float32Array(N); let k = 0; for (let i = 0; i < N; i++) { while (k + 1 < seen.length && seen[k + 1] <= i) k++; const a = seen[k], b = seen[Math.min(k + 1, seen.length - 1)], x = i <= a || a === b ? 0 : (i - a) / (b - a); v[i] = raw[a][d][j] * (1 - x) + raw[b][d][j] * x } const med = v.map((_, i) => [...v.subarray(Math.max(0, i - 3), i + 4)].sort((a, b) => a - b)[Math.min(3, v.subarray(Math.max(0, i - 3), i + 4).length >> 1)]), r = Math.max(2, Math.round(fps * .1)); return med.map((_, i) => { let s = 0, w = 0; for (let k = -r; k <= r; k++) { const j = i + k; if (j < 0 || j >= N) continue; const g = 1 + Math.cos(Math.PI * k / (r + 1)); s += med[j] * g; w += g } return s / w }) };
  const curls = {}; for (const d of FINGERS) curls[d] = [0, 1, 2].map(j => val(d, j)); return { share, curls };
}

// m: a solved motion. root: the character as loaded. Returns an AnimationClip whose tracks point at the character's bones.
export function retarget(m, root, { inPlace = false, hand = 'auto', fix = null, lock = true, room = null } = {}) {
  const rig = inspect(root, fix), { map: M, all } = rig;
  if (!all.length) throw Error('This file has no skeleton. It needs to be a rigged character.');
  if (rig.missing.length) { const e = Error('This character is missing bones the motion needs: ' + rig.missing.slice(0, 4).map(label).join(', ') + '. Pick them by hand under the characters.'); e.rig = rig; throw e }
  const wp = b => b.getWorldPosition(V()), wq = b => b.getWorldQuaternion(Q());
  // face +Z, like the motion
  const across = wp(M.leftUpperArm).sub(wp(M.rightUpperArm)); root.rotation.y += Math.atan2(across.z, across.x); root.updateMatrixWorld(true);
  const src = n => new THREE.Vector3(...m.rest[m.names.indexOf(n)]), qi = n => m.qn.indexOf(n), T0 = new Map(), P0 = new Map(); all.forEach(b => { T0.set(b, wq(b)); P0.set(b, wp(b)) }); const L0 = new Map(all.map(b => [b, b.quaternion.clone()]));
  // line up the resting limbs, so a T-pose or A-pose character ends in the same pose as the motion
  const A = {}, line = (a, b) => between(P0.get(M[b]).clone().sub(P0.get(M[a])), src(b).sub(src(a)));
  for (const s of SIDES) { A[s + 'UpperArm'] = line(s + 'UpperArm', s + 'LowerArm'); if (M[s + 'Hand']) A[s + 'LowerArm'] = A[s + 'Hand'] = line(s + 'LowerArm', s + 'Hand'); else A[s + 'LowerArm'] = A[s + 'UpperArm']; A[s + 'UpperLeg'] = line(s + 'UpperLeg', s + 'LowerLeg'); A[s + 'LowerLeg'] = line(s + 'LowerLeg', s + 'Foot') }
  // who turns each bone: the whole back shares the bend between pelvis and chest, the whole neck shares the turn between chest and head
  const job = new Map(), n1 = rig.spine.length, n2 = rig.neck.length;
  for (const [r, b] of Object.entries(M)) if (qi(r) >= 0 && r !== 'neck') job.set(b, f => at(f, r));
  rig.spine.forEach((b, i) => job.set(b, f => at(f, 'hips').slerp(at(f, 'chest'), (i + 1) / n1)));
  rig.neck.forEach((b, i) => job.set(b, f => (n1 ? at(f, 'chest') : at(f, 'hips')).slerp(at(f, 'head'), (i + 1) / (n2 + 1))));
  const at = (f, r) => { const s = m.q[f][qi(r)]; return Q().set(s[0], s[1], s[2], s[3]) };
  const role = new Map(Object.entries(M).map(([r, b]) => [b, r])), order = [], down = new Set(); for (const b of [...job.keys()]) { let p = b; while (p?.isBone) { down.add(p); p = p.parent } } root.traverse(b => b.isBone && down.has(b) && order.push(b));
  const N = m.q.length, qt = new Map(), put = (b, f, q) => { let a = qt.get(b); if (!a) { a = new Float32Array(N * 4); const r = L0.get(b); for (let i = 0; i < N; i++) r.toArray(a, i * 4); qt.set(b, a) } if (f) { const o = (f - 1) * 4; if (a[o] * q.x + a[o + 1] * q.y + a[o + 2] * q.z + a[o + 3] * q.w < 0) q.set(-q.x, -q.y, -q.z, -q.w) } q.toArray(a, f * 4) };
  const hp = new Float32Array(N * 3), parInv = M.hips.parent.matrixWorld.clone().invert(), hs = m.names.indexOf('hips'), F = { left: m.names.indexOf('leftFoot'), right: m.names.indexOf('rightFoot') }, srcFoot = Math.min(m.rest[F.left][1], m.rest[F.right][1]), box = new THREE.Box3().setFromObject(root), floor = box.min.y;
  const h0 = P0.get(M.hips), ankle0 = Math.min(P0.get(M.leftFoot).y, P0.get(M.rightFoot).y), legT = h0.y - ankle0, legS = m.rest[hs][1] - srcFoot, k = legT / legS, first = m.pos[0][hs];
  // people in one shared room travel in real metres, whatever the size of their legs
  const go = room ? room.metre * (box.max.y - box.min.y) / room.tall : k;
  const off = new Map(all.map(b => [b, b.position.clone().multiply(b.parent.getWorldScale(V()))]));
  // fingers: bend each joint around the knuckle line, starting from how the finger rests
  const track = m.hands || {}, digits = []; for (const s of SIDES) { const Fg = rig.fingers[s], h = M[s + 'Hand']; if (!h || !Object.keys(Fg).length) continue; const pose = hand === 'auto' ? (rig.coarse ? 'rest' : track[s]?.curls ? 'tracked' : 'relaxed') : hand; if (pose === 'rest') continue;
    const base = d => P0.get(Fg[d][0]), row = ['index', 'middle', 'ring', 'pinky'].filter(d => Fg[d]); let knuckles = row.length > 1 ? base(row[0]).clone().sub(base(row[row.length - 1])) : null; const ahead = row.length ? base(row[0]).clone().add(base(row[row.length - 1])).multiplyScalar(.5).sub(P0.get(h)) : null; if (!knuckles || !ahead) continue; knuckles.normalize(); ahead.normalize(); const palm = X(ahead, knuckles).normalize().multiplyScalar(s === 'left' ? 1 : -1); // out of the palm
    for (const d of FINGERS) { const c = Fg[d]; if (!c) continue; const dir = i => (c[i + 1] ? P0.get(c[i + 1]).clone().sub(P0.get(c[i])) : P0.get(c[i]).clone().sub(P0.get(c[i - 1]))).normalize(), thumb = d === 'thumb';
      const into = thumb ? palm.clone().multiplyScalar(.55).addScaledVector(knuckles, -.85) : palm; let ax = X(dir(0), into); if (ax.length() < .1) ax = X(ahead, palm); ax.normalize();
      const restBend = i => { if (thumb) return 0; const a = i ? dir(i - 1) : ahead, b = dir(i); return Math.atan2(X(a, b).dot(ax), a.dot(b)) }; const spread = thumb ? 0 : ({ index: 1, middle: .2, ring: -.5, pinky: -1.2 })[d];
      digits.push({ s, h, d, c, ax, palm, rest: c.map((_, i) => clamp(restBend(i), -.3, 1.2)), spread, pose, P: pose === 'tracked' ? null : HANDS[pose], cur: pose === 'tracked' ? track[s].curls[d] : null }) } }
  const long = {}; for (const s of SIDES) for (const [a, b] of [['UpperArm', 'LowerArm'], ['LowerArm', 'Hand'], ['UpperLeg', 'LowerLeg'], ['LowerLeg', 'Foot']]) if (M[s + a] && M[s + b]) long[s + a] = P0.get(M[s + b]).clone().sub(P0.get(M[s + a])).normalize();
  const W = new Map(), up = new THREE.Vector3(0, 1, 0), parentW = b => W.get(b.parent) || T0.get(b.parent) || wq(b.parent), store = (b, f) => put(b, f, parentW(b).clone().invert().multiply(W.get(b)).normalize());
  const pose = f => { // world turn of every bone in frame f
    for (const b of order) { const r = role.get(b); if (job.has(b)) { const w = job.get(b)(f); if (A[r]) w.multiply(A[r]); w.multiply(T0.get(b)); W.set(b, w) } else W.set(b, parentW(b).clone().multiply(L0.get(b))) }
    // collarbones lift and reach with the arm, as they do on a person; the arm itself still points where it was tracked
    for (const s of SIDES) { const c = M[s + 'Shoulder']; if (!c || !long[s + 'UpperArm']) continue; const top = W.get(rig.spine[n1 - 1] || M.hips), t0 = T0.get(rig.spine[n1 - 1] || M.hips), body = top.clone().multiply(t0.clone().invert()), arm = long[s + 'UpperArm'].clone().applyQuaternion(W.get(M[s + 'UpperArm']).clone().multiply(T0.get(M[s + 'UpperArm']).clone().invert())).applyQuaternion(body.clone().invert()), sg = s === 'left' ? 1 : -1; const lift = clamp((Math.asin(clamp(arm.y, -1, 1)) + .7) * .22, 0, .42), reach = clamp(arm.z * .22, -.12, .24); W.set(c, body.clone().multiply(Q().setFromAxisAngle(new THREE.Vector3(0, 0, 1), sg * lift)).multiply(Q().setFromAxisAngle(up, -sg * reach)).multiply(T0.get(c))) }
  };
  const chain = (b, f) => { const d = V(); while (b !== M.hips) { d.add(off.get(b).clone().applyQuaternion(parentW(b))); b = b.parent } return d }, foot = { left: [], right: [] }, hip = [];
  for (let f = 0; f < N; f++) {
    pose(f); for (const b of order) if (job.has(b) || (role.get(b) || '').endsWith('Shoulder')) store(b, f);
    const p = m.pos[f][hs], y = new THREE.Vector3(inPlace ? h0.x : h0.x + (p[0] - first[0]) * go, 0, inPlace ? h0.z : h0.z + (p[2] - first[2]) * go), dl = chain(M.leftFoot, f), dr = chain(M.rightFoot, f);
    // keep the lower foot at the height the motion says, whatever the leg proportions
    const want = Math.min(m.pos[f][F.left][1], m.pos[f][F.right][1]) - srcFoot; y.y = ankle0 + want * k - Math.min(dl.y, dr.y); hip.push(y); foot.left.push(dl.add(y)); foot.right.push(dr.add(y));
  }
  // foot lock: while the captured foot stands still, the character's foot does too, with the knee taking up the difference
  const slide = { before: 0, after: 0, frames: 0 }; const goal = {};
  if (!inPlace) for (const s of SIDES) { const S = m.pos.map(q => q[F[s]]), R = foot[s], g = R.map(v => v.clone()), low = Math.min(...S.map(q => q[1])), still = S.map((q, f) => { const a = S[Math.max(0, f - 1)], b = S[Math.min(N - 1, f + 1)], v = Math.hypot(b[0] - a[0], b[2] - a[2]) * m.fps / 2 / m.height; return v < .12 && q[1] - low < .05 * m.height }), D = R.map(() => V());
    for (let i = 0; i < N;) { if (!still[i]) { i++; continue } let j = i; while (j + 1 < N && still[j + 1]) j++; if (j - i >= 3) { const c = V(); for (let f = i; f <= j; f++) c.add(R[f]); c.divideScalar(j - i + 1); for (let f = i; f <= j; f++) { D[f].set(c.x - R[f].x, 0, c.z - R[f].z); if (f > i) { slide.before += Math.hypot(R[f].x - R[f - 1].x, R[f].z - R[f - 1].z); slide.frames++ } } D[i].hold = D[j].hold = true; for (let f = i; f <= j; f++) D[f].on = true } i = j + 1 }
    const r = Math.max(2, Math.round(m.fps * .12)); for (let f = 0; f < N; f++) if (!D[f].on) { let a = f, b = f; while (a >= 0 && !D[a].on) a--; while (b < N && !D[b].on) b++; const x = a >= 0 && f - a <= r ? 1 - (f - a) / (r + 1) : 0, z = b < N && b - f <= r ? 1 - (b - f) / (r + 1) : 0; const u = V(); if (x) u.addScaledVector(D[a], x); if (z) u.addScaledVector(D[b], z); D[f].tmp = u } for (let f = 0; f < N; f++) g[f].add(D[f].on ? D[f] : D[f].tmp); goal[s] = { g, D } }
  for (let f = 0; f < N; f++) {
    if (lock && !inPlace) { pose(f); for (const s of SIDES) { const [a, b, c] = ['UpperLeg', 'LowerLeg', 'Foot'].map(x => M[s + x]), g = goal[s].g[f], d = g.clone().sub(foot[s][f]); if (d.length() < 1e-5) continue;
      const pa = chain(a, f).add(hip[f]), pb = chain(b, f).add(hip[f]), pc = foot[s][f], l1 = pa.distanceTo(pb), l2 = pb.distanceTo(pc), dir = g.clone().sub(pa), D = clamp(dir.length(), Math.abs(l1 - l2) + 1e-4, (l1 + l2) * .9995); dir.normalize(); const pole = pb.clone().sub(pa); pole.addScaledVector(dir, -pole.dot(dir)); if (pole.length() < 1e-4 * l1) continue; pole.normalize();
      const x = (l1 * l1 - l2 * l2 + D * D) / (2 * D), nb = pa.clone().addScaledVector(dir, x).addScaledVector(pole, Math.sqrt(Math.max(0, l1 * l1 - x * x))), nc = pa.clone().addScaledVector(dir, D), wa = between(pb.clone().sub(pa), nb.clone().sub(pa)).multiply(W.get(a)), wb = between(pc.clone().sub(pb), nc.clone().sub(nb)).multiply(W.get(b)), wc = W.get(c).clone(); W.set(a, wa); W.set(b, wb); W.set(c, wc); store(a, f); store(b, f); store(c, f); foot[s][f] = nc } } else if (rig.twist.length || digits.length) pose(f);
    hip[f].clone().applyMatrix4(parInv).toArray(hp, f * 3);
    // twist bones share the turn of the wrist, shoulder, hip and ankle, so the skin does not wring at the joint
    for (const t of rig.twist) { const a = M[t.side + t.from], e = M[t.side + t.to], ax = long[t.side + t.from]; if (!a || !e || !ax) continue; const wa = W.get(a), axis = ax.clone().applyQuaternion(T0.get(a).clone().invert()); let q;
      if (t.share) { const rel = wa.clone().invert().multiply(parentW(a)), r0 = T0.get(a).clone().invert().multiply(T0.get(a.parent) || wq(a.parent)); q = Q().slerp(rel.multiply(r0.invert()), .5) } // the joint filler sits halfway through the bend
      else if (t.from === 'LowerArm' || t.from === 'LowerLeg') { const rel = wa.clone().invert().multiply(W.get(e)).multiply(T0.get(a).clone().invert().multiply(T0.get(e)).invert()); q = Q().setFromAxisAngle(axis, twistOf(rel, axis) * t.t) }
      else { const pr = parentW(a).clone().multiply((T0.get(a.parent) || wq(a.parent)).clone().invert()), rel = wa.clone().multiply(T0.get(a).clone().invert()), d0 = ax.clone().applyQuaternion(pr), d1 = ax.clone().applyQuaternion(rel), free = between(d0, d1).multiply(pr), left = rel.clone().invert().multiply(free), w0 = twistOf(left, ax); q = Q().setFromAxisAngle(axis, w0 * (1 - t.t) * .7) }
      const local = T0.get(a).clone().invert().multiply(T0.get(t.bone)); let host = wa.clone().multiply(q).multiply(local); W.set(t.bone, host); store(t.bone, f) }
    for (const g of digits) { const wh = W.get(g.h), th = T0.get(g.h).clone().invert(), toHand = q => th.clone().multiply(q).multiply(T0.get(g.h)); let sum = 0; const sp = g.P && g.spread ? Q().setFromAxisAngle(g.palm, (g.P.spread / 57.3) * g.spread * (g.s === 'left' ? 1 : -1)) : Q(); g.c.forEach((b, i) => { sum += (g.cur ? g.cur[i][f] : (g.d === 'thumb' ? g.P.thumb : g.P.finger)[i]) / 57.2958 - g.rest[i]; W.set(b, wh.clone().multiply(toHand(sp.clone().multiply(Q().setFromAxisAngle(g.ax, sum)))).multiply(th).multiply(T0.get(b))); store(b, f) }) }
  }
  if (slide.frames) for (const s of SIDES) if (goal[s]) for (let f = 1; f < N; f++) if (goal[s].D[f].on && goal[s].D[f - 1].on) slide.after += Math.hypot(foot[s][f].x - foot[s][f - 1].x, foot[s][f].z - foot[s][f - 1].z);
  const times = Float32Array.from({ length: N }, (_, i) => i / m.fps), tracks = [new THREE.VectorKeyframeTrack(M.hips.uuid + '.position', times, hp)]; for (const [b, a] of qt) tracks.push(new THREE.QuaternionKeyframeTrack(b.uuid + '.quaternion', times, a));
  const handMode = {}; for (const s of SIDES) handMode[s] = digits.find(g => g.s === s)?.pose || (Object.keys(rig.fingers[s]).length ? 'rest' : 'none');
  return { hip: [h0.x, h0.z], clip: new THREE.AnimationClip('Captured motion', N / m.fps, tracks), floor, height: box.max.y - box.min.y, rig, driven: new Set(qt.keys()), hands: handMode, slide: slide.frames ? [slide.before, slide.after].map(v => v / slide.frames / (box.max.y - box.min.y) * 170 * m.fps) : null };
}
