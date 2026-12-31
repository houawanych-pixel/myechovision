// Fight mode: keeps two people apart through contact, overlap and swapping sides.
// Idea from PHALP (Rajasegaran et al., CVPR 2022): remember how each person looks, where they are and how they were posed, predict the next frame, then match. Own code, runs on a phone.
export const CORE = [0, 11, 12, 23, 24, 25, 26], BODY = [11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28], TRUNK = [11, 12, 23, 24];
export const LIMBS = [[11, 13], [13, 15], [12, 14], [14, 16], [23, 25], [25, 27], [24, 26], [26, 28]];
const SWAP = [0, 4, 5, 6, 1, 2, 3, 8, 7, 10, 9, 12, 11, 14, 13, 16, 15, 18, 17, 20, 19, 22, 21, 24, 23, 26, 25, 28, 27, 30, 29, 32, 31];
export const mid = (a, b, t = .5) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t], dist = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]), clamp = (v, a, b) => Math.min(b, Math.max(a, v));
export const mean = (p, ix) => ix.reduce((s, i) => [s[0] + p[i][0] / ix.length, s[1] + p[i][1] / ix.length], [0, 0]), gap = (a, b, ix) => ix.reduce((s, i) => s + dist(a[i], b[i]), 0) / ix.length;
// standing height in pixels, from torso and leg lengths
export const reach = p => { const l = (a, b) => dist(p[a], p[b]); return 2.05 * (Math.max(l(11, 23), l(12, 24)) * .95 + (Math.max(l(23, 25), l(24, 26)) + Math.max(l(25, 27), l(26, 28))) * .62) };
export const bounds = p => { const q = [0, ...BODY].map(i => p[i]), X = q.map(v => v[0]), Y = q.map(v => v[1]); return [Math.min(...X), Math.min(...Y), Math.max(...X), Math.max(...Y)] };
const lin = v => (v /= 255) > .04045 ? ((v + .055) / 1.055) ** 2.4 : v / 12.92, fl = t => t > .008856 ? Math.cbrt(t) : 7.787 * t + 16 / 116;
export const lab = (r, g, b) => { r = lin(r); g = lin(g); b = lin(b); const x = fl((.4124 * r + .3576 * g + .1805 * b) / .9505), y = fl(.2126 * r + .7152 * g + .0722 * b), z = fl((.0193 * r + .1192 * g + .9505 * b) / 1.089); return [2.55 * (116 * y - 16), 500 * (x - y), 200 * (y - z)] };
const median = a => a.sort((x, y) => x - y)[a.length >> 1];

