// Motion studio (owner, Dec 2026: "put the tool into My Echo Vision ... uploading a clip and getting the motion ... plugged into your GLB character").
// Tracking (MediaPipe) and the motion engine (Hova clip2motion) both run on this device. The clip is never uploaded or saved.
import * as THREE from 'three';
import { GLTFLoader } from '../vendor/three/loaders/GLTFLoader.js';
import { MeshoptDecoder } from '../vendor/three/libs/meshopt_decoder.module.js';
import { OrbitControls } from '../vendor/three/controls/OrbitControls.js';
import { GLTFExporter } from '../vendor/three/exporters/GLTFExporter.js';
import { retarget } from './retarget.mjs?v=1';
const $ = i => document.getElementById(i), COL = ['#ff9d3c', '#4db8ff', '#8be36b'], FPS = 30, MAXS = 20;
const CHARS = [['hova', 'Hova', 'assets/rigs/hova.glb'], ['judy', 'Judy', 'assets/rigs/judy.glb'], ['tack', 'Tack', 'assets/rigs/tack.glb']];
let url = null, dur = 0, boxes = [], drag = null, run = 0, people = [], cur = 0, char = 'stick', own = null, clipTime = [0, 0];
const show = n => { for (let i = 1; i < 6; i++) $('s' + i).hidden = i !== n; $('again').hidden = n === 1 || n === 2; if (n !== 5) $('rv').pause(); scrollTo(0, 0) };
const fail = t => { $('err').textContent = t || ''; $('err').hidden = !t; if (t) scrollTo(0, 0) };
const pause = ms => new Promise(r => setTimeout(r, ms));

// ---- 1 the clip
function drop() { run++; for (const k of ['v', 'rv']) { $(k).pause(); $(k).removeAttribute('src'); $(k).load() } if (url) URL.revokeObjectURL(url); url = null; people = []; boxes = [] }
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
  [...boxes, ...(drag ? [norm(drag)] : [])].forEach((b, i) => { const q = [b[0] * c.width, b[1] * c.height, b[2] * c.width, b[3] * c.height]; x.lineWidth = 3; x.strokeStyle = x.fillStyle = COL[i % 3]; x.strokeRect(...q); x.fillRect(q[0] - 1.5, q[1] - 1.5, 28, 26); x.fillStyle = '#111'; x.font = '700 16px sans-serif'; x.fillText(i + 1, q[0] + 8, q[1] + 17) });
  $('chips').replaceChildren(...boxes.map((b, i) => { const s = document.createElement('span'), d = document.createElement('button'); s.className = 'chip'; s.style.setProperty('--c', COL[i]); s.append('Person ' + (i + 1)); d.textContent = 'Remove'; d.setAttribute('aria-label', 'Remove person ' + (i + 1)); d.onclick = () => { boxes.splice(i, 1); draw() }; s.append(d); return s }));
  $('go').disabled = !boxes.length || $('b').value - $('a').value > MAXS;
}
const pt = e => { const r = $('c').getBoundingClientRect(), k = v => Math.min(1, Math.max(0, v)); return [k((e.clientX - r.left) / r.width), k((e.clientY - r.top) / r.height)] };
$('c').onpointerdown = e => { if (boxes.length > 1) return; $('v').currentTime = +$('a').value; $('c').setPointerCapture(e.pointerId); const p = pt(e); drag = [...p, ...p] };
$('c').onpointermove = e => { if (drag) { [drag[2], drag[3]] = pt(e); draw() } }; $('c').onpointerup = () => { if (!drag) return; const b = norm(drag); drag = null; if (b[2] > .03 && b[3] > .05) boxes.push(b); draw() }; $('c').onpointercancel = () => { drag = null; draw() };

