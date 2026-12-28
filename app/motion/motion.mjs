// Motion studio (owner, Dec 2026: "put the tool into My Echo Vision ... uploading a clip and getting the motion ... plugged into your GLB character").
// Tracking (MediaPipe) and the motion engine (Hova clip2motion) both run on this device. The clip is never uploaded or saved.
import * as THREE from 'three';
import { GLTFLoader } from '../vendor/three/loaders/GLTFLoader.js';
import { MeshoptDecoder } from '../vendor/three/libs/meshopt_decoder.module.js';
import { OrbitControls } from '../vendor/three/controls/OrbitControls.js';
import { GLTFExporter } from '../vendor/three/exporters/GLTFExporter.js';
import { DRACOLoader } from '../vendor/three/loaders/DRACOLoader.js';
import { retarget, handTrack } from './retarget.mjs?v=4';
import { inspect, label, ROLES, NEED, SIDES } from './rig.mjs?v=1';
import { Bones, TINT } from './skeleton.mjs?v=1';
import { saved, remember, toProfile, check } from './profiles.mjs?v=1';
import * as OV from './overlay.mjs?v=1';
import { loadPose } from './pose.mjs?v=2';
import { People } from './people.mjs?v=2';
import { FightTracker } from './fight.mjs?v=2';
const $ = i => document.getElementById(i), COL = ['#ff4b4b', '#3d8bff', '#35c26b', '#f0b429'], NAME = ['Red', 'Blue', 'Green', 'Yellow'], MOST = 4, HANDSTEP = 4, four = v => [0, 1, 2, 3].map(() => v), FPS = 30, MAXS = 20;
const CHARS = [['man', 'Mannequin', 'assets/rigs/mannequin-man.glb'], ['woman', 'Woman mannequin', 'assets/rigs/mannequin-woman.glb'], ['stick', 'Stick figure'], ['hova', 'Hova', 'assets/rigs/hova.glb'], ['judy', 'Judy', 'assets/rigs/judy.glb'], ['tack', 'Tack', 'assets/rigs/tack.glb']];
let url = null, dur = 0, boxes = [], drag = null, run = 0, people = [], cur = 0, char = four('man'), own = four(null), hand = four('auto'), clipTime = [0, 0];
const show = n => { for (let i = 1; i < 6; i++) $('s' + i).hidden = i !== n; $('again').hidden = n === 1 || n === 2; if (n !== 5) $('rv').pause(); scrollTo(0, 0) };
const fail = t => { $('err').textContent = t || ''; $('err').hidden = !t; if (t) scrollTo(0, 0) };
const pause = ms => new Promise(r => setTimeout(r, ms));

// ---- 1 the clip
function drop() { run++; closeFix(); session = null; edits = []; for (const k of ['v', 'rv']) { $(k).pause(); $(k).removeAttribute('src'); $(k).load() } if (url) URL.revokeObjectURL(url); url = null; people = []; boxes = [] }
$('again').onclick = () => { drop(); fail(); $('file').value = ''; show(1) };
$('file').onchange = e => { const f = e.target.files[0]; if (f) openClip(f) };
async function openClip(blob) {
  drop(); fail(); url = URL.createObjectURL(blob); const v = $('v'); v.src = url;
  const ok = await new Promise(r => { v.onloadeddata = () => r(true); v.onerror = () => r(false); setTimeout(() => r(v.readyState > 1), 15000) });
  if (!ok || !v.videoWidth) { drop(); show(1); return fail('This browser could not open that video. Try an MP4.') }
  if (!isFinite(v.duration)) { v.currentTime = 1e7; await new Promise(r => { v.ondurationchange = () => isFinite(v.duration) && r(); setTimeout(r, 4000) }) } // screen recordings arrive without a length
  dur = isFinite(v.duration) ? v.duration : v.currentTime; if (dur < .3) { drop(); show(1); return fail('That clip is too short.') }
  $('a').max = $('b').max = dur; $('a').value = 0; $('b').value = Math.min(dur, 10); $('slow').value = '1'; show(3); await seek(v, 0); nums(); fit();
}
if (!navigator.mediaDevices?.getDisplayMedia || /Android|iPhone|iPad/i.test(navigator.userAgent)) $('rec').hidden = true;
$('rec').onclick = async () => {
  fail(); let s; try { s = await navigator.mediaDevices.getDisplayMedia({ video: { frameRate: 30 }, audio: false }) } catch (e) { if (e.name !== 'NotAllowedError') fail('Screen recording could not start: ' + e.message); return }
  const parts = [], type = ['video/webm;codecs=vp8', 'video/webm', 'video/mp4'].find(x => MediaRecorder.isTypeSupported(x)), m = new MediaRecorder(s, { mimeType: type, videoBitsPerSecond: 1e7 }), t0 = Date.now();
  const tick = setInterval(() => { const q = (Date.now() - t0) / 1e3 | 0; $('clock').textContent = (q / 60 | 0) + ':' + String(q % 60).padStart(2, '0') }, 250); $('clock').textContent = '0:00';
  m.ondataavailable = e => e.data.size && parts.push(e.data); m.onstop = () => { clearInterval(tick); s.getTracks().forEach(x => x.stop()); openClip(new Blob(parts, { type })) };
  const end = () => m.state !== 'inactive' && m.stop(); $('stop').onclick = end; s.getVideoTracks()[0].onended = end; m.start(1000); show(2);
};

// ---- 2 trim and box
const seek = (v, t) => new Promise(r => { let d = false; const ok = () => { if (!d) { d = true; v.removeEventListener('seeked', ok); r() } }; v.addEventListener('seeked', ok); v.currentTime = Math.min(t, Math.max(0, dur - .02)); setTimeout(ok, 3000) });
function nums() { const l = $('b').value - $('a').value; $('an').textContent = (+$('a').value).toFixed(1) + ' s'; $('bn').textContent = (+$('b').value).toFixed(1) + ' s'; $('len').textContent = l > MAXS ? `That is ${l.toFixed(0)} seconds. Keep it to ${MAXS} or less.` : `${l.toFixed(1)} seconds picked.`; draw() }
$('a').oninput = () => { if (+$('a').value > $('b').value - .3) $('a').value = Math.max(0, $('b').value - .3); $('v').currentTime = +$('a').value; nums() };
$('b').oninput = () => { if (+$('b').value < +$('a').value + .3) $('b').value = +$('a').value + .3; $('v').currentTime = Math.max(0, $('b').value - .04); nums() }; $('b').onchange = () => $('v').currentTime = +$('a').value;
function fit() { const v = $('v'), c = $('c'); if (!v.videoWidth || $('s3').hidden) return; c.style.left = v.offsetLeft + 'px'; c.style.top = v.offsetTop + 'px'; c.width = v.clientWidth; c.height = v.clientHeight; draw() } addEventListener('resize', fit); $('v').addEventListener('seeked', fit);
const norm = d => [Math.min(d[0], d[2]), Math.min(d[1], d[3]), Math.abs(d[2] - d[0]), Math.abs(d[3] - d[1])];
function draw() {
  const c = $('c'), x = c.getContext('2d'); x.clearRect(0, 0, c.width, c.height);
  [...boxes, ...(drag ? [norm(drag)] : [])].forEach((b, i) => { const q = [b[0] * c.width, b[1] * c.height, b[2] * c.width, b[3] * c.height]; x.lineWidth = 3; x.strokeStyle = x.fillStyle = COL[i % 4]; x.strokeRect(...q); x.fillRect(q[0] - 1.5, q[1] - 1.5, 28, 26); x.fillStyle = '#111'; x.font = '700 16px sans-serif'; x.fillText(i + 1, q[0] + 8, q[1] + 17) });
  $('chips').replaceChildren(...boxes.map((b, i) => { const s = document.createElement('span'), d = document.createElement('button'); s.className = 'chip'; s.style.setProperty('--c', COL[i]); s.append(boxes.length > 1 ? NAME[i] : 'Person 1'); d.textContent = 'Remove'; d.setAttribute('aria-label', 'Remove person ' + (i + 1)); d.onclick = () => { boxes.splice(i, 1); draw() }; s.append(d); return s }));
  $('mode').hidden = boxes.length < 2; if (boxes.length > 2 && $('fine').value === 'fast') $('fine').value = 'high'; $('fine').options[1].disabled = boxes.length > 2; $('finen').textContent = $('fine').value === 'fast' ? 'Quick look. Fine for one clear person, rough on fights and falls.' : 'Follows kicks, falls and people who block each other much better. Takes longer; a phone may need several minutes.'; $('go').disabled = !boxes.length || $('b').value - $('a').value > MAXS;
}
const pt = e => { const r = $('c').getBoundingClientRect(), k = v => Math.min(1, Math.max(0, v)); return [k((e.clientX - r.left) / r.width), k((e.clientY - r.top) / r.height)] };
$('c').onpointerdown = e => { if (boxes.length >= MOST) return; $('v').currentTime = +$('a').value; $('c').setPointerCapture(e.pointerId); const p = pt(e); drag = [...p, ...p] };
$('c').onpointermove = e => { if (drag) { [drag[2], drag[3]] = pt(e); draw() } }; $('c').onpointerup = () => { if (!drag) return; const b = norm(drag); drag = null; if (b[2] > .03 && b[3] > .05) boxes.push(b); draw() }; $('c').onpointercancel = () => { drag = null; draw() };

