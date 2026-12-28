// Reads any humanoid skeleton: which bone is which, how detailed it is, and what is missing. Never changes the character.
// Names first (Tripo, Mixamo, Rigify deform, Unreal, VRM), then the shape of the skeleton when the names say nothing.
import * as THREE from 'three';
export const SIDES = ['left', 'right'], FINGERS = ['thumb', 'index', 'middle', 'ring', 'pinky'];
export const NEED = ['hips', 'leftUpperArm', 'leftLowerArm', 'rightUpperArm', 'rightLowerArm', 'leftUpperLeg', 'leftLowerLeg', 'leftFoot', 'rightUpperLeg', 'rightLowerLeg', 'rightFoot'];
export const ROLES = ['hips', 'neck', 'head', ...SIDES.flatMap(s => ['Shoulder', 'UpperArm', 'LowerArm', 'Hand', 'UpperLeg', 'LowerLeg', 'Foot', 'Toes'].map(p => s + p))];
export const label = r => r.replace(/([A-Z])/g, ' $1').replace(/(\d+)$/, ' $1').toLowerCase();
const PART = { Shoulder: ['shoulder', 'clavicle', 'collar', 'collarbone'], UpperArm: ['upperarm', 'arm', 'uparm'], LowerArm: ['forearm', 'lowerarm', 'loarm'], Hand: ['hand', 'wrist'], UpperLeg: ['thigh', 'upleg', 'upperleg'], LowerLeg: ['calf', 'leg', 'lowerleg', 'shin', 'knee'], Foot: ['foot', 'ankle'], Toes: ['toebase', 'toe', 'toes', 'ball'] };
const DIGIT = { thumb: ['thumb'], index: ['index', 'findex'], middle: ['middle', 'mid', 'fmiddle'], ring: ['ring', 'fring'], pinky: ['pinky', 'little', 'fpinky'] };
const EXTRA = /twist|roll|share|corrective|helper|volume/i, END = /(end|leaf|nub|tip|site)(_?[lr])?$|headtop/i;
export const clean = n => n.toLowerCase().replace(/^mixamorig\d*[:_]?/, '').replace(/^(def|bip\d*|j_bip_[clr]|cc_base|org|bip001)[-_ ]/, '').replace(/[^a-z0-9]/g, '');
const V = () => new THREE.Vector3(), wp = b => b.getWorldPosition(V());
export const signature = all => { let h = 5381; for (const c of all.map(b => b.name).join('|')) h = (h * 33 ^ c.charCodeAt(0)) >>> 0; return all.length + '-' + h.toString(36) };
const above = (b, top) => { while (b) { if (b === top) return true; b = b.parent } return false };

