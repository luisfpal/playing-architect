# Statecharts

Two machines. Both are enforced by a script, so the diagrams cannot drift from the code: `viewer/test_viewer.py` parses the viewer chart below and compares it with the `MACHINE` table in `viewer/machine.js`; `make all` runs the pipeline in the order of the second chart and fails at the first red stage.

Status 2026-12: chart 1 is implemented by `viewer/machine.js` (the only writer of the mode is `send()`), and `viewer/test_viewer.py` fails if the table and this chart differ.

## 1. Viewer modes

An event that is not drawn from the current state is ignored (`send` returns false). Nothing else changes the mode: no boolean flags such as `isWalking`. The help panel and the HUD are UI, not modes.

```mermaid
stateDiagram-v2
    [*] --> loading
    loading --> orbit : loaded
    loading --> error : failed
    orbit --> walk : enterWalk
    orbit --> walk : teleport
    walk --> paused : pause
    walk --> orbit : exitWalk
    walk --> walk : teleport
    walk --> walk : unstick
    paused --> walk : resume
    paused --> walk : teleport
    paused --> orbit : exitWalk
    walk --> seated : sit
    seated --> walk : stand
    seated --> orbit : exitWalk
    error --> [*]
```

| State | Meaning | Camera and input | Physics |
|---|---|---|---|
| loading | `house.glb` downloading and colliders building; progress bar | none | not created |
| orbit | outside view. Target is the house centre; distance is clamped to at least the house bounding radius + 2 m, polar angle at most 85 degrees, so the camera can never enter the house or go under the ground | OrbitControls (drag, wheel) | player capsule frozen |
| walk | first person. Capsule radius 0.30 m, height 1.70 m, eye 1.60 m above the feet | WASD move, Shift run, mouse look (pointer lock), wheel changes field of view only (35 to 75 degrees), never position | Rapier kinematic character controller, gravity, autostep 0.20 m, snap to ground 0.30 m, fixed 60 Hz step |
| paused | walk interrupted; menu with the room list, help and the two buttons "Keep walking" and "View from outside" | menu clicks | player frozen in place |
| seated | in the driver's seat of a parked Tesla in the garage, looking around from the cockpit | mouse or touch look only; E or the action button gets out | player capsule frozen beside the driver's door |
| error | load failed; message visible; terminal | none | none |

Events (the only ways in or out of a state):

| Event | Source |
|---|---|
| `loaded`, `failed` | GLB loader and collider build |
| `enterWalk` | Tab key or the "Walk in" button in orbit. The capsule spawns on the street in front of the gate, facing the house: the house is entered on foot, through the garage and the front door |
| `exitWalk` | Tab key in walk, "View from outside" in paused |
| `pause` | pointer lock released (Esc) or the M key |
| `resume` | click on the canvas or "Keep walking" |
| `teleport(room)` | a room in the menu: the capsule lands at that room's `spawn` (from the GLB extras, a point checked free of walls and furniture), facing the room's centre |
| `sit` | E (or the action button) while aiming at a parked car within reach: the hint reads "Get in Tesla Cybertruck" or "Get in Tesla Model 3" |
| `stand` | E or the action button while seated: the capsule stands outside the driver's door |
| `unstick` | the stuck detector (input held for 2 s with less than 1 cm of movement) or the R key: the capsule returns to the last grounded position that had 0.35 m of free radius; a fall below the lowest floor minus 1 m does the same |

## 2. Build and verification pipeline

Each stage is a Makefile target. A failing check stops the chain so a broken scene is never packaged for the site. `pipeline/` ships a small standalone sample of the Python-to-IFC-to-GLB stages.

```mermaid
stateDiagram-v2
    [*] --> plan
    plan --> ifc : pipeline/example_plan.py
    ifc --> scene : pipeline/ifc_to_glb.py / make glb
    scene --> web_glb : make optimize + make split
    web_glb --> viewer_verified : make test
    viewer_verified --> site : make site
    scene --> failed : contract check red
    viewer_verified --> failed : any viewer check red
    site --> [*]
    failed --> [*]
```

| Stage | Verification |
|---|---|
| `ifc` | `pipeline/example_plan.py` writes a sample IFC with rooms, walls, openings, and spawns |
| `scene` | `make glb` fetches the release GLB (or Blender exports a raw scene following `docs/glb_contract.md`) |
| `web_glb` | `tools/web/optimize.mjs` (meshopt + WebP q90 base colour, lossless normals/roughness) and `tools/web/split_stages.mjs` (`house.glb` + `cars.glb`), verified with `tools/web/compare_shots.py` |
| `viewer_verified` | `make test` in headless Chromium: statechart parity, 189 viewer checks, 226 openable parts, cistern hatch/lights/ladder, car seating, roof ladder, motion at 30/60/120 fps, touch, sink arrival, and 32-room luminance |
| `site` | `make site` bundles landing page, viewer, staged GLBs, HDRI sky, and precompressed `.gz` assets |
