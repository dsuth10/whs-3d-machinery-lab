# WHS 3D Website — Proposed Information Architecture & Navigation Plan

**Audited:** 14 December 2026 · **Scope:** All 15 pages under `site/whs/` (`https://douglassutherland.com/whs/`)

## 1. What our audit found (why it feels disorganised today)

An automated audit of all 15 HTML pages under `site/whs/` identified four root causes:

1. **All 71 external links & manufacturer PDFs open in the same tab** (`target="_blank"` is missing on 71 of 71 links across 10 pages—including all 5 Caterpillar PDF links on `cat-950.html`, 12 on `manufacturers.html`, 11 on `compute.html`, and 9 on `workshop.html`). Every click pulls the user off the site.
2. **9 of 15 pages have no top `<nav>` bar at all** (`lesson.html`, `toyota.html`, `excavator.html`, `machinery.html`, `workflow.html`, `environments.html`, `manufacturers.html`, `compute.html`, `delivery.html`).
3. **Inconsistent labels for the same destinations:** `index.html` is called *Scroll presentation* on some pages and *Machinery lab* on `digger.html`; `library.html` is called *Library*, *Model library*, and *Project library*.
4. **Two competing hubs & flat sibling pages:** `index.html` and `library.html` overlap in role, while interactive lessons, engineering comparisons, and background research documents sit side-by-side without clear grouping.

---

## 2. Proposed 4-Pillar Architecture (Flowchart)

Every page keeps its existing URL (zero broken links or QR codes) and gets **one consistent top navigation bar**:

> **WHS 3D** (`index.html`) · **Lessons** (`library.html#lessons`) · **Machines** (`library.html#machines`) · **Research & Delivery** (`library.html#research`) · **Production Log** (`production/`)

```mermaid
flowchart TD
    HOME["Overview & Showcase<br/>index.html<br/>(Scroll film + 4-pillar launch cards)"]

    NAV["Shared Top Nav Bar (on all 15 pages)<br/>Overview · Lessons · Machines · Research · Production"]

    HOME --- NAV

    NAV --> P1["1. Interactive Lessons<br/>(Learner-facing activities)"]
    NAV --> P2["2. Machine Studies & 3D<br/>(Engineering & SME review)"]
    NAV --> P3["3. Research & Delivery<br/>(Governance & L&D planning)"]
    NAV --> P4["4. Production Log<br/>production/index.html<br/>(89 events · 17 decisions · 5 trials)"]

    P1 --> L1["Generic Forklift Lesson<br/>lesson.html<br/>(Warehouse · Dock · Path Lab · Editor · WebXR)"]
    P1 --> L2["Toyota 8FG25 Lesson<br/>lesson.html?machine=toyota<br/>(Reused lesson shell)"]
    P1 --> L3["Kubota KX080-4 Lesson<br/>digger.html<br/>(4 joints · Yard · Sweep ring)"]

    P2 --> M1["Cat 950 Wheel Loader<br/>cat-950.html<br/>(9.8 s cycle · 5 tracked cylinders · Sliders)"]
    P2 --> M2["Genie GS-1932 Workshop<br/>workshop.html<br/>(3-stage live build · 7 candidates)"]
    P2 --> M3["Toyota 8FG25 Comparison<br/>toyota.html<br/>(Blender vs AI mesh)"]
    P2 --> M4["Kubota KX080-4 Comparison<br/>excavator.html<br/>(Single-photo AI vs Rig)"]
    P2 --> M5["Forklift 3-Way Comparison<br/>library.html#compare<br/>(Reference vs AI vs Hybrid)"]

    P3 --> R1["Authoring, LMS & WebXR<br/>delivery.html"]
    P3 --> R2["3D Production Workflow<br/>workflow.html"]
    P3 --> R3["Machinery Dossier<br/>machinery.html"]
    P3 --> R4["3D Environments<br/>environments.html"]
    P3 --> R5["Manufacturer Specs & CAD<br/>manufacturers.html"]
    P3 --> R6["Local vs Cloud Compute<br/>compute.html"]

    M1 -. "Opens in new tab ↗<br/>target=_blank rel=noopener" .-> EXT["External Manufacturer PDFs<br/>& Reference Links (71 total)<br/>Never leaves douglassutherland.com"]
    M2 -. "New tab ↗" .-> EXT
    M3 -. "New tab ↗" .-> EXT
    M4 -. "New tab ↗" .-> EXT
    P3 -. "New tab ↗" .-> EXT
    P4 -. "New tab ↗" .-> EXT
```

---

## 3. Concrete fixes to implement once approved

1. **Open all 71 external & PDF links in a new tab:** Add `target="_blank" rel="noopener noreferrer"` (and a consistent `↗` cue where missing) on every `https://` link across all 15 HTML pages so PDFs and manufacturer pages never take the user off the site.
2. **Unified sticky/top navigation bar across all 15 pages:** Replace the inconsistent per-page back links with one clean 5-item nav bar (`Overview`, `Lessons`, `Machines`, `Research`, `Production`) with `aria-current="page"` highlighting the active pillar—plus a subtle breadcrumb back to the pillar hub on subpages.
3. **Clear role split between `index.html` and `library.html`:**
   - `index.html` = **Executive / Stakeholder Showcase** (scroll film + 4-pillar quick launch + featured machines).
   - `library.html` = **Structured Directory** organised into three clear visual bands (`#lessons`, `#machines`, `#research`) plus the `#compare` 3-way viewer.
4. **Cross-link paired machine pages cleanly:**
   - `digger.html` ↔ `excavator.html` ("Switch to interactive lesson" / "Compare Blender vs AI mesh")
   - `lesson.html?machine=toyota` ↔ `toyota.html`
   - Keep all existing URLs and anchor fragments intact so every QR code, PDF link, and QA test (`tests/documentation_qa.py`, `tests/pack_qa.py`, `tests/loader_qa.py`, `tests/lesson_qa.py`, `tests/rig_qa.py`) continues to pass.