// ---- 3 track, then solve
let tracker = null, worker = null, jobs = new Map(), jid = 0;
const script = src => new Promise((r, j) => { const s = document.createElement('script'); s.src = src; s.onload = r; s.onerror = () => j(Error('The tracker could not be downloaded. Check your connection.')); document.head.append(s) });
async function getTracker() { if (tracker) return tracker; if (!window.Holistic) await script('vendor/holistic/holistic.js'); const h = new window.Holistic({ locateFile: f => 'vendor/holistic/' + f }); h.setOptions({ modelComplexity: 1, smoothLandmarks: false, minDetectionConfidence: .5, minTrackingConfidence: .5 }); await h.initialize(); return tracker = h }
function getWorker() { if (worker) return worker; worker = new Worker(new URL('worker.js?v=1', import.meta.url), { type: 'module' }); worker.onmessage = e => { const d = e.data; if (d.fail) { jobs.forEach(j => j.no(Error('The motion engine could not start: ' + d.fail))); jobs.clear(); worker = null; return } const j = jobs.get(d.id); if (!j) return; jobs.delete(d.id); d.error ? j.no(Error(d.error)) : j.ok(JSON.parse(d.result)) }; worker.onerror = e => { jobs.forEach(j => j.no(Error('The motion engine stopped: ' + (e.message || 'out of memory')))); jobs.clear(); worker = null }; return worker }
const solve = o => new Promise((ok, no) => { const id = ++jid; jobs.set(id, { ok, no }); getWorker().postMessage({ id, text: JSON.stringify(o) }) });
$('cancel').onclick = () => { run++; show(3); fit() };
$('go').onclick = async () => {
  const me = ++run, v = $('v'), W = v.videoWidth, H = v.videoHeight, a = +$('a').value, b = +$('b').value, n = Math.max(4, Math.round((b - a) * FPS)), slow = +$('slow').value, can = document.createElement('canvas'), cx = can.getContext('2d', { willReadFrequently: false });
  fail(); show(4); $('pb').style.width = '2%'; $('wt').textContent = 'Getting ready. The first time takes a little longer.'; getWorker(); let lock = null; try { lock = await navigator.wakeLock?.request('screen') } catch { }
  try {
    const h = await getTracker(), out = []; let got = null; h.onResults(r => got = r);
    const xy = (L, vis) => L.map(p => vis ? [p.x, p.y, p.z, p.visibility ?? 1] : [p.x, p.y, p.z]);
    for (let k = 0; k < boxes.length; k++) {
      h.reset(); let B = [boxes[k][0] * W, boxes[k][1] * H, boxes[k][2] * W, boxes[k][3] * H]; const frames = [], t0 = performance.now();
      for (let i = 0; i < n; i++) {
        await seek(v, a + (i + .5) / FPS); if (me !== run) return;
        const x0 = Math.max(0, B[0] | 0), y0 = Math.max(0, B[1] | 0), cw = Math.min(W, B[0] + B[2]) - x0 | 0, ch = Math.min(H, B[1] + B[3]) - y0 | 0; let f = null;
        if (cw > 31 && ch > 31) {
          const s = Math.min(1, 720 / Math.max(cw, ch)); can.width = Math.round(cw * s); can.height = Math.round(ch * s); cx.drawImage(v, x0, y0, cw, ch, 0, 0, can.width, can.height); got = null; await h.send({ image: can }); if (me !== run) return;
          const w = got?.poseWorldLandmarks || got?.ea || got?.za;
          if (got?.poseLandmarks && w) {
            f = { box: [x0, y0, cw, ch], pose: xy(got.poseLandmarks, 1), world: xy(w) }; if (got.leftHandLandmarks) f.Left = xy(got.leftHandLandmarks); if (got.rightHandLandmarks) f.Right = xy(got.rightHandLandmarks);
            const X = f.pose.map(p => p[0] * cw + x0), Y = f.pose.map(p => p[1] * ch + y0), lx = Math.min(...X), hx = Math.max(...X), ly = Math.min(...Y), hy = Math.max(...Y), m = .22 * Math.max(hx - lx, hy - ly), T = [lx - m, ly - m, hx - lx + 2 * m, hy - ly + 2 * m]; B = B.map((q, j) => .6 * q + .4 * T[j]);
          }
        }
        frames.push(f); const done = (k + (i + 1) / n) / boxes.length, left = (performance.now() - t0) / (i + 1) * ((n - i - 1) + (boxes.length - k - 1) * n) / 1e3;
        $('pb').style.width = 2 + done * 86 + '%'; $('wt').textContent = `${boxes.length > 1 ? `Person ${k + 1} of ${boxes.length}. ` : ''}Frame ${i + 1} of ${n}${i > 8 ? `, about ${left > 90 ? Math.round(left / 60) + ' minutes' : Math.max(1, Math.round(left)) + ' seconds'} left` : ''}`;
      }
      out.push(frames);
    }
    $('wt').textContent = 'Building the motion, pinning the feet and straightening the knees.'; $('pb').style.width = '92%';
    const res = []; for (const frames of out) { const r = await solve({ w: W, h: H, fps: FPS, slow, frames }); if (me !== run) return; res.push(r) }
    if (!res.some(r => r.pos)) throw Error('Nobody was found in that box. Draw it closer around the whole body, or pick a clearer part of the clip.');
    people = res; cur = res.findIndex(r => r.pos); clipTime = [a, b]; const rv = $('rv'); rv.src = url; rv.hidden = false; show(5); open3D(); whoRow(); await wear(char);
  } catch (e) { if (me === run) { show(3); fit(); fail(e.message || 'Something went wrong. Try again.') } } finally { lock?.release?.() }
};

