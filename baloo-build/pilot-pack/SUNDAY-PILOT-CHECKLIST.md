# Baloo Build v1 — Sunday Pilot Test Checklist (WHS Queensland)

> **Date:** Sunday 20 December 2026  
> **Prepared for:** Bronwyn Fletcher (WHS Queensland)  
> **Zero software install · Zero runtime AI · Runs offline on locked-down DJAG laptops**

---

## What's in This Pilot Pack (`baloo-build/pilot-pack/`)

| File | What It Is | How to Test |
| :--- | :--- | :--- |
| **`baloo-build.html`** | Full **Baloo Build v1 Authoring Studio** (single offline HTML file) | Double-click in Edge or Chrome on your work laptop — no install, no internet needed |
| **`kubota_weld_turntable_scorm12.zip`** | 10-angle Photo Turntable + 5× deep zoom + 2 pins + 4 weld photos + Spot-Check | Upload as a **SCORM 1.2** activity in a Totara test course |
| **`workshop_360_room_scorm12.zip`** | 2-room 360° Workshop Tour + clickable pop-out 10-angle Turntable | Upload as a **SCORM 1.2** activity in a Totara test course |
| **`kubota_weld_turntable.ggpkg`** & **`workshop_360_room.ggpkg`** | Garden Gnome Package exports (`type: "object"` & `type: "panorama"`) | Drag into your IT-approved **Garden Gnome Package Viewer** |
| **`kubota_weld_turntable.html`** | Standalone Static HTML viewer | Double-click directly in Edge (or link from Totara as static reference) |
| **`kubota_weld_turntable.baloo.zip`** | Editable source project (full-resolution originals preserved) | Drag onto `baloo-build.html` to edit callouts, reorder angles, or re-export |

---

## Test 1 — Totara LMS Upload (SCORM 1.2 — 3 Minutes)
1. In a **Totara test course**, add a **SCORM package** activity and upload **`kubota_weld_turntable_scorm12.zip`** (do not unzip it).
2. Under **Appearance → Display package**, select **New window (simple)** (or *Current window* to test inline iframe sizing).
3. Launch as a test learner:
   - Drag to spin all 8 angles, test **Top** and **Bottom** views, and **scroll-wheel to zoom up to 5×**.
   - Click **Pin 1** (Boom weld) → view the 4 weld defect photos → complete the **Spot-Check** tab.
   - Click **Pin 2** (Undercarriage) → close the window.
4. Confirm Totara records **Status: Completed** and **Score: 100** (if the Spot-Check was answered correctly).
5. Repeat with **`workshop_360_room_scorm12.zip`** to verify 360° scroll-zoom, room-to-room walkaround, and the pop-out reusable Turntable!

*(Optional pre-Totara check without LMS access: upload either SCORM `.zip` to free **SCORM Cloud** at `cloud.scorm.com` or **Moodle Sandbox** at `sandbox.moodledemo.net`.)*

---

## Test 2 — Garden Gnome Package Viewer (10-Second Smoke Test)
1. Open your IT-approved **Garden Gnome Package Viewer** on Windows.
2. Drag **`kubota_weld_turntable.ggpkg`** into the viewer window (then try **`workshop_360_room.ggpkg`**).
3. Record **Pass / Fail**: does it open `index.html`, allow spinning/looking around, zooming in, and clicking callout pins?

---

## Test 3 — Hands-On Authoring on Your Work Laptop (5 Minutes)
1. Double-click **`baloo-build.html`** in Microsoft Edge (or visit `https://douglassutherland.com/whs/baloo-build.html`).
2. Try dragging **`kubota_weld_turntable.baloo.zip`** (or even the exported SCORM `.zip`!) straight onto the page to confirm lossless re-editing.
3. Click **+ Ring Photos** and drop 8+ of your own field photos (or **+ 360° Room Panorama Photo(s)** with a stitched Pano2VR equirectangular JPG).
4. Drag thumbnails to reorder, double-click a thumbnail label to rename, click **+ Place Callout Pin**, attach Good/Bad photos, switch to **Inspector Preview** (check the **Live SCORM 1.2 API Call Log**), and click **SCORM 1.2 `.zip`** to export your own package!
