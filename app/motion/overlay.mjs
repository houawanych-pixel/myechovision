// Draws skeletons on the film: the raw tracking, the corrected rig, and the finished 3D body put back through the film's own camera.
const BONES = [[11, 13], [13, 15], [12, 14], [14, 16], [23, 25], [25, 27], [24, 26], [26, 28], [27, 29], [27, 31], [28, 30], [28, 32]], BOX = [[11, 12], [11, 23], [12, 24], [23, 24]], JOINTS = [11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28, 31, 32];
const FINGER = [[0, 1, 2, 3, 4], [0, 5, 6, 7, 8], [0, 9, 10, 11, 12], [0, 13, 14, 15, 16], [0, 17, 18, 19, 20]], mid = (p, a, b) => [(p[a][0] + p[b][0]) / 2, (p[a][1] + p[b][1]) / 2];
const SOLID = [['hips', 'spine'], ['spine', 'chest'], ['chest', 'neck'], ['neck', 'head'], ...['left', 'right'].flatMap(s => [['chest', s + 'UpperArm'], [s + 'UpperArm', s + 'LowerArm'], [s + 'LowerArm', s + 'Hand'], ['hips', s + 'UpperLeg'], [s + 'UpperLeg', s + 'LowerLeg'], [s + 'LowerLeg', s + 'Foot'], [s + 'Foot', s + 'Toes']])];
export const GREY = '#c9cddb', sure = v => v > .7 ? '#63e08f' : v > .4 ? '#ffc65c' : '#ff6b6b';
// p: 33 picture points. k: canvas pixels per film pixel. o: { alpha, wide, state, conf, head, thin }
export function rig(x, p, k, colour, { alpha = 1, wide = 1, state = null, conf = null, head = true, thin = false } = {}) {
  if (!p) return; const W = Math.max(1.4, x.canvas.width / 130) * wide * (thin ? .5 : 1), line = (a, b, g) => { x.strokeStyle = g ? GREY : colour; x.lineWidth = g ? W * .6 : W; x.setLineDash(g ? [W * 1.5, W * 1.7] : []); x.beginPath(); x.moveTo(a[0] * k, a[1] * k); x.lineTo(b[0] * k, b[1] * k); x.stroke() }, off = (a, b) => state && Math.max(state[a], state[b]) > 0;
  x.save(); x.globalAlpha = alpha; x.lineCap = 'round'; const sh = mid(p, 11, 12), hp = mid(p, 23, 24), ear = mid(p, 7, 8);
  if (!thin) { x.fillStyle = colour; x.globalAlpha = alpha * .22; x.beginPath();[11, 12, 24, 23].forEach((i, j) => x[j ? 'lineTo' : 'moveTo'](p[i][0] * k, p[i][1] * k)); x.closePath(); x.fill(); x.globalAlpha = alpha }
  for (const [a, b] of BOX) line(p[a], p[b], off(a, b)); line(hp, sh, off(23, 11) && off(24, 12)); line(sh, ear, off(11, 12)); for (const [a, b] of BONES) line(p[a], p[b], off(a, b)); x.setLineDash([]);
  if (head) { const d = [p[0][0] - ear[0], p[0][1] - ear[1]], n = Math.hypot(...d) || 1, w = Math.max(n * .32, 3 / k); x.fillStyle = thin ? colour : '#fff'; x.beginPath(); x.moveTo((ear[0] - d[1] / n * w) * k, (ear[1] + d[0] / n * w) * k); x.lineTo((ear[0] + d[1] / n * w) * k, (ear[1] - d[0] / n * w) * k); x.lineTo((ear[0] + d[0] * 2.3) * k, (ear[1] + d[1] * 2.3) * k); x.fill(); x.strokeStyle = colour; x.lineWidth = W; x.beginPath(); x.arc(ear[0] * k, ear[1] * k, W * 2.2, 0, 7); x.stroke() }
  if (!thin) for (const i of JOINTS) { x.fillStyle = state?.[i] ? '#8d93a8' : conf ? sure(conf[i]) : '#fff'; x.beginPath(); x.arc(p[i][0] * k, p[i][1] * k, W * (conf ? 1.05 : .75), 0, 7); x.fill() } x.restore();
}
// the finished 3D body, seen by the film's camera. px3: points in the order of names
export function solid(x, px3, names, k, colour, { alpha = 1, wide = 1 } = {}) {
  if (!px3) return; const at = n => px3[names.indexOf(n)], W = Math.max(1.4, x.canvas.width / 130) * wide * .8; x.save(); x.globalAlpha = alpha; x.lineCap = 'round'; for (const [c, w] of [['#0b1020', W * 1.9], [colour, W * .8]]) { x.strokeStyle = c; x.lineWidth = w; for (const [a, b] of SOLID) { const p = at(a), q = at(b); if (!p || !q) continue; x.beginPath(); x.moveTo(p[0] * k, p[1] * k); x.lineTo(q[0] * k, q[1] * k); x.stroke() } } x.restore();
}
export function fingers(x, f, k, colour, { alpha = 1, wide = 1 } = {}) {
  if (!f) return; x.save(); x.globalAlpha = alpha; x.strokeStyle = colour; x.lineWidth = Math.max(1, x.canvas.width / 330) * wide; for (const s of ['Left', 'Right']) { const h = f[s]; if (!h) continue; for (const c of FINGER) { x.beginPath(); c.forEach((i, j) => x[j ? 'lineTo' : 'moveTo']((h[i][0] * f.box[2] + f.box[0]) * k, (h[i][1] * f.box[3] + f.box[1]) * k)); x.stroke() } } x.restore();
}