// ---- 4 see it, wear it, take it
let R, S, cam, orb, holder, mixer, action, T = 0, playing = true, slowmo = false, inPlace = false, built = null; const clock = new THREE.Clock(), loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder), cache = {};
function open3D() {
  if (R) return; R = new THREE.WebGLRenderer({ canvas: $('g'), alpha: true, antialias: true }); R.setPixelRatio(Math.min(2, devicePixelRatio)); S = new THREE.Scene(); cam = new THREE.PerspectiveCamera(35, 1, .05, 100); cam.position.set(1.6, 1.5, 4.6); orb = new OrbitControls(cam, R.domElement); orb.target.set(0, .9, 0); orb.enablePan = false; orb.minDistance = 1.5; orb.maxDistance = 12; orb.maxPolarAngle = 1.6;
  S.add(new THREE.HemisphereLight(0xdfe6ff, 0x2a2540, 2.4)); const d = new THREE.DirectionalLight(0xffffff, 2.2); d.position.set(2, 4, 3); S.add(d); const g = new THREE.GridHelper(12, 24, 0x6b62a8, 0x2c3350); S.add(g); holder = new THREE.Group(); S.add(holder); loop();
}
function loop() {
  requestAnimationFrame(loop); if ($('s5').hidden) return; const c = $('g'), w = c.clientWidth, h = c.clientHeight, dt = Math.min(.1, clock.getDelta()); if (c.width !== Math.round(w * R.getPixelRatio()) || c.height !== Math.round(h * R.getPixelRatio())) { R.setSize(w, h, false); cam.aspect = w / h; cam.updateProjectionMatrix() }
  const m = people[cur]; if (m?.pos) {
    const len = m.pos.length / m.fps; if (playing) T = (T + dt * (slowmo ? .25 : 1)) % len; const f = Math.min(m.pos.length - 1, T * m.fps | 0);
    if (built?.mixer) built.mixer.setTime(T); else if (built?.stick) built.stick(f);
    if (built) { const p = built.at(f); orb.target.lerp(p, .15); cam.position.add(p.clone().sub(built.last ?? p)); built.last = p }
    const rv = $('rv'), want = clipTime[0] + T * +$('slow').value; if (rv.readyState > 1 && !rv.seeking && Math.abs(rv.currentTime - want) > .045) rv.currentTime = want;
  } orb.update(); R.render(S, cam);
}
function stick(m) {
  const k = 1.7 / m.height, g = new THREE.Group(), mat = new THREE.MeshStandardMaterial({ color: COL[cur], roughness: .5 }), thin = /Index|Middle|Ring|Little|Thumb/, bones = [], o = m.pos[0][0], at = p => new THREE.Vector3((p[0] - (inPlace ? 0 : o[0])) * k, p[1] * k, (p[2] - (inPlace ? 0 : o[2])) * k);
  m.parents.forEach((a, i) => { if (a < 0) return; const b = new THREE.Mesh(new THREE.CapsuleGeometry(thin.test(m.names[i] + m.names[a]) ? .008 : .032, 1, 4, 10), mat); g.add(b); bones.push([b, a, i]) }); const head = new THREE.Mesh(new THREE.SphereGeometry(.1, 24, 18), mat), hi = m.names.indexOf('head'); head.scale.y = 1.2; g.add(head); holder.add(g);
  const up = new THREE.Vector3(0, 1, 0), P = f => { const F = m.pos[f], h = F[0]; return F.map(p => at(inPlace ? [p[0] - h[0], p[1], p[2] - h[2]] : p)) };
  return { stick: f => { const q = P(f); for (const [b, a, i] of bones) { const d = q[i].clone().sub(q[a]), l = d.length() || .001; b.position.copy(q[a]).addScaledVector(d, .5); b.scale.y = l / 1.03; b.quaternion.setFromUnitVectors(up, d.divideScalar(l)) } head.position.copy(q[hi]).y += .06 }, at: f => { const p = P(f)[0]; return new THREE.Vector3(p.x, .9, p.z) } };
}
async function load(src) { const buf = src instanceof File ? await src.arrayBuffer() : await (await fetch(src)).arrayBuffer(); return new Promise((r, j) => loader.parse(buf, '', r, () => j(Error('That file could not be read as a GLB character.')))) }
async function wear(id) {
  const m = people[cur], me = run; char = id; charRow(); holder.clear(); built = null; T = 0; $('dlg').hidden = id === 'stick'; $('note').textContent = '';
  if (id === 'stick') { built = stick(m); return note() }
  $('load').hidden = false; $('load').textContent = 'Loading the character'; try {
    const g = await load(id === 'own' ? own : CHARS.find(c => c[0] === id)[2]); if (me !== run || char !== id) return; const root = g.scene, r = retarget(m, root, { inPlace }), wrap = new THREE.Group(), s = 1.7 / r.height; wrap.scale.setScalar(s); wrap.position.y = -r.floor * s; wrap.add(root); root.traverse(o => { if (o.isMesh) o.frustumCulled = false }); holder.clear(); holder.add(wrap);
    const mx = new THREE.AnimationMixer(root); mx.clipAction(r.clip).play(); let hip = null; root.traverse(b => { if (r.clip.tracks[0].name.startsWith(b.uuid)) hip = b }); built = { mixer: mx, root, clip: r.clip, at: () => { const p = hip.getWorldPosition(new THREE.Vector3()); p.y = .9; return p } }; mx.setTime(0); note();
  } catch (e) { if (char === id) { fail(e.message); if (id === 'own') own = null; wear('stick') } } finally { $('load').hidden = true }
}
const note = () => { const m = people[cur]; $('note').textContent = `Tracked in ${Math.round(m.tracked / m.total * 100)}% of frames. Drag to look around. Your clip is dropped when you press New clip or leave this page.` };
const btn = (t, on, fn) => { const b = document.createElement('button'); b.textContent = t; b.setAttribute('aria-pressed', on); b.onclick = fn; return b };
function whoRow() { $('who').hidden = people.length < 2; $('who').replaceChildren(...people.map((p, i) => { const b = btn(p.pos ? 'Person ' + (i + 1) : `Person ${i + 1}: not found`, i === cur, () => { cur = i; whoRow(); fail(); wear(char) }); b.disabled = !p.pos; return b })) }
function charRow() { const l = document.createElement('label'); l.className = 'btn'; l.innerHTML = '<span></span><input type="file" accept=".glb,model/gltf-binary">'; l.firstChild.textContent = own ? 'Change my GLB' : '+ My GLB character'; l.lastChild.onchange = e => { const f = e.target.files[0]; if (f) { fail(); own = f; wear('own') } }; $('chars').replaceChildren(btn('Plain figure', char === 'stick', () => { fail(); wear('stick') }), ...CHARS.map(([id, n]) => btn(n, char === id, () => { fail(); wear(id) })), ...(own ? [btn(own.name.replace(/\.glb$/i, '').slice(0, 24), char === 'own', () => { fail(); wear('own') })] : []), l) }
$('play').onclick = () => { playing = !playing; $('play').textContent = playing ? 'Pause' : 'Play' }; $('spd').onclick = () => { slowmo = !slowmo; $('spd').setAttribute('aria-pressed', slowmo) }; $('stay').onclick = () => { inPlace = !inPlace; $('stay').setAttribute('aria-pressed', inPlace); wear(char) }; $('redo').onclick = () => { fail(); show(3); seek($('v'), +$('a').value).then(fit) };
const save = (blob, name) => { const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 6e4) };
$('dlb').onclick = () => save(new Blob([people[cur].bvh], { type: 'text/plain' }), `motion-person${cur + 1}.bvh`);
$('dlg').onclick = async () => { if (!built?.root) return; const b = $('dlg'), was = b.textContent; b.disabled = true; b.textContent = 'Packing the GLB'; const t = T, p = playing; playing = false; try { built.mixer.stopAllAction(); await pause(30); const buf = await new GLTFExporter().parseAsync(built.root, { binary: true, animations: [built.clip], onlyVisible: false }); save(new Blob([buf], { type: 'model/gltf-binary' }), `${char === 'own' ? own.name.replace(/\.glb$/i, '') : char}-motion.glb`) } catch (e) { fail('The GLB could not be made: ' + e.message) } finally { built.mixer.clipAction(built.clip).play(); T = t; playing = p; b.disabled = false; b.textContent = was } };
