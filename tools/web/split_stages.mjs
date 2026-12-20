// Staged loading: split the web GLB into what is needed to walk immediately (the house) and what can arrive a few seconds
// later (the two parked cars in the garage), with zero change to any triangle, texture, or node:
//
//   node tools/web/split_stages.mjs build/house.glb build/split
//
// Writes split/house.glb (every node except the cars; its scene extras list ['cars.glb']) and split/cars.glb (the two car
// subtrees at their world placement). viewer/main.js loads house.glb, lets the person walk, then fetches each stage and adds
// its meshes and colliders. The single-file build/house.glb that the headless tests read stays untouched and has no stages.
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { cloneDocument, prune } from '@gltf-transform/functions';
import { MeshoptEncoder, MeshoptDecoder } from 'meshoptimizer';
import fs from 'node:fs';
import path from 'node:path';

const [src = 'build/house.glb', outDir = 'build/split'] = process.argv.slice(2);
const LATE = /Tesla Cybertruck|Tesla Model [3Y]/;
await Promise.all([MeshoptEncoder.ready, MeshoptDecoder.ready]);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS)
  .registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder });
const doc = await io.read(src);
const keep = { keepLeaves: true, keepAttributes: true, keepSolidTextures: true };
const tris = (d) => d.getRoot().listNodes().reduce((t, n) => t + (n.getMesh()?.listPrimitives() ?? [])
  .reduce((a, p) => a + (p.getIndices()?.getCount() ?? p.getAttribute('POSITION').getCount()) / 3, 0), 0);
const parentOf = (d) => {
  const m = new Map();
  for (const n of d.getRoot().listNodes()) for (const c of n.listChildren()) m.set(c, n);
  return m;
};
const lateRoots = (d) => {
  const par = parentOf(d);
  return d.getRoot().listNodes().filter((n) => LATE.test(n.getName()) && !(par.get(n) && LATE.test(par.get(n).getName())));
};

// Stage 1 (the house): everything except the two cars
const house = cloneDocument(doc);
const hr = lateRoots(house);
if (hr.length !== 2) throw new Error(`expected the 2 cars, found ${hr.map((n) => n.getName())}`);
for (const n of hr) n.dispose();
const hs = house.getRoot().getDefaultScene() ?? house.getRoot().listScenes()[0];
hs.setExtras({ ...hs.getExtras(), stages: ['cars.glb'] });
await house.transform(prune(keep));

// Stage 2 (the cars): their subtrees moved to the scene root with their world matrix, nothing else
const late = cloneDocument(doc);
const ls = late.getRoot().getDefaultScene() ?? late.getRoot().listScenes()[0];
const roots = lateRoots(late);
const par = parentOf(late);
for (const n of roots) {
  const world = n.getWorldMatrix();
  par.get(n)?.removeChild(n);
  n.setMatrix(world);
}
const doomed = [];
const collect = (n) => { doomed.push(n); n.listChildren().forEach(collect); };
for (const c of ls.listChildren()) { ls.removeChild(c); collect(c); }
for (const n of doomed) n.dispose();
for (const n of roots) ls.addChild(n);
await late.transform(prune(keep));

fs.mkdirSync(outDir, { recursive: true });
await io.write(path.join(outDir, 'house.glb'), house);
await io.write(path.join(outDir, 'cars.glb'), late);
const mb = (f) => (fs.statSync(path.join(outDir, f)).size / 1e6).toFixed(1);
const [t0, t1, t2] = [tris(doc), tris(house), tris(late)];
if (t1 + t2 !== t0) throw new Error(`triangles changed: ${t0} -> ${t1} + ${t2}`);
console.log(`${src} -> ${outDir}/house.glb (${mb('house.glb')} MB, ${t1} triangles) + cars.glb (${mb('cars.glb')} MB, ${t2} triangles); `
  + `${t0} triangles in both`);
