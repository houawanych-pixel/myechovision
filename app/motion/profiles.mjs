// Bone maps: which bone plays which part. Saved in this browser per skeleton, and shareable as a small JSON file. See RIGS.md.
import { ROLES, NEED, label } from './rig.mjs?v=1';
const KEY = 'echo-motion-rigs', FORMAT = 'hova-rig-profile', orig = b => b.userData.name || b.name, read = () => { try { return JSON.parse(localStorage.getItem(KEY)) || {} } catch { return {} } };
export const saved = sig => read()[sig]?.map || null;
export function remember(sig, map) { try { const a = read(); if (map) a[sig] = { map, at: Date.now() }; else delete a[sig]; localStorage.setItem(KEY, JSON.stringify(a)); return true } catch { return false } }
export function toProfile(rig, info = {}) {
  const map = {}; for (const r of ROLES) if (rig.map[r]) map[r] = orig(rig.map[r]);
  return { format: FORMAT, version: 1, name: info.name || rig.family + ' rig', family: rig.family, kind: rig.kind, author: info.author || '', license: info.license || '', source: info.source || '', map, spine: rig.spine.map(orig), neck: rig.neck.map(orig), fingers: Object.fromEntries(Object.entries(rig.fingers).map(([s, f]) => [s, Object.fromEntries(Object.entries(f).map(([d, c]) => [d, c.map(orig)]))])), skeleton: rig.all.map(b => [orig(b), b.parent?.isBone ? orig(b.parent) : null]) };
}
// is this a sound profile, and does it fit the character on screen?
export function check(p, rig) {
  if (!p || p.format !== FORMAT || typeof p.map !== 'object' || !p.map) return { ok: false, why: 'That file is not a bone map from this tool.' };
  if (p.version > 1) return { ok: false, why: 'That bone map was made by a newer version of this tool.' };
  const map = {}; for (const [r, n] of Object.entries(p.map)) if (ROLES.includes(r) && typeof n === 'string') map[r] = n; const lack = NEED.filter(r => !map[r]); if (lack.length) return { ok: false, why: 'That bone map has no ' + lack.slice(0, 3).map(label).join(', ') + '.' };
  const has = new Set(rig.all.flatMap(b => [b.name, orig(b)])), gone = Object.values(map).filter(n => !has.has(n)); if (gone.length) return { ok: false, why: `That bone map is for a different skeleton. This character has no bone called ${gone.slice(0, 3).join(', ')}.` };
  return { ok: true, map };
}