// ---- 3 track, then solve
let tracker = null, worker = null, jobs = new Map(), jid = 0;
const script = src => new Promise((r, j) => { const s = document.createElement('script'); s.src = src; s.onload = r; s.onerror = () => j(Error('The tracker could not be downloaded. Check your connection.')); document.head.append(s) });
async function getTracker() { if (tracker) return tracker; if (!window.Holistic) await script('vendor/holistic/holistic.js'); const h = new window.Holistic({ locateFile: f => 'vendor/holistic/' + f }); h.setOptions({ modelComplexity: 1, smoothLandmarks: false, minDetectionConfidence: .5, minTrackingConfidence: .5 }); await h.initialize(); return tracker = h }
function getWorker() { if (worker) return worker; worker = new Worker(new URL('worker.js?v=7', import.meta.url), { type: 'module' }); worker.onmessage = e => { const d = e.data; if (d.fail) { jobs.forEach(j => j.no(Error('The motion engine could not start: ' + d.fail))); jobs.clear(); worker = null; return } const j = jobs.get(d.id); if (!j) return; jobs.delete(d.id); d.error ? j.no(Error(d.error)) : j.ok(JSON.parse(d.result)) }; worker.onerror = e => { jobs.forEach(j => j.no(Error('The motion engine stopped: ' + (e.message || 'out of memory')))); jobs.clear(); worker = null }; return worker }
const solve = o => new Promise((ok, no) => { const id = ++jid; jobs.set(id, { ok, no }); getWorker().postMessage({ id, text: JSON.stringify(o) }) });
$('cancel').onclick = () => { run++; show(3); fit() };
$('go').onclick = async () => {
  const me = ++run, v = $('v'), W = v.videoWidth, H = v.videoHeight, a = +$('a').value, b = +$('b').value, n = Math.max(4, Math.round((b - a) * FPS)), slow = +$('slow').value, can = document.createElement('canvas'), cx = can.getContext('2d', { willReadFrequently: false });
  fail(); show(4); $('pb').style.width = '2%'; $('wt').textContent = 'Getting ready. The first time takes a little longer.'; getWorker(); let lock = null; try { lock = await navigator.wakeLock?.request('screen') } catch { }
  try {
    const fine = $('fine').value !== 'fast' || boxes.length > 2, net = fine && await loadPose(f => { if (me === run) $('wt').textContent = `Getting the tracker, ${Math.round(f * 28)} of 28 MB. Only the first time.` }); if (me !== run) return; const people3 = fine && new People(boxes.map(b => [b[0] * W, b[1] * H, b[2] * W, b[3] * H]), W, H, net), still = document.createElement('canvas'), handF = boxes.map(() => []);
    const h = await getTracker(), two = boxes.length > 1, out = boxes.map(() => []), blank = Object.assign(document.createElement('canvas'), { width: 64, height: 64 }); blank.getContext('2d').fillRect(0, 0, 64, 64); let got = null; h.onResults(r => got = r); h.setOptions({ minDetectionConfidence: two ? .3 : .5 }); h.reset();
    const xy = (L, vis) => L?.map(p => vis ? [p.x, p.y, p.z, p.visibility ?? 1] : [p.x, p.y, p.z]), light = document.createElement('canvas');
    const once = async c => { got = null; await h.send({ image: c }); const w = got?.poseWorldLandmarks || got?.ea || got?.za; return got?.poseLandmarks && w ? { pose: xy(got.poseLandmarks, 1), world: xy(w), Left: xy(got.leftHandLandmarks), Right: xy(got.rightHandLandmarks) } : null };
    // nobody found: look again with the picture brightened, which helps with dark clothes
    const look = async c => { const r = await once(c); if (r) return r; light.width = c.width; light.height = c.height; const x = light.getContext('2d'); x.filter = 'brightness(2.2) contrast(1.1)'; if (x.filter === 'none') return null; x.drawImage(c, 0, 0); return once(light) };
    const px = boxes.map(b => [b[0] * W, b[1] * H, b[2] * W, b[3] * H]), t0 = performance.now(); let B = px[0];
    // two people: a blank picture between looks makes the tracker start fresh, so it never follows the wrong body
    const fight = !fine && two && new FightTracker(px, W, H, async c => { await once(blank); return look(c) });
    for (let i = 0; i < n; i++) {
      await seek(v, a + (i + .5) / FPS); if (me !== run) return; let seen;
      if (fine) {
        if (still.width !== W) { still.width = W; still.height = H } const X = still.getContext('2d'); X.drawImage(v, 0, 0); const L = await people3.frame(still); if (me !== run) return; seen = L.map((l, k) => { out[k].push(l); handF[k].push(null); return l.length ? l.reduce((a, b) => b.cost < a.cost ? b : a) : null });
        // fingers: a closer look every few frames, only when the person is big enough to have readable hands
        if (i % HANDSTEP === 0) for (let k = 0; k < seen.length; k++) if (seen[k] && people3.F[k].size > 420) { handF[k][i] = await fingers(still, seen[k].px, people3.F[k].size, W, H, once); if (me !== run) return }
      } else if (two) seen = await fight.step(v); else {
        const x0 = Math.max(0, B[0] | 0), y0 = Math.max(0, B[1] | 0), cw = Math.min(W, B[0] + B[2]) - x0 | 0, ch = Math.min(H, B[1] + B[3]) - y0 | 0; let f = null;
        if (cw > 31 && ch > 31) {
          const s = Math.min(1, 720 / Math.max(cw, ch)); can.width = Math.round(cw * s); can.height = Math.round(ch * s); cx.drawImage(v, x0, y0, cw, ch, 0, 0, can.width, can.height); f = await look(can);
          if (f) { f.box = [x0, y0, cw, ch]; f.px = f.pose.map(p => [p[0] * cw + x0, p[1] * ch + y0]); const X = f.px.map(p => p[0]), Y = f.px.map(p => p[1]), lx = Math.min(...X), hx = Math.max(...X), ly = Math.min(...Y), hy = Math.max(...Y), m = .22 * Math.max(hx - lx, hy - ly), T = [lx - m, ly - m, hx - lx + 2 * m, hy - ly + 2 * m]; B = B.map((q, j) => .6 * q + .4 * T[j]) }
        } seen = [f];
      }
      if (me !== run) return; if (!fine) seen.forEach((f, k) => out[k].push(f)); if (i % 2 === 0) preview(v, seen, W, H);
      const left = (performance.now() - t0) / (i + 1) * (n - i - 1) / 1e3; $('pb').style.width = 2 + (i + 1) / n * 86 + '%'; $('wt').textContent = `Frame ${i + 1} of ${n}${i > 8 ? `, about ${left > 90 ? Math.round(left / 60) + ' minutes' : Math.max(1, Math.round(left)) + ' seconds'} left` : ''}`;
    }
    $('wt').textContent = 'Building the motion, pinning the feet and working out who stands where.'; $('pb').style.width = '92%';
    let res = []; if (fine) { const g = await solve({ w: W, h: H, fps: FPS, slow, people: out.map((L, k) => ({ looks: L.map(slim), hands: spread(handF[k], L, W, H) })) }); if (me !== run) return; res = g.people; scene = g } else { scene = null; for (const frames of out) { const r = await solve({ w: W, h: H, fps: FPS, slow, frames: frames.map(f => f && { ...f, px: undefined }) }); if (me !== run) return; res.push(r) } }
    if (!res.some(r => r.pos)) throw Error('Nobody was found in that box. Draw it closer around the whole body, or pick a clearer part of the clip.');
    session = fine ? { looks: out.map(L => L.map(slim)), handF, W, H, slow } : null; edits = []; closeFix(); $('fixb').hidden = !fine;
    res.forEach((r, k) => { r.fine = fine; r.px = fine ? r.px || [] : out[k].map(f => f?.px); r.start = 0; if (r.pos) r.hands = Object.fromEntries(SIDES.map(s => [s, handTrack(fine ? handF[k] : out[k], s, W, H, r.fps, fine ? HANDSTEP : 1)])) }); if (!fine && res.filter(r => r.pos).length > 1) place(res.filter(r => r.pos), W); people = res; cur = res.findIndex(r => r.pos); clipTime = [a, b]; const rv = $('rv'); rv.src = url; $('ov').width = Math.min(720, W); $('ov').height = $('ov').width * H / W; $('clip').style.aspectRatio = W + '/' + H; show(5); open3D(); resetHelpers(); whoRow(); handRow(); look(); T = 0; clearSticks(); camAt = 'free'; holders.forEach(g => g.clear()); built = four(null); eye = null; await Promise.all(res.map((r, k) => r.pos && wear(k, char[k])));
  } catch (e) { if (me === run) { show(3); fit(); fail(e.message || 'Something went wrong. Try again.') } } finally { lock?.release?.() }
};

