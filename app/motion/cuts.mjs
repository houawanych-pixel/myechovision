// Finds the places where a film jumps to another camera. A pan, a zoom or a fast kick still leaves most of the picture somewhere close by; after a cut nearly nothing of the old picture is left.
const w = 90, B = 9, R = 11; // small picture, tile, how far a tile may have moved
export class Cuts {
  constructor(W, H) { const k = w / Math.max(W, H); this.w = Math.max(24, Math.round(W * k)); this.h = Math.max(24, Math.round(H * k)); this.prev = null; this.log = [] }
  // rgba of this.w x this.h. Returns how much of the last picture is still there, 0 to 1
  kept(rgba) {
    const { w, h } = this, a = new Float32Array(w * h); for (let i = 0, j = 0; i < a.length; i++, j += 4) a[i] = .3 * rgba[j] + .59 * rgba[j + 1] + .11 * rgba[j + 2]; const p = this.prev; this.prev = a; if (!p) return 1; let n = 0, good = 0;
    for (let y = 0; y + B <= h; y += B) for (let x = 0; x + B <= w; x += B) {
      let m = 0, s = 0; for (let v = 0; v < B; v++) for (let u = 0; u < B; u++) { const q = p[(y + v) * w + x + u]; m += q; s += q * q } m /= B * B; s = Math.sqrt(Math.max(0, s / B / B - m * m)); if (s < 7) continue; let best = -1; // plain tiles say nothing
      for (let dy = -R; dy <= R; dy++) for (let dx = -R; dx <= R; dx++) { const X = x + dx, Y = y + dy; if (X < 0 || Y < 0 || X + B > w || Y + B > h) continue; let mb = 0, sb = 0, c = 0; for (let v = 0; v < B; v += 1) for (let u = 0; u < B; u++) { const q = a[(Y + v) * w + X + u], o = p[(y + v) * w + x + u]; mb += q; sb += q * q; c += q * o } mb /= B * B; sb = Math.sqrt(Math.max(1, sb / B / B - mb * mb)); const r = (c / B / B - m * mb) / s / sb; if (r > best) best = r } n++; good += best > .8 }
    return n < 6 ? 1 : good / n }
  // true on the first frame of a new shot
  step(rgba) { const k = this.kept(rgba), L = this.log, m = L.length ? Math.min(...L.slice(-3)) : 1; // a whip or a fast zoom is already moving just before; a cut comes out of nowhere
    this.last = k; const cut = L.length > 2 && k < .6 * m && k < .5; if (cut) this.log = []; else { L.push(k); if (L.length > 7) L.shift() } return cut }
}
