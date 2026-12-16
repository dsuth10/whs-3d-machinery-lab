"""End-to-end Playwright QA for Baloo Build v1 (file:// boot, 5 exports, SCORM 1.2 mock, xAPI offline, .ggpkg, round-trip reopen, 3D .glb)."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json
import tempfile
import threading
import xml.etree.ElementTree as ET
import zipfile

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
STUDIO_HTML = ROOT / "baloo-build" / "dist" / "baloo-build.html"
RENDERS = ROOT / "kubota-renders"
WELDS = ROOT / "kubota-weld-demo" / "images"
GLB_PATH = ROOT / "kubota-weld-demo" / "excavator.glb"


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def start_server(directory: Path):
    srv = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=str(directory)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_port}/"


def verify_scorm_runtime(browser, scorm_zip: Path, reject_commit: bool = False):
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        sco_dir = tmp_path / "sco"
        sco_dir.mkdir()
        with zipfile.ZipFile(scorm_zip) as z:
            assert z.testzip() is None, "Corrupt SCORM ZIP"
            names = z.namelist()
            assert "imsmanifest.xml" in names
            assert "index.html" in names
            assert "baloo/project.json" in names
            manifest = ET.fromstring(z.read("imsmanifest.xml"))
            res = manifest.find(".//{*}resource[@href='index.html']")
            assert res is not None, "Missing resource href=index.html"
            z.extractall(sco_dir)

        host_html = f"""<!doctype html><html><body>
        <iframe id="sco" src="sco/index.html" style="width:1200px;height:820px;border:0"></iframe>
        <script>
          window.__scormLog = {{ init: false, commit: 0, finish: false, data: {{}} }};
          window.API = {{
            LMSInitialize() {{ window.__scormLog.init = true; return "true"; }},
            LMSSetValue(k, v) {{ window.__scormLog.data[k] = String(v); return "true"; }},
            LMSGetValue(k) {{ return window.__scormLog.data[k] || ""; }},
            LMSCommit() {{ window.__scormLog.commit++; return "{ 'false' if reject_commit else 'true' }"; }},
            LMSFinish() {{ window.__scormLog.finish = true; return "true"; }},
            LMSGetLastError() {{ return "0"; }}
          }};
        </script></body></html>"""
        (tmp_path / "host.html").write_text(host_html, encoding="utf-8")
        srv, base = start_server(tmp_path)
        try:
            page = browser.new_page(viewport={"width": 1280, "height": 860})
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            page.goto(base + "host.html", wait_until="networkidle")
            frame = page.frame_locator("#sco")
            frame.locator("#viewer-pins .pin-card").first.click()
            frame.locator('[data-act="tabSpot"]').click()
            # Select second option (weld-02-crack)
            frame.locator('[data-ev]').nth(1).click()
            frame.locator('[data-spot="submit"]').click()

            if reject_commit:
                notice = frame.locator('[data-el="noticeText"]').text_content()
                assert "did not confirm" in (notice or "").lower(), f"Expected reject notice, got: {notice}"
            else:
                log = page.evaluate("window.__scormLog")
                assert log["init"] is True
                assert log["data"].get("cmi.core.lesson_status") == "completed", log
                assert log["data"].get("cmi.core.score.min") == "0", log
                assert log["data"].get("cmi.core.score.max") == "100", log
                assert log["data"].get("cmi.core.score.raw") == "100", log
                assert log["commit"] >= 2, log

            # Trigger unload -> LMSFinish
            page.evaluate("document.getElementById('sco').src = 'about:blank'")
            page.wait_for_timeout(250)
            log_end = page.evaluate("window.__scormLog")
            assert log_end["finish"] is True, log_end
            assert not errs, errs
            page.close()
        finally:
            srv.shutdown()


def main():
    assert STUDIO_HTML.is_file(), f"Missing {STUDIO_HTML}"
    with tempfile.TemporaryDirectory() as out_tmp, sync_playwright() as p:
        out_dir = Path(out_tmp)
        browser = p.chromium.launch(channel="msedge", headless=True, args=["--enable-unsafe-swiftshader"])
        page = browser.new_page(viewport={"width": 1366, "height": 860})
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))

        # 1. Boot directly via file:/// (zero HTTP server!)
        page.goto(STUDIO_HTML.as_uri(), wait_until="load")
        assert "Baloo Build" in page.title()

        # 2. Import 8 ring photos + Top + Bottom
        ring_files = [str(RENDERS / f) for f in sorted(x.name for x in RENDERS.glob("0[1-8]-*.png"))]
        page.set_input_files("#pickRing", ring_files)
        page.wait_for_function("document.querySelectorAll('.filmstrip .thumb').length === 8")
        page.set_input_files("#pickTop", str(RENDERS / "09-top.png"))
        page.set_input_files("#pickBottom", str(RENDERS / "10-bottom.png"))
        page.wait_for_function("document.querySelectorAll('.filmstrip .thumb').length === 10")

        # 3. Set title, place a Callout Pin, attach 4 weld photos, enable Spot-Check
        page.fill("#metaTitle", "Kubota KX080-4 Weld Inspection")
        page.click("#btnPlacePin")
        box = page.locator('[data-el="frameImg"]').bounding_box()
        page.mouse.click(box["x"] + box["width"] * 0.45, box["y"] + box["height"] * 0.40)
        page.wait_for_function("document.querySelectorAll('#pinList .pin-card').length === 1")

        weld_files = [str(WELDS / f) for f in sorted(x.name for x in WELDS.glob("weld-*.jpg"))]
        page.set_input_files("#pickEvidence", weld_files)
        page.wait_for_function("document.querySelectorAll('#evMiniList .ev-mini').length === 4")
        page.check("#edSpotToggle")
        page.locator('#evMiniList input[type="checkbox"]').nth(1).check()

        # 4. Export all 5 formats by clicking the real UI export buttons
        page.select_option("#presetSelect", "lms-compact")
        exported = {}
        for fmt in ("scorm-1.2", "xapi", "static-html", "ggpkg", "baloo-project"):
            with page.expect_download() as dl_info:
                page.click(f'[data-export="{fmt}"]')
            dl = dl_info.value
            fp = out_dir / dl.suggested_filename
            dl.save_as(str(fp))
            exported[fmt] = fp
            print(f"Exported {fmt:14s} -> {fp.name} ({fp.stat().st_size:,} bytes)")

        # 5. Validate SCORM 1.2 (happy path + rejected commit)
        verify_scorm_runtime(browser, exported["scorm-1.2"], reject_commit=False)
        verify_scorm_runtime(browser, exported["scorm-1.2"], reject_commit=True)
        print("SCORM 1.2 runtime (normal + rejected commit) PASSED")

        # 6. Validate xAPI .zip structure & offline launch
        with zipfile.ZipFile(exported["xapi"]) as z:
            assert z.testzip() is None
            assert "tincan.xml" in z.namelist()
            tc = ET.fromstring(z.read("tincan.xml"))
            assert tc.find(".//{*}launch") is not None
            xdir = out_dir / "xapi_out"
            z.extractall(xdir)
        srv, xbase = start_server(xdir)
        try:
            xp = browser.new_page(viewport={"width": 1200, "height": 800})
            xerrs = []
            xp.on("pageerror", lambda e: xerrs.append(str(e)))
            xp.goto(xbase + "index.html", wait_until="networkidle")
            notice = xp.locator('[data-el="noticeText"]').text_content()
            assert "offline" in (notice or "").lower(), f"Expected offline xAPI notice, got: {notice}"
            assert not xerrs, xerrs
            xp.close()
        finally:
            srv.shutdown()
        print("xAPI .zip structure & offline fallback PASSED")

        # 7. Validate Standalone Static HTML opened directly via file:///
        sp = browser.new_page(viewport={"width": 1200, "height": 800})
        serrs = []
        sp.on("pageerror", lambda e: serrs.append(str(e)))
        sp.goto(exported["static-html"].as_uri(), wait_until="load")
        sp.wait_for_function('document.querySelector(\'[data-el="frameImg"]\').naturalWidth > 0')
        sp.locator("#viewer-pins .pin-card").first.click()
        assert sp.locator('[data-el="modalBackdrop"].open').count() == 1
        assert not serrs, serrs
        sp.close()
        print("Standalone Static HTML on file:// PASSED")

        # 8. Validate Garden Gnome .ggpkg flat-root structure & gginfo.json
        with zipfile.ZipFile(exported["ggpkg"]) as z:
            assert z.testzip() is None
            names = z.namelist()
            assert "index.html" in names and "gginfo.json" in names and "preview.jpg" in names and "baloo/project.json" in names
            gg = json.loads(z.read("gginfo.json"))
            assert gg["version"] == 1 and gg["type"] == "object" and gg["preview"]["img"] == "preview.jpg"
            assert z.read("preview.jpg")[:2] == b"\xff\xd8", "preview.jpg is not valid JPEG"
        print("Garden Gnome .ggpkg manifest & preview.jpg PASSED")

        # 9. Validate Universal Drag-to-Reopen via real #pickReopen file input
        for fmt, expect_from in (("baloo-project", "project"), ("scorm-1.2", "delivery"), ("static-html", "delivery")):
            fp = exported[fmt]
            page.set_input_files("#pickReopen", str(fp))
            page.wait_for_function(
                f"window.__BALOO_QA__.getProject().exportedFrom === '{expect_from}' && window.__BALOO_QA__.getProject().pins.length === 1"
            )
            banner_vis = page.locator("#deliveryNotice.show").count() == 1
            assert banner_vis == (expect_from == "delivery"), (fmt, banner_vis)
        print("Universal round-trip reopen (.baloo.zip, SCORM .zip, Static HTML) PASSED")

        # 10. Validate 3D .glb import + raycast surface pinning + 3D SCORM export
        page.set_input_files("#pickGlb", str(GLB_PATH))
        page.wait_for_selector('[data-el="host3d"] canvas')
        page.wait_for_timeout(600)
        page.click("#btnPlacePin")
        cbox = page.locator('[data-el="host3d"] canvas').bounding_box()
        page.mouse.click(cbox["x"] + cbox["width"] * 0.5, cbox["y"] + cbox["height"] * 0.5)
        page.wait_for_timeout(300)
        proj3d = page.evaluate("window.__BALOO_QA__.getProject()")
        assert proj3d["object"]["mode"] == "glb"
        pins3d = [pin for pin in proj3d["pins"] if pin["anchor"].get("point3d")]
        assert len(pins3d) >= 1, f"Expected 3D raycast pin, got: {proj3d['pins']}"
        with page.expect_download() as dl3d_info:
            page.click('[data-export="scorm-1.2"]')
        dl3d = dl3d_info.value
        fp3d = out_dir / ("3d_" + dl3d.suggested_filename)
        dl3d.save_as(str(fp3d))
        with zipfile.ZipFile(fp3d) as z:
            assert z.testzip() is None
            assert any(n.endswith(".glb") for n in z.namelist())
        print(f"3D .glb raycast pinning & SCORM export PASSED ({fp3d.stat().st_size:,} bytes)")

        # 11. Validate Stage 1 Multi-Node 360° Panorama Room + Nested 3D .glb Hotspot Authoring + Return to Room + .ggpkg panorama
        page.set_input_files("#pickRoom", [str(RENDERS / "01-front.png"), str(RENDERS / "05-rear.png")])
        page.wait_for_selector('[data-el="host3d"] canvas')
        page.wait_for_timeout(400)
        page.click("#btnPlacePin")
        rbox = page.locator('[data-el="host3d"] canvas').bounding_box()
        page.mouse.click(rbox["x"] + rbox["width"] * 0.5, rbox["y"] + rbox["height"] * 0.5)
        page.wait_for_timeout(200)
        page.select_option("#edRoomAction", "object")
        page.set_input_files("#pickRoomGlb", str(GLB_PATH))
        page.wait_for_selector("#nestedEditBar.show")
        page.wait_for_timeout(600)
        assert page.evaluate("window.__BALOO_QA__.getEditDepth()") == 1
        assert page.evaluate("window.__BALOO_QA__.getProject().object.mode") == "glb"

        # Place an inner 3D Callout Pin directly on the attached .glb while inside Nested Editor
        page.click("#btnPlacePin")
        nbox = page.locator('[data-el="host3d"] canvas').bounding_box()
        page.mouse.click(nbox["x"] + nbox["width"] * 0.5, nbox["y"] + nbox["height"] * 0.5)
        page.wait_for_timeout(300)
        sub_proj = page.evaluate("window.__BALOO_QA__.getProject()")
        assert len(sub_proj["pins"]) == 1, sub_proj["pins"]

        # Export the annotated 3D object as a standalone reusable .baloo.zip
        with page.expect_download() as dl_reusable:
            page.click("#btnSaveReusableObj")
        fp_reusable = out_dir / ("reusable_" + dl_reusable.value.suggested_filename)
        dl_reusable.value.save_as(str(fp_reusable))
        with zipfile.ZipFile(fp_reusable) as z:
            assert z.testzip() is None
            assert any(n.endswith(".glb") for n in z.namelist())

        # Click "← Save & Back to 360° Room" and confirm parent 360° room is restored with the inner pin saved
        page.click("#btnBackToParent")
        page.wait_for_timeout(400)
        assert page.evaluate("window.__BALOO_QA__.getEditDepth()") == 0
        proj_room = page.evaluate("window.__BALOO_QA__.getProject()")
        assert proj_room["object"]["mode"] == "room360"
        assert len(proj_room["object"]["roomNodes"]) == 2
        room_pins = [pin for pin in proj_room["pins"] if pin["anchor"].get("room360")]
        assert len(room_pins) >= 1 and room_pins[-1].get("embeddedProject"), room_pins
        assert len(room_pins[-1]["embeddedProject"]["pins"]) == 1, room_pins[-1]["embeddedProject"]["pins"]

        with page.expect_download() as dl_room_gg:
            page.click('[data-export="ggpkg"]')
        fp_room_gg = out_dir / ("room_" + dl_room_gg.value.suggested_filename)
        dl_room_gg.value.save_as(str(fp_room_gg))
        with zipfile.ZipFile(fp_room_gg) as z:
            assert z.testzip() is None
            gg_room = json.loads(z.read("gginfo.json"))
            assert gg_room["type"] == "panorama", gg_room
            assert any(n.endswith(".glb") for n in z.namelist())
        print(f"360° Room + Nested 3D .glb Hotspot Authoring & Back-to-Room + .ggpkg PASSED ({fp_room_gg.stat().st_size:,} bytes)")

        # 12. Validate 360° Room -> Pop-Out Reusable .baloo.zip Photo Turntable + Live SCORM Log
        page.set_input_files("#pickRoomGlb", str(exported["baloo-project"]))
        page.wait_for_timeout(400)
        proj_room2 = page.evaluate("window.__BALOO_QA__.getProject()")
        emb_pins = [pin for pin in proj_room2["pins"] if pin.get("embeddedProject")]
        assert len(emb_pins) >= 1 and emb_pins[-1]["embeddedProject"]["object"]["mode"] == "turntable", emb_pins
        with page.expect_download() as dl_room_scorm:
            page.click('[data-export="scorm-1.2"]')
        fp_room_scorm = out_dir / ("room_turntable_" + dl_room_scorm.value.suggested_filename)
        dl_room_scorm.value.save_as(str(fp_room_scorm))
        with zipfile.ZipFile(fp_room_scorm) as z:
            assert z.testzip() is None
            assert len([n for n in z.namelist() if n.startswith("assets/sub_")]) >= 10
        page.click("#btnModeViewer")
        page.locator("details summary").click()
        page.click("#btnSimFinish")
        log_txt = page.locator("#scormLogPre").text_content() or ""
        assert "LMSInitialize" in log_txt and "LMSFinish" in log_txt, log_txt
        print(f"360° Room + Reusable .baloo.zip Turntable Pop-Out & Live SCORM Log PASSED ({fp_room_scorm.stat().st_size:,} bytes)")

        assert not errs, errs
        browser.close()
        print("ALL BALOO BUILD v1 QA CHECKS PASSED!")


if __name__ == "__main__":
    main()