const slim = L => L.map(q => ({ px: q.px.map((p, i) => [+p[0].toFixed(1), +p[1].toFixed(1), +q.vis[i].toFixed(3)]), world: q.world.map(p => p.map(v => +v.toFixed(4))) }));
// a close-up of one person for the hand tracker
const near = document.createElement('canvas');
async function fingers(src, p, size, W, H, once) {
  const X = p.map(q => q[0]), Y = p.map(q => q[1]), m = .1 * size, x0 = Math.max(0, Math.min(...X) - m | 0), y0 = Math.max(0, Math.min(...Y) - m | 0), cw = Math.min(W, Math.max(...X) + m) - x0 | 0, ch = Math.min(H, Math.max(...Y) + m) - y0 | 0; if (cw < 48 || ch < 48) return null;
  const s = Math.min(1, 720 / Math.max(cw, ch)); near.width = cw * s; near.height = ch * s; near.getContext('2d').drawImage(src, x0, y0, cw, ch, 0, 0, near.width, near.height); const f = await once(near); if (!f) return null; f.box = [x0, y0, cw, ch]; const w = i => [f.pose[i][0] * cw + x0, f.pose[i][1] * ch + y0];
  if (Math.hypot(w(11)[0] - p[11][0], w(11)[1] - p[11][1]) > .12 * size && Math.hypot(w(12)[0] - p[12][0], w(12)[1] - p[12][1]) > .12 * size) return null; // that was the other person
  for (const s of ['Left', 'Right']) { const h = f[s], j = p[s === 'Left' ? 15 : 16]; if (h && Math.hypot(h[0][0] * cw + x0 - j[0], h[0][1] * ch + y0 - j[1]) > .09 * size) f[s] = null } return f;
}
// hands seen every few frames: carry them along with the wrist in between, for the turn of the wrist
function spread(F, L, W, H) {
  const o = L.map(() => ({})); for (const [s, w] of [['Left', 15], ['Right', 16]]) { const at = F.map((f, i) => f?.[s] && L[i].length ? i : -1).filter(i => i >= 0); if (at.length < .35 * F.length / HANDSTEP) continue; const pt = (i, j) => { const f = F[i], h = f[s][j], a = f[s][0]; return [(h[0] - a[0]) * f.box[2], (h[1] - a[1]) * f.box[3], (h[2] - a[2]) * f.box[2]] };
    for (let q = 0; q + 1 < at.length; q++) { const [a, b] = [at[q], at[q + 1]]; if (b - a > HANDSTEP * 3) continue; for (let i = a; i <= b; i++) { if (!L[i].length) continue; const c = L[i][0].px[w], t = (i - a) / (b - a); o[i][s] = Array.from({ length: 21 }, (_, j) => { const u = pt(a, j), v = pt(b, j); return [u[0] + (v[0] - u[0]) * t + c[0], u[1] + (v[1] - u[1]) * t + c[1], u[2] + (v[2] - u[2]) * t].map(z => +z.toFixed(2)) }) } } } return o;
}
// the clip with a coloured skeleton on each person. Grey and thin: hidden behind something, so estimated. The white cone shows where the head points
const LINES = [[11, 12], [11, 23], [12, 24], [23, 24], [11, 13], [13, 15], [12, 14], [14, 16], [23, 25], [25, 27], [24, 26], [26, 28], [27, 31], [28, 32]];
function bones(x, p, k, c, st) {
  if (!p) return; const W = Math.max(2, x.canvas.width / 130), L = (a, b) => { x.beginPath(); x.moveTo(a[0] * k, a[1] * k); x.lineTo(b[0] * k, b[1] * k); x.stroke() }; x.lineCap = 'round';
  for (const [a, b] of LINES) { const g = st && Math.max(st[a], st[b]) > 0; x.strokeStyle = g ? '#c3c7d4' : c; x.lineWidth = g ? W * .55 : W; x.setLineDash(g ? [W * 1.6, W * 1.8] : []); L(p[a], p[b]) } x.setLineDash([]);
  const e = [(p[7][0] + p[8][0]) / 2, (p[7][1] + p[8][1]) / 2], d = [p[0][0] - e[0], p[0][1] - e[1]], n = Math.hypot(...d) || 1, w = Math.max(n * .32, 3 / k); x.fillStyle = '#ffffffdd'; x.beginPath(); x.moveTo((e[0] - d[1] / n * w) * k, (e[1] + d[0] / n * w) * k); x.lineTo((e[0] + d[1] / n * w) * k, (e[1] - d[0] / n * w) * k); x.lineTo((e[0] + d[0] * 2.3) * k, (e[1] + d[1] * 2.3) * k); x.fill(); x.strokeStyle = c; x.lineWidth = W; x.beginPath(); x.arc(e[0] * k, e[1] * k, W * 2.2, 0, 7); x.stroke();
}
function preview(src, seen, W, H) { const c = $('pv'), x = c.getContext('2d'); if (c.dataset.w != W + 'x' + H) { c.dataset.w = W + 'x' + H; c.width = Math.min(640, W); c.height = c.width * H / W } x.drawImage(src, 0, 0, c.width, c.height); seen.forEach((f, k) => bones(x, f?.px, c.width / W, COL[k])) }
// where the two stand from each other, in metres, read from the picture
function place(R, W) {
  const hip = p => (p[23][0] + p[24][0]) / 2, len = R.flatMap(r => r.px.filter(Boolean).map(p => Math.hypot((p[11][0] + p[12][0] - p[23][0] - p[24][0]) / 2, (p[11][1] + p[12][1] - p[23][1] - p[24][1]) / 2))).sort((a, b) => a - b), m = .49 / len[len.length * .75 | 0];
  R.forEach(r => { const k = 1.7 / r.height, d = r.px.map((p, f) => p && r.pos[f] ? (hip(p) - W / 2) * m - r.pos[f][0][0] * k : null).filter(v => v !== null).sort((a, b) => a - b); r.start = d[d.length >> 1] + r.pos[0][0][0] * k }); const c = R.reduce((s, r) => s + r.start, 0) / R.length; R.forEach(r => r.start -= c); }

