"""Cistern test, with real keys in headless Chromium against build/house.glb:

  uv run --no-project --python 3.12 --with playwright python viewer/test_cistern.py

1. In the central aisle between the two Teslas, looking at the closed hatch, the hint offers "Open cistern hatch";
2. E opens the hatch (172 deg flat onto the floor) and the cistern's 12 V LED lights turn on;
3. Holding W walks into the manhole, climbs down the stainless ladder and stands on the cistern floor (-2.2 m, HUD names
   "Cistern"), never sent back by the fall guard;
4. Facing the ladder and holding W climbs back up and steps out onto the garage floor;
5. Approaching from the street side too climbs down cleanly over the open 172 deg hatch and stands on the floor;
6. Looking at the open hatch, E closes it, the lights go off, and holding W over the closed hatch never starts a climb."""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from playwright.sync_api import sync_playwright  # noqa: E402
from test_viewer import serve  # noqa: E402

fails = []


def check(label, ok, got):
    print(f"{'PASS' if ok else 'FAIL'}  {label}: {got}")
    if not ok:
        fails.append(label)


def hold(page, key, until_js, limit=8.0):
    """Hold a real key until the page condition holds or the limit passes; returns the seconds held."""
    page.keyboard.down(key)
    t0 = time.time()
    try:
        page.wait_for_function(until_js, timeout=int(limit * 1000), polling=100)
    except Exception:  # noqa: BLE001
        pass
    page.keyboard.up(key)
    return time.time() - t0


srv = serve()
url = f"http://127.0.0.1:{srv.server_address[1]}/viewer/index.html?ao=0&render=0"
with sync_playwright() as pw:
    b = pw.chromium.launch(args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
    page = b.new_page(viewport={"width": 1000, "height": 700})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(url)
    page.wait_for_function("window.house && window.house.ready && window.houseInteract", timeout=900000)
    page.evaluate("window.house.send('enterWalk')")
    page.wait_for_function("window.house.state === 'walk'", timeout=60000)
    look_lid = """() => { window.house.place(3.41, 0.02, -5.85); window.house.setYaw(Math.PI); window.house.setPitch(-62 * Math.PI / 180); }"""
    page.evaluate(look_lid)
    page.wait_for_timeout(1500)
    hatch = "() => window.houseInteract.list().find((e) => e.kind === 'hatch')"
    h = page.evaluate(hatch)
    hint = page.evaluate("document.getElementById('interactHint')?.textContent || ''")
    check("1 a floor hatch exists and the hint offers to open it", bool(h) and "cistern hatch" in hint, f"hatch {h and h['name']}, hint '{hint}'")
    page.keyboard.press("KeyE")
    page.wait_for_function("window.houseInteract.settled", timeout=30000)
    h = page.evaluate(hatch) or {}
    lights = page.evaluate("window.house.partLights")
    check("2 E opens the hatch and the cistern lights come on", h.get("open") and lights and all(lt["intensity"] > 0 for lt in lights),
          f"open {h.get('open')}, lights {lights}")
    page.evaluate("window.house.setPitch(-0.17)")
    s = hold(page, "KeyW", "window.house.player.room === 'Cistern' && window.house.player.feet[1] < -2.1 && window.house.player.grounded", 25)
    p = page.evaluate("window.house.player")
    check("3 holding W climbs down into the cistern and stands on its floor", p["room"] == "Cistern" and p["feet"][1] < -2.1 and p["grounded"],
          f"{s:.1f} s, feet y {p['feet'][1]:.2f}, room {p['room']}, grounded {p['grounded']}")
    page.wait_for_timeout(800)
    p = page.evaluate("window.house.player")
    check("3b the fall guard leaves the player in the cistern", p["room"] == "Cistern", f"room {p['room']}, feet y {p['feet'][1]:.2f}")
    page.evaluate("window.house.setYaw(0); window.house.setPitch(0)")
    s = hold(page, "KeyW", "window.house.player.feet[1] > -0.05 && !window.house.player.climbing && window.house.player.room !== 'Cistern'", 25)
    p = page.evaluate("window.house.player")
    check("4 facing the ladder, holding W climbs up and steps out onto the garage floor", p["feet"][1] > -0.05 and p["room"] != "Cistern",
          f"{s:.1f} s, feet y {p['feet'][1]:.2f}, room {p['room']}")
    # Approaching from the street side too (open 172 deg hatch never blocks the aisle)
    page.evaluate("window.house.place(3.41, 0.02, -3.70); window.house.setYaw(0); window.house.setPitch(-0.3)")
    s = hold(page, "KeyW", "window.house.player.room === 'Cistern' && window.house.player.feet[1] < -2.1 && window.house.player.grounded", 25)
    p = page.evaluate("window.house.player")
    check("4b approaching from the street side climbs down into the cistern and stays on its floor",
          p["room"] == "Cistern" and p["feet"][1] < -2.1 and p["grounded"],
          f"{s:.1f} s, feet y {p['feet'][1]:.2f}, room {p['room']}, grounded {p['grounded']}")
    page.evaluate("window.house.setYaw(0); window.house.setPitch(0)")
    s = hold(page, "KeyW", "window.house.player.feet[1] > -0.05 && !window.house.player.climbing && window.house.player.room !== 'Cistern'", 25)
    page.evaluate(look_lid.replace("-62", "-30"))
    page.wait_for_timeout(1500)
    page.keyboard.press("KeyE")
    page.wait_for_function("window.houseInteract.settled", timeout=30000)
    h = page.evaluate(hatch) or {}
    lights = page.evaluate("window.house.partLights")
    page.evaluate("window.house.setPitch(-0.17)")
    page.keyboard.down("KeyW")
    climbed, low = False, 9.0
    for _ in range(20):
        page.wait_for_timeout(100)
        q = page.evaluate("window.house.player")
        climbed = climbed or q["climbing"]
        low = min(low, q["feet"][1])
    page.keyboard.up("KeyW")
    check("5 E closes the hatch, the lights go off, and walking over the closed hatch never climbs down",
          not h.get("open") and all(lt["intensity"] == 0 for lt in lights) and not climbed and low > -0.1,
          f"open {h.get('open')}, lights {[lt['intensity'] for lt in lights]}, climbed {climbed}, lowest feet {low:.2f}")
    check("no page errors", not errors, errors[:3] or "none")
    b.close()
srv.shutdown()
print("test_cistern:", "FAIL " + "; ".join(fails) if fails else "PASS")
sys.exit(1 if fails else 0)