function byName(all) {
  const by = {}, M = {}; for (const b of all) by[clean(b.name)] ??= b; for (const b of all) by[clean(b.name.replace(/_\d{1,2}$/, ''))] ??= b; // the loader adds _1 when a name repeats
  for (const [s, tags] of [['left', ['l', 'left']], ['right', ['r', 'right']]]) for (const [p, words] of Object.entries(PART)) for (const w of words) { for (const t of tags) { const b = by[t + w] || by[w + t] || by[t + w + '01'] || by[w + '01' + t]; if (b) { M[s + p] ??= b; break } } if (M[s + p]) break }
  M.hips = by.hips || by.hip || by.pelvis; M.head = by.head; M.neck = by.neck || by.neck01 || by.necktwist01 || by.neck1;
  if (!M.hips && M.leftUpperLeg?.parent?.isBone) M.hips = M.leftUpperLeg.parent;
  // Rigify calls its hip bone "spine" or "hips"; whatever the name, both legs and the back must hang from it
  if (M.hips && M.leftUpperLeg && !above(M.leftUpperLeg, M.hips)) { let p = M.leftUpperLeg.parent; while (p?.isBone && !(above(M.rightUpperLeg, p) && above(M.leftUpperArm, p))) p = p.parent; if (p?.isBone) M.hips = p }
  return M;
}
// no useful names: find the pelvis where two mirrored chains go down, the chest where two go out sideways
function byShape(all) {
  const P = new Map(all.map(b => [b, wp(b)])), kids = b => b.children.filter(c => c.isBone), leaves = b => { const k = kids(b); return k.length ? k.flatMap(leaves) : [b] }, M = {}, ys = all.map(b => P.get(b).y), lo = Math.min(...ys), H = Math.max(...ys) - lo || 1;
  const far = (b, score) => leaves(b).reduce((x, l) => score(P.get(l)) > score(P.get(x)) ? l : x), path = (top, end) => { const r = []; while (end && end !== top) { r.unshift(end); end = end.parent } return [top, ...r] };
  const size = b => 1 + kids(b).reduce((n, k) => n + size(k), 0), alike = (i, j) => { const a = size(i), b = size(j); return Math.min(a, b) >= .6 * Math.max(a, b) };
  const pairs = (root, want) => { let best = null; for (const b of all.filter(b => above(b, root))) { const k = kids(b); for (let i = 0; i < k.length; i++) for (let j = i + 1; j < k.length; j++) { if (!alike(k[i], k[j])) continue; const s = want(b, k[i], k[j]); if (s !== null && (!best || s > best.s)) best = { s, b, k: [k[i], k[j]] } } } return best };
  const top = all.find(b => !b.parent?.isBone), depth = b => { let d = 0; while (b?.isBone) { d++; b = b.parent } return d };
  const legs = pairs(top, (b, i, j) => { const a = P.get(far(i, p => -p.y)), c = P.get(far(j, p => -p.y)); return Math.abs(a.y - c.y) < .06 * H && a.y - lo < .15 * H && c.y - lo < .15 * H && P.get(b).y - lo > .3 * H && Math.hypot(a.x - c.x, a.z - c.z) > .04 * H ? depth(b) : null }); if (!legs) return M;
  M.hips = legs.b; const L = P.get(legs.k[0]), Rr = P.get(legs.k[1]), side = V().subVectors(L, Rr).setY(0).normalize();
  const arms = pairs(top, (b, i, j) => { if (legs.k.includes(i) || legs.k.includes(j)) return null; const a = far(i, p => Math.abs(p.clone().sub(P.get(b)).dot(side))), c = far(j, p => Math.abs(p.clone().sub(P.get(b)).dot(side))), x = P.get(a).clone().sub(P.get(b)).dot(side), y = P.get(c).clone().sub(P.get(b)).dot(side); return x * y < 0 && Math.min(Math.abs(x), Math.abs(y)) > .1 * H && P.get(b).y > P.get(legs.b).y && !above(legs.b, i) && !above(legs.b, j) ? Math.min(Math.abs(x), Math.abs(y)) + depth(b) * 1e-3 : null }); if (!arms) return M;
  while (M.hips.parent?.isBone && !above(arms.b, M.hips)) M.hips = M.hips.parent;
  // the two long bones of a limb are the two longest gaps in a row along its chain
  const limb = (chain, hand) => { let c = chain; if (hand) { const i = c.findIndex(b => kids(b).filter(k => leaves(k).length).length > 2); if (i > 1) c = c.slice(0, i + 1) } let best = [0, 0]; for (let i = 0; i + 2 < c.length; i++) for (let j = i + 1; j + 1 < c.length; j++) for (let k = j + 1; k < c.length; k++) { const a = P.get(c[i]).distanceTo(P.get(c[j])), d = P.get(c[j]).distanceTo(P.get(c[k])), s = Math.min(a, d) * 3 - Math.max(a, d) - .02 * H * (k - i - 2); if (Math.max(a, d) < 1.7 * Math.min(a, d) && s > best[0] + 1e-6) best = [s, i, j, k] } return best.length > 2 ? best.slice(1).map(i => c[i]).concat([c[best[3] + 1], c[best[1] - 1]]) : null };
  const legsC = legs.k.map(k => limb(path(k, far(k, p => -p.y)))), armC = arms.k.map(k => limb(path(k, far(k, p => Math.abs(p.clone().sub(P.get(arms.b)).dot(side)))), true)); if (!legsC[0] || !legsC[1] || !armC[0] || !armC[1]) return M;
  // front is where the toes point, which tells left from right
  const toe = legsC.reduce((s, c) => c[3] ? s.add(P.get(c[3]).clone().sub(P.get(c[2])).setY(0)) : s, V()), left = new THREE.Vector3(0, 1, 0).cross(toe), known = toe.length() > .01 * H, sgn = (known ? left.dot(side) : side.x) > 0 ? 1 : -1;
  legsC.forEach((c, i) => { const s = (i ? -1 : 1) * sgn > 0 ? 'left' : 'right';[M[s + 'UpperLeg'], M[s + 'LowerLeg'], M[s + 'Foot']] = c; if (c[3]) M[s + 'Toes'] = c[3] });
  armC.forEach((c, i) => { const x = P.get(c[2]).clone().sub(P.get(arms.b)).dot(side) * sgn, s = x > 0 ? 'left' : 'right';[M[s + 'UpperArm'], M[s + 'LowerArm'], M[s + 'Hand']] = c; if (c[4] && c[4] !== arms.b) M[s + 'Shoulder'] = c[4] });
  const up = kids(arms.b).filter(k => !arms.k.includes(k)).map(k => path(k, far(k, p => p.y))).sort((a, b) => P.get(b[b.length - 1]).y - P.get(a[a.length - 1]).y)[0]; if (up) { M.neck = up[0]; M.head = up.length > 1 ? up[Math.min(up.length - 1, up.length > 2 ? up.length - 2 : 1)] : up[0]; if (M.head === M.neck) delete M.neck }
  M.guessedFront = !known; return M;
}
function family(names) { const t = names.join(' '); return /mixamorig/i.test(t) ? 'Mixamo' : /DEF-/.test(t) ? 'Blender Rigify' : /J_Bip_/.test(t) ? 'VRM' : /[LR]_(Calf|Thigh)Twist|ShareBone|NeckTwist/.test(t) ? 'Tripo' : /upperarm_l/i.test(t) && /thigh_l/i.test(t) ? 'Unreal Engine' : /\bLeftUpLeg\b/.test(t) && /\bLeftForeArm\b/.test(t) ? 'Mixamo style' : 'Custom' }

