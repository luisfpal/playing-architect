# playing-architect

A two-storey house designed as code, walkable in your browser.

[![Live demo](https://img.shields.io/badge/live%20demo-walk%20the%20house-2f7cf6)](https://luisfpal.github.io/playing-architect/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

Built for fun with AI coding agents using plan-as-code, headless Blender, and browser physics. [Walk the house](https://luisfpal.github.io/playing-architect/) on desktop or phone.

![Outside view of the house with roof terrace and garage](docs/shots/outside.png)

| Garage (Model 3 and Cybertruck) | Open 172 deg cistern hatch |
|---|---|
| ![Garage with Model 3 and Cybertruck](docs/shots/garage.png) | ![Open 172 deg cistern hatch](docs/shots/cistern.png) |

| Inside Tesla Model 3 | Inside Tesla Cybertruck |
|---|---|
| ![Inside Tesla Model 3](docs/shots/model3_cockpit.png) | ![Inside Tesla Cybertruck](docs/shots/cybertruck_cockpit.png) |

## Architecture

```mermaid
flowchart LR
    A["Python floor plan"] --> B["IFC model<br/>(IfcOpenShell)"]
    B --> C["Headless Blender<br/>PBR + interiors"]
    C --> D["meshopt + WebP q90<br/>staged split"]
    D --> E["three.js + Rapier<br/>browser viewer"]
    E --> F["Playwright E2E<br/>189 checks"]
```

No build step in the browser: plain ES modules load the staged GLB, build Rapier trimesh and box colliders from node extras ([docs/glb_contract.md](docs/glb_contract.md)), and enforce viewer modes against [docs/statecharts.md](docs/statecharts.md).

## Engineering proofs (v1.3)

| Area | Measured result |
|---|---|
| Staged web loading | 1.53M triangles compressed to 33.5 MB; `18.5 MB` house walks in ~20 s on an emulated 15 Mbps 4G phone while `15.0 MB` cars stream behind it |
| Interactive physics | 226 openable doors, drawers, windows, and a 172 deg cistern hatch with linked 12 V lights; 2 climbable ladders; 2 enterable Tesla cockpits with Starbase, TX plates |
| Automated testing | 189 core viewer checks, 30/60/120 fps motion tests, and 32-room luminance checks in headless Chromium (catching a partial-joystick stair snag and a one-way bathroom door) |
| Agent workflow | Reusable review, rendering, and optimization rules in [skills/](skills/) |

<details>
<summary>Run locally and repository layout</summary>

Needs Python 3, [uv](https://docs.astral.sh/uv/), and Node 20+ (only for `make optimize` or `make split`).

```sh
make glb      # download v1.3 house.glb (33.5 MB) to build/house.glb
make serve    # local preview with gzip + ETag at http://127.0.0.1:8080/
make test     # headless Chromium suite (motion, stairs, rooms, 226 openables, cistern, cars, touch, ladder)
```

```text
viewer/      plain-ES three.js + Rapier viewer and Playwright E2E tests
pipeline/    plan-as-code to IFC to GLB on a small sample floor plan
tools/web/   meshopt/WebP optimizer, staged splitter, 4G load profiler, visual diff
docs/        GLB contract, enforced viewer statechart, v1.3 screenshots
skills/      instructions the coding agents followed
site/        landing page
deploy/      static server (gzip + ETag) and systemd unit
```

</details>

## Limits and license

Not an engineered building: structure, plumbing, and wiring are placeholders, and automated checks verify geometry, clearances, exposure, and reachability only. Code is MIT ([LICENSE](LICENSE)); third-party CC BY 4.0 and CC0 models, textures, and HDRI sky are listed in [CREDITS.md](CREDITS.md).
