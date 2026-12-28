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
