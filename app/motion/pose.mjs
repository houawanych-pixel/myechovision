// High accuracy tracking. Runs Google's heavier BlazePose landmark model (Apache 2.0) directly, without its person finder,
// so we decide where to look and which way up the body is. That is what keeps kicks, falls and people lying down readable.
const HERE = new URL('.', import.meta.url), S = 256, sg = x => 1 / (1 + Math.exp(-Math.max(-30, Math.min(30, x))));
export const SWAP = [0, 4, 5, 6, 1, 2, 3, 8, 7, 10, 9, 12, 11, 14, 13, 16, 15, 18, 17, 20, 19, 22, 21, 24, 23, 26, 25, 28, 27, 30, 29, 32, 31];
let ready = null;
async function fetchModel(tell) {
  const u = new URL('../vendor/pose/pose_heavy.onnx?v=1', HERE).href; let c = null; try { c = await caches.open('motion-model-1'); const m = await c.match(u); if (m) return m.arrayBuffer() } catch { }
  const r = await fetch(u); if (!r.ok) throw Error('The tracker could not be downloaded. Check your connection.'); const n = +r.headers.get('content-length') || 28e6, parts = []; let got = 0;
  for (const rd = r.body.getReader(); ;) { const { done, value } = await rd.read(); if (done) break; parts.push(value); got += value.length; tell?.(Math.min(1, got / n)) } const b = await new Blob(parts).arrayBuffer(); try { await c?.put(u, new Response(b)) } catch { } return b;
}
export function loadPose(tell) { return ready ||= start(tell).catch(e => { ready = null; throw e }) }
async function start(tell) {
  const ort = await import('../vendor/ort2/ort.webgpu.min.mjs'), buf = await fetchModel(tell); ort.env.wasm.wasmPaths = new URL('../vendor/ort2/', HERE).href; ort.env.wasm.numThreads = self.crossOriginIsolated ? Math.min(4, Math.max(1, (navigator.hardwareConcurrency || 2) - 1)) : 1; ort.env.logLevel = 'error';
  const open = ep => ort.InferenceSession.create(new Uint8Array(buf.slice(0)), { executionProviders: [ep], graphOptimizationLevel: 'all' }), cpu = await open('wasm');
  let use = new Pose(ort, cpu, 'wasm'); if (!navigator.gpu || /nogpu/.test(location.search)) return use;
  // the graphics chip is much faster, but some give wrong answers. Trust it only if it agrees with the processor.
  try {
    if (!await navigator.gpu.requestAdapter()) return use; const gpu = new Pose(ort, await open('webgpu'), 'webgpu'), x = new Float32Array(S * S * 3).map((_, i) => .5 + .5 * Math.sin(i * .013) * Math.cos(i * .00071)), run = async p => { const t = performance.now(), r = await p.raw(x); return [r, performance.now() - t] };
    await run(gpu); await run(use); const [a, ta] = await run(use), [b, tb] = await run(gpu); let far = 0; for (let i = 0; i < 195; i++) far = Math.max(far, Math.abs(a.L[i] - b.L[i])); if (far < 1.5 && tb < ta) { cpu.release?.(); use = gpu; gpu.ms = tb } else gpu.s.release?.();
  } catch { } return use;
}
// a whole person as a thick outline: limbs, trunk, neck and head
function whole(s, p, z) {
  const line = (a, b, w) => { s.lineWidth = w * z; s.beginPath(); s.moveTo(...a); s.lineTo(...b); s.stroke() }, mid = (a, b) => [(p[a][0] + p[b][0]) / 2, (p[a][1] + p[b][1]) / 2]; s.lineJoin = 'round'; s.fillStyle = '#000';
  for (const [a, b, w] of [[25, 27, .085], [26, 28, .085], [27, 31, .07], [28, 32, .07], [23, 25, .115], [24, 26, .115], [11, 13, .075], [12, 14, .075], [13, 15, .065], [14, 16, .065], [15, 19, .06], [16, 20, .06]]) line(p[a], p[b], w);
  s.lineWidth = .07 * z; s.beginPath(); for (const j of [11, 12, 24, 23]) s.lineTo(...p[j]); s.closePath(); s.fill(); s.stroke(); s.beginPath(); for (const j of [11, 24, 23, 12]) s.lineTo(...p[j]); s.closePath(); s.fill();
  const h = mid(7, 8); line(mid(11, 12), h, .08); s.beginPath(); s.arc(h[0] * .7 + p[0][0] * .3, h[1] * .7 + p[0][1] * .3, .085 * z, 0, 7); s.fill();
}
class Pose {
  constructor(ort, s, on) { this.ort = ort; this.s = s; this.on = on; this.calls = 0; this.ms = 0; this.can = Object.assign(document.createElement('canvas'), { width: S, height: S }); this.cx = this.can.getContext('2d', { willReadFrequently: true }); this.soft = Object.assign(document.createElement('canvas'), { width: S, height: S }); this.sx = this.soft.getContext('2d'); this.tiny = Object.assign(document.createElement('canvas'), { width: 10, height: 10 }) }
  async raw(x) { const t = performance.now(), r = await this.s.run({ input_1: new this.ort.Tensor('float32', x, [1, S, S, 3]) }), g = n => r[n].data; this.ms = this.ms ? this.ms * .9 + (performance.now() - t) * .1 : performance.now() - t; return { L: g('Identity'), score: g('Identity_1')[0], H: g('Identity_3'), M: g('Identity_2'), Q: g('Identity_4') } }
  // src: the frame. c: centre in pixels. size: side of the square. rot: degrees the body leans clockwise. hide: another person's points whose legs (all: whole body) are blurred out
  async look(src, c, size, rot = 0, flip = false, hide = null) {
    const k = S / size, a = rot * Math.PI / 180, A = k * Math.cos(a), B = k * Math.sin(a), e = S / 2 - A * c[0] - B * c[1], f = S / 2 + B * c[0] - A * c[1], x = this.cx, set = t => flip ? t.setTransform(-A, -B, -B, A, S - e, f) : t.setTransform(A, -B, B, A, e, f);
    x.setTransform(1, 0, 0, 1, 0, 0); x.globalCompositeOperation = 'source-over'; x.fillStyle = '#000'; x.fillRect(0, 0, S, S); x.imageSmoothingEnabled = true; x.imageSmoothingQuality = 'high'; set(x); x.drawImage(src, 0, 0);
    if (hide) { const s = this.sx, t = this.tiny.getContext('2d'); t.imageSmoothingQuality = 'high'; t.drawImage(this.can, 0, 0, 10, 10); s.setTransform(1, 0, 0, 1, 0, 0); s.globalCompositeOperation = 'source-over'; s.clearRect(0, 0, S, S); set(s); s.lineCap = 'round'; s.strokeStyle = '#000'; s.lineWidth = .1 * hide.size; for (const [i, j] of [[25, 27], [26, 28], [27, 31], [28, 32]]) { s.beginPath(); s.moveTo(...hide.px[i]); s.lineTo(...hide.px[j]); s.stroke() } if (hide.all) whole(s, hide.px, hide.size); s.setTransform(1, 0, 0, 1, 0, 0); s.globalCompositeOperation = 'source-in'; s.drawImage(this.tiny, 0, 0, S, S); x.setTransform(1, 0, 0, 1, 0, 0); x.drawImage(this.soft, 0, 0) }
    const D = x.getImageData(0, 0, S, S).data, I = new Float32Array(S * S * 3); for (let i = 0, j = 0; i < D.length; i += 4) { I[j++] = D[i] / 255; I[j++] = D[i + 1] / 255; I[j++] = D[i + 2] / 255 }
    const { L, score, H, Q, M } = await this.raw(I); this.calls++; const px = [], vis = [], world = [], at = [], iw = src.videoWidth || src.width, ih = src.videoHeight || src.height, d = A * A + B * B, cs = Math.cos(a), sn = Math.sin(a);
    for (let i = 0; i < 33; i++) {
      let u = L[i * 5], v = L[i * 5 + 1]; const gx = Math.trunc(u / 4), gy = Math.trunc(v / 4);
      if (gx >= 0 && gx < 64 && gy >= 0 && gy < 64) { let W = 0, X = 0, Y = 0, top = 0; for (let y = Math.max(0, gy - 3); y < Math.min(64, gy + 4); y++) for (let q = Math.max(0, gx - 3); q < Math.min(64, gx + 4); q++) { const h = sg(H[(y * 64 + q) * 39 + i]); W += h; X += h * q; Y += h * y; if (h > top) top = h } if (top >= .5) { u = X / W * 4; v = Y / W * 4 } }
      at.push([u, v]); let wx = Q[i * 3]; if (flip) { u = S - u; wx = -wx } const wy = Q[i * 3 + 1], p = u - e, q = v - f; px.push([(A * p - B * q) / d, (B * p + A * q) / d]); vis.push(Math.min(sg(L[i * 5 + 3]), sg(L[i * 5 + 4]))); world.push([cs * wx - sn * wy, sn * wx + cs * wy, Q[i * 3 + 2]]);
    }
    // does the model's own outline of the body back these points up? A guess with no body under it is not trusted
    const back = (a, b, ts) => { let n = 0, h = 0; for (const t of ts) { const m = (p, k) => p[a][k] * (1 - t) + p[b][k] * t, x = Math.trunc(m(at, 0)), y = Math.trunc(m(at, 1)), X = m(px, 0), Y = m(px, 1); if (x >= 0 && x < S && y >= 0 && y < S && X >= 0 && X < iw && Y >= 0 && Y < ih) { n++; if (M[y * S + x] > 0) h++ } } return [n, h] };
    const G = [[11, 23], [12, 24], [11, 24], [12, 23]].map(([a, b]) => back(a, b, [0, .3, .6, 1])), gn = G.reduce((s, g) => s + g[0], 0), trunk = gn > 3 ? G.reduce((s, g) => s + g[1], 0) / gn : 1;
    for (const [a, b, ...x] of [[13, 15, 17, 19, 21], [14, 16, 18, 20, 22], [25, 27, 29, 31], [26, 28, 30, 32]]) { const [n, h] = back(a, b, [0, .25, .5, .75, 1]); if (n > 2 && h / n < .4) { vis[a] *= .6; for (const j of [b, ...x]) vis[j] *= .3 } }
    // the model's outline of the body, laid back on the film at small size (long side 160). -1: this look did not reach there
    const g = Math.max(iw, ih) / 160, w = Math.round(iw / g), h = Math.round(ih / g), mask = new Float32Array(w * h).fill(-1);
    for (let y = 0, o = 0; y < h; y++) for (let q = 0; q < w; q++, o++) { const X = (q + .5) * g, Y = (y + .5) * g; let u = A * X + B * Y + e; const v = f - B * X + A * Y; if (flip) u = S - u; if (u >= 0 && u < S && v >= 0 && v < S) mask[o] = sg(M[(v | 0) * S + (u | 0)]) }
    return flip ? { mask, trunk, px: SWAP.map(i => px[i]), vis: SWAP.map(i => vis[i]), world: SWAP.map(i => world[i]), score } : { mask, trunk, px, vis, world, score };
  }
}