// root: a loaded character. fix: {role: boneName} chosen by hand, wins over everything.
export function inspect(root, fix = null) {
  // FBX files can hold the same bone twice, one inside the other: only the outer one counts
  const all = []; root.updateMatrixWorld(true); root.traverse(b => b.isBone && !(b.parent?.isBone && b.parent.name === b.name) && all.push(b)); const names = all.map(b => b.name), named = byName(all); let M = named, how = 'names';
  const missing0 = NEED.filter(r => !named[r]); if (all.length && missing0.length) { const s = byShape(all); if (NEED.filter(r => !s[r]).length < missing0.length) { M = { ...s }; how = 'shape' } }
  const guessedFront = !!M.guessedFront; delete M.guessedFront;
  if (fix) for (const [r, n] of Object.entries(fix)) { if (!ROLES.includes(r)) continue; const b = n && all.find(x => x.name === n || x.userData.name === n); if (b) M[r] = b; else if (n === '') delete M[r] }
  for (const k in M) if (!M[k]) delete M[k];
  const spine = [], neck = []; if (M.hips) { let p = (M.leftShoulder || M.leftUpperArm)?.parent; while (p?.isBone && p !== M.hips) { spine.unshift(p); p = p.parent } if (p !== M.hips) spine.length = 0; const top = spine[spine.length - 1] || M.hips; p = M.head?.parent; while (p?.isBone && p !== top) { neck.unshift(p); p = p.parent } if (p !== top) { neck.length = 0; if (M.neck) neck.push(M.neck) } }
  // fingers: by name, else the chains that hang from the hand
  const fingers = {}; for (const s of SIDES) { const h = M[s + 'Hand'], F = fingers[s] = {}; if (!h) continue; const inHand = all.filter(b => b !== h && above(b, h) && !END.test(b.name)); for (const d of FINGERS) { const q = inHand.filter(b => { const n = clean(b.name.replace(/(\d)_\d{1,2}$|([LR])_\d{1,2}$/, '$1$2')); return DIGIT[d].some(w => new RegExp('^(l|r|left|right)?(hand)?(f)?' + w + '(finger)?(meta|metacarpal|proximal|intermediate|distal|)\\d*(l|r|left|right)?$').test(n)) && !/meta/.test(n) }).slice(0, 3); if (q.length > 1) F[d] = q }
    if (!Object.keys(F).length && how === 'shape') { const c = h.children.filter(b => b.isBone).map(b => { const r = [b]; while (r[r.length - 1].children.find(x => x.isBone)) r.push(r[r.length - 1].children.find(x => x.isBone)); return r.slice(0, 3) }).filter(r => r.length > 1); if (c.length === 5) { const e = c.map(r => wp(r[0]).distanceTo(wp(h))), t = e.indexOf(Math.min(...e)), th = c.splice(t, 1)[0], at = wp(th[0]); c.sort((a, b) => wp(a[0]).distanceTo(at) - wp(b[0]).distanceTo(at)); F.thumb = th;['index', 'middle', 'ring', 'pinky'].forEach((d, i) => F[d] = c[i]) } } }
  const used = new Set([...Object.values(M), ...spine, ...neck, ...SIDES.flatMap(s => Object.values(fingers[s]).flat())]), twist = [], other = [];
  // twist bones: which limb they sit on and how far along it
  const SEG = SIDES.flatMap(s => [[s, 'UpperArm', 'LowerArm'], [s, 'LowerArm', 'Hand'], [s, 'UpperLeg', 'LowerLeg'], [s, 'LowerLeg', 'Foot']]);
  for (const b of all) { if (used.has(b)) continue; let q = b.parent; while (q?.isBone && !used.has(q)) q = q.parent; const seg = SEG.find(([s, a]) => q && q === M[s + a]); if (seg && EXTRA.test(b.name) && !b.children.some(c => used.has(c))) { const a = wp(M[seg[0] + seg[1]]), e = M[seg[0] + seg[2]] ? wp(M[seg[0] + seg[2]]) : a, d = e.clone().sub(a); twist.push({ bone: b, side: seg[0], from: seg[1], to: seg[2], share: /share/i.test(b.name), t: clamp(wp(b).sub(a).dot(d) / (d.lengthSq() || 1)) }) } else other.push(b) }
  const digits = SIDES.reduce((n, s) => n + Object.keys(fingers[s]).length, 0), missing = NEED.filter(r => !M[r]), problems = [], notes = [];
  // does it hang together?
  const child = (a, b) => M[a] && M[b] && !above(M[b], M[a]) && problems.push(`${label(b)} is not attached below ${label(a)}`);
  for (const s of SIDES) { child('hips', s + 'UpperLeg'); child(s + 'UpperLeg', s + 'LowerLeg'); child(s + 'LowerLeg', s + 'Foot'); child(s + 'UpperArm', s + 'LowerArm'); child(s + 'LowerArm', s + 'Hand') }
  const seen = new Map(); for (const [r, b] of Object.entries(M)) { if (seen.has(b)) problems.push(`${b.name} is used for both ${label(seen.get(b))} and ${label(r)}`); seen.set(b, r) }
  if (M.leftFoot && M.rightFoot && M.head && wp(M.head).y < wp(M.leftFoot).y) problems.push('the character looks upside down');
  const skins = []; root.traverse(o => o.isSkinnedMesh && skins.push(o)); const load = new Map(); let loose = 0, verts = 0;
  for (const o of skins) { const I = o.geometry.attributes.skinIndex, w = o.geometry.attributes.skinWeight; if (!I || !w) continue; for (let i = 0; i < I.count; i++) { let s = 0; for (const c of ['getX', 'getY', 'getZ', 'getW']) { const x = w[c](i); if (x > 0) { s += x; const b = o.skeleton.bones[I[c](i)]; load.set(b, (load.get(b) || 0) + x) } } verts++; if (s < .5) loose++ } }
  if (!skins.length) problems.push('no skin: the mesh is not attached to the skeleton'); else if (loose > verts * .01) notes.push(`${loose} points of the mesh are not held by any bone`);
  const idle = NEED.filter(r => M[r] && skins.length && !all.some(b => above(b, M[r]) && load.get(b))); if (idle.length) notes.push(idle.map(label).join(', ') + ' moves no part of the mesh');
  if (!M.leftHand || !M.rightHand) notes.push('no hand bones, so the wrists stay straight'); if (!M.head) notes.push('no head bone'); if (!spine.length) notes.push('no spine bones, so the upper body follows the hips'); if (guessedFront) notes.push('no toes, so left and right are a guess');
  const fam = family(names), rich = (digits >= 6) + (twist.length >= 4) + (spine.length >= 3), kind = missing.length || problems.length || (fam === 'Custom' && how === 'shape') ? 'custom' : digits >= 6 || rich > 1 ? 'advanced' : 'basic';
  // very light characters: too few mesh points on the fingers to bend them without tearing
  const per = SIDES.flatMap(s => Object.values(fingers[s]).map(c => c.reduce((n, b) => n + (load.get(b) || 0), 0))).sort((a, b) => a - b), coarse = per.length > 0 && per[per.length >> 1] < 50; if (coarse) notes.push('the hand mesh is too simple to bend the fingers cleanly, so the hands keep their own pose unless you pick one');
  return { coarse, per: per[per.length >> 1] || 0, all, map: M, spine, neck, fingers, twist, other, digits, family: fam, kind, how, missing, problems, notes, load, sure: !missing.length && !problems.length && how === 'names', signature: signature(all) };
}
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
