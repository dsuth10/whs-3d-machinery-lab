# Project files and review

The [project library](https://douglassutherland.com/whs/) and [dashboard](https://douglassutherland.com/whs/production/) live in `site/whs/` in the neighbouring `Code Projects/douglassutherland.com` checkout. Run `python -m http.server 8751 --bind 127.0.0.1 --directory "../../Code Projects/douglassutherland.com/site"` here and check `/whs/` on localhost. Select all comparison models, rotate and reset, then check dashboard filters. Push scoped commits to main, check GitHub Actions and verify the live files on Hostinger.

Record assignments, decisions, retries, evidence and releases in [PRODUCTION.md](PRODUCTION.md). Use `python production.py add --help` for measured events. Export a reviewed snapshot with `python production.py export <folder>` and verify the counts and dashboard filters. Keep private logs out of public exports. [Decisions](decisions.json) follow Wayfinder round order.

The [calibration input](tests/input/notes.md), `tests/trellis/` run folders and `tests/review/` contain the local test evidence. Check [GPU options](gpu-options.md) before renting compute.

See [project terminology](CONTEXT.md) for the agreed workflow and [environment research](3d-environment-research.md) for the studio, warehouse, loading dock and construction yard.

Start with the [presentation pack index](bronwyn-whs-3d-presentation-pack/bronwyn-whs-3d-pack/README.md). Use the [machinery research pack](au-heavy-machinery-3d-whs-research-pack.md) for candidate specifications and hotspots. Retain hotspot IDs and source references. Check the caveats before using model-specific claims or images. Record new deliverable paths here and in the index.

See the [excavator dossier](best-documented-digger-3d-whs-dossier.md) and [published Kubota review](https://douglassutherland.com/whs/excavator.html). Use printed page 101 (PDF page 125) of the base KX080-4 manual for dimensions. Keep HS-01 to HS-18 separate from the original 41 proposals.

The editable lesson shell is [lesson-template.html](lesson-template.html). Its styles, scripts, JSON and GLBs live under the website’s `site/whs/`. The deployed `lesson.html` is generated from `lesson.js`, `workshop.js`, `spatial.js`, `author.js`, `tracking.js`, styles, packages and models. Set `ESBUILD` to an esbuild 0.28.2 executable if the local viewer toolchain is unavailable. Run `python offline_lesson.py web` after changing lesson inputs and before committing the resulting page. It embeds both models and the Three.js viewer.

Build the [excavator lesson](https://douglassutherland.com/whs/digger.html) with `python offline_lesson.py digger` from [the template](digger-template.html) and the website’s `digger.js`, `workshop.js`, `yard.js`, `joints.js`, Three.js module and `excavator.glb`. Rebuild the meeting kit after the page. Run `python tests/digger_qa.py` locally, then repeat with `--cpu`, `--offline` and `--live` separately. Confirm all seven anchors on the rendered model before approving any replacement GLB.

Run `python package_forklift.py` to validate the named GLBs and refresh the second lesson. Test with `python tests/lesson_qa.py`, adding `--toyota` for the 8FG25 or `--live` after deployment. Rebuild standalone copies with `python offline_lesson.py` and `python offline_lesson.py toyota`. Verify both with `--offline`. See [review checks](REVIEW.md) and [viewer research](pano2vr-evaluation.md).

Run `python tests/verify_comparisons.py` for GLB hashes and scale, and `python tests/rig_qa.py` for the [articulated study](tests/kubota/motion/notes.md). Regenerate the [evidence sheet](bronwyn-whs-3d-presentation-pack/bronwyn-whs-3d-pack/05-Evidence-and-limits.md) and [presenter guide](bronwyn-whs-3d-presentation-pack/bronwyn-whs-3d-pack/04-Meeting-walkthrough.md) with `python meeting_guide.py`, then run `python meeting_bundle.py` and `python tests/meeting_qa.py` to refresh and verify [the offline kit](Meeting-demo/START.html). Run `python tests/pack_qa.py` with PyMuPDF and Beautiful Soup to check internal references, PDF destinations, the archive, dashboard event IDs and review hashes. Keep [the ZIP](Meeting-demo.zip) local.

## Extended production and delivery

The [current motion rig](tests/kubota/motion/notes.md) replaces the folded export in the web lesson. The [motion record](tests/kubota/motion/motion.json) identifies sampled joint paths. The browser uses `yard.js`, `joints.js` and `digger.js` with the revised `excavator.glb`. Run `python tests/motion_qa.py` locally and repeat with `--offline`, `--cpu` and `--live`. The original [yard staging checks](tests/yard_qa.py) cover Luna’s handover only.

Run `python tests/author_qa.py` to exercise the loading dock, warehouse paths, headset fallback, media and portable editor exports. Run `python tests/headset_qa.py` to check simulated select, squeeze and exit events. This does not exercise headset hardware. Pass a trusted named GLB with embedded resources and a matching JSON package to `python build_machine.py package.json machine.glb fresh-folder`. Keep the eight forklift nodes in the same functional order, three fault scenarios and metre coordinates. Recheck fault marks, eye position and geometry on every variant. The receipt records source, mesh and page hashes.

See [course packaging and checks](Course-delivery/README.md) and [acceptance procedure](PILOT.md). Run `python review_sheet.py` for a fresh hash-linked register. Preserve existing registers. Keep these, test enrolments and course packages out of the public checkout.

Use Australian English and metric units. Edit Markdown first and keep matching PDF filenames. Open changed files, check headings, units, page breaks and links, and report checks and pending exports. Run `python tests/hotspot_qa.py` for WebGL, software rendering and blocked secondary requests, then `python tests/fallback_qa.py` for narrow keyboard checks. Start with the [current Blender motion file](tests/kubota/motion/Kubota-KX080-4-motion.blend). Keep the [original constraint study](tests/kubota/model/rigged-notes.md) and [native source notes](tests/kubota/model/native-notes.md) for comparison. Only the designated Blender worker operates Blender.

Run `python tests/documentation_qa.py` locally and repeat with `--live` to check all twelve pages. Use `python tests/verify_live.py` after Hostinger sync to compare the deployed files against the website checkout. If only the two JPEGs differ, inspect the dimensions and colour differences with `python tests/verify_live.py --allow-recompressed-jpeg`. This optional test allows a per-channel RMS difference below 5 on an 8-bit scale and reports each exception. The scripts run from this workspace using Python, NumPy, Pillow, Playwright with Edge, Markdown and ReportLab.

## Scroll presentation · 13 December 2026

Open the [local film and production timeline](Scroll-preview/index.html) directly in Edge. This preview is separate from the published library and the meeting ZIP. Keep the [editable equipment](tests/scroll-film/safety-assets.blend), [forklift shot](tests/scroll-film/scroll-film.blend), [equipment shot](tests/scroll-film/detail.blend), [export checks](tests/scroll-film/asset-checks.json) and [Blender source](tests/scroll-film/build_scroll_film.py) together. Route any Blender changes through its designated operator.

After each task, record a unique numbered event with production.py add. Keep measured processing time and human work in separate fields. Leave unknown durations empty. Review the descriptive text and filenames for privacy before rebuilding. Run python scroll_build.py to bundle the Three.js viewer, inspect the three GLBs, encode the 84, 64 and 144 frames at 24 fps with FFmpeg and include the reviewed production entries. It uses trimesh and the esbuild installation described above. Run python scroll_build.py --log for event-only updates with unchanged source assets. Keep the page, CSS and scripts alongside the generated files. Run python tests/scroll_qa.py and python tests/pack_qa.py. Refresh public and meeting snapshots together for each reviewed release.

Both build modes refresh the [portable preview](Scroll-preview.zip) and compare its 21 files with the local presentation. See [render timings](tests/scroll-film/notes.md) for the first two shots. The GLB dimensions describe the original objects, with scaled instances in the film.

### Kubota chapter

Use the [corrected animated scene](tests/kubota/corrected/kubota.blend), [bucket builder](tests/kubota/corrected/correct_bucket.py) and [motion source](tests/kubota/motion/notes.md). The third shot uses 144 frames at 24 fps from tests/kubota/corrected/kubota. The film starts this scene at frame 149. Movement labels in Scroll-preview/film.js use one-based numbers within this shot. The four stills come from frames 20, 43, 78 and 135.

The local lesson embeds the [GLB](tests/kubota/corrected/excavator.glb) from the [revised rig](tests/kubota/corrected/motion.blend). The [checked poses](tests/kubota/corrected/checks.json) use positive glTF Z for inward curl. Use printed page 101 of the [Kubota manual](https://cdn.bfldr.com/JXWPO0W5/as/jh2g9vvnrqm4vr43zg9h54/KX080-4-Operator-Manual-English#page=125) as a visual reference. Run python tests/bucket_qa.py to compare the five tooth paths and embedded model. Run python tests/digger_qa.py --preview and python tests/motion_qa.py --preview against the local server.

Run python tests/scroll_qa.py for direct file access or add --http for the local preview on port 8752. The optional --stage flag on scroll_build.py and tests/scroll_qa.py targets output/scroll-kubota. Copy the editable index.html, film.css and film.js there first when using a fresh staging directory.

### Opening range and next machines

Use [browser preset checks](tests/kubota/opening/browser-addendum.md) alongside the [initial sweep](tests/kubota/opening/notes.md). The [Teeth down preset](Scroll-preview/digger.html#teeth-down) sets Reach with −69° bucket offset. The floor check raises the boom when necessary. Preserve the +36° curl stop. See the [animation shortlist](machinery-animation-research.md) before choosing the next configuration.


### Cat 950 and the public film · 13 December 2026

Use the [source guide](Cat-950/README.md), [original technical specifications](Cat-950/references/Cat-950-Technical-Specifications.pdf) and [Blender source script](Cat-950/model/build_cat950.py). Ask Sol in the Blender pane to rebuild or change the scene. Keep the manufacturer files and working geometry local. Only the reviewed render and web export accompany the [interactive study](https://douglassutherland.com/whs/cat-950.html).

The website's digger scripts are the shared source. Run python scroll_build.py --lesson-only after lesson changes. Refresh the private review sheet if reviewed assets change. Export approved events with python production.py export "../../Code Projects/douglassutherland.com/site/whs/production", then run python scroll_build.py --log, python publish_film.py and python meeting_bundle.py. The [film publisher](publish_film.py) copies a fixed list of public assets and checks both histories. Preserve library.html for legacy anchors.

Use a range-capable server on 127.0.0.1 port 8753 with the website's site directory as root. Run python tests/scroll_qa.py --site, python tests/loader_qa.py, python tests/documentation_qa.py and the existing lesson, rig and pack checks. Verify the deployed files and repeat browser checks with --live after the GitHub Actions run.