// ---- 4 see it, wear it, take it
let eye = null, R, S, cam, orb, holders = [], rings = [], T = 0, playing = true, slowmo = false, inPlace = false, built = four(null), helper = four(null), layer = null, view = 'char', scene = null, camAt = 'free'; const clock = new THREE.Clock(), loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).setDRACOLoader(new DRACOLoader().setDecoderPath('vendor/three/libs/draco/')), cache = {};
function open3D() {
  if (R) return; R = new THREE.WebGLRenderer({ canvas: $('g'), alpha: true, antialias: true }); R.setPixelRatio(Math.min(2, devicePixelRatio)); S = new THREE.Scene(); cam = new THREE.PerspectiveCamera(35, 1, .05, 100); cam.position.set(1.6, 1.5, 4.6); orb = new OrbitControls(cam, R.domElement); orb.target.set(0, .9, 0); orb.enablePan = false; orb.minDistance = 1.5; orb.maxDistance = 12; orb.maxPolarAngle = 1.6;
  S.add(new THREE.HemisphereLight(0xdfe6ff, 0x2a2540, 2.4)); const d = new THREE.DirectionalLight(0xffffff, 2.2); d.position.set(2, 4, 3); S.add(d); const g = new THREE.GridHelper(12, 24, 0x6b62a8, 0x2c3350); S.add(g); for (const c of COL) { const h = new THREE.Group(), r = new THREE.Mesh(new THREE.RingGeometry(.3, .36, 48), new THREE.MeshBasicMaterial({ color: c, transparent: true, opacity: .9 })); r.rotation.x = -Math.PI / 2; r.position.y = .006; r.visible = false; S.add(h, r); holders.push(h); rings.push(r) } layer = new THREE.Group(); S.add(layer); loop();
}
function loop() {
  requestAnimationFrame(loop); if ($('s5').hidden) return; const c = $('g'), w = c.clientWidth, h = c.clientHeight, dt = Math.min(.1, clock.getDelta()); if (c.width !== Math.round(w * R.getPixelRatio()) || c.height !== Math.round(h * R.getPixelRatio())) { R.setSize(w, h, false); cam.aspect = w / h; cam.updateProjectionMatrix() }
  const m = people[cur]; if (m?.pos) {
    const N = Math.max(...people.map(p => p.pos?.length || 0)), len = N / m.fps, was = T; if (playing) T = (T + dt * (slowmo ? .25 : 1)) % len; const mid = new THREE.Vector3(); let c = 0, lo = 9, hi = -9;
    people.forEach((p, k) => { const u = built[k]; rings[k].visible = !!u && people.length > 1; if (!u || !p.pos) return; const f = Math.min(p.pos.length - 1, T * p.fps | 0); if (u.mixer) u.mixer.setTime(Math.min(T, u.clip.duration - 1e-3)); else u.stick(f); if (view === 'torso') helper[k]?.stick(f); if (u.bones?.group.visible) { u.root.updateWorldMatrix(true, true); u.bones.update() } const q = u.at(f); rings[k].position.x = q.x; rings[k].position.z = q.z; mid.add(q); c++; lo = Math.min(lo, q.x); hi = Math.max(hi, q.x) });
    for (let k = people.length; k < 4; k++) rings[k].visible = false; const spread = Math.max(0, hi - lo);
    if (c) { mid.divideScalar(c); if (!eye) { eye = mid.clone(); const far = Math.max(4.8, (spread + 1.9) / 2 / Math.tan(cam.fov * Math.PI / 360) / Math.min(1.3, cam.aspect)); orb.maxDistance = Math.max(12, far + 2); cam.position.set(mid.x + far * .29, 1.5, mid.z + far * .96); orb.target.copy(mid) } else { const d = mid.sub(eye).multiplyScalar(T < was ? 1 : .15); eye.add(d); cam.position.add(d); orb.target.add(d) } }
    marks(T);
    const O = $('ov').getContext('2d'); O.clearRect(0, 0, O.canvas.width, O.canvas.height); if (view !== 'video') film(O, SHOW); if (fixing) dots(O);
    const rv = $('rv'), want = clipTime[0] + T * +$('slow').value; if (rv.readyState > 1 && !rv.seeking && Math.abs(rv.currentTime - want) > (fixing ? .008 : .045)) rv.currentTime = want;
    tellBone();
    $('at').max = N - 1; if (document.activeElement !== $('at') || playing) $('at').value = Math.min(N - 1, T * m.fps | 0); $('atn').textContent = `Frame ${Math.min(N, (T * m.fps | 0) + 1)} of ${N}`;
  } orb.update(); if (view === 'compare') compare(); else R.render(S, cam);
}
const dye = (o, k) => o.traverse(b => { if (b.isMesh) { const c = b.material = b.material.clone(); c.color.set(people.length > 1 ? COL[k] : '#9b9ea6'); if (people.length > 1) c.color.lerp(new THREE.Color('#9b9ea6'), .22); c.roughness = .6; c.metalness = 0 } });
function stick(m, k0, into = holders[k0], box = false) {
  const k = m.metre || 1.7 / m.height, g = new THREE.Group(), mat = new THREE.MeshStandardMaterial({ color: people.length > 1 ? COL[k0] : '#c9cddb', roughness: .5 }), thin = /Index|Middle|Ring|Little|Thumb/, bones = [], o = m.metre && !inPlace ? [0, 0, 0] : m.pos[0][0], at = p => new THREE.Vector3((p[0] - (inPlace ? 0 : o[0])) * k, p[1] * k, (p[2] - (inPlace ? 0 : o[2])) * k);
  m.parents.forEach((a, i) => { if (a < 0) return; const b = new THREE.Mesh(new THREE.CapsuleGeometry(thin.test(m.names[i] + m.names[a]) ? .008 : .032, 1, 4, 10), mat); g.add(b); bones.push([b, a, i]) }); if (m.metre && inPlace) g.position.z = m.pos[0][0][2] * k; const head = new THREE.Mesh(new THREE.SphereGeometry(.1, 24, 18), mat), hi = m.names.indexOf('head'); head.scale.y = 1.2; g.add(head); into.add(g);
  const TR = ['leftUpperArm', 'rightUpperArm', 'rightUpperLeg', 'leftUpperLeg'].map(n => m.names.indexOf(n)); let quad = null, rim = null; if (box) { g.position.x = m.start; const q = new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(new Float32Array(12), 3)); q.setIndex([0, 1, 2, 0, 2, 3]); quad = new THREE.Mesh(q, new THREE.MeshBasicMaterial({ color: COL[k0], transparent: true, opacity: .45, side: THREE.DoubleSide, depthTest: false })); rim = new THREE.LineLoop(q, new THREE.LineBasicMaterial({ color: '#ffffff', depthTest: false })); quad.frustumCulled = rim.frustumCulled = false; quad.renderOrder = 7; rim.renderOrder = 8; const dots = TR.map(() => { const d = new THREE.Mesh(new THREE.SphereGeometry(.035, 14, 10), new THREE.MeshBasicMaterial({ color: '#ffffff', depthTest: false })); d.renderOrder = 9; g.add(d); return d }); quad.dots = dots; const loop = new THREE.LineLoop(new THREE.BufferGeometry().setAttribute('position', q.attributes.position), rim.material); loop.frustumCulled = false; loop.renderOrder = 8; g.add(quad, loop) }
  const up = new THREE.Vector3(0, 1, 0), P = f => { const F = m.pos[f], h = F[0]; return F.map(p => at(inPlace ? [p[0] - h[0], p[1], p[2] - h[2]] : p)) };
  return { stick: f => { const q = P(f); for (const [b, a, i] of bones) { const d = q[i].clone().sub(q[a]), l = d.length() || .001; b.position.copy(q[a]).addScaledVector(d, .5); b.scale.y = l / 1.03; b.quaternion.setFromUnitVectors(up, d.divideScalar(l)) } head.position.copy(q[hi]).y += .06; if (quad) { const a = quad.geometry.attributes.position; TR.forEach((i, j) => { a.setXYZ(j, q[i].x, q[i].y, q[i].z); quad.dots[j].position.copy(q[i]) }); a.needsUpdate = true } }, at: f => { const p = P(f)[0]; return new THREE.Vector3(p.x + m.start, .9, p.z) } };
}
// FBX characters made of several meshes arrive with some bones twice, one inside the other. Keep one of each.
function single(root) {
  const twin = new Map(), list = []; root.traverse(b => { if (b.isBone && b.parent?.isBone && b.parent.name === b.name) { let p = b.parent; while (twin.has(p)) p = twin.get(p); twin.set(b, p); list.push(b) } }); if (!list.length) return root;
  root.traverse(o => { if (o.isSkinnedMesh) o.skeleton.bones = o.skeleton.bones.map(b => twin.get(b) || b) }); for (const b of list) { const p = twin.get(b); for (const c of [...b.children]) if (!twin.has(c)) p.add(c); } for (const b of list) b.removeFromParent(); return root;
}
async function load(src) {
  const buf = src instanceof File ? await src.arrayBuffer() : await (await fetch(src)).arrayBuffer();
  if (src instanceof File && /\.fbx$/i.test(src.name)) { const { FBXLoader } = await import('../vendor/three/loaders/FBXLoader.js'); try { return { scene: single(new FBXLoader().parse(buf, '')) } } catch (e) { throw Error('That FBX could not be read. Export it again as binary FBX, version 7.0 or newer, or use GLB.') } }
  return new Promise((r, j) => loader.parse(buf, '', r, e => j(Error(/\.gltf$/i.test(src.name || '') ? 'That GLTF needs its other files next to it. Save it as one GLB file instead.' : 'That file could not be read as a character.'))));
}
async function wear(k, id) {
  const m = people[k], me = run, H = holders[k], tall = m.tall || 1.7; char[k] = id; $('check').hidden = true; charRow(); H.position.set(m.start, 0, 0); $('note').textContent = ''; built[k]?.bones?.group.removeFromParent();
  if (id === 'stick') { H.clear(); built[k] = stick(m, k); look(); rigCard(); return note() }
  $('load').hidden = false; $('load').textContent = 'Loading the character'; try {
    const g = await load(id === 'own' ? own[k] : CHARS.find(c => c[0] === id)[2]); if (me !== run || char[k] !== id) return; const root = g.scene, first = inspect(root), fix = saved(first.signature); let r;
    try { r = retarget(m, root, { inPlace, hand: hand[k], fix, room: m.metre ? { metre: m.metre, tall } : null }) } catch (e) { if (!e.rig) throw e; H.clear(); built[k] = { broken: e.rig, sig: first.signature }; H.add(root); const b = new THREE.Box3().setFromObject(root), z = 1.7 / (b.max.y - b.min.y || 1); root.scale.multiplyScalar(z); root.position.y -= b.min.y * z; built[k].stick = () => { }; built[k].at = () => new THREE.Vector3(m.start, .9, 0); fail(e.message); look(); rigCard(true); return note() }
    const wrap = new THREE.Group(), s = tall / r.height; if (m.metre) { const p = m.pos[0][m.names.indexOf('hips')]; H.position.set(p[0] * m.metre - r.hip[0] * s, 0, p[2] * m.metre - r.hip[1] * s) } wrap.scale.setScalar(s); wrap.position.y = -r.floor * s; wrap.add(root); root.traverse(o => { if (o.isMesh) o.frustumCulled = false }); if (/man$/.test(id)) dye(root, k); H.clear(); H.add(wrap);
    const mx = new THREE.AnimationMixer(root); const bv = new Bones(r.rig, r.driven); layer.add(bv.group); mx.clipAction(r.clip).play(); const hip = r.rig.map.hips; built[k] = { mixer: mx, root, wrap, clip: r.clip, rig: r.rig, sig: first.signature, fixed: !!fix, hands: r.hands, slide: r.slide, bones: bv, at: () => { const p = hip.getWorldPosition(new THREE.Vector3()); p.y = .9; return p } }; mx.setTime(0); look(); rigCard(); note();
  } catch (e) { if (char[k] === id) { fail(e.message); if (id === 'own') own[k] = null; wear(k, 'stick') } } finally { $('load').hidden = true }
}
// ---- ways to look at it
const VIEWS = [['char', 'Character'], ['both', 'Character and bones'], ['bones', 'Bones'], ['torso', 'Torso box'], ['points', 'Skeleton on your clip'], ['video', 'Your clip'], ['compare', 'Compare all']];
function look() {
  $('views').replaceChildren(...VIEWS.map(([id, n]) => btn(n, view === id, () => { view = id; look() }))); const flat = ['points', 'video'].includes(view), cmp = view === 'compare'; $('cmp').hidden = !cmp; document.body.classList.toggle('cmp', cmp); $('clip').style.visibility = cmp ? 'hidden' : ''; $('g').style.visibility = cmp ? 'hidden' : ''; $('lay').hidden = !(view === 'points' || cmp); $('cams').hidden = flat || cmp; if (!cmp) for (const h of sticks) h.visible = false; layRow(); camRow(); $('clip').classList.toggle('full', flat); if (flat) $('clip').classList.remove('big');
  people.forEach((p, k) => { const u = built[k]; if (!u || !p.pos) return; holders[k].visible = !u.root || !['bones', 'torso'].includes(view) ? view !== 'torso' : false; if (u.bones) u.bones.group.visible = view === 'bones' || view === 'both' || cmp; if (view === 'torso' && !helper[k]) helper[k] = stick(p, k, helperG(k), true) }); boxes3D.forEach(g => g.visible = view === 'torso');
  $('key').hidden = !((view === 'bones' || view === 'both') && built.some(u => u?.bones)); if ($('key').hidden) $('bone').hidden = true;
}
const boxes3D = []; function helperG(k) { boxes3D[k]?.removeFromParent(); const g = boxes3D[k] = new THREE.Group(); S.add(g); return g }
function resetHelpers() { boxes3D.forEach(g => g.removeFromParent()); boxes3D.length = 0; helper = four(null) }
$('key').innerHTML = [['body', 'body'], ['finger', 'fingers'], ['twist', 'twist'], ['still', 'not moved']].map(([k, n]) => `<span style="--c:${TINT[k]}">${n}</span>`).join('') + '<em>Tap a joint to check it</em>';
let pressed = null; $('g').addEventListener('pointerdown', e => pressed = [e.clientX, e.clientY]); $('g').addEventListener('pointerup', e => { if (!pressed || Math.hypot(e.clientX - pressed[0], e.clientY - pressed[1]) > 7 || $('key').hidden) return; const r = $('g').getBoundingClientRect(); let hit = null, w = -1; built.forEach((u, k) => { const b = u?.bones?.hit(e.clientX - r.left, e.clientY - r.top, cam, r.width, r.height); if (b && (w < 0 || k === cur)) { hit = b; w = k } }); built.forEach((u, k) => u?.bones?.pick(k === w ? hit : null)); $('bone').hidden = !hit; $('bone').dataset.t = '' });
let toldAt = 0; function tellBone() { if ($('bone').hidden || performance.now() - toldAt < 120) return; toldAt = performance.now(); const u = built.find(u => u?.bones?.picked); if (!u) return $('bone').hidden = true; const i = u.bones.tell(u.bones.picked, u.clip); $('bone').innerHTML = '<strong></strong> <span></span>'; $('bone').firstChild.textContent = i.name; $('bone').lastChild.textContent = `${i.role}. ${i.driven ? `Turned ${Math.round(i.now)}\u00b0 now, up to ${Math.round(i.range)}\u00b0 in this clip.` : 'This motion does not move it.'}${i.under ? ' Attached to ' + i.under + '.' : ''}` }

