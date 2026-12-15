"""Generate the real Sunday Pilot Pack exports directly from baloo-build/dist/baloo-build.html."""
from pathlib import Path
import shutil
import zipfile
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
STUDIO = ROOT / "baloo-build" / "dist" / "baloo-build.html"
RENDERS = ROOT / "kubota-renders"
WELDS = ROOT / "kubota-weld-demo" / "images"
ROOMS = ROOT / "baloo-build" / "sample-rooms"
PACK = ROOT / "baloo-build" / "pilot-pack"


def main():
    PACK.mkdir(parents=True, exist_ok=True)
    # Copy standalone double-clickable studio right into the pilot pack for Bronwyn
    shutil.copy2(STUDIO, PACK / "baloo-build.html")

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True, args=["--enable-unsafe-swiftshader"])
        page = browser.new_page(viewport={"width": 1366, "height": 860})
        page.goto(STUDIO.as_uri(), wait_until="load")

        # --- Sample 1: 10-Angle Kubota Structural Weld Inspection Turntable ---
        ring_files = [str(RENDERS / f) for f in sorted(x.name for x in RENDERS.glob("0[1-8]-*.png"))]
        page.set_input_files("#pickRing", ring_files)
        page.wait_for_function("document.querySelectorAll('.filmstrip .thumb').length === 8")
        page.set_input_files("#pickTop", str(RENDERS / "09-top.png"))
        page.set_input_files("#pickBottom", str(RENDERS / "10-bottom.png"))
        page.wait_for_function("document.querySelectorAll('.filmstrip .thumb').length === 10")

        page.fill("#metaTitle", "Kubota KX080-4 Structural Weld Inspection")
        page.fill("#metaSubtitle", "10-angle photo turntable with 5x deep zoom and weld defect Spot-Check")
        page.select_option("#presetSelect", "lms-compact")

        # Pin 1 on Front-Right (index 1)
        page.locator(".filmstrip .thumb").nth(1).click()
        page.click("#btnPlacePin")
        box = page.locator('[data-el="frameImg"]').bounding_box()
        page.mouse.click(box["x"] + box["width"] * 0.42, box["y"] + box["height"] * 0.34)
        page.fill("#edTitle", "Boom-to-arm structural weld")
        page.fill("#edNotes", "Inspect the full perimeter of the boom-to-arm fillet weld for porosity, toe cracks, undercut, and heavy spatter before lifting.")
        weld_files = [str(WELDS / f) for f in sorted(x.name for x in WELDS.glob("weld-*.jpg"))]
        page.set_input_files("#pickEvidence", weld_files)
        page.wait_for_function("document.querySelectorAll('#evMiniList .ev-mini').length === 4")
        page.check("#edSpotToggle")
        page.fill("#edSpotPrompt", "Which weld image shows a longitudinal toe crack requiring immediate tag-out?")
        page.locator('#evMiniList input[type="checkbox"]').nth(1).check()

        # Pin 2 on Bottom view
        page.locator('[data-act="bottom"]').click()
        page.click("#btnPlacePin")
        box2 = page.locator('[data-el="frameImg"]').bounding_box()
        page.mouse.click(box2["x"] + box2["width"] * 0.50, box2["y"] + box2["height"] * 0.52)
        page.fill("#edTitle", "Undercarriage frame & track rollers")
        page.fill("#edNotes", "Check underside chassis welds, travel motor guards, and track tension from the bottom view.")
        page.set_input_files("#pickEvidence", [str(WELDS / "weld-03-undercut.jpg")])

        # Export all 4 deliverables for Sample 1
        saved = {}
        for fmt, out_name in (
            ("scorm-1.2", "kubota_weld_turntable_scorm12.zip"),
            ("ggpkg", "kubota_weld_turntable.ggpkg"),
            ("static-html", "kubota_weld_turntable.html"),
            ("baloo-project", "kubota_weld_turntable.baloo.zip"),
        ):
            with page.expect_download() as dl:
                page.click(f'[data-export="{fmt}"]')
            dest = PACK / out_name
            dl.value.save_as(str(dest))
            saved[fmt] = dest
            if dest.suffix in (".zip", ".ggpkg"):
                with zipfile.ZipFile(dest) as z:
                    assert z.testzip() is None
            print(f"Created {dest.name} ({dest.stat().st_size:,} bytes)")

        # --- Sample 2: Multi-Room 360° Workshop Tour + Pop-Out Reusable Turntable ---
        page.goto(STUDIO.as_uri(), wait_until="load")
        page.set_input_files("#pickRoom", [str(ROOMS / "aircraft_workshop_01.jpg"), str(ROOMS / "carpentry_shop_01.jpg")])
        page.wait_for_selector('[data-el="host3d"] canvas')
        page.wait_for_timeout(500)
        page.fill("#metaTitle", "WHS Industrial Workshop 360 Tour")
        page.fill("#metaSubtitle", "Two-room 360-degree inspection tour with pop-out reusable plant turntable")
        page.select_option("#presetSelect", "lms-compact")

        # Hotspot 1: Pop-Out Reusable Kubota Turntable (.baloo.zip)
        page.click("#btnPlacePin")
        rbox = page.locator('[data-el="host3d"] canvas').bounding_box()
        page.mouse.click(rbox["x"] + rbox["width"] * 0.42, rbox["y"] + rbox["height"] * 0.52)
        page.fill("#edTitle", "Inspect Plant Welds (10-Angle Turntable)")
        page.select_option("#edRoomAction", "object")
        page.set_input_files("#pickRoomGlb", str(saved["baloo-project"]))
        page.wait_for_timeout(500)

        # Hotspot 2: Walk to Carpentry Shop
        page.click("#btnPlacePin")
        page.mouse.click(rbox["x"] + rbox["width"] * 0.65, rbox["y"] + rbox["height"] * 0.50)
        page.fill("#edTitle", "Walk to Carpentry Workshop")
        page.select_option("#edRoomAction", "navigate")
        page.locator("#edTargetNode").select_option(index=1)

        for fmt, out_name in (
            ("scorm-1.2", "workshop_360_room_scorm12.zip"),
            ("ggpkg", "workshop_360_room.ggpkg"),
        ):
            with page.expect_download() as dl:
                page.click(f'[data-export="{fmt}"]')
            dest = PACK / out_name
            dl.value.save_as(str(dest))
            with zipfile.ZipFile(dest) as z:
                assert z.testzip() is None
            print(f"Created {dest.name} ({dest.stat().st_size:,} bytes)")

        browser.close()
        print("Sunday Pilot Pack complete!")


if __name__ == "__main__":
    main()
