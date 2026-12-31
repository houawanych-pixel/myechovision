// How many pictures a second a film really has, read from the file itself (MP4 or MOV). Films made at 24 or 25 and looked at 30 times a second repeat a picture every few frames, and the motion stutters.
const text = (d, p) => String.fromCharCode(d.getUint8(p), d.getUint8(p + 1), d.getUint8(p + 2), d.getUint8(p + 3));
function* boxes(d, a, b) { while (a + 8 <= b) { let n = d.getUint32(a), h = 8; if (n === 1) { n = Number(d.getBigUint64(a + 8)); h = 16 } else if (!n) n = b - a; if (n < h || a + n > b) return; yield [text(d, a + 4), a + h, a + n]; a += n } }
const inside = (d, a, b, name) => { for (const [t, x, y] of boxes(d, a, b)) if (t === name) return [x, y]; return null };
export function rateOf(d) {   // d: DataView over the inside of the moov box
  for (const [t, a, b] of boxes(d, 0, d.byteLength)) {
    if (t !== 'trak') continue; const m = inside(d, a, b, 'mdia'); if (!m) continue; const h = inside(d, ...m, 'hdlr'); if (!h || text(d, h[0] + 8) !== 'vide') continue;
    const k = inside(d, ...m, 'mdhd'), i = inside(d, ...m, 'minf'), s = i && inside(d, ...i, 'stbl'), q = s && inside(d, ...s, 'stts'); if (!k || !q) return 0;
    const scale = d.getUint32(k[0] + (d.getUint8(k[0]) === 1 ? 20 : 12)), n = d.getUint32(q[0] + 4); let c = 0, l = 0, most = 0; for (let j = 0; j < n && q[0] + 16 + 8 * j <= q[1]; j++) { const u = d.getUint32(q[0] + 8 + 8 * j), v = d.getUint32(q[0] + 12 + 8 * j); c += u; l += u * v; most = Math.max(most, u) }
    return l && c > 1 && most > .5 * c ? scale * c / l : 0   // a film with no steady rhythm is left alone
  } return 0
}
export async function filmRate(file) {
  try { let a = 0; for (let i = 0; i < 64 && a + 8 <= file.size; i++) { const h = new DataView(await file.slice(a, a + 16).arrayBuffer()); let n = h.getUint32(0), k = 8; if (n === 1) { n = Number(h.getBigUint64(8)); k = 16 } else if (!n) n = file.size - a; if (n < k) break; if (text(h, 4) === 'moov') return n > 4e7 ? 0 : rateOf(new DataView(await file.slice(a + k, a + n).arrayBuffer())); a += n } } catch { } return 0
}
// The speed to work at: the film's own when it is slower than 30, otherwise 30.
export const workRate = r => r >= 20 && r < 29 ? Math.round(r * 1000) / 1000 : 30;