export class FightTracker {
  // boxes in clip pixels. detect(canvas) gives {pose, world, Left?, Right?} in 0..1 of that canvas, or null
  constructor(boxes, W, H, detect) {
    this.W = W; this.H = H; this.detect = detect; this.F = boxes.map(b => ({ box: b, P: null, V: null, look: null, n: 0, lost: 0, size: b[3] * .9 }));
    this.can = document.createElement('canvas'); this.cx = this.can.getContext('2d'); this.hide = document.createElement('canvas'); this.hx = this.hide.getContext('2d');
    const s = Math.min(1, 640 / Math.max(W, H)); this.s = s; this.small = document.createElement('canvas'); this.small.width = Math.round(W * s); this.small.height = Math.round(H * s); this.sx = this.small.getContext('2d', { willReadFrequently: true });
  }
  predict(f) {
    if (!f.P) return null; const h = mean(f.V, TRUNK), k = Math.min(f.lost, 6), c = .12 * f.size;
    return f.P.map((p, i) => f.lost ? [p[0] + h[0] * (k + 1), p[1] + h[1] * (k + 1)] : [p[0] + .5 * h[0] + .5 * clamp(f.V[i][0], -c, c), p[1] + .5 * h[1] + .5 * clamp(f.V[i][1], -c, c)]);
  }
  // colour of head, hair, chest, belly, thighs and shins
  lookOf(p) {
    const ear = mid(p[7], p[8]), mouth = mid(p[9], p[10]), up = [p[0][0] - mouth[0], p[0][1] - mouth[1]], sh = mid(p[11], p[12]), hp = mid(p[23], p[24]), ac = [p[11][0] - p[12][0], p[11][1] - p[12][1]], D = this.px.data, w = this.small.width, h = this.small.height;
    const row = (ts, u) => ts.flatMap(t => [-u, 0, u].map(k => { const m = mid(sh, hp, t); return [m[0] + ac[0] * k, m[1] + ac[1] * k] })), leg = q => q.flatMap(([a, b]) => [.25, .5, .75].map(t => mid(p[a], p[b], t)));
    return [[p[0], ear, [ear[0] + up[0] * 1.6, ear[1] + up[1] * 1.6], [ear[0] + up[0] * 2.6, ear[1] + up[1] * 2.6]], row([.15, .35], .25), row([.55, .8], .2), leg([[23, 25], [24, 26]]), leg([[25, 27], [26, 28]])].map(pts => {
      const c = []; for (const q of pts) { const x = Math.round(q[0] * this.s), y = Math.round(q[1] * this.s); if (x < 1 || y < 1 || x >= w - 1 || y >= h - 1) continue; let r = 0, g = 0, b = 0; for (let j = -1; j < 2; j++) for (let i = -1; i < 2; i++) { const o = ((y + j) * w + x + i) * 4; r += D[o] / 9; g += D[o + 1] / 9; b += D[o + 2] / 9 } c.push(lab(r, g, b)) }
      return c.length > 1 ? [0, 1, 2].map(k => median(c.map(v => v[k]))) : null
    });
  }
  lookGap(a, b) { if (!a || !b) return null; const d = a.map((q, i) => q && b[i] ? Math.hypot((q[0] - b[i][0]) * .5, (q[1] - b[i][1]) * 1.4, (q[2] - b[i][2]) * 1.4) : null).filter(v => v !== null); return d.length > 1 ? d.reduce((s, v) => s + v, 0) / d.length : null }
  // cut the picture down to one fighter, painting the other one out when they are close
  async see(src, k, pred, other, m, mask, flip) {
    const { W, H } = this, f = this.F[k]; let b;
    if (pred) { b = bounds(pred); const z = Math.max(b[2] - b[0], b[3] - b[1], .7 * f.size); b = [b[0] - m * z, b[1] - (m + .06) * z, b[2] + m * z, b[3] + m * z] } else b = [f.box[0], f.box[1], f.box[0] + f.box[2], f.box[1] + f.box[3]];
    const x0 = Math.max(0, b[0] | 0), y0 = Math.max(0, b[1] | 0), cw = Math.min(W, b[2]) - x0 | 0, ch = Math.min(H, b[3]) - y0 | 0; if (cw < 24 || ch < 24) return null;
    const s = Math.min(1, 720 / Math.max(cw, ch)), w = Math.round(cw * s), h = Math.round(ch * s), { can, cx, hide, hx } = this; can.width = w; can.height = h; cx.save(); if (flip) { cx.translate(w, 0); cx.scale(-1, 1) } cx.drawImage(src, x0, y0, cw, ch, 0, 0, w, h);
    if (mask && other) {
      hide.width = w; hide.height = h; const L = (x, a, b, t) => { x.lineWidth = t; x.beginPath(); x.moveTo((a[0] - x0) * s, (a[1] - y0) * s); x.lineTo((b[0] - x0) * s, (b[1] - y0) * s); x.stroke() }, dot = (x, a, r) => { x.beginPath(); x.arc((a[0] - x0) * s, (a[1] - y0) * s, r, 0, 7); x.fill() }, t = Math.max(4, .085 * f.size * s);
      const sm = this.small, X = [x0, x0 + cw - 1].map(v => clamp(v * this.s | 0, 0, sm.width - 1)), Y = [0, .25, .5, .75, 1].map(v => clamp((y0 + ch * v) * this.s | 0, 0, sm.height - 1)), bg = [0, 1, 2].map(c => median(X.flatMap(x => Y.map(y => this.px.data[(y * sm.width + x) * 4 + c]))));
      hx.lineCap = 'round'; hx.fillStyle = hx.strokeStyle = `rgb(${bg})`; const o = other; hx.beginPath(); [11, 12, 24, 23].forEach((i, j) => hx[j ? 'lineTo' : 'moveTo']((o[i][0] - x0) * s, (o[i][1] - y0) * s)); hx.closePath(); hx.fill();
      L(hx, mid(o[11], o[12]), mid(o[23], o[24]), t); dot(hx, mid(o[7], o[8]), t * .75); for (const [a, b] of LIMBS.slice(4)) L(hx, o[a], o[b], t * .55);
      if (pred) { hx.globalCompositeOperation = 'destination-out'; for (const [a, b] of [...LIMBS, [11, 12], [23, 24], [11, 23], [12, 24]]) L(hx, pred[a], pred[b], Math.max(3, t * .45)); dot(hx, mid(pred[7], pred[8]), t * .6); hx.globalCompositeOperation = 'source-over' }
      cx.drawImage(hide, 0, 0);
    }
    cx.restore(); let r = await this.detect(can); this.looks = (this.looks || 0) + 1; if (!r) return null;
    if (flip) { const hf = a => a?.map(p => [1 - p[0], p[1], p[2]]); r = { pose: SWAP.map(i => { const p = r.pose[i]; return [1 - p[0], p[1], p[2], p[3]] }), world: SWAP.map(i => { const p = r.world[i]; return [-p[0], p[1], p[2]] }), Left: hf(r.Right), Right: hf(r.Left) } }
    const out = { box: [x0, y0, cw, ch], pose: r.pose, world: r.world, px: r.pose.map(p => [p[0] * cw + x0, p[1] * ch + y0]) }; if (r.Left) out.Left = r.Left; if (r.Right) out.Right = r.Right; return out;
  }
  // how unlike this fighter the sighting is: place, pose, colours
  cost(px, look, f, pred) {
    const a = mean(px, TRUNK), b = mean(pred, TRUNK), pose = BODY.reduce((s, i) => s + Math.hypot(px[i][0] - a[0] - pred[i][0] + b[0], px[i][1] - a[1] - pred[i][1] + b[1]), 0) / BODY.length / f.size, g = this.lookGap(look, f.look);
    return gap(px, pred, CORE) / f.size / (1 + .25 * Math.min(f.lost, 8)) * 1.6 + pose * .7 + (g === null ? 0 : Math.min(g / 40, 1.5) * this.tell);
  }
  // one frame of the clip in, one sighting (or null) per fighter out
  async step(src) {
    this.sx.drawImage(src, 0, 0, this.small.width, this.small.height); this.px = this.sx.getImageData(0, 0, this.small.width, this.small.height);
    const F = this.F, pred = F.map(f => this.predict(f)), both = pred[0] && pred[1], g = this.lookGap(F[0].look, F[1].look); this.tell = g === null ? 0 : clamp((g - 6) / 22, 0, 1); let near = false;
    if (both) { const [a, b] = pred.map(bounds), p = .24 * F[0].size; near = Math.min(a[2], b[2]) + p > Math.max(a[0], b[0]) && Math.min(a[3], b[3]) + p > Math.max(a[1], b[1]) }
    const best = [null, null], cst = [9, 9];
    for (const k of [0, 1]) for (const [m, mask, flip] of pred[k] ? [[.22, near, 0], [.34, near, 1], [.14, near, 0], [.3, false, 0], ...(F[k].lost > 2 ? [[.7, !!pred[1 - k], 0], [1.6, !!pred[1 - k], F[k].lost % 2]] : [])] : [[.2, false, 0], [.2, false, 1]]) {
      const c = await this.see(src, k, pred[k], pred[1 - k], m, mask, flip); if (!c) continue; if (!pred[k]) { best[k] = c; cst[k] = 0; break }
      if (F[k].n > 5) { const q = reach(c.px) / F[k].size; if (q < .55 || q > 1.7) continue } // folded up on one limb, or swallowed both people
      const look = this.lookOf(c.px), me = this.cost(c.px, look, F[k], pred[k]), ot = pred[1 - k] ? this.cost(c.px, look, F[1 - k], pred[1 - k]) : 9;
      if (me < ot * .92 && me < 1.15 + .1 * Math.min(F[k].lost, 6) && me < cst[k]) { best[k] = c; cst[k] = me } if (best[k] && cst[k] < .45) break;
    }
    // both landed on the same body: the worse match lets go
    if (best[0] && best[1] && both) { const d = gap(best[0].px, best[1].px, CORE) / F[0].size; if (d < .09 && gap(pred[0], pred[1], CORE) / F[0].size > d * 1.5) best[cst[1] > cst[0] ? 1 : 0] = null }
    F.forEach((f, k) => {
      const c = best[k]; if (!c) { f.lost++; if (f.P && f.lost <= 6) { const h = mean(f.V, TRUNK); f.P = f.P.map(p => [p[0] + h[0] * .8, p[1] + h[1] * .8]) } return }
      const p = c.px; let v = p.map(() => [0, 0]); if (f.P) { if (f.lost) { const a = mean(p, TRUNK), b = mean(f.P, TRUNK), h = [(a[0] - b[0]) / (f.lost + 1), (a[1] - b[1]) / (f.lost + 1)]; v = p.map(() => h) } else v = p.map((q, i) => [q[0] - f.P[i][0], q[1] - f.P[i][1]]) }
      f.V = f.V ? v.map((q, i) => [.5 * q[0] + .5 * f.V[i][0], .5 * q[1] + .5 * f.V[i][1]]) : v; f.P = p; f.lost = 0; f.n++; const z = reach(p); f.size = f.n > 5 ? .96 * f.size + .04 * z : z;
      if (!near || !f.look) { const L = this.lookOf(p), t = f.n > 12 ? .06 : .3; f.look = f.look ? L.map((q, i) => !q ? f.look[i] : !f.look[i] ? q : q.map((x, j) => x * t + f.look[i][j] * (1 - t))) : L }
    });
    return best;
  }
}
