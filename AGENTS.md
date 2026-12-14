# Repository Guidelines

## Herdr coordination

Use the Workplace Health and Safety Queensland Herdr tab at `C:\Users\dsuth\Documents\Consulting\Workplace Health and Safety Queensland`. Codex coordinates two persistent GPT-6.2 Sol workers. Keep **one operator per application** across sessions.

- **Sol | Blender - 3D modelling and GLB export** owns Blender, including scene queries, background scripts, modelling, cleanup and export.
- **Sol | ComfyUI - Image-to-3D generation** owns every local ComfyUI instance, including API calls, workflows, queue monitoring and output retrieval.

Use Consulting’s **WHS - Software Production** tab for software. Luna works from this project root and routes all Blender and ComfyUI requests through the coordinator. Keep briefs and handovers concise. Use Cursor and Gemini capacity for suitable tasks when available.

On startup, run `herdr pane list`. Match the project path, tab, labels and live conversations before sending work. Inherited pane IDs can point to another project. Check active jobs and recover existing sessions before replacing workers.

The coordinator sends each assignment through `herdr agent prompt` with inputs, output location and acceptance checks. Only the designated worker may operate its application. Route cross-tool work through the coordinator. Pass generated GLBs to Blender for cleanup. Preserve unsaved scenes and queued work.

Before transferring control, confirm the previous operator has stopped, record pending jobs and output paths, and obtain acknowledgement from the new owner. If ownership is unclear, pause that application's work. Stagger GPU-intensive jobs.

## Comparing 3D assets

Demonstrate AI creation of the forklift from specifications and images across all three trials. Keep source references and intermediate outputs for the walkthrough. Reuse suitable scenery after checking scale and permissions.

Give both workers the same reference material and target dimensions. Preserve each original GLB before cleanup. Record generation and cleanup times separately, file size, triangle count, dimensional accuracy and which parts can accept hotspots. Verify safety-critical geometry and hotspot text against the exact manufacturer's documentation and current WHS guidance before training use.

## Project files and review

Start with the [presentation index](bronwyn-whs-3d-presentation-pack/bronwyn-whs-3d-pack/README.md) and [build and verification guide](CONTRIBUTING.md). Record deliverables in both. Use Australian English and metric measurements. Edit Markdown first, match PDF filenames and check links, units and page breaks.

Record work in [PRODUCTION.md](PRODUCTION.md). Run `python tests/lesson_qa.py` and `python tests/rig_qa.py` before release. Publish only reviewed files under `site/whs/` in the Douglas Sutherland checkout. Verify GitHub Actions and the live release separately. Keep private records and [the meeting kit](Meeting-demo/START.html) local.
