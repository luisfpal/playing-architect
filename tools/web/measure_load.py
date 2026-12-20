"""Measure load time on an emulated phone link (CDP network + CPU throttling) in the real viewer.

  uv run --no-project --python 3.12 --with playwright python tools/web/measure_load.py [MBPS] [GLB_URL_PATH ...]

Defaults: 15 Mbit/s down, 60 ms RTT, 4x CPU slowdown, ../build/split/house.glb.
Prints per GLB: first paint of the loading screen, JS ready, scene walkable (house.ready), and when staged cars finish loading."""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "viewer"))
from playwright.sync_api import sync_playwright  # noqa: E402
from test_viewer import serve  # noqa: E402

MBPS, RTT, CPU = float(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].replace(".", "").isdigit() else 15.0, 60, 4
glbs = [a for a in sys.argv[1:] if not a.replace(".", "").isdigit()] or ["../build/split/house.glb"]
srv = serve()
base = f"http://127.0.0.1:{srv.server_address[1]}/viewer/index.html"
with sync_playwright() as pw:
    b = pw.chromium.launch(args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
    for glb in glbs:
        ctx = b.new_context(viewport={"width": 412, "height": 915}, device_scale_factor=2)
        page = ctx.new_page()
        cdp = ctx.new_cdp_session(page)
        cdp.send("Network.enable")
        cdp.send("Network.setCacheDisabled", {"cacheDisabled": True})
        cdp.send("Network.emulateNetworkConditions", {"offline": False, "latency": RTT, "downloadThroughput": MBPS * 1e6 / 8,
                                                      "uploadThroughput": 5e6 / 8})
        cdp.send("Emulation.setCPUThrottlingRate", {"rate": CPU})
        t0 = time.time()
        page.goto(f"{base}?glb={glb}", wait_until="commit")
        page.wait_for_function("document.getElementById('loading') && getComputedStyle(document.getElementById('loading')).display !== 'none'", timeout=120000,
                               polling=50)
        t_screen = time.time() - t0
        page.wait_for_function("!!window.house", timeout=300000, polling=100)
        t_js = time.time() - t0
        page.wait_for_function("window.house && window.house.ready", timeout=900000, polling=200)
        t_ready = time.time() - t0
        res = page.evaluate("""() => performance.getEntriesByType('resource').filter(r => /\\.glb/.test(r.name))
            .map(r => ({name: r.name.split('/').pop(), end: r.responseEnd / 1000, kb: Math.round(r.encodedBodySize / 1024)}))""")
        late = None
        try:
            page.wait_for_function("window.house.info && window.house.info.stages && window.house.info.stages.every(s => s.done)", timeout=600000,
                                   polling=250)
            late = time.time() - t0
        except Exception:  # noqa: BLE001
            pass
        info = page.evaluate("window.house.info")
        row = {"glb": glb, "link_mbps": MBPS, "cpu_slowdown": CPU, "loading_screen_s": round(t_screen, 1), "js_ready_s": round(t_js, 1), "walkable_s": round(t_ready, 1),
               "everything_s": round(late, 1) if late else None, "downloads": res, "triangles": info.get("triangles"),
               "stages": info.get("stages")}
        print(json.dumps(row, indent=1))
        ctx.close()
    b.close()
srv.shutdown()
