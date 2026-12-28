// Follows one to four people through a clip. Every frame it looks at each person several times, exactly where they should be,
// and keeps all the believable answers. The motion engine then picks the best path through them for the whole clip at once.
import { FightTracker, CORE, mean, reach, bounds } from './fight.mjs?v=2';
const BODY = [11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28], T4 = [11, 12, 23, 24], clamp = (v, a, b) => Math.min(b, Math.max(a, v)), dist = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]), avg = (v, ix) => ix.reduce((s, i) => s + v[i], 0) / ix.length, near2 = (p, q, ix) => ix.reduce((s, i) => s + dist(p[i], q[i]), 0) / ix.length, med = a => { a = [...a].sort((x, y) => x - y); const n = a.length; return n % 2 ? a[n >> 1] : (a[n / 2 - 1] + a[n / 2]) / 2 };
const lean = p => { const x = (p[11][0] + p[12][0] - p[23][0] - p[24][0]) / 2, y = (p[11][1] + p[12][1] - p[23][1] - p[24][1]) / 2; return Math.atan2(x, -y) * 180 / Math.PI }, hips = p => mean(p, [23, 24]);
// legs of p (0 left, 1 right) that lie on a leg of the other person
export function stolen(p, o, z) { const r = []; [[25, 27], [26, 28]].forEach(([k, a], i) => { for (const [K, A] of [[25, 27], [26, 28]]) { const u = [p[a][0] - p[k][0], p[a][1] - p[k][1]], v = [o[A][0] - o[K][0], o[A][1] - o[K][1]], c = (u[0] * v[0] + u[1] * v[1]) / (Math.hypot(...u) * Math.hypot(...v) + 1e-6); if (dist(p[a], o[A]) < .07 * z && dist(p[k], o[K]) < .2 * z && c > .8) { r.push(i); break } } }); return r }
const LEGS = [[23, 25], [25, 27], [24, 26], [26, 28]], BODYLINES = [...LEGS, [11, 23], [12, 24], [11, 24], [12, 23]];
const onleg = (v, B, z, S = LEGS) => S.some(([a, b]) => { const d = [B[b][0] - B[a][0], B[b][1] - B[a][1]], k = clamp(((v[0] - B[a][0]) * d[0] + (v[1] - B[a][1]) * d[1]) / (d[0] * d[0] + d[1] * d[1] + 1e-6), 0, 1); return Math.hypot(v[0] - B[a][0] - k * d[0], v[1] - B[a][1] - k * d[1]) < .06 * z });
export class People extends FightTracker {
  constructor(boxes, W, H, net) { super(boxes, W, H, null); this.net = net; this.t = 0; for (const f of this.F) { f.V = null; f.size = f.box[3] * .95; f.last = [f.box[0] + f.box[2] / 2, f.box[1] + f.box[3] / 2]; f.home = []; f.leg = null; f.down = 0; f.weak = false } }
  predict(f) { if (!f.P) return null; const h = mean(f.V, T4), c = .12 * f.size; return f.P.map((p, i) => f.lost ? [p[0] + h[0], p[1] + h[1]] : [p[0] + .5 * h[0] + .5 * clamp(f.V[i][0], -c, c), p[1] + .5 * h[1] + .5 * clamp(f.V[i][1], -c, c)]) }
  price(p, look, f, pred, tell) { const z = f.size, a = mean(p, T4), b = mean(pred, T4), g = this.lookGap(look, f.look); return near2(p, pred, CORE) / z / (1 + .25 * Math.min(f.lost, 8)) * 1.6 + BODY.reduce((s, i) => s + Math.hypot(p[i][0] - a[0] - pred[i][0] + b[0], p[i][1] - a[1] - pred[i][1] + b[1]), 0) / BODY.length / z * .7 + (g === null ? 0 : Math.min(g / 40, 1.5) * tell) + .8 * Math.max(0, Math.abs(Math.log(Math.max(reach(p), 1) / z)) - .15) }
  // one frame in; for every person a list of looks out. full: more looks, slower and steadier
  async frame(src, full = true) {
    this.sx.drawImage(src, 0, 0, this.small.width, this.small.height); this.px = this.sx.getImageData(0, 0, this.small.width, this.small.height); this.t++;
    const { F, W, H, net } = this, N = F.length, pred = F.map(f => this.predict(f)), out = [], bb = pred.map(p => p && bounds(p)), touch = (a, b) => { if (!bb[a] || !bb[b]) return false; const m = .12 * F[a].size, A = bb[a], B = bb[b]; return Math.min(A[2], B[2]) + m > Math.max(A[0], B[0]) - m && Math.min(A[3], B[3]) + m > Math.max(A[1], B[1]) - m };
    const tell = F.map((f, k) => { const g = F.map((o, j) => j === k ? null : this.lookGap(f.look, o.look)).filter(v => v !== null); return g.length ? clamp((Math.min(...g) - 6) / 22, 0, 1) : 0 });
    for (let k = 0; k < N; k++) {
      const f = F[k], L = []; let p = pred[k];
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
      for (const [c, sz, r, fl] of tries) {
        const q = await net.look(src, c, sz, r, !!fl), R = reach(q.px) / z; if (q.score < .5 || q.trunk < .5 || f.n > 5 && !(R > .45 && R < 1.9)) continue;
        const lk = this.lookOf(q.px), me = this.price(q.px, lk, f, p, tell[k]); let ot = 9; for (let j = 0; j < N; j++) if (j !== k && pred[j]) ot = Math.min(ot, this.price(q.px, lk, F[j], pred[j], tell[j])); if (me < ot * (f.lost ? .7 : .92) && me < 1.15 + .1 * Math.min(f.lost, 6)) { q.cost = me; L.push(q) }
      } out.push(L);
    }
    const low = L => L.reduce((a, b) => b.cost < a.cost ? b : a), pick = L => L.reduce((a, b) => b.cost - .5 * avg(b.vis, BODY) < a.cost - .5 * avg(a.vis, BODY) ? b : a);
    // two people cannot be one body: whoever was sure of it a moment ago keeps it, a lost person never takes it over
    for (let a = 0; a < N; a++) for (let b = 0; b < N; b++) {
      if (a === b || !pred[a] || !pred[b] || !out[b].length) continue; const B = low(out[b]), z = F[b].size, apart = near2(pred[a], pred[b], CORE) / z;
      out[a] = out[a].filter(x => { const d = near2(x.px, B.px, CORE) / z; if (F[a].down && Math.abs(lean(B.px)) < 45 && T4.filter(j => onleg(x.px[j], B.px, 1.7 * z, BODYLINES)).length > 1) return false; // someone on the floor does not hop onto a standing body
        if ((F[a].lost > F[b].lost || x.cost > B.cost) && [[0, 7, 8], [11, 12]].some(J => dist(mean(x.px, J), mean(B.px, J)) < .075 * z) && near2(x.px, B.px, [0, 11, 12]) < .11 * z) return false; return !(d < (F[a].lost ? .2 : .11) && apart > 1.4 * d && (F[a].lost > F[b].lost || F[a].lost === F[b].lost && x.cost > B.cost)) });
    }
    // a leg cannot belong to two people: the one whose leg was there before keeps it, the other is looked at again with it hidden
    const top = out.map(L => L.length ? pick(L) : null);
    for (let a = 0; a < N; a++) for (let b = 0; b < N; b++) {
      if (a === b || !top[a] || !top[b] || !F[a].leg || !F[b].leg) continue; const z = F[a].size, B = top[b].px, mine = (k, p, i) => { const h = hips(p), j = [27, 28][i], v = [p[j][0] - h[0], p[j][1] - h[1]]; return Math.min(dist(v, F[k].leg[0]), dist(v, F[k].leg[1])) }; let bad = 0;
      if (Math.abs(lean(B)) < 45) for (const q of out[a]) if (Math.abs(lean(q.px)) > 50) for (const j of [25, 26, 27, 28].filter(j => onleg(q.px[j], B, 1.7 * z))) { bad = 1; for (const m of j % 2 ? [25, 27, 29, 31] : [26, 28, 30, 32]) if (m >= j) q.vis[m] *= .08 } // someone lying down next to standing legs: do not borrow them
      for (const q of out[a]) for (const i of stolen(q.px, B, z)) { const A = q.px, an = A[[27, 28][i]], jb = dist(B[27], an) <= dist(B[28], an) ? 0 : 1; if (mine(a, A, i) > 1.3 * mine(b, B, jb) + .04 * z) { for (const j of [[25, 27, 29, 31], [26, 28, 30, 32]][i]) q.vis[j] *= .08; bad++ } }
      if (bad) { const p = pred[a], c = hips(p), up = lean(p); for (const [sz, r, fl] of [[1.14, up, 1], [1.14, up, 0], [1, up * .5, 0]]) { const q = await net.look(src, c, sz * z, r, !!fl, { px: B, size: z }), R = reach(q.px) / z; if (q.score < .5 || q.trunk < .5 || !(R > .45 && R < 1.9) || near2(q.px, p, CORE) > .15 * z || stolen(q.px, B, z).length || Math.abs(lean(q.px)) > 50 && Math.abs(lean(B)) < 45 && [25, 26, 27, 28].some(j => onleg(q.px[j], B, 1.7 * z))) continue; q.cost = top[a].cost + .05; out[a].push(q) } }
    }
    F.forEach((f, k) => {
      if (!out[k].length) { f.lost++; f.weak = true; if (f.P && f.lost <= 6) { f.V = f.V.map(v => [v[0] * .6, v[1] * .6]); const h = mean(f.V, T4); f.P = f.P.map(p => [p[0] + h[0], p[1] + h[1]]) } return }
      const q = pick(out[k]), p = q.px; let v = p.map(() => [0, 0]); if (f.P) { if (f.lost) { const a = mean(p, T4), b = mean(f.P, T4), h = [(a[0] - b[0]) / (f.lost + 1), (a[1] - b[1]) / (f.lost + 1)]; v = p.map(() => h) } else v = p.map((q, i) => [q[0] - f.P[i][0], q[1] - f.P[i][1]]) }
      f.at = q.cost; f.V = v.map((x, i) => [.5 * x[0] + .5 * (f.V?.[i][0] || 0), .5 * x[1] + .5 * (f.V?.[i][1] || 0)]); f.P = p; f.lost = 0; f.n++; const z = reach(p); f.size = f.n > 5 ? .97 * f.size + .03 * z : Math.max(z, .6 * f.size);
      const h = hips(p), g = [27, 28].map(j => [p[j][0] - h[0], p[j][1] - h[1]]); f.leg ||= g; f.down = Math.abs(lean(p)) > 50 || Math.max(g[0][1], g[1][1]) < .28 * f.size && avg(q.vis, T4) > .5 ? 25 : Math.max(0, f.down - 1); f.leg = f.leg.map((o, i) => q.vis[27 + i] > .5 ? g[i] : o); f.last = mean(p, T4); f.weak = avg(q.vis, T4) < .6 || q.cost > .5; const R = z / f.size; if (R > .72 && R < 1.4 && avg(q.vis, T4) > .5) f.home = [...f.home, [...h, f.size]].slice(-12);
      if (!f.look || !F.some((_, j) => j !== k && touch(k, j))) { const L = this.lookOf(p), t = f.n > 12 ? .06 : .3; f.look = f.look ? L.map((q, i) => !q ? f.look[i] : !f.look[i] ? q : q.map((x, j) => x * t + f.look[i][j] * (1 - t))) : L }
    });
    return out;
  }
}
