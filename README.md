# playing-architect

[![Live demo](https://img.shields.io/badge/demo-walk%20the%20house-2f7cf6)](https://luisfpal.github.io/playing-architect/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![three.js](https://img.shields.io/badge/three.js-r186-black?logo=threedotjs)](https://threejs.org)
[![Rapier](https://img.shields.io/badge/physics-Rapier-orange)](https://rapier.rs)
[![Blender](https://img.shields.io/badge/Blender-headless-E87D0D?logo=blender&logoColor=white)](https://www.blender.org)
[![IFC](https://img.shields.io/badge/BIM-IFC%20%2F%20IfcOpenShell-5a6b8c)](https://ifcopenshell.org)
[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org)
[![Tests: Playwright](https://img.shields.io/badge/tests-Playwright-2EAD33?logo=playwright&logoColor=white)](viewer/)

A side project where I played architect with AI coding agents, to see how far they would get.

![Walking through the house](docs/demo.gif)

**[Walk the house in your browser](https://luisfpal.github.io/playing-architect/)**, on a computer or a phone. Two storeys,
a draining roof terrace on pedestals, an underground 12 m³ cistern with a 172° openable floor hatch, 12 V lights and a climbable ladder,
two parked Teslas you can sit inside (Cybertruck and Model 3, with full interiors and Starbase, TX plates), collisions, stairs,
a ladder to the roof deck, 226 doors, drawers and windows that open, a room menu, a minimap and touch controls.

| Garage (Cybertruck + Model 3) | Underground cistern hatch |
|---|---|
| ![Garage with Cybertruck and Model 3](docs/shots/garage.png) | ![Open 172-degree cistern hatch](docs/shots/cistern.png) |

| Inside Tesla Model 3 | Inside Tesla Cybertruck |
|---|---|
| ![Inside Tesla Model 3](docs/shots/model3_cockpit.png) | ![Inside Tesla Cybertruck](docs/shots/cybertruck_cockpit.png) |

## How it's built

- **The plan is code.** Rooms, walls, openings, stairs, terrace drainage and furniture are described in Python and written to IFC with
  IfcOpenShell. Checks read the IFC back and measure it: room sizes, door clearances, stair rise and run, every room
  reachable. [pipeline/](pipeline/) runs the same steps on a small sample plan.
- **Blender, headless,** turns the IFC into the scene (materials, lights, furniture, appliances, vehicles) and exports a GLB. Each
  node carries a few extras (what collides, what opens and around which hinge, where each room's spawn point is),
  documented in [docs/glb_contract.md](docs/glb_contract.md).
- **The viewer** is plain ES modules with no build step: three.js for rendering, Rapier for the character controller and
  colliders. Its modes (loading, orbit, walk, seated, paused, error) are a statechart ([docs/statecharts.md](docs/statecharts.md)),
  and a test fails if the code and the diagram disagree.
- **The agents.** I ran them (Cursor, Claude Code, and DeepSeek for bulk edits) in review rounds. Each round
  ended the same way: rebuild, render fixed views of every room and look at the pictures, then walk the house for real
  in headless Chromium. Many bugs only showed up there: a washer door that opened onto a flat panel, a bathroom you could walk into
  and not get out of, or a partial joystick push snagging on the first stair riser.
  The instructions they followed are in [skills/](skills/).
- **Loading.** About 1.5 million triangles in a 33.5 MB GLB (meshopt, WebP q90 on colour maps, lossless normals/roughness, pruned
  attributes), checked by rendering the same views before and after ([tools/web/](tools/web/)). For the web site,
  `tools/web/split_stages.mjs` splits it into an 18.5 MB `house.glb` (walkable first) and a 15.0 MB `cars.glb` loaded in the background.

## Layout

```
viewer/      the walk-through viewer (main, physics, interact, nav, minimap, touch) and its Playwright tests
pipeline/    plan-as-code to IFC to GLB, on a small sample floor plan
tools/web/   GLB optimisation, staged splitting, 4G load profiling and render comparison
docs/        GLB contract and viewer statecharts
skills/      the instructions the agents followed
site/        landing page
deploy/      static server (gzip + ETag) and a systemd unit
```

## Run it

```sh
make glb      # download the scene (33.5 MB release asset) to build/house.glb
make serve    # http://127.0.0.1:8080/
make test     # headless Chromium: 30/60/120 fps motion, stairs, every room, 226 openables, cistern, cars, touch, ladder
```

Needs Python 3, [uv](https://docs.astral.sh/uv/) and, for `make optimize` or `make split`, Node 20+. The tests are end to end under
software rendering, so they take minutes, not seconds.

## Status

Updated in December 2026 for release v1.3 (1.53 million triangles, 33.5 MB combined; 18.5 MB `house.glb` + 15.0 MB `cars.glb` staged for the web, walkable in ~20 s on an emulated 15 Mbps 4G phone). All end-to-end tests pass on this build with zero console errors: 189 core viewer checks, 226 openable parts, cistern hatch/lights/ladder, car seating for both Teslas, roof ladder, motion at 30/60/120 fps, touch, sink arrival, and room luminance across all 32 rooms.

## Limits

Not an engineered building: structure, plumbing and wiring are placeholders, and the checks cover geometry and
reachability only.

Code is MIT. Third-party models, textures and the sky keep their own licences (CC BY 4.0 and CC0), listed in
[CREDITS.md](CREDITS.md).