// ---- layers on the film, camera angles, and the comparison
const SHOW = { raw: false, fixed: true, solid: false, head: true, conf: false, fingers: false }, LAY = [['fixed', 'Corrected skeleton'], ['raw', 'Raw tracking'], ['solid', 'Finished 3D body'], ['head', 'Head direction'], ['conf', 'Confidence colours'], ['fingers', 'Fingers']]; let alpha = 1, wide = 1;
function layRow() { $('layr').replaceChildren(...LAY.filter(([id]) => id !== 'raw' && id !== 'solid' && id !== 'conf' || people.some(p => p.rawpx)).map(([id, n]) => btn(n, SHOW[id], () => { SHOW[id] = !SHOW[id]; layRow() }))) }
$('alpha').oninput = () => alpha = +$('alpha').value / 100; $('wide').oninput = () => wide = +$('wide').value / 100;
function film(x, on, only = null) {
  const k = x.canvas.width / ($('rv').videoWidth || 1); people.forEach((p, i) => { if (!p.pos) return; const f = Math.min(p.px.length - 1, T * p.fps | 0), c = COL[i];
    if (on.raw && p.rawpx) OV.rig(x, p.rawpx[f], k, on.fixed ? '#ffffff' : c, { alpha: alpha * (on.fixed ? .75 : 1), wide, head: on.head, thin: on.fixed });
    if (on.fixed) OV.rig(x, p.px[f], k, c, { alpha, wide, state: p.state?.[f], conf: on.conf ? p.conf?.[f] : null, head: on.head });
    if (on.solid && p.px3) OV.solid(x, p.px3[f], p.qn, k, c, { alpha, wide });
    if (on.fingers && session) { const F = session.handF[i]; OV.fingers(x, F[Math.min(F.length - 1, Math.round(f / HANDSTEP) * HANDSTEP)], k, '#ffe08a', { alpha, wide }) } });
}
// where the camera stands
const CAMS = [['free', 'Free'], ['film', 'Like the film'], ['front', 'Front'], ['side', 'Side'], ['back', 'Back'], ['top', 'From above']];
function camRow() { $('camr').replaceChildren(...CAMS.filter(c => c[0] !== 'film' || scene?.camera).map(([id, n]) => btn(n, camAt === id, () => { camAt = id; aimCam(cam, id); camRow() })), btn('Distances and hits', gauge, () => { gauge = !gauge; camRow() })) }
let gauge = true; const filmCam = c => { const q = scene.camera, h = $('rv').videoHeight || 1; c.position.set(-q.mid[0], q.h, -q.mid[2]); c.lookAt(-q.mid[0], q.h - Math.sin(q.tilt), -q.mid[2] - Math.cos(q.tilt)); return Math.atan(h / 2 / q.f) * 360 / Math.PI };
function middle(f) { const m = new THREE.Vector3(); let n = 0, r = 0; const L = people.map((p, k) => p.pos && built[k]?.at(Math.min(p.pos.length - 1, f))).filter(Boolean); L.forEach(q => { m.add(q); n++ }); m.divideScalar(n || 1); L.forEach(q => r = Math.max(r, q.distanceTo(m))); m.y = .9; return [m, r] }
function aimCam(c, id, tight = false) {
  const [m, r] = middle(T * people[cur].fps | 0); if (id === 'free') { orb.maxDistance = 14; if (c.fov !== 35) { c.fov = 35; c.updateProjectionMatrix() } return } if (c === cam && c.fov !== 35 && id !== 'film') { c.fov = 35; c.updateProjectionMatrix() } if (id === 'film') { orb.maxDistance = 40; const v = filmCam(c); if (c === cam) { c.fov = v; c.updateProjectionMatrix() } if (c === cam) { const d = new THREE.Vector3(); c.getWorldDirection(d); orb.target.copy(c.position).addScaledVector(d, c.position.distanceTo(m)) } return }
  const half = Math.tan(c.fov * Math.PI / 360), far = Math.max(1.15 / half, (r + (tight ? .55 : .8)) / half / Math.max(.35, c.aspect)) * (tight ? 1 : 1.05), v = { front: [0, .12, 1], side: [1, .12, 0], back: [0, .12, -1], top: [0, 1, .001] }[id]; c.position.set(m.x + v[0] * far, m.y + v[1] * far, m.z + v[2] * far); if (c === cam) { orb.target.copy(m); eye = m.clone() } else c.lookAt(m);
}
// on the floor and in the air: how far apart, where a hit lands, where bodies still overlap
const G3 = { line: null, hits: [], over: null, path: [] };
function marks(T) {
  if (!G3.line) { const M = (c, o = 1) => new THREE.MeshBasicMaterial({ color: c, transparent: true, opacity: o, depthTest: false }); G3.line = new THREE.Mesh(new THREE.BoxGeometry(1, .012, .03), M('#ffe08a', .9)); G3.over = new THREE.Mesh(new THREE.SphereGeometry(1, 16, 12), M('#ff3355', .5)); G3.hit = new THREE.Mesh(new THREE.TorusGeometry(.1, .014, 10, 36), M('#fff36b')); for (const m of [G3.line, G3.over, G3.hit]) { m.renderOrder = 12; m.visible = false; S.add(m) } }
  const on = gauge && scene?.camera && !['points', 'video'].includes(view), L = people.map((p, k) => p.pos ? k : -1).filter(k => k >= 0 && built[k]), f = T * (people[cur]?.fps || 30) | 0; let say = ''; G3.line.visible = false; G3.hit.visible = false; G3.over.visible = false; if (on && L.length > 1 && !inPlace) {
    const o = L.includes(cur) ? cur : L[0], q = L.filter(k => k !== o).map(k => [k, built[k].at(f)]), a = built[o].at(f); q.sort((x, y) => x[1].distanceTo(a) - y[1].distanceTo(a)); const [k, b] = q[0], d = b.clone().sub(a); d.y = 0; const l = d.length(); G3.line.visible = true; G3.line.position.set((a.x + b.x) / 2, .015, (a.z + b.z) / 2); G3.line.scale.x = l; G3.line.rotation.y = -Math.atan2(d.z, d.x); say = `${NAME[o]} to ${NAME[k]}: ${l.toFixed(2)} m apart (${Math.abs(d.x).toFixed(2)} across, ${Math.abs(d.z).toFixed(2)} in depth).`;
    const h = scene.hits.find(h => h.ok && Math.abs(h.t3 - f) <= 5); if (h) { G3.hit.visible = true; G3.hit.position.set(...h.at); G3.hit.scale.setScalar(1 + Math.abs(h.t3 - f) * .12); say += ` Hit: ${NAME[h.a]} ${h.limb} on ${NAME[h.b]} ${h.part}.` } const w = scene.inside?.[f]; if (w && w[0] > .03) { G3.over.visible = true; G3.over.position.set(w[1], w[2], w[3]); G3.over.scale.setScalar(.03 + w[0]); say += ` Bodies overlap by ${Math.round(w[0] * 100)} cm.` } }
  if (G3.hit.visible) G3.hit.lookAt(cam.position); if ($('gap').textContent !== say) $('gap').textContent = say;
}
// everything side by side, drawn from the same frame
const sticks = [], clearSticks = () => { sticks.splice(0).forEach(g => g.removeFromParent()) }, cam2 = new THREE.PerspectiveCamera(35, 1, .05, 100); let ticked = 0;
function panes() { const three = scene?.camera ? 'film' : 'front'; return [['Film', 'video'], ['Raw tracking', 'raw'], ['Corrected skeleton', 'fixed'], ['3D body on the film', 'solid'], ['3D body', 'body', three], ['Character with bones', 'char', three], ['From the side', 'char', 'side'], ['From above', 'char', 'top']].filter(p => p[1] !== 'raw' && p[1] !== 'solid' || people.some(q => q.rawpx)) }
function compare() {
  if (performance.now() < ticked) return; const began = performance.now(); const C = $('cmp'), v = $('rv'), P = panes(), wd = C.clientWidth, cols = wd > 760 ? 4 : 2, dpr = Math.min(2, devicePixelRatio), w = Math.round(wd / cols * dpr), ar = Math.min(1.5, Math.max(.8, (v.videoHeight || 1) / (v.videoWidth || 1))), h = Math.round(w * ar), rows = Math.ceil(P.length / cols); if (C.width !== w * cols || C.height !== h * rows) { C.width = w * cols; C.height = h * rows; C.style.height = h * rows / dpr + 'px' }
  if (sticks.length !== people.length) { clearSticks(); people.forEach((p, k) => { const g = new THREE.Group(); S.add(g); sticks.push(g); if (p.pos) { g.S = stick(p, k, g); g.position.x = p.start } }) } const x = C.getContext('2d'); x.fillStyle = '#0b0f1a'; x.fillRect(0, 0, C.width, C.height); const small = compare.c ||= document.createElement('canvas'), W = v.videoWidth || 1, H = v.videoHeight || 1, r = Math.min(w / W, h / H); if (small.width !== Math.round(W * r)) { small.width = Math.round(W * r); small.height = Math.round(H * r) } const y = small.getContext('2d'), G = $('g');
  R.setPixelRatio(1); P.forEach(([name, what, from], i) => { const X = i % cols * w, Y = (i / cols | 0) * h; if (!from) { y.clearRect(0, 0, small.width, small.height); y.drawImage(v, 0, 0, small.width, small.height); if (what !== 'video') film(y, { [what]: true, head: SHOW.head, conf: SHOW.conf && what === 'fixed', fingers: SHOW.fingers && what === 'fixed' }); x.drawImage(small, X + (w - small.width) / 2, Y + (h - small.height) / 2) }
    else { const f = T * people[cur].fps | 0; people.forEach((p, k) => { if (!p.pos || !built[k]) return; const b = what === 'body'; holders[k].visible = !b; if (built[k].bones) built[k].bones.group.visible = !b; sticks[k].visible = b; if (b) sticks[k].S.stick(Math.min(p.pos.length - 1, f)) }); let a = w, b = h; if (from === 'film') { a = small.width; b = small.height } R.setSize(a, b, false); cam2.aspect = a / b; cam2.fov = 35; if (from === 'film') cam2.fov = filmCam(cam2); cam2.updateProjectionMatrix(); if (from !== 'film') aimCam(cam2, from, true); R.render(S, cam2); x.drawImage(G, X + (w - a) / 2, Y + (h - b) / 2) }
    x.font = `600 ${Math.round(12 * dpr)}px system-ui`; const tw = x.measureText(name).width; x.fillStyle = '#0b0f1acc'; x.fillRect(X + 4 * dpr, Y + h - 24 * dpr, Math.min(w - 8 * dpr, tw + 14 * dpr), 20 * dpr); x.fillStyle = '#f3f2fc'; x.fillText(name, X + 11 * dpr, Y + h - 10 * dpr, w - 22 * dpr); x.strokeStyle = '#2c3350'; x.strokeRect(X + .5, Y + .5, w - 1, h - 1) });
  sticks.forEach(g => g.visible = false); R.setPixelRatio(dpr); G.width = 1; ticked = performance.now() + Math.max(30, (performance.now() - began) * 1.5); // never hogs a slow phone; the big view sizes itself again when it comes back
}

