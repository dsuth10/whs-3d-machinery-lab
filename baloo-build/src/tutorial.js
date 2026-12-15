// Zero-dependency 7-Step Interactive Guided Tutorial for Baloo Build v1.
// Uses a non-blocking floating coach card + pulsing spotlight ring (.tour-highlight)
// so authors click the real live UI buttons and steps auto-advance on completion.

const STORAGE_KEY = "baloo_build_tour_v1_seen";

const STEPS = [
  {
    id: "import-rooms",
    title: "1. Import 2 CC0 360° Workshop Rooms",
    body: "Click the flashing <strong>+ 360° Room Photo(s)</strong> button, tick at least 2 Creative Commons workshops (e.g. Aircraft Workshop + Carpentry Workshop), and click <strong>Import Selected Room(s)</strong>.",
    target: () => document.getElementById("emptyPickRoom") || document.getElementById("btnPickRoom"),
    isDone: ctx => ctx.project.object.mode === "room360" && (ctx.project.object.roomNodes?.length || 0) >= 2
  },
  {
    id: "look-zoom",
    title: "2. Look Around 360° & Scroll-Zoom",
    body: "Drag inside the workshop to look around 360° and use your <strong>scroll wheel to zoom in</strong> on details (fixing Storyline's no-zoom limit). Click <strong>Next</strong> when you're ready to place hotspots.",
    target: () => document.getElementById("stageHost"),
    isDone: () => false // manual Next
  },
  {
    id: "link-rooms",
    title: "3. Connect Rooms with a Walkaround Hotspot",
    body: "Click <strong>+ Place Callout Pin</strong>, click a doorway in the room, then set <strong>360° Room Hotspot Action</strong> to <strong>Walk to Another 360° Room Node</strong> and choose the second workshop.",
    target: ctx => {
      const hasPins = ctx.project.pins.some(p => p.anchor?.room360);
      return hasPins && document.getElementById("edRoomAction")?.offsetParent
        ? document.getElementById("edRoomAction")
        : document.getElementById("btnPlacePin");
    },
    isDone: ctx => ctx.project.pins.some(p => p.roomAction === "navigate")
  },
  {
    id: "add-evidence",
    title: "4. Add a Reference Photo Hotspot",
    body: "Click <strong>+ Place Callout Pin</strong>, click an equipment bay in the room, then click <strong>+ Sample Welds</strong> in the Pin Editor to attach 4 macro weld defect reference photos in one click.",
    target: ctx => {
      const sel = ctx.getSelectedPin();
      if (sel && sel.roomAction === "callout" && !sel.evidence.length && document.getElementById("btnSampleWelds")?.offsetParent) {
        return document.getElementById("btnSampleWelds");
      }
      return document.getElementById("btnPlacePin");
    },
    isDone: ctx => ctx.project.pins.some(p => (p.roomAction || "callout") === "callout" && (p.evidence?.length || 0) > 0)
  },
  {
    id: "embed-3d",
    title: "5. Embed a 3D .glb with Its Own Inner Hotspots",
    body: "Place one more pin on the floor, set Action to <strong>Pop-Out Reusable Object</strong>, click <strong>Attach .baloo.zip / .glb</strong>, and choose <strong>Kubota KX080-4 (Pre-Pinned 3D)</strong> — it comes with inner 3D boom-weld hotspots ready to inspect!",
    target: ctx => {
      const sel = ctx.getSelectedPin();
      if (sel && sel.roomAction === "object" && document.getElementById("btnAttachRoomGlb")?.offsetParent) {
        return document.getElementById("btnAttachRoomGlb");
      }
      if (sel && !sel.embeddedProject && !sel.embeddedGlbAssetId && sel.roomAction !== "navigate" && !sel.evidence.length && document.getElementById("edRoomAction")?.offsetParent) {
        return document.getElementById("edRoomAction");
      }
      return document.getElementById("btnPlacePin");
    },
    isDone: ctx => ctx.project.pins.some(p => p.roomAction === "object" && (p.embeddedProject || p.embeddedGlbAssetId))
  },
  {
    id: "preview-inspector",
    title: "6. Test as a WHS Inspector",
    body: "Click <strong>Inspector Preview</strong> in the top bar! Walk between rooms, click your 3D Kubota hotspot to orbit & click its inner 3D boom-weld pin, and expand <strong>Live SCORM 1.2 API Call Log</strong>.",
    target: () => document.getElementById("btnModeViewer"),
    isDone: ctx => ctx.getMode() === "viewer"
  },
  {
    id: "export-scorm",
    title: "7. Export for Totara LMS or Garden Gnome",
    body: "Switch back to <strong>Studio (Author)</strong> and click <strong>SCORM 1.2 .zip</strong> (uploads straight into Totara LMS) or <strong>Garden Gnome .ggpkg</strong>. You can drag any exported file back here later to keep editing!",
    target: ctx => (ctx.getMode() === "viewer" ? document.getElementById("btnModeAuthor") : document.querySelector('[data-export="scorm-1.2"]')),
    isDone: () => false
  }
];

