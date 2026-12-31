// Turns tracked points into clean motion, on this device. Python (Pyodide) runs the same engine as Hova clip2motion.
import { loadPyodide } from '../vendor/pyodide/pyodide.mjs';
const base = new URL('../vendor/pyodide/', import.meta.url).href;
const ready = (async () => {
  const py = await loadPyodide({ indexURL: base });
  const get = async u => { const r = await fetch(u); if (!r.ok) throw Error('Could not load ' + u); return r.arrayBuffer() };
  const [np, eng] = await Promise.all([get(base + 'numpy-2.6.0rc1-cp314-cp314-pyemscripten_2026_0_wasm32.whl'), get(new URL('engine.zip?v=17', import.meta.url))]);
  const site = py.runPython('import site;site.getsitepackages()[0]');
  py.unpackArchive(np, 'wheel', { extractDir: site }); py.unpackArchive(eng, 'zip', { extractDir: site });
  py.runPython('import importlib;importlib.invalidate_caches();import engine');
  return py.globals.get('engine').solve;
})();
ready.then(() => postMessage({ ready: true }), e => postMessage({ fail: String(e.message || e) }));
onmessage = async e => { try { const solve = await ready; postMessage({ id: e.data.id, result: solve(e.data.text) }) } catch (x) { postMessage({ id: e.data.id, error: String(x.message || x).trim().split('\n').pop() }) } };