// ---- what the skeleton is, and putting it right by hand
const PARTS = r => NEED.includes(r) ? label(r) + ' (needed)' : label(r), nm = b => b.userData.name || b.name;
function rigCard(open = false) {
  const u = built[cur], rig = u?.rig || u?.broken, E = $('rig'); E.hidden = !rig; $('hands').hidden = !u?.rig || !u.rig.digits; if (!rig) return; if (open) E.open = true;
  const n = rig.digits, KIND = { basic: 'Basic rig', advanced: 'Advanced rig', custom: 'Custom rig' }; $('rigt').textContent = `${KIND[rig.kind]}: ${rig.family === 'Custom' ? '' : rig.family + ', '}${rig.all.length} bones, ${n ? n + ' fingers' : 'no finger bones'}`;
  const L = []; if (u.broken) L.push('Not ready yet. Missing: ' + rig.missing.map(label).join(', ') + '. Pick those bones below.'); else { L.push(`Moving ${u.clip.tracks.length - 1} bones: ${rig.spine.length} in the back, ${rig.neck.length + (rig.map.head ? 1 : 0)} in the neck and head, ${rig.map.leftShoulder ? 'both collarbones, ' : ''}arms, legs${rig.map.leftToes ? ', toes' : ''}${rig.twist.length ? `, ${rig.twist.length} twist bones` : ''}.`);
    const say = { tracked: 'follow your clip', relaxed: 'relaxed', open: 'open', fist: 'closed fist', grip: 'gripping', rest: 'keep their own pose', none: 'no finger bones, so the hand keeps its shape and turns at the wrist' }; L.push('Hands: ' + (u.hands.left === u.hands.right ? say[u.hands.left] : `left ${say[u.hands.left]}, right ${say[u.hands.right]}`) + '.'); if (hand[cur] === 'auto' && n && !rig.coarse && u.hands.left === 'relaxed' && u.hands.right === 'relaxed') L.push('The fingers were too small or hidden in the clip to follow, so they are set to relaxed.'); if (u.slide && !inPlace) L.push('Feet: locked to the floor while they stand still.') }
  if (rig.how === 'shape' && !u.fixed) L.push('The bone names were not familiar, so the parts were worked out from the shape. Check left and right.'); if (u.fixed) L.push('Using the bones you picked for this skeleton.'); for (const x of rig.problems) L.push('Problem: ' + x + '.'); for (const x of rig.notes) L.push('Note: ' + x + '.');
  $('rigl').replaceChildren(...L.map(x => { const p = document.createElement('li'); p.textContent = x; return p }));
  const opt = ['<option value="">none</option>', ...rig.all.map(b => `<option></option>`)].join(''); $('map').replaceChildren(...ROLES.map(r => { const l = document.createElement('label'), s = document.createElement('select'); s.innerHTML = opt; [...s.options].slice(1).forEach((o, i) => { o.value = rig.all[i].name; o.textContent = nm(rig.all[i]) }); s.value = rig.map[r]?.name || ''; s.dataset.r = r; if (NEED.includes(r) && !s.value) l.className = 'need'; s.onchange = () => { built[cur]?.bones?.pick(rig.all.find(b => b.name === s.value) || null) }; l.append(PARTS(r), s); return l }));
}
const picks = () => Object.fromEntries([...$('map').querySelectorAll('select')].map(s => [s.dataset.r, s.value]));
$('mapok').onclick = () => { const u = built[cur]; if (!u) return; fail(); if (!remember(u.sig, picks())) toast('This browser would not save it, so it lasts until you leave.'); wear(cur, char[cur]) };
$('mapno').onclick = () => { const u = built[cur]; if (!u) return; fail(); remember(u.sig, null); wear(cur, char[cur]) };
$('mapdl').onclick = () => { const u = built[cur], rig = u?.rig || u?.broken; if (rig) save(new Blob([JSON.stringify(toProfile(rig, { name: fname(cur) }), null, 1)], { type: 'application/json' }), fname(cur) + '.rig.json') };
$('mapup').onchange = async e => { const f = e.target.files[0], u = built[cur], rig = u?.rig || u?.broken; e.target.value = ''; if (!f || !rig) return; let p = null; try { p = JSON.parse(await f.text()) } catch { } const c = check(p, rig); if (!c.ok) return fail(c.why); fail(); remember(u.sig, c.map); wear(cur, char[cur]) };
const toast = x => { const e = $('toast'); e.textContent = x; e.classList.add('show'); setTimeout(() => e.classList.remove('show'), 4000) };
const HAND = [['auto', 'Automatic'], ['open', 'Open'], ['relaxed', 'Relaxed'], ['fist', 'Closed fist'], ['grip', 'Gripping'], ['rest', 'Leave as is']];
function handRow() { $('handr').replaceChildren(...HAND.map(([id, n]) => btn(n, hand[cur] === id, () => { hand[cur] = id; handRow(); wear(cur, char[cur]) }))) }
const note = () => { const two = people.length > 1; $('dlg').hidden = !built[cur]?.root; $('dl2').hidden = !(two && people.every((p, k) => !p.pos || built[k]?.root)); $('dl2').textContent = people.length > 2 ? 'Everyone in one GLB' : 'Both in one GLB'; $('dlg').textContent = two ? `Download ${NAME[cur].toLowerCase()} (GLB)` : 'Download character with motion (GLB)'; $('dlb').textContent = two ? `${NAME[cur]} motion only (BVH)` : 'Motion only (BVH)'; $('note').textContent = `Tracked in ${people.map((m, k) => (two ? NAME[k] + ' ' : '') + Math.round(m.tracked / m.total * 100) + '%').join(', ')} of frames.${guess()}${people.some(m => m.no_legs) ? ' The legs were not in the picture, so it stands on both feet and moves from the hips up.' : ''} Drag to look around. Tap the clip to make it bigger. Your clip is dropped when you press New clip or leave this page.` };
const guess = () => { const g = people.filter(p => p.state).flatMap(p => p.state.flatMap(s => [11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28].map(i => s[i] > 0 ? 1 : 0))); return g.length ? ` ${Math.round(g.reduce((a, b) => a + b, 0) / g.length * 100)}% of the joints were hidden or outside the picture; those are estimated and drawn as grey dashes on your clip.` : '' };
const btn = (t, on, fn) => { const b = document.createElement('button'); b.textContent = t; b.setAttribute('aria-pressed', on); b.onclick = fn; return b };
function whoRow() { $('who').hidden = people.length < 2; $('who').replaceChildren(...people.map((p, i) => { const b = btn(p.pos ? NAME[i] : NAME[i] + ': not found', i === cur, () => { cur = i; if (fixing) { closeFix(); openFix() } whoRow(); fail(); charRow(); handRow(); rigCard(); note() }); b.style.setProperty('--c', COL[i]); b.disabled = !p.pos; return b })) }
function charRow() { const l = document.createElement('label'), pick = id => () => { fail(); wear(cur, id) }; l.className = 'btn'; l.innerHTML = '<span></span><input type="file" accept=".glb,.gltf,.fbx,model/gltf-binary">'; l.firstChild.textContent = own[cur] ? 'Change my character' : '+ My character'; l.lastChild.onchange = e => { const f = e.target.files[0]; if (f) { fail(); own[cur] = f; wear(cur, 'own') } }; $('puton').textContent = people.length > 1 ? `Put the ${NAME[cur].toLowerCase()} motion on` : 'Put it on'; $('chars').replaceChildren(...CHARS.map(([id, n]) => btn(n, char[cur] === id, pick(id))), ...(own[cur] ? [btn(own[cur].name.replace(/\.(glb|gltf|fbx)$/i, '').slice(0, 24), char[cur] === 'own', pick('own'))] : []), l) }
$('clip').onclick = () => !fixing && !['points', 'video', 'compare'].includes(view) && $('clip').classList.toggle('big');
$('play').onclick = () => { if (fixing) closeFix(); playing = !playing; $('play').textContent = playing ? 'Pause' : 'Play' }; $('spd').onclick = () => { slowmo = !slowmo; $('spd').setAttribute('aria-pressed', slowmo) }; $('stay').onclick = () => { inPlace = !inPlace; $('stay').setAttribute('aria-pressed', inPlace); resetHelpers(); people.forEach((p, k) => p.pos && wear(k, char[k])) }; $('redo').onclick = () => { fail(); show(3); seek($('v'), +$('a').value).then(fit) };
const save = (blob, name) => { const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 6e4) };
$('at').oninput = () => { playing = false; $('play').textContent = 'Play'; T = (+$('at').value + .5) / people[cur].fps }; const step = d => () => { playing = false; $('play').textContent = 'Play'; const p = people[cur], n = p.pos.length; T = (Math.max(0, Math.min(n - 1, (T * p.fps | 0) + d)) + .5) / p.fps }; $('atp').onclick = step(-1); $('atn2').onclick = step(1);
$('dlb').onclick = () => save(new Blob([people[cur].bvh], { type: 'text/plain' }), people.length > 1 ? `motion-${NAME[cur].toLowerCase()}.bvh` : 'motion.bvh');
const fname = k => char[k] === 'own' ? own[k].name.replace(/\.(glb|gltf|fbx)$/i, '') : /man$/.test(char[k]) ? 'mannequin' : char[k];
async function pack(b, ks, name) {
  const U = ks.map(k => built[k]); if (U.some(u => !u?.root)) return; const was = b.textContent, t = T, p = playing, named = [], hid = holders.map(h => h.visible); b.disabled = true; b.textContent = 'Packing the GLB'; playing = false; await pause(30); $('check').hidden = true;
  try {
    U.forEach(u => u.mixer.stopAllAction()); holders.forEach(h => h.visible = true); let root = U[0].root; if (ks.length > 1) { root = new THREE.Group(); root.name = 'Fight'; ks.forEach(k => { holders[k].name = NAME[k]; root.add(holders[k]) }) }
    root.traverse(o => { if (o.userData.name) { named.push([o, o.name, o.userData]); o.name = o.userData.name; const { name, ...rest } = o.userData; o.userData = rest } }); // the loader tidies bone names; give back the real ones
    const buf = await new GLTFExporter().parseAsync(root, { binary: true, animations: [new THREE.AnimationClip(ks.length > 1 ? 'Fight' : 'Captured motion', -1, U.flatMap(u => u.clip.tracks))], onlyVisible: false });
    named.forEach(([o, n, d]) => { o.name = n; o.userData = d }); named.length = 0; b.textContent = 'Checking the file'; await pause(20); const v = await verify(buf, U, root); $('check').hidden = false; $('check').className = 'filecheck' + (v.ok ? '' : ' off'); $('check').textContent = v.text; if (!v.ok) $('check').scrollIntoView({ block: 'nearest' });
    save(new Blob([buf], { type: 'model/gltf-binary' }), name);
  } catch (e) { fail('The GLB could not be made: ' + e.message) } finally { named.forEach(([o, n, d]) => { o.name = n; o.userData = d }); holders.forEach((h, i) => { S.add(h); h.visible = hid[i] }); U.forEach(u => u.mixer.clipAction(u.clip).play()); T = t; playing = p; b.disabled = false; b.textContent = was }
}
// open the finished file again, play it, and compare every bone with what is on screen
async function verify(buf, U, live) {
  const g = await new Promise((r, j) => loader.parse(buf.slice(0), '', r, j)), A = [], B = [], tree = (o, l) => o.traverse(x => x.isBone && !(x.parent?.isBone && x.parent.name === x.name) && l.push(x)); tree(live, A); const bad = [], real = b => b.userData.name || b.name, pool = new Map(); g.scene.traverse(x => { const n = real(x); pool.has(n) ? pool.get(n).push(x) : pool.set(n, [x]) }); for (const b of A) { const x = pool.get(real(b))?.shift(); if (x) B.push(x) } // end bones that hold no skin come back as plain points, which is fine
  if (A.length !== B.length) return { ok: false, text: `Check failed: only ${B.length} of the character's ${A.length} bones are in the file. Tell Claude which character this was.` }; const bone = new Set(A.map(real)), up = b => b.parent && bone.has(real(b.parent)) ? real(b.parent) : ''; if (A.some((b, i) => real(b) !== real(B[i]) || up(b) !== up(B[i]))) bad.push('the bone order or names changed');
  const clip = g.animations[0]; if (!clip) return { ok: false, text: 'Check failed: the file has no motion in it.' }; const mx = new THREE.AnimationMixer(g.scene); mx.clipAction(clip).play(); const len = Math.min(clip.duration, ...U.map(u => u.clip.duration)), p = new THREE.Vector3(), q = new THREE.Vector3(), a = new THREE.Quaternion(), c = new THREE.Quaternion(); let far = 0, turn = 0; const box = new THREE.Box3(); U.forEach(u => u.mixer.clipAction(u.clip).play());
  let size = 1; for (const f of [.02, .27, .51, .76, .97]) { U.forEach(u => u.mixer.setTime(len * f)); mx.setTime(len * f); live.updateWorldMatrix(true, true); g.scene.updateMatrixWorld(true); const M = live.matrixWorld.clone().invert(), G = (g.scene.children.length === 1 ? g.scene.children[0] : g.scene), N = G.matrixWorld.clone().invert(); box.makeEmpty(); A.forEach((b, i) => { p.setFromMatrixPosition(b.matrixWorld).applyMatrix4(M); q.setFromMatrixPosition(B[i].matrixWorld).applyMatrix4(N); box.expandByPoint(p); far = Math.max(far, p.distanceTo(q)); turn = Math.max(turn, b.quaternion.angleTo(B[i].quaternion) * 57.3) }); size = Math.max(size === 1 ? 0 : size, box.max.y - box.min.y) } U.forEach(u => u.mixer.stopAllAction());
  const cm = far / (size || 1) * 170; if (cm > .5 || turn > 1) bad.push(`the movement is off by up to ${cm.toFixed(1)} cm`); const parts = []; for (const u of U) { const moves = b => b && u.bones.range(b, u.clip) > 2, r = u.rig; if (r.spine.some(moves)) parts.push('chest'); if (moves(r.map.hips)) parts.push('hips'); if (moves(r.map.leftShoulder) || moves(r.map.rightShoulder)) parts.push('shoulders'); if (moves(r.map.leftFoot) || moves(r.map.rightFoot)) parts.push('feet'); if (u.hands.left === 'tracked' || u.hands.right === 'tracked') parts.push('fingers') }
  return bad.length ? { ok: false, text: 'Check failed: ' + bad.join(', and ') + '. The file was still saved, but look it over before you use it.' } : { ok: true, text: `File checked: opened again and played. All ${B.length} bones are there with their own names, and the movement matches what you see. Moving parts include ${[...new Set(parts)].join(', ')}.` };
}
$('dlg').onclick = () => pack($('dlg'), [cur], people.length > 1 ? `${NAME[cur].toLowerCase()}-${fname(cur)}-motion.glb` : fname(cur) + '-motion.glb');
$('dl2').onclick = () => pack($('dl2'), people.map((p, k) => k).filter(k => people[k].pos), people.length > 2 ? 'everyone.glb' : 'fight-red-and-blue.glb');
$('fine').onchange = draw;

