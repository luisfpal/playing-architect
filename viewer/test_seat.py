"""Vehicle seating test, with real keys in headless Chromium against build/house.glb:

  uv run --no-project --python 3.12 --with playwright python viewer/test_seat.py

For each parked Tesla (Model 3 and Cybertruck): standing at its driver's door and looking at it, the hint offers
"Get in <car>"; E seats the eye in the driver's seat (inside the cabin, behind the wheel) and mode is `seated`;
walking keys do not move it; E gets out and places the capsule on the garage floor beside the door, free to walk."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from playwright.sync_api import sync_playwright  # noqa: E402
from test_viewer import serve  # noqa: E402

fails = []


def check(label, ok, got):
    print(f"{'PASS' if ok else 'FAIL'}  {label}: {got}")
    if not ok:
        fails.append(label)


# Standing spot (glTF x, z) and yaw facing each car's driver door (both cars face the street +Z, so driver side is +X:
# Model 3 from the central aisle, Cybertruck from the east garage aisle).
DOORS = {
    "Tesla Model 3": ((3.35, -2.75), 3.14159 / 2, (1.05, 1.28)),
    "Tesla Cybertruck": ((6.35, -2.72), 3.14159 / 2, (1.22, 1.46)),
}
srv = serve()
with sync_playwright() as pw:
    b = pw.chromium.launch(args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
    page = b.new_page(viewport={"width": 1000, "height": 700})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(f"http://127.0.0.1:{srv.server_address[1]}/viewer/index.html?ao=0&render=0")
    page.wait_for_function("window.house && window.house.ready && window.houseInteract && window.houseInteract.vehicles.length === 2", timeout=900000)
    page.evaluate("window.house.send('enterWalk')")
    for label, ((x, z), yaw, (y_lo, y_hi)) in DOORS.items():
        page.evaluate(f"(() => {{ window.house.place({x}, 0.02, {z}); window.house.setYaw({yaw}); window.house.setPitch(-0.15); }})()")
        page.wait_for_timeout(700)
        hint = page.evaluate("document.getElementById('interactHint')?.textContent || ''")
        check(f"{label}: at the driver's door the hint offers to get in", f"Get in {label}" in hint, f"hint '{hint}'")
        page.keyboard.press("KeyE")
        page.wait_for_timeout(500)
        st, s = page.evaluate("window.house.state"), page.evaluate("window.house.seat")
        key = "Cybertruck" if "Cybertruck" in label else "Model"
        box = next(t for t in page.evaluate("window.house.byRole('car')") if key in t["name"])
        inside = s and all(box["min"][i] < s["eye"][i] < box["max"][i] for i in (0, 2)) and y_lo < s["eye"][1] < y_hi
        check(f"{label}: E seats the eye in the driver's seat, inside the cabin", st == "seated" and s and s["label"] == label and inside,
              f"state {st}, seat {s}, body x {box['min'][0]:.2f}..{box['max'][0]:.2f} z {box['min'][2]:.2f}..{box['max'][2]:.2f}")
        page.keyboard.down("KeyW")
        page.wait_for_timeout(600)
        page.keyboard.up("KeyW")
        s2 = page.evaluate("window.house.seat")
        check(f"{label}: walking keys do not move a seated person", s2 and s2["eye"] == s["eye"], f"{s2 and s2['eye']}")
        page.keyboard.press("KeyE")
        page.wait_for_timeout(700)
        st, p = page.evaluate("window.house.state"), page.evaluate("window.house.player")
        out = not (box["min"][0] < p["feet"][0] < box["max"][0] and box["min"][2] < p["feet"][2] < box["max"][2])
        page.keyboard.down("KeyS")
        page.wait_for_timeout(500)
        page.keyboard.up("KeyS")
        q = page.evaluate("window.house.player")
        moved = abs(q["feet"][2] - p["feet"][2]) + abs(q["feet"][0] - p["feet"][0]) > 0.2
        check(f"{label}: E gets out beside the door, on the floor, free to walk", st == "walk" and out and abs(p["feet"][1]) < 0.1 and moved,
              f"state {st}, feet {[round(v, 2) for v in p['feet']]}, outside {out}, walked {moved}")
    check("no page errors", not errors, errors[:3] or "none")
    b.close()
srv.shutdown()
print("test_seat:", "FAIL " + "; ".join(fails) if fails else "PASS")
sys.exit(1 if fails else 0)