// ---- notes on the film: left and right, planted feet, the foot that carries the weight, the striking limb, readings that were thrown out
const LIMBS = { 'left hand': [11, 13, 15], 'right hand': [12, 14, 16], 'left foot': [23, 25, 27], 'right foot': [24, 26, 28], 'left knee': [23, 25], 'right knee': [24, 26] };
export const standing = (p, f) => (p.steps || []).filter(s => f >= s.t0 && f <= s.t1);
// one foot down: that one. Both down: the one nearer under the hips
export function support(p, f) { const S = standing(p, f); const seen = S.filter(s => !(p.state?.[f]?.[s.foot === 'left' ? 27 : 28] > 0)); if (S.length < 2 || seen.length === 1) return (seen[0] || S[0])?.foot || null; const h = p.pos?.[f]?.[p.names.indexOf('hips')]; if (!h || !p.metre) return null; const d = s => Math.hypot(s.at[0] - h[0] * p.metre, s.at[2] - h[2] * p.metre), [a, b] = S.map(d); return Math.abs(a - b) < .08 ? 'both' : S[a < b ? 0 : 1].foot }
export function unstable(p, f) { const r = p.rawpx?.[f], q = p.px?.[f]; if (!r || !q) return []; const z = Math.hypot(q[11][0] + q[12][0] - q[23][0] - q[24][0], q[11][1] + q[12][1] - q[23][1] - q[24][1]) / 2 * 3.4; return JOINTS.filter(j => Math.hypot(r[j][0] - q[j][0], r[j][1] - q[j][1]) > .1 * z) }
export function notes(x, p, f, k, colour, on, hits = []) {
  const q = p.px?.[f]; if (!q) return; const W = Math.max(1.4, x.canvas.width / 130), ring = (a, r, c, w = W * .7) => { x.strokeStyle = c; x.lineWidth = w; x.beginPath(); x.arc(a[0] * k, a[1] * k, r, 0, 7); x.stroke() }, word = (t, a, c, dy = 0) => { x.font = `700 ${W * 4}px system-ui,sans-serif`; x.textAlign = 'center'; x.textBaseline = 'middle'; x.lineWidth = W * 1.1; x.strokeStyle = '#0b1020'; x.strokeText(t, a[0] * k, a[1] * k + dy); x.fillStyle = c; x.fillText(t, a[0] * k, a[1] * k + dy) };
  x.save(); x.lineCap = 'round';
  if (on.strike) for (const h of hits) { const L = LIMBS[h.limb]; if (!L || Math.abs(h.t3 - f) > 6) continue; x.globalAlpha = .55; x.strokeStyle = '#fff36b'; x.lineWidth = W * 3; x.beginPath(); L.forEach((j, i) => x[i ? 'lineTo' : 'moveTo'](q[j][0] * k, q[j][1] * k)); x.stroke(); x.globalAlpha = 1; if (Math.abs(h.t3 - f) <= 3) { const e = q[L[L.length - 1]]; ring(e, W * 4.2, { confirmed: '#fff36b', probable: '#ff9d3c' }[h.sure] || '#b9bfd2', W) } }
  if (on.feet) { const S = standing(p, f), u = support(p, f); for (const s of S) { const a = q[s.foot === 'left' ? 31 : 32], b = q[s.foot === 'left' ? 29 : 30], c = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]; const guess = p.state?.[f]?.[s.foot === 'left' ? 27 : 28] > 0; x.strokeStyle = guess ? GREY : '#63e08f'; x.setLineDash(guess ? [W * 1.5, W * 1.7] : []); x.lineWidth = W; x.beginPath(); x.ellipse(c[0] * k, c[1] * k + W * 1.5, W * 6, W * 2.2, 0, 0, 7); x.stroke(); x.setLineDash([]); if (!guess && (u === s.foot || u === 'both')) { x.fillStyle = 'rgba(99,224,143,.45)'; x.fill() } } }
  if (on.side) for (const [j, t] of [[15, 'L'], [16, 'R'], [27, 'L'], [28, 'R']]) word(t, q[j], t === 'L' ? '#fff' : colour, -W * 3.4);
  if (on.shaky) for (const j of unstable(p, f)) { ring(q[j], W * 2.2, '#ff4d6d'); const r = p.rawpx[f][j]; x.setLineDash([W, W]); x.beginPath(); x.moveTo(q[j][0] * k, q[j][1] * k); x.lineTo(r[0] * k, r[1] * k); x.stroke(); x.setLineDash([]) }
  x.restore();
}