// ---- 5 put a moment right by hand. The tracked looks stay as they are; corrections are a separate list the engine lays on top
var session = null, edits = [], fixing = false, held = null; const HANDLES = [0, 11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28], PARTNAME = { 0: 'nose', 11: 'left shoulder', 12: 'right shoulder', 13: 'left elbow', 14: 'right elbow', 15: 'left hand', 16: 'right hand', 23: 'left hip', 24: 'right hip', 25: 'left knee', 26: 'right knee', 27: 'left foot', 28: 'right foot' };
const fnow = () => Math.min(people[cur].px.length - 1, T * people[cur].fps | 0), fset = f => { const p = people[cur], n = p.px.length; f = Math.max(0, Math.min(n - 1, f)); T = (f + .5) / p.fps; $('fat').max = n - 1; $('fat').value = f; tellFix() };
const pinAt = (f, j) => edits.findLast(e => e.pin && e.k === cur && e.f === f && e.j === j);
function tellFix(x) { const f = fnow(), p = people[cur], g = HANDLES.filter(j => p.state?.[f]?.[j] > 0).length, mine = edits.filter(e => e.k === cur).length; $('fsay').textContent = x || `${people.length > 1 ? NAME[cur] + ', f' : 'F'}rame ${f + 1} of ${p.px.length}. ${g ? g + ' of 13 dots are estimates (grey).' : 'Every dot was seen.'}${mine ? ` ${mine} change${mine > 1 ? 's' : ''} waiting or made.` : ''}`; $('fundo').disabled = !edits.length }
function dots(x) { const p = people[cur], f = fnow(), k = x.canvas.width / session.W; if (!p.px[f]) return; for (const j of HANDLES) { const e = pinAt(f, j), q = held?.j === j ? held.at : e ? e.at : p.px[f][j], g = p.state?.[f]?.[j] > 0; x.beginPath(); x.arc(q[0] * k, q[1] * k, x.canvas.width / 58, 0, 7); x.fillStyle = held?.j === j || e ? '#7df0c0' : g ? '#8d93a8' : '#fff'; x.fill(); x.lineWidth = x.canvas.width / 200; x.strokeStyle = COL[cur]; x.stroke() } }
function openFix() { if (!session || !people[cur]?.pos) return; fixing = true; document.body.classList.add('fixing'); playing = false; $('play').textContent = 'Play'; view = 'points'; look(); $('clip').classList.add('edit'); $('fixp').hidden = false; $('fixb').hidden = true; $('fwho').replaceChildren(...people.map((p, o) => o).filter(o => o !== cur && people[o].pos).map(o => { const b = btn(`Swap ${NAME[cur]} and ${NAME[o]} from here on`, false, () => { edits.push({ people: true, k: cur, o, f: fnow() }); tellFix(`${NAME[cur]} and ${NAME[o]} trade places from this frame on. Press it again on a later frame to trade back.`) }); b.className = 'mini'; return b })); fset(fnow()); $('clip').scrollIntoView({ block: 'center' }) }
function closeFix() { if (!fixing) return; fixing = false; document.body.classList.remove('fixing'); view = 'char'; held = null; $('clip').classList.remove('edit'); $('fixp').hidden = true; $('fixb').hidden = !session; if (people.length) look() }
$('fixb').onclick = openFix; $('fout').onclick = closeFix; $('fprev').onclick = () => fset(fnow() - 1); $('fnext').onclick = () => fset(fnow() + 1); $('fat').oninput = () => fset(+$('fat').value);
$('fundo').onclick = () => { edits.pop(); tellFix() };
const swap = part => () => { edits.push({ swap: part, k: cur, f: fnow() }); tellFix(`Left and right ${part} trade places from this frame on. Press it again on a later frame to stop.`) }; $('flegs').onclick = swap('legs'); $('farms').onclick = swap('arms');
$('fbad').onclick = () => { const p = people[cur], n = p.px.length, bad = f => HANDLES.filter(j => p.state[f][j] > 0).length + (f ? Math.min(6, Math.max(...HANDLES.map(j => Math.hypot(p.px[f][j][0] - p.px[f - 1][j][0], p.px[f][j][1] - p.px[f - 1][j][1]))) / session.H * 60) : 0); let best = -1, v = 3.5; const now = fnow(); for (let q = 6; q < n; q++) { const f = (now + q) % n, b = bad(f); if (b > v) { v = b; best = f } if (best >= 0 && q > 30) break } if (best < 0) tellFix('No unsure spots found for this person.'); else fset(best) };
// where a touch lands in the clip, with the clip letterboxed inside its box
const onclip = e => { const r = $('ov').getBoundingClientRect(), k = Math.min(r.width / session.W, r.height / session.H); return [(e.clientX - r.left - (r.width - session.W * k) / 2) / k, (e.clientY - r.top - (r.height - session.H * k) / 2) / k, k] };
$('ov').addEventListener('pointerdown', e => { if (!fixing) return; const p = people[cur], f = fnow(), [x, y, k] = onclip(e); let b = null, d = 34 / k; for (const j of HANDLES) { const q = pinAt(f, j)?.at || p.px[f][j], v = Math.hypot(q[0] - x, q[1] - y); if (v < d) { d = v; b = { j, f, off: [q[0] - x, q[1] - y], at: [...q] } } } if (!b) return; held = b; $('ov').setPointerCapture(e.pointerId); e.preventDefault(); tellFix('Moving the ' + PARTNAME[b.j] + '.') });
$('ov').addEventListener('pointermove', e => { if (!held) return; const [x, y] = onclip(e); held.at = [x + held.off[0], y + held.off[1]] });
const letgo = keep => () => { if (!held) return; const h = held; held = null; if (keep) { edits = edits.filter(q => !(q.pin && q.k === cur && q.f === h.f && q.j === h.j)); edits.push({ pin: true, k: cur, f: h.f, j: h.j, at: h.at.map(v => +v.toFixed(1)) }) } tellFix() }; $('ov').addEventListener('pointerup', letgo(true)); $('ov').addEventListener('pointercancel', letgo(false));
$('fgo').onclick = async () => {
  const me = run, S0 = session, b = $('fgo'), was = b.textContent; b.disabled = true; b.textContent = 'Rebuilding'; fail(); try {
    const L = S0.looks.map(l => [...l]), F = S0.handF.map(l => [...l]), n = L[0].length; for (const e of edits) if (e.people) for (let i = e.f; i < n; i++) { [L[e.k][i], L[e.o][i]] = [L[e.o][i], L[e.k][i]];[F[e.k][i], F[e.o][i]] = [F[e.o][i], F[e.k][i]] }
    tellFix('Rebuilding.'); const g = await solve({ w: S0.W, h: S0.H, fps: FPS, slow: S0.slow, people: L.map((l, k) => { const mine = edits.filter(e => e.k === k); return { looks: l, hands: spread(F[k], l, S0.W, S0.H), fix: { pins: mine.filter(e => e.pin).map(({ f, j, at }) => ({ f, j, at })), swaps: mine.filter(e => e.swap).map(e => ({ part: e.swap, from: e.f, to: n - 1 })) } } }) }); if (me !== run) return; const res = g.people;
    if (res.some((r, k) => !r.pos && people[k].pos)) throw Error('That change left too little to work with. Undo it and try again.'); res.forEach((r, k) => { r.fine = true; r.start = 0; r.px ||= []; if (r.pos) r.hands = Object.fromEntries(SIDES.map(s => [s, handTrack(F[k], s, S0.W, S0.H, r.fps, HANDSTEP)])) });
    scene = g; people = res; resetHelpers(); clearSticks(); const f = fnow(); await Promise.all(res.map((r, k) => r.pos && wear(k, char[k]))); look(); fset(f); tellFix('Rebuilt. Press Close to see it on the character, or fix another frame.');
  } catch (e) { if (me === run) fail(e.message) } finally { b.disabled = false; b.textContent = was }
};
