// Follows one to four people through a clip. Every frame it looks at each person several times, exactly where they should be,
// and keeps all the believable answers. The motion engine then picks the best path through them for the whole clip at once.
import { FightTracker, CORE, mean, reach, bounds, lab } from './fight.mjs?v=3';
const BODY = [11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28], T4 = [11, 12, 23, 24], clamp = (v, a, b) => Math.min(b, Math.max(a, v)), dist = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]), avg = (v, ix) => ix.reduce((s, i) => s + v[i], 0) / ix.length, near2 = (p, q, ix) => ix.reduce((s, i) => s + dist(p[i], q[i]), 0) / ix.length, med = a => { a = [...a].sort((x, y) => x - y); const n = a.length; return n % 2 ? a[n >> 1] : (a[n / 2 - 1] + a[n / 2]) / 2 };
const lean = p => { const x = (p[11][0] + p[12][0] - p[23][0] - p[24][0]) / 2, y = (p[11][1] + p[12][1] - p[23][1] - p[24][1]) / 2; return Math.atan2(x, -y) * 180 / Math.PI }, hips = p => mean(p, [23, 24]);
// all looks of one person together: the outline of the body in this frame, one bit per point
const outline = L => { const n = L[0].mask.length, b = new Uint8Array(Math.ceil(n / 8)); for (let i = 0; i < n; i++) { let s = 0, c = 0; for (const q of L) if (q.mask[i] >= 0) { s += q.mask[i]; c++ } if (s > .5 * Math.max(c, 1)) b[i >> 3] |= 128 >> (i & 7) } for (const q of L) delete q.mask; let t = ''; for (const x of b) t += String.fromCharCode(x); return btoa(t) };
// legs of p (0 left, 1 right) that lie on a leg of the other person
export function stolen(p, o, z) { const r = []; [[25, 27], [26, 28]].forEach(([k, a], i) => { for (const [K, A] of [[25, 27], [26, 28]]) { const u = [p[a][0] - p[k][0], p[a][1] - p[k][1]], v = [o[A][0] - o[K][0], o[A][1] - o[K][1]], c = (u[0] * v[0] + u[1] * v[1]) / (Math.hypot(...u) * Math.hypot(...v) + 1e-6); if (dist(p[a], o[A]) < .07 * z && dist(p[k], o[K]) < .2 * z && c > .8) { r.push(i); break } } }); return r }
const low = L => L.reduce((a, b) => b.cost < a.cost ? b : a), pick = L => L.reduce((a, b) => b.cost - .5 * avg(b.vis, BODY) < a.cost - .5 * avg(a.vis, BODY) ? b : a), apart2 = p => dist(p[27], p[28]);
const LEGS = [[23, 25], [25, 27], [24, 26], [26, 28]], BODYLINES = [...LEGS, [11, 23], [12, 24], [11, 24], [12, 23]];
const onleg = (v, B, z, S = LEGS) => S.some(([a, b]) => { const d = [B[b][0] - B[a][0], B[b][1] - B[a][1]], k = clamp(((v[0] - B[a][0]) * d[0] + (v[1] - B[a][1]) * d[1]) / (d[0] * d[0] + d[1] * d[1] + 1e-6), 0, 1); return Math.hypot(v[0] - B[a][0] - k * d[0], v[1] - B[a][1] - k * d[1]) < .06 * z });
// which way the body looks, seen from above: across the hips and shoulders in the model's own 3D
const facing = q => { const w = q.world, x = w[11][0] + w[23][0] - w[12][0] - w[24][0], z = w[11][2] + w[23][2] - w[12][2] - w[24][2], n = Math.hypot(x, z); return n > .12 ? [x / n, z / n] : null };
// a leg stretched out to the side whose knee and ankle both lie on the other person's legs is that person's leg
const borrowed = (p, o, z) => [[23, 25, 27], [24, 26, 28]].filter(([h, k, a]) => { const x = p[a][0] - p[h][0], y = p[a][1] - p[h][1]; return Math.abs(x) > .6 * Math.abs(y) && Math.hypot(x, y) > .12 * z && (onleg(p[k], o, 1.6 * z) && onleg(p[a], o, 1.6 * z) || Math.hypot(x, y) > .33 * z && onleg(p[k], o, 1.8 * z, BODYLINES) && onleg(p[a], o, 1.8 * z, BODYLINES)) });
export class People extends FightTracker {
  constructor(boxes, W, H, net) { super(boxes, W, H, null); this.net = net; this.t = 0; for (const f of this.F) { f.V = null; f.size = f.box[3] * .95; f.last = [f.box[0] + f.box[2] / 2, f.box[1] + f.box[3] / 2]; f.home = []; f.leg = null; f.down = 0; f.weak = false; f.go = [0, 0]; f.face = null; f.close = 0 } }
  predict(f) { if (!f.P) return null; if (f.lost) return f.P; const h = mean(f.V, T4), c = .12 * f.size; return f.P.map((p, i) => [p[0] + .5 * h[0] + .5 * clamp(f.V[i][0], -c, c), p[1] + .5 * h[1] + .5 * clamp(f.V[i][1], -c, c)]) }
  price(p, look, f, pred, tell, face) { const z = f.size, d = near2(p, pred, CORE) / z, lost = Math.min(f.lost, 8), a = mean(p, T4), b = mean(pred, T4), g = this.lookGap(look, f.look); return d / (1 + .25 * lost) * 1.6 + 1.5 * Math.max(0, d - .14 - .05 * lost) + (face && f.face ? .4 * f.close * Math.max(0, .8 - face[0] * f.face[0] - face[1] * f.face[1]) / (1 + .06 * f.lost) : 0) + BODY.reduce((s, i) => s + Math.hypot(p[i][0] - a[0] - pred[i][0] + b[0], p[i][1] - a[1] - pred[i][1] + b[1]), 0) / BODY.length / z * .7 + (g === null ? 0 : Math.min(g / 40, 1.5) * tell) + .8 * Math.max(0, Math.abs(Math.log(Math.max(reach(p), 1) / z)) - .15) }
  // what somebody wears: hat or hair, chest, shorts, thighs, shins, each from many spots. Holds up when light and camera change
  dress(p) {
    const D = this.px.data, w = this.small.width, h = this.small.height, m = (a, b, t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t], sh = mean(p, [11, 12]), hp = mean(p, [23, 24]), L = dist(sh, hp) + 1e-6, ear = mean(p, [7, 8]), up = [(sh[0] - hp[0]), (sh[1] - hp[1])]; let ax = [p[11][0] - p[12][0], p[11][1] - p[12][1]]; if (Math.hypot(...ax) < .25 * L) ax = [.25 * L, 0];
    const row = (o, d, ts, us) => ts.flatMap(t => us.map(u => [o[0] + d[0] * t + ax[0] * u, o[1] + d[1] * t + ax[1] * u])), leg = (Q, ts) => Q.flatMap(([a, b]) => ts.flatMap(t => [-1, 0, 1].map(o => { const q = m(p[a], p[b], t); return [q[0] + o * L * .05, q[1]] }))), T = [[23, 25], [24, 26]], C = [[25, 27], [26, 28]], dn = [-up[0], -up[1]], U = [-1, -.5, 0, .5, 1];
    return [row(ear, up, [.12, .2, .28, .36], [-.15, 0, .15]), row(sh, dn, [.2, .35, .5, .65], U.map(u => u * .3)), [...row(sh, dn, [.95, 1.05, 1.15], U.map(u => u * .35)), ...leg(T, [.12, .25, .35])], leg(T, [.6, .75]), leg(C, [.35, .5, .65, .8])].map(R => { const v = []; for (const q of R) { const x = Math.round(q[0] * this.s), y = Math.round(q[1] * this.s); if (x < 0 || y < 0 || x >= w || y >= h) continue; const o = (y * w + x) * 4; v.push(lab(D[o], D[o + 1], D[o + 2])) } return v.length > 3 ? [0, 1, 2].map(i => med(v.map(c => c[i]))) : null }) }
  dressGap(a, b) { if (!a || !b) return null; const d = a.map((q, i) => q && b[i] ? Math.hypot((q[0] - b[i][0]) * .35, (q[1] - b[i][1]) * 1.4, (q[2] - b[i][2]) * 1.4) : null).filter(v => v !== null); return d.length > 1 ? d.reduce((s, v) => s + v, 0) / d.length : null }
  wore(f) { const L = f.worn || []; return L.length ? [0, 1, 2, 3, 4].map(r => { const v = L.map(d => d[r]).filter(Boolean); return v.length ? [0, 1, 2].map(i => med(v.map(c => c[i]))) : null }) : null }
  // the film jumped to another camera: nobody is where they were. Search the whole picture, then tell people apart by their colours
  async recut(src) {
    this.sx.drawImage(src, 0, 0, this.small.width, this.small.height); this.px = this.sx.getImageData(0, 0, this.small.width, this.small.height); const { F, W, H, net } = this, C = []; const good = q => q.score > .5 && q.trunk > .5 && avg(q.vis, BODY) > .4;
    const add = q => { if (!good(q)) return; const z = reach(q.px), v = q.score * avg(q.vis, BODY); if (z < .12 * H || !T4.some(j => q.px[j][0] > 0 && q.px[j][0] < W && q.px[j][1] > 0 && q.px[j][1] < H)) return; const o = C.find(o => near2(o.q.px, q.px, CORE) < .2 * Math.max(o.z, z)); if (!o) C.push({ q, z, v }); else if (v > o.v) { o.q = q; o.z = z; o.v = v } };
    for (const k of [.95, .7, .48]) { const Z = k * H, n = Math.max(2, Math.round(W / (.42 * Z)) + 1); for (let i = 0; i < n; i++) for (const y of k > .8 ? [.52] : [.45, .62]) add(await net.look(src, [W * (i + .5) / n, H * y], 1.2 * Z, 0)) }
    for (const c of [...C].sort((a, b) => b.v - a.v).slice(0, 5)) { add(await net.look(src, hips(c.q.px), 1.14 * c.z, lean(c.q.px))); for (const s of [-1, 1]) add(await net.look(src, [hips(c.q.px)[0] + s * .3 * c.z, hips(c.q.px)[1]], 1.14 * c.z, 0, false, { px: c.q.px, size: c.z, all: true })) }
    const L = C.sort((a, b) => b.v * b.z - a.v * a.z).slice(0, 6).map(c => ({ ...c, look: this.dress(c.q.px) })), N = F.length, big = Math.max(1, ...L.map(c => c.z)); let best = null; // smaller people far behind are most likely the crowd
    const was = F.map(f => this.wore(f)), price = (f, c) => { const g = this.dressGap(c.look, was[F.indexOf(f)]); return (g === null ? .5 : Math.min(g / 12, 1.5)) + .8 * Math.max(0, .75 - c.z / big) - .2 * c.v };
    const go = (k, used, pick, s) => { if (best && s >= best.s) return; if (k === N) { best = { s, pick: [...pick] }; return } L.forEach((c, i) => { if (!used.has(i)) go(k + 1, new Set([...used, i]), [...pick, i], s + price(F[k], c)) }); go(k + 1, used, [...pick, -1], s + 1.1) }; go(0, new Set(), [], 0);
    F.forEach((f, k) => { const c = best && best.pick[k] >= 0 ? L[best.pick[k]] : null; f.V = null; f.home = []; f.leg = null; f.face = null; f.go = [0, 0]; f.down = 0; f.weak = false; f.close = 0; f.n = 0; f.away = !c; if (c) { f.P = c.q.px; f.V = f.P.map(() => [0, 0]); f.size = c.z; f.last = mean(f.P, T4); f.lost = 0 } else { f.P = null; f.lost = 1 } }); this.since = 0; return F.map(f => !f.away) }
  // one frame in; for every person a list of looks out. full: more looks, slower and steadier
  async frame(src, full = true) {
    if (this.F.some(f => f.away) && ++this.since % 12 === 0 && this.since < 90) await this.recut(src);
    this.sx.drawImage(src, 0, 0, this.small.width, this.small.height); this.px = this.sx.getImageData(0, 0, this.small.width, this.small.height); this.t++;
    const { F, W, H, net } = this, N = F.length, pred = F.map(f => this.predict(f)), out = [], bb = pred.map(p => p && bounds(p)), touch = (a, b) => { if (!bb[a] || !bb[b]) return false; const m = .12 * F[a].size, A = bb[a], B = bb[b]; return Math.min(A[2], B[2]) + m > Math.max(A[0], B[0]) - m && Math.min(A[3], B[3]) + m > Math.max(A[1], B[1]) - m };
    const tell = F.map((f, k) => { const g = F.map((o, j) => j === k ? null : this.lookGap(f.look, o.look)).filter(v => v !== null); return g.length ? clamp((Math.min(...g) - 6) / 22, 0, 1) : 0 });
    // which way someone faces only settles it while two bodies are on top of each other
    F.forEach((f, k) => { const d = F.map((_, j) => j !== k && pred[k] && pred[j] ? dist(mean(pred[k], T4), mean(pred[j], T4)) / f.size : 9); f.close = Math.min(...d) < 9 ? clamp((.45 - Math.min(...d)) / .25, .12, 1) : 0 });
    for (let k = 0; k < N; k++) {
      const f = F[k], L = []; let p = pred[k]; if (f.away) { out.push([]); continue }
      if (!p) {
        const [x, y, w, h] = f.box, c = [x + w / 2, y + h * .52], Z = Math.max(w, h); let best = null, bv = 0;
        for (const z of [1, 1.2, 1.45]) for (const r of h > w * .9 ? [0] : [0, 90, -90]) { const q = await net.look(src, c, z * Z, r), v = q.score * avg(q.vis, BODY); if (!best || v > bv) { bv = v; best = q } }
        if (bv <= .25) { out.push([]); continue } p = best.px; f.size = Math.max(reach(p), .45 * Z);
      }
      const c = hips(p), z = f.size, up = lean(p), level = Math.abs(up) < 40, tries = [[c, 1.14 * z, up, 0]], easy = net.ms > 110 && f.n > 8 && !f.weak && !f.lost && f.at < .3 && Math.abs(up) < 30 && !F.some((_, j) => j !== k && touch(k, j)); // slow device, clear view of one person: two looks are enough
      if (easy) tries.push([c, 1.2 * z, 0, 1]); else if (full) tries.push([c, 1.14 * z, up * .5 - 20 * (this.t % 2), 0], [c, 1.14 * z, up * .5 + 20 * (this.t % 2), 1], [c, 1.38 * z, level ? 0 : up, 1]); else tries.push([c, 1.2 * z, up, 1]);
      if (full && !easy && Math.abs(up) > 35) tries.push([c, 1.14 * z, 0, 0]);
      if (f.home.length > 4 && (f.lost || full && !easy && this.t % 3 === 0)) tries.push([[med(f.home.map(h => h[0])), med(f.home.map(h => h[1]))], 1.2 * med(f.home.map(h => h[2])), Math.abs(up) < 50 ? 0 : up, 0]);
      if (f.lost || f.weak) { const q = [clamp(f.last[0], .05 * W, .95 * W), clamp(f.last[1], .05 * H, .95 * H)]; for (const r of [0, up, 60, -60, 100, -100]) tries.push([q, 1.1 * z, r, 0]) }
      const take = (q, m) => { const lk = this.lookOf(q.px), fc = facing(q), me = this.price(q.px, lk, f, p, tell[k], fc); let ot = 9; for (let j = 0; j < N; j++) if (j !== k && pred[j]) ot = Math.min(ot, this.price(q.px, lk, F[j], pred[j], tell[j], fc)); if (me < ot * m && me < 1.15 + .1 * Math.min(f.lost, 6)) { q.cost = me; L.push(q) } };
      for (const [c, sz, r, fl] of tries) {
        const q = await net.look(src, c, sz, r, !!fl), R = reach(q.px) / z; if (q.score < .5 || q.trunk < .5 || f.n > 5 && !(R > .45 && R < 1.9)) continue;
        take(q, f.lost ? .7 : .92);
      }
      if (full && !easy && L.length && f.n > 2) { // both legs in one place and one of them doubtful: it may be up in a kick. Look again, to both sides and tilted
        const q = pick(L); if ((apart2(q.px) < .14 * z && Math.min(q.vis[27], q.vis[28]) < .75 || Math.max(...L.map(x => Math.min(...x.vis.slice(25, 29)))) < .45) && Math.abs(lean(q.px)) < 60) { const h = hips(q.px); for (const [dx, sz, r, fl] of [[.18, 1.38, 15, 1], [-.18, 1.38, -15, 1], [.18, 1.7, 15, 0], [-.18, 1.7, -15, 0]]) { const q = await net.look(src, [h[0] + dx * z, h[1] - .08 * z], sz * z, up * .5 + r, !!fl), R = reach(q.px) / z; if (q.score < .5 || q.trunk < .5 || !(R > .45 && R < 1.9) || apart2(q.px) < .2 * z || Math.min(q.vis[27], q.vis[28]) < .5 || pred.some((o, j) => j !== k && o && borrowed(q.px, o, z).length)) continue; take(q, .92) } }
      } out.push(L);
    }
    // two people cannot be one body: whoever was sure of it a moment ago keeps it, a lost person never takes it over
    for (let a = 0; a < N; a++) for (let b = 0; b < N; b++) {
      if (a === b || !pred[a] || !pred[b] || !out[b].length) continue; const B = low(out[b]), z = F[b].size, apart = near2(pred[a], pred[b], CORE) / z;
      out[a] = out[a].filter(x => { const d = near2(x.px, B.px, CORE) / z; if (F[a].down && Math.abs(lean(B.px)) < 45 && T4.filter(j => onleg(x.px[j], B.px, 1.7 * z, BODYLINES)).length > 1) return false; // someone on the floor does not hop onto a standing body
        if ((F[a].lost > F[b].lost || x.cost > B.cost) && [[0, 7, 8], [11, 12]].some(J => dist(mean(x.px, J), mean(B.px, J)) < .075 * z) && near2(x.px, B.px, [0, 11, 12]) < .11 * z) return false; return !(d < (F[a].lost ? .2 : .11) && apart > 1.4 * d && (F[a].lost > F[b].lost || F[a].lost === F[b].lost && x.cost > B.cost)) });
    }
    // hidden behind somebody: blur that body out and look for what is left
    if (full) for (let a = 0; a < N; a++) { const f = F[a], z = f.size; if (!pred[a] || out[a].length || this.t % 2 && f.lost > 30) continue; for (let b = 0; b < N; b++) {
      if (a === b || !out[b].length || !pred[b] || out[a].length) continue; const B = pick(out[b]).px, hb = hips(B), c = hips(pred[a]); if (Math.abs(c[0] - hb[0]) > .75 * z || Math.abs(c[1] - hb[1]) > 1.1 * z) continue; const up = lean(pred[a]), side = Math.sign(f.go[0]) || Math.sign(c[0] - hb[0]) || 1;
      for (const [q0, sz, r, fl] of [[c, 1.14, up, 0], [c, 1.2, up * .5, 1], [[hb[0] + side * .22 * z, c[1]], 1.14, up * .5, 0], [[hb[0] - side * .22 * z, c[1]], 1.14, up * .5, 0]]) {
        const q = await net.look(src, q0, sz * z, r, !!fl, { px: B, size: F[b].size, all: true }), R = reach(q.px) / z; if (q.score < .5 || q.trunk < .5 || !(R > .55 && R < 1.6)) continue;
        const lk = this.lookOf(q.px), fc = facing(q), me = this.price(q.px, lk, f, pred[a], tell[a], fc), ot = this.price(q.px, lk, F[b], pred[b], tell[b], fc); if (me < ot * .92 && me < 1.15 + .02 * Math.min(f.lost, 15) && near2(q.px, B, CORE) > .09 * z) { q.cost = me; out[a].push(q) }
      } } }
    // a leg cannot belong to two people: the one whose leg was there before keeps it, the other is looked at again with it hidden
    const top = out.map(L => L.length ? pick(L) : null);
    for (let a = 0; a < N; a++) for (let b = 0; b < N; b++) {
      if (a === b || !top[a] || !top[b] || !F[a].leg || !F[b].leg) continue; const z = F[a].size, B = top[b].px, mine = (k, p, i) => { const h = hips(p), j = [27, 28][i], v = [p[j][0] - h[0], p[j][1] - h[1]]; return Math.min(dist(v, F[k].leg[0]), dist(v, F[k].leg[1])) }; let bad = 0;
      for (const q of out[a]) for (const [, k, an] of borrowed(q.px, B, z)) for (const j of [k, an, an + 2, an + 4]) q.vis[j] *= .08;
      if (Math.abs(lean(B)) < 45) for (const q of out[a]) if (Math.abs(lean(q.px)) > 50) for (const j of [25, 26, 27, 28].filter(j => onleg(q.px[j], B, 1.7 * z))) { bad = 1; for (const m of j % 2 ? [25, 27, 29, 31] : [26, 28, 30, 32]) if (m >= j) q.vis[m] *= .08 } // someone lying down next to standing legs: do not borrow them
      for (const q of out[a]) for (const i of stolen(q.px, B, z)) { const A = q.px, an = A[[27, 28][i]], jb = dist(B[27], an) <= dist(B[28], an) ? 0 : 1; if (mine(a, A, i) > 1.3 * mine(b, B, jb) + .04 * z) { for (const j of [[25, 27, 29, 31], [26, 28, 30, 32]][i]) q.vis[j] *= .08; bad++ } }
      if (bad) { const p = pred[a], c = hips(p), up = lean(p); for (const [sz, r, fl] of [[1.14, up, 1], [1.14, up, 0], [1, up * .5, 0]]) { const q = await net.look(src, c, sz * z, r, !!fl, { px: B, size: z }), R = reach(q.px) / z; if (q.score < .5 || q.trunk < .5 || !(R > .45 && R < 1.9) || near2(q.px, p, CORE) > .15 * z || stolen(q.px, B, z).length || Math.abs(lean(q.px)) > 50 && Math.abs(lean(B)) < 45 && [25, 26, 27, 28].some(j => onleg(q.px[j], B, 1.7 * z))) continue; q.cost = top[a].cost + .05; out[a].push(q) } }
    }
    // remember what they wear, a few times a second, while they stand clear
    if (this.t % 5 === 0) F.forEach((f, k) => { const q = out[k].length ? pick(out[k]) : null; if (q && avg(q.vis, BODY) > .55 && !F.some((_, j) => j !== k && out[j].length && near2(pick(out[j]).px, q.px, T4) < .25 * f.size)) f.worn = [...(f.worn || []), this.dress(q.px)].slice(-15) });
    F.forEach((f, k) => {
      if (!out[k].length) { f.lost++; f.weak = true; if (f.P && f.lost <= 15) { f.V = f.V.map(v => [v[0] * .6, v[1] * .6]); const h = f.go, s = F.some((_, j) => j !== k && touch(k, j)) ? .97 : .7; f.P = f.P.map(p => [p[0] + h[0], p[1] + h[1]]); f.go = [h[0] * s, h[1] * s] } return }
      const q = pick(out[k]), p = q.px; let v = p.map(() => [0, 0]); if (f.P) { if (f.lost) { const a = mean(p, T4), b = mean(f.P, T4), h = [(a[0] - b[0]) / (f.lost + 1), (a[1] - b[1]) / (f.lost + 1)]; v = p.map(() => h) } else v = p.map((q, i) => [q[0] - f.P[i][0], q[1] - f.P[i][1]]) }
      const go = mean(v, T4), gc = .08 * f.size, fc = facing(q); f.go = f.go.map((x, i) => .8 * x + .2 * clamp(go[i], -gc, gc)); if (fc) { const m = f.face ? [.65 * f.face[0] + .35 * fc[0], .65 * f.face[1] + .35 * fc[1]] : fc, n = Math.hypot(...m) + 1e-6; f.face = [m[0] / n, m[1] / n] }
      f.at = q.cost; f.V = v.map((x, i) => [.5 * x[0] + .5 * (f.V?.[i][0] || 0), .5 * x[1] + .5 * (f.V?.[i][1] || 0)]); f.P = p; f.lost = 0; f.n++; const z = reach(p); f.size = f.n > 5 ? .97 * f.size + .03 * z : Math.max(z, .6 * f.size);
      const h = hips(p), g = [27, 28].map(j => [p[j][0] - h[0], p[j][1] - h[1]]); f.leg ||= g; f.down = Math.abs(lean(p)) > 50 || Math.max(g[0][1], g[1][1]) < .28 * f.size && avg(q.vis, T4) > .5 ? 25 : Math.max(0, f.down - 1); f.leg = f.leg.map((o, i) => q.vis[27 + i] > .5 ? g[i] : o); f.last = mean(p, T4); f.weak = avg(q.vis, T4) < .6 || q.cost > .5; const R = z / f.size; if (R > .72 && R < 1.4 && avg(q.vis, T4) > .5) f.home = [...f.home, [...h, f.size]].slice(-12);
      if (!f.look || !F.some((_, j) => j !== k && touch(k, j))) { const L = this.lookOf(p), t = f.n > 12 ? .06 : .3; f.look = f.look ? L.map((q, i) => !q ? f.look[i] : !f.look[i] ? q : q.map((x, j) => x * t + f.look[i][j] * (1 - t))) : L }
    });
    for (const L of out) if (L.length) L.outline = outline(L);
    return out;
  }
}