export function createTutorial(ctx) {
  let active = false;
  let stepIdx = 0;
  let highlightedEl = null;

  const card = document.createElement("aside");
  card.id = "tourCard";
  card.className = "tour-card";
  card.setAttribute("aria-live", "polite");
  document.body.appendChild(card);

  function clearHighlight() {
    if (highlightedEl) {
      highlightedEl.classList.remove("tour-highlight");
      highlightedEl = null;
    }
  }

  function render() {
    clearHighlight();
    if (!active) {
      card.classList.remove("open");
      return;
    }
    const step = STEPS[stepIdx];
    const target = step.target(ctx);
    if (target) {
      target.classList.add("tour-highlight");
      highlightedEl = target;
    }
    card.classList.add("open");
    card.innerHTML = `
      <div class="tour-head">
        <span class="tour-step-pill">Guided Tour · Step ${stepIdx + 1} of ${STEPS.length}</span>
        <button type="button" class="tour-close" data-tour="close" title="Close tour">✕</button>
      </div>
      <h4>${step.title}</h4>
      <p>${step.body}</p>
      <div class="tour-actions">
        <button type="button" class="btn" data-tour="prev" ${stepIdx === 0 ? "disabled" : ""}>← Back</button>
        <div style="display:flex;gap:6px;">
          <button type="button" class="btn" data-tour="skip">Skip Tour</button>
          ${stepIdx < STEPS.length - 1
            ? `<button type="button" class="btn primary" data-tour="next">Next →</button>`
            : `<button type="button" class="btn good" data-tour="done">Finish ✓</button>`}
        </div>
      </div>
    `;
    card.querySelector('[data-tour="close"]')?.addEventListener("click", stop);
    card.querySelector('[data-tour="skip"]')?.addEventListener("click", stop);
    card.querySelector('[data-tour="done"]')?.addEventListener("click", stop);
    card.querySelector('[data-tour="prev"]')?.addEventListener("click", () => {
      if (stepIdx > 0) { stepIdx--; render(); }
    });
    card.querySelector('[data-tour="next"]')?.addEventListener("click", () => {
      if (stepIdx < STEPS.length - 1) { stepIdx++; render(); }
    });
  }

  function start(resetToFirst = true) {
    active = true;
    if (resetToFirst) stepIdx = 0;
    render();
  }

  function stop() {
    active = false;
    clearHighlight();
    card.classList.remove("open");
    try { localStorage.setItem(STORAGE_KEY, "1"); } catch { /* ignore */ }
  }

  function checkAutoAdvance() {
    if (!active) return;
    let advanced = false;
    while (stepIdx < STEPS.length - 1 && STEPS[stepIdx].isDone(ctx)) {
      stepIdx++;
      advanced = true;
    }
    if (advanced || active) render();
  }

  function maybeAutoStart() {
    // Only auto-start on hosted HTTP(S) first visit so offline file:// QA stays clean unless user clicks Guided Tour
    if (window.location.protocol === "file:") return;
    let seen = false;
    try { seen = localStorage.getItem(STORAGE_KEY) === "1"; } catch { seen = false; }
    if (!seen) start(true);
  }

  return { start, stop, checkAutoAdvance, maybeAutoStart, isActive: () => active };
}
