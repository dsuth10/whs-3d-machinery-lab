// Baloo Build Inspector Viewer Runtime (Turntable + 5x Deep Zoom + 3D .glb Raycast & Occlusion + Spot-Check + SCORM/xAPI).
import { createTracker } from "./tracking.js";
import { base64ToUint8 } from "./media.js";

/**
 * Mounts the interactive Inspector Viewer into `rootEl`.
 * Works both standalone (exported SCORM/xAPI/HTML/.ggpkg) and inside the Authoring Studio.
 */
export function mountViewer(rootEl, {
  project,
  resolveAssetUrl,
  resolveAssetBytes,
  courseMode = "auto",
  threeLib = null,
  authorHooks = null
}) {
  const ui = {
    viewSlot: "ring", // "ring" | "top" | "bottom"
    ringIndex: 0,
    roomNodeId: project.object.roomNodes?.[0]?.id || null,
    zoom: 1,
    panX: 0,
    panY: 0,
    selectedPinId: project.pins[0]?.id || null,
    viewedPinIds: new Set(),
    spotAttempts: {},
    modalPinId: null,
    modalTab: "ref"
  };

  let noticeText = "";
  const tracker = createTracker(
    courseMode,
    `https://douglassutherland.com/whs/baloo-build/${slugify(project.meta.title)}`,
    project.meta.title,
    msg => { noticeText = msg; renderNotice(); }
  );

  rootEl.innerHTML = `
    <div class="notice-bar" data-el="notice"><span data-el="noticeText"></span></div>
    <div class="whs-banner">
      <div><strong data-el="bannerTitle"></strong><span data-el="bannerOrg"></span></div>
      <span data-el="bannerHint"></span>
    </div>
    <div class="viewport-wrap" data-el="viewport">
      <div class="hud-top-left">
        <div class="hud-chip">View: <b data-el="hudFrame">—</b></div>
        <div class="hud-chip" data-el="hudZoomChip">Zoom: <b data-el="hudZoom">1.0×</b> (<span data-el="hudGesture">Drag = Spin</span>)</div>
      </div>
      <div class="stage-transform" data-el="stageTransform">
        <div class="frame-box" data-el="frameBox">
          <img data-el="frameImg" alt="Inspection angle">
          <div data-el="pinLayer"></div>
        </div>
      </div>
      <div class="canvas-3d-host" data-el="host3d" style="display:none;"></div>
      <div class="pin-overlay-3d" data-el="pinLayer3d" style="display:none;"></div>
      <div class="hud-bottom" data-el="hudBottom">
        <button class="btn" type="button" data-act="prev">← Prev</button>
        <button class="btn" type="button" data-act="next">Next →</button>
        <button class="btn primary" type="button" data-act="ring">360° Ring</button>
        <button class="btn" type="button" data-act="top">Top</button>
        <button class="btn" type="button" data-act="bottom">Bottom</button>
        <button class="btn" type="button" data-act="zoomOut">−</button>
        <button class="btn" type="button" data-act="zoomIn">+</button>
        <button class="btn" type="button" data-act="reset">Reset 1×</button>
      </div>
    </div>
    <div class="filmstrip" data-el="filmstrip"></div>
    <div class="modal-backdrop" data-el="modalBackdrop">
      <div class="modal" role="dialog" aria-modal="true">
        <div class="modal-head">
          <div><h3 data-el="modalTitle"></h3><small data-el="modalSub" style="color:var(--muted);"></small></div>
          <button class="btn" type="button" data-act="closeModal">Close ✕</button>
        </div>
        <div class="modal-tabs">
          <button type="button" class="active" data-act="tabRef">Reference Evidence</button>
          <button type="button" data-act="tabSpot">Spot-Check</button>
        </div>
        <div class="modal-body" data-el="modalBody"></div>
      </div>
    </div>
    <div class="modal-backdrop" data-el="objModalBackdrop">
      <div class="modal" role="dialog" aria-modal="true" style="width:min(1060px,96vw);height:86dvh;">
        <div class="modal-head">
          <div><h3 data-el="objModalTitle">Reusable Object Inspector</h3><small style="color:var(--muted);">Inspect this object up close, then close to return to the room</small></div>
          <button class="btn" type="button" data-act="closeObjModal">Back to Room ✕</button>
        </div>
        <div style="flex:1;min-height:0;display:flex;flex-direction:column;" data-el="objModalHost"></div>
      </div>
    </div>
  `;

  const q = name => rootEl.querySelector(`[data-el="${name}"]`);
  const act = name => rootEl.querySelector(`[data-act="${name}"]`);
  const viewport = q("viewport");
  const stageTransform = q("stageTransform");
  const frameImg = q("frameImg");
  const pinLayer = q("pinLayer");
  const host3d = q("host3d");
  const pinLayer3d = q("pinLayer3d");

  let threeState = null;
  let roomState = null;
  let nestedObjViewer = null;

  function renderNotice() {
    const bar = q("notice");
    q("noticeText").textContent = noticeText;
    bar.classList.toggle("show", Boolean(noticeText));
  }

  function renderMeta() {
    q("bannerTitle").textContent = project.meta.title || "Untitled Inspection Object";
    q("bannerOrg").textContent = project.meta.organisation ? ` · ${project.meta.organisation}` : "";
    q("bannerHint").textContent = project.meta.instructions || "Drag to rotate, scroll to zoom, click numbered pins.";
  }

  function getCurrentFrame() {
    if (project.object.mode !== "turntable") return null;
    if (ui.viewSlot === "top" && project.object.topFrame) return project.object.topFrame;
    if (ui.viewSlot === "bottom" && project.object.bottomFrame) return project.object.bottomFrame;
    const frames = project.object.ringFrames || [];
    if (!frames.length) return null;
    ui.ringIndex = ((ui.ringIndex % frames.length) + frames.length) % frames.length;
    return frames[ui.ringIndex];
  }

  function applyTransform() {
    stageTransform.style.transform = `translate(${ui.panX}px, ${ui.panY}px) scale(${ui.zoom})`;
    q("hudZoom").textContent = ui.zoom.toFixed(1) + "×";
    q("hudGesture").textContent = ui.zoom > 1.02 ? "Drag = Pan" : "Drag = Spin";
  }

  function resetZoom() {
    ui.zoom = 1;
    ui.panX = 0;
    ui.panY = 0;
    applyTransform();
    if (threeState && threeState.defaultCam) {
      glideCamera(threeState.defaultCam.pos, threeState.defaultCam.target);
    }
  }

  function zoomBy(factor, clientX, clientY) {
    if (project.object.mode === "glb") return;
    const rect = viewport.getBoundingClientRect();
    const cx = clientX !== undefined ? clientX - rect.left : rect.width / 2;
    const cy = clientY !== undefined ? clientY - rect.top : rect.height / 2;
    const next = Math.min(5, Math.max(1, ui.zoom * factor));
    if (next === 1) { resetZoom(); return; }
    const ratio = next / ui.zoom;
    ui.panX = cx - (cx - ui.panX) * ratio;
    ui.panY = cy - (cy - ui.panY) * ratio;
    ui.zoom = next;
    applyTransform();
  }

  function renderTurntable() {
    stageTransform.style.display = "flex";
    host3d.style.display = "none";
    pinLayer3d.style.display = "none";
    q("hudZoomChip").style.display = "block";
    act("prev").style.display = "inline-flex";
    act("next").style.display = "inline-flex";
    act("ring").style.display = "inline-flex";
    act("top").style.display = project.object.topFrame ? "inline-flex" : "none";
    act("bottom").style.display = project.object.bottomFrame ? "inline-flex" : "none";
    act("zoomIn").style.display = "inline-flex";
    act("zoomOut").style.display = "inline-flex";
    q("filmstrip").style.display = "flex";

    const frame = getCurrentFrame();
    if (!frame) {
      frameImg.removeAttribute("src");
      q("hudFrame").textContent = "No photos loaded";
      pinLayer.innerHTML = "";
      return;
    }

    frameImg.src = resolveAssetUrl(frame.assetId);
    frameImg.alt = frame.label || frame.id;
    q("hudFrame").textContent = ui.viewSlot === "ring"
      ? `${frame.label} (${ui.ringIndex + 1} / ${project.object.ringFrames.length})`
      : `${frame.label} View`;

    act("ring").classList.toggle("primary", ui.viewSlot === "ring");
    act("top").classList.toggle("primary", ui.viewSlot === "top");
    act("bottom").classList.toggle("primary", ui.viewSlot === "bottom");

    renderPins2d(frame);
    renderFilmstrip(frame);
  }

  function renderPins2d(frame) {
    pinLayer.innerHTML = "";
    project.pins.forEach(pin => {
      const coord = pin.anchor?.frameCoords?.[frame.id];
      if (!coord) return;
      const el = document.createElement("button");
      el.type = "button";
      el.className = "pin" +
        (ui.viewedPinIds.has(pin.id) ? " viewed" : "") +
        (authorHooks && ui.selectedPinId === pin.id ? " selected" : "");
      el.style.left = (coord.x * 100) + "%";
      el.style.top = (coord.y * 100) + "%";
      el.innerHTML = `${pin.number}<span class="pin-label">${escapeHtml(pin.title)}</span>`;
      el.addEventListener("click", ev => {
        ev.stopPropagation();
        ui.selectedPinId = pin.id;
        if (authorHooks?.isAuthorMode?.()) {
          authorHooks.onSelectPin?.(pin.id);
        } else {
          openPinModal(pin.id);
        }
      });
      pinLayer.appendChild(el);
    });
  }

  function renderFilmstrip(currentFrame) {
    const strip = q("filmstrip");
    strip.innerHTML = "";
    const all = [
      ...(project.object.ringFrames || []).map((f, i) => ({ ...f, slot: "ring", idx: i })),
      ...(project.object.topFrame ? [{ ...project.object.topFrame, slot: "top", idx: -1 }] : []),
      ...(project.object.bottomFrame ? [{ ...project.object.bottomFrame, slot: "bottom", idx: -1 }] : [])
    ];
    all.forEach(f => {
      const pinCount = project.pins.filter(p => p.anchor?.frameCoords?.[f.id]).length;
      const d = document.createElement("div");
      d.className = "thumb" + (currentFrame && f.id === currentFrame.id ? " active" : "");
      d.innerHTML = `<img src="${resolveAssetUrl(f.assetId)}" alt="${escapeHtml(f.label)}"><span title="Double-click to rename">${escapeHtml(f.label)}</span>` +
        (pinCount ? `<div class="pin-dot">${pinCount}</div>` : "");
      if (authorHooks?.isAuthorMode?.() && f.slot === "ring") {
        d.draggable = true;
        d.addEventListener("dragstart", ev => {
          ev.dataTransfer.setData("text/baloo-frame-idx", String(f.idx));
          d.style.opacity = "0.45";
        });
        d.addEventListener("dragend", () => { d.style.opacity = ""; });
        d.addEventListener("dragover", ev => { ev.preventDefault(); d.style.borderColor = "var(--gold)"; });
        d.addEventListener("dragleave", () => { d.style.borderColor = ""; });
        d.addEventListener("drop", ev => {
          ev.preventDefault();
          d.style.borderColor = "";
          const fromIdx = Number(ev.dataTransfer.getData("text/baloo-frame-idx"));
          if (!Number.isNaN(fromIdx) && fromIdx !== f.idx) {
            authorHooks.onReorderFrame?.(fromIdx, f.idx);
          }
        });
        d.querySelector("span")?.addEventListener("dblclick", ev => {
          ev.stopPropagation();
          const next = window.prompt("Rename angle frame label:", f.label);
          if (next && next.trim()) authorHooks.onRenameFrame?.(f.id, next.trim());
        });
        const rm = document.createElement("button");
        rm.type = "button";
        rm.className = "rm-btn";
        rm.textContent = "×";
        rm.title = "Remove frame";
        rm.addEventListener("click", ev => {
          ev.stopPropagation();
          authorHooks.onRemoveFrame?.(f.id);
        });
        d.appendChild(rm);
      }
      d.addEventListener("click", () => {
        ui.viewSlot = f.slot;
        if (f.slot === "ring") ui.ringIndex = f.idx;
        resetZoom();
        render();
      });
      strip.appendChild(d);
    });
  }

  // --- 3D .glb Viewer + Raycast Surface Pinning + Back-Face/Ray Occlusion ---
  async function init3dMode() {
    stageTransform.style.display = "none";
    host3d.style.display = "block";
    pinLayer3d.style.display = "block";
    q("hudZoomChip").style.display = "none";
    q("filmstrip").style.display = "none";
    ["prev", "next", "ring", "top", "bottom", "zoomIn", "zoomOut"].forEach(k => { act(k).style.display = "none"; });
    q("hudFrame").textContent = "3D Object (Orbit & Scroll)";

    const T = threeLib || window.BALOO_THREE;
    if (!T || !project.object.glbAssetId) {
      host3d.innerHTML = `<div class="empty-stage"><p>3D runtime or .glb model unavailable.</p></div>`;
      return;
    }

    if (threeState && threeState.assetId === project.object.glbAssetId) {
      renderPins3dDom();
      return;
    }
    dispose3d();

    const w = host3d.clientWidth || 800;
    const h = host3d.clientHeight || 500;
    const scene = new T.Scene();
    const camera = new T.PerspectiveCamera(42, w / h, 0.05, 500);
    const renderer = new T.WebGLRenderer({ antialias: true, alpha: true });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.setSize(w, h);
    if (T.SRGBColorSpace) renderer.outputColorSpace = T.SRGBColorSpace;
    host3d.innerHTML = "";
    host3d.appendChild(renderer.domElement);

    renderer.domElement.addEventListener("webglcontextlost", ev => ev.preventDefault());

    scene.add(new T.HemisphereLight(0xf3f7ff, 0x263244, 1.35));
    const dir = new T.DirectionalLight(0xffffff, 1.5);
    dir.position.set(5, 9, 6);
    scene.add(dir);
    const back = new T.DirectionalLight(0x88bbee, 0.65);
    back.position.set(-6, 4, -5);
    scene.add(back);

    const controls = new T.OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.dampingFactor = 0.08;

    const bytes = await resolveAssetBytes(project.object.glbAssetId);
    const loader = new T.GLTFLoader();
    const gltf = await loader.parseAsync(bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength), "");
    const model = gltf.scene;
    scene.add(model);

    // Frame model
    const box = new T.Box3().setFromObject(model);
    const size = box.getSize(new T.Vector3());
    const center = box.getCenter(new T.Vector3());
    const radius = Math.max(size.length() * 0.5, 0.5);
    const defaultPos = [center.x + radius * 1.65, center.y + radius * 0.85, center.z + radius * 1.75];
    const defaultTarget = [center.x, center.y, center.z];
    camera.position.set(...defaultPos);
    controls.target.set(...defaultTarget);
    controls.update();

    const raycaster = new T.Raycaster();
    const meshes = [];
    model.traverse(obj => { if (obj.isMesh) meshes.push(obj); });

    const state = {
      assetId: project.object.glbAssetId,
      T, scene, camera, renderer, controls, model, meshes, raycaster,
      defaultCam: { pos: defaultPos, target: defaultTarget },
      glide: null,
      pinEls: new Map(),
      raf: 0
    };
    threeState = state;

    const ro = new ResizeObserver(() => {
      if (!threeState) return;
      const rw = host3d.clientWidth || 800;
      const rh = host3d.clientHeight || 500;
      camera.aspect = rw / rh;
      camera.updateProjectionMatrix();
      renderer.setSize(rw, rh);
    });
    ro.observe(host3d);
    state.ro = ro;

    // Click-on-surface raycast pinning in author mode
    let downPt = null;
    renderer.domElement.addEventListener("pointerdown", ev => { downPt = { x: ev.clientX, y: ev.clientY }; });
    renderer.domElement.addEventListener("pointerup", ev => {
      if (!downPt || !authorHooks?.isPlacingPin?.()) return;
      if (Math.hypot(ev.clientX - downPt.x, ev.clientY - downPt.y) >= 6) return;
      const rect = renderer.domElement.getBoundingClientRect();
      const ndc = new T.Vector2(
        ((ev.clientX - rect.left) / rect.width) * 2 - 1,
        -((ev.clientY - rect.top) / rect.height) * 2 + 1
      );
      raycaster.setFromCamera(ndc, camera);
      const hits = raycaster.intersectObjects(meshes, false);
      if (!hits.length) return;
      const hit = hits[0];
      const worldNormal = hit.face ? hit.face.normal.clone().transformDirection(hit.object.matrixWorld).normalize() : new T.Vector3(0, 1, 0);
      authorHooks.onPlacePin3d?.({
        point3d: [Number(hit.point.x.toFixed(4)), Number(hit.point.y.toFixed(4)), Number(hit.point.z.toFixed(4))],
        normal3d: [Number(worldNormal.x.toFixed(4)), Number(worldNormal.y.toFixed(4)), Number(worldNormal.z.toFixed(4))],
        camera3d: {
          pos: [Number(camera.position.x.toFixed(3)), Number(camera.position.y.toFixed(3)), Number(camera.position.z.toFixed(3))],
          target: [Number(controls.target.x.toFixed(3)), Number(controls.target.y.toFixed(3)), Number(controls.target.z.toFixed(3))]
        }
      });
    });

    renderPins3dDom();

    const tmpPos = new T.Vector3();
    const tmpNorm = new T.Vector3();
    const tmpDir = new T.Vector3();

    function animate() {
      if (!threeState) return;
      state.raf = requestAnimationFrame(animate);
      if (state.glide) {
        state.glide.t = Math.min(1, state.glide.t + 0.08);
        const k = 1 - Math.pow(1 - state.glide.t, 3);
        camera.position.lerpVectors(state.glide.fromPos, state.glide.toPos, k);
        controls.target.lerpVectors(state.glide.fromTarget, state.glide.toTarget, k);
        if (state.glide.t >= 1) state.glide = null;
      }
      controls.update();
      renderer.render(scene, camera);

      // Update 3D pin screen projection + back-face & ray occlusion
      const rw = host3d.clientWidth || 800;
      const rh = host3d.clientHeight || 500;
      project.pins.forEach(pin => {
        const el = state.pinEls.get(pin.id);
        const p3 = pin.anchor?.point3d;
        if (!el || !p3) return;
        tmpPos.set(p3[0], p3[1], p3[2]);
        const proj = tmpPos.clone().project(camera);
        if (proj.z > 1) { el.style.display = "none"; return; }
        el.style.display = "flex";
        el.style.left = ((proj.x * 0.5 + 0.5) * rw) + "px";
        el.style.top = ((-proj.y * 0.5 + 0.5) * rh) + "px";

        let occluded = false;
        const camToPin = tmpDir.subVectors(tmpPos, camera.position);
        const dist = camToPin.length();
        camToPin.normalize();
        if (pin.anchor.normal3d) {
          tmpNorm.set(...pin.anchor.normal3d);
          if (tmpNorm.dot(camToPin) >= 0.08) occluded = true;
        }
        if (!occluded && meshes.length) {
          raycaster.set(camera.position, camToPin);
          raycaster.far = Math.max(0.01, dist - 0.04);
          if (raycaster.intersectObjects(meshes, false).length > 0) occluded = true;
          raycaster.far = Infinity;
        }
        el.classList.toggle("occluded", occluded);
      });
    }
    animate();
  }

  function renderPins3dDom() {
    if (!threeState) return;
    pinLayer3d.innerHTML = "";
    threeState.pinEls.clear();
    project.pins.forEach(pin => {
      if (!pin.anchor?.point3d) return;
      const el = document.createElement("button");
      el.type = "button";
      el.className = "pin" +
        (ui.viewedPinIds.has(pin.id) ? " viewed" : "") +
        (authorHooks && ui.selectedPinId === pin.id ? " selected" : "");
      el.innerHTML = `${pin.number}<span class="pin-label">${escapeHtml(pin.title)}</span>`;
      el.addEventListener("click", ev => {
        ev.stopPropagation();
        ui.selectedPinId = pin.id;
        if (authorHooks?.isAuthorMode?.()) {
          authorHooks.onSelectPin?.(pin.id);
        } else {
          openPinModal(pin.id);
        }
      });
      pinLayer3d.appendChild(el);
      threeState.pinEls.set(pin.id, el);
    });
  }

  function glideCamera(posArr, targetArr) {
    if (!threeState) return;
    const { T, camera, controls } = threeState;
    threeState.glide = {
      t: 0,
      fromPos: camera.position.clone(),
      toPos: new T.Vector3(...posArr),
      fromTarget: controls.target.clone(),
      toTarget: new T.Vector3(...targetArr)
    };
  }

  function dispose3d() {
    if (threeState) {
      cancelAnimationFrame(threeState.raf);
      threeState.ro?.disconnect();
      threeState.renderer?.dispose();
      threeState = null;
    }
    if (roomState) {
      cancelAnimationFrame(roomState.raf);
      roomState.ro?.disconnect();
      roomState.renderer?.dispose();
      roomState = null;
    }
  }

  // --- Stage 1: Multi-Node 360° Panorama Room + Reusable Object Pop-Out ---
  async function initRoom360Mode() {
    stageTransform.style.display = "none";
    host3d.style.display = "block";
    pinLayer3d.style.display = "block";
    q("hudZoomChip").style.display = "none";
    ["prev", "next", "ring", "top", "bottom", "zoomIn", "zoomOut"].forEach(k => { act(k).style.display = "none"; });

    const nodes = project.object.roomNodes || [];
    if (!nodes.length) {
      host3d.innerHTML = `<div class="empty-stage"><p>No 360° room photos loaded.</p></div>`;
      q("filmstrip").style.display = "none";
      return;
    }
    if (!nodes.some(n => n.id === ui.roomNodeId)) ui.roomNodeId = nodes[0].id;
    const activeNode = nodes.find(n => n.id === ui.roomNodeId) || nodes[0];
    q("hudFrame").textContent = `360° Room: ${activeNode.label} (Drag to look · Scroll to zoom)`;

    renderRoomFilmstrip(activeNode);

    const T = threeLib || window.BALOO_THREE;
    if (!T) {
      host3d.innerHTML = `<div class="empty-stage"><p>3D runtime unavailable.</p></div>`;
      return;
    }

    if (roomState && roomState.nodeId === activeNode.id) {
      renderPinsRoomDom();
      return;
    }
    dispose3d();

    const w = host3d.clientWidth || 800;
    const h = host3d.clientHeight || 500;
    const scene = new T.Scene();
    const camera = new T.PerspectiveCamera(72, w / h, 0.1, 200);
    camera.position.set(0, 0, 0);

    const renderer = new T.WebGLRenderer({ antialias: true });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.setSize(w, h);
    if (T.SRGBColorSpace) renderer.outputColorSpace = T.SRGBColorSpace;
    host3d.innerHTML = "";
    host3d.appendChild(renderer.domElement);
    renderer.domElement.addEventListener("webglcontextlost", ev => ev.preventDefault());

    // Load equirectangular image onto CanvasTexture (works with existing three.module.js!)
    const bytes = await resolveAssetBytes(activeNode.assetId);
    const mime = project.assets?.[activeNode.assetId]?.mime || "image/jpeg";
    const imgUrl = URL.createObjectURL(new Blob([bytes], { type: mime }));
    const img = await new Promise((resolve, reject) => {
      const im = new Image();
      im.onload = () => { URL.revokeObjectURL(imgUrl); resolve(im); };
      im.onerror = err => { URL.revokeObjectURL(imgUrl); reject(err); };
      im.src = imgUrl;
    });
    const maxW = Math.min(img.naturalWidth || 2048, 4096);
    const maxH = Math.round(maxW * ((img.naturalHeight || 1024) / (img.naturalWidth || 2048)));
    const cvs = document.createElement("canvas");
    cvs.width = maxW;
    cvs.height = maxH;
    cvs.getContext("2d").drawImage(img, 0, 0, maxW, maxH);
    const tex = new T.CanvasTexture(cvs);
    if (T.SRGBColorSpace) tex.colorSpace = T.SRGBColorSpace;

    const geo = new T.SphereGeometry(50, 48, 32);
    const mat = new T.MeshBasicMaterial({ map: tex, side: T.DoubleSide });
    const sphere = new T.Mesh(geo, mat);
    sphere.scale.set(-1, 1, 1);
    scene.add(sphere);

    const raycaster = new T.Raycaster();
    const state = {
      nodeId: activeNode.id,
      T, scene, camera, renderer, sphere, raycaster,
      yaw: 0, pitch: 0, fov: 72,
      pinEls: new Map(),
      raf: 0
    };
    roomState = state;

    const ro = new ResizeObserver(() => {
      if (!roomState) return;
      const rw = host3d.clientWidth || 800;
      const rh = host3d.clientHeight || 500;
      camera.aspect = rw / rh;
      camera.updateProjectionMatrix();
      renderer.setSize(rw, rh);
    });
    ro.observe(host3d);
    state.ro = ro;

    let lookDrag = null;
    renderer.domElement.addEventListener("pointerdown", ev => {
      renderer.domElement.setPointerCapture(ev.pointerId);
      lookDrag = { id: ev.pointerId, startX: ev.clientX, startY: ev.clientY, lastX: ev.clientX, lastY: ev.clientY, moved: false };
    });
    renderer.domElement.addEventListener("pointermove", ev => {
      if (!lookDrag || lookDrag.id !== ev.pointerId) return;
      if (!lookDrag.moved && Math.hypot(ev.clientX - lookDrag.startX, ev.clientY - lookDrag.startY) >= 6) {
        lookDrag.moved = true;
      }
      if (!lookDrag.moved) return;
      const dx = ev.clientX - lookDrag.lastX;
      const dy = ev.clientY - lookDrag.lastY;
      lookDrag.lastX = ev.clientX;
      lookDrag.lastY = ev.clientY;
      const sens = 0.0032 * (state.fov / 72);
      state.yaw -= dx * sens;
      state.pitch = Math.max(-1.35, Math.min(1.35, state.pitch + dy * sens));
    });
    renderer.domElement.addEventListener("pointerup", ev => {
      if (!lookDrag || lookDrag.id !== ev.pointerId) return;
      const wasClick = !lookDrag.moved;
      lookDrag = null;
      if (wasClick && authorHooks?.isPlacingPin?.()) {
        const rect = renderer.domElement.getBoundingClientRect();
        const ndc = new T.Vector2(
          ((ev.clientX - rect.left) / rect.width) * 2 - 1,
          -((ev.clientY - rect.top) / rect.height) * 2 + 1
        );
        raycaster.setFromCamera(ndc, camera);
        const dir = raycaster.ray.direction.clone().normalize();
        authorHooks.onPlacePinRoom?.({
          nodeId: activeNode.id,
          dir: [Number(dir.x.toFixed(4)), Number(dir.y.toFixed(4)), Number(dir.z.toFixed(4))]
        });
      }
    });
    renderer.domElement.addEventListener("wheel", ev => {
      ev.preventDefault();
      state.fov = Math.max(26, Math.min(85, state.fov + (ev.deltaY > 0 ? 4 : -4)));
      camera.fov = state.fov;
      camera.updateProjectionMatrix();
    }, { passive: false });

    renderPinsRoomDom();

    const lookTarget = new T.Vector3();
    const camDir = new T.Vector3();
    const pinPos = new T.Vector3();

    function animate() {
      if (!roomState) return;
      state.raf = requestAnimationFrame(animate);
      lookTarget.set(
        Math.cos(state.pitch) * Math.sin(state.yaw),
        Math.sin(state.pitch),
        Math.cos(state.pitch) * Math.cos(state.yaw)
      );
      camera.lookAt(lookTarget);
      renderer.render(scene, camera);

      const rw = host3d.clientWidth || 800;
      const rh = host3d.clientHeight || 500;
      camera.getWorldDirection(camDir);
      project.pins.forEach(pin => {
        const el = state.pinEls.get(pin.id);
        const rm = pin.anchor?.room360;
        if (!el || !rm || rm.nodeId !== state.nodeId) return;
        pinPos.set(rm.dir[0] * 40, rm.dir[1] * 40, rm.dir[2] * 40);
        if (pinPos.clone().normalize().dot(camDir) <= 0.05) {
          el.style.display = "none";
          return;
        }
        const proj = pinPos.clone().project(camera);
        if (proj.z > 1) { el.style.display = "none"; return; }
        el.style.display = "flex";
        el.style.left = ((proj.x * 0.5 + 0.5) * rw) + "px";
        el.style.top = ((-proj.y * 0.5 + 0.5) * rh) + "px";
      });
    }
    animate();
  }

  function renderRoomFilmstrip(activeNode) {
    const strip = q("filmstrip");
    strip.style.display = "flex";
    strip.innerHTML = "";
    (project.object.roomNodes || []).forEach((node, idx) => {
      const pinCount = project.pins.filter(p => p.anchor?.room360?.nodeId === node.id).length;
      const d = document.createElement("div");
      d.className = "thumb" + (activeNode && node.id === activeNode.id ? " active" : "");
      d.innerHTML = `<img src="${resolveAssetUrl(node.assetId)}" alt="${escapeHtml(node.label)}"><span title="Double-click to rename">${escapeHtml(node.label)}</span>` +
        (pinCount ? `<div class="pin-dot">${pinCount}</div>` : "");
      if (authorHooks?.isAuthorMode?.()) {
        d.draggable = true;
        d.addEventListener("dragstart", ev => {
          ev.dataTransfer.setData("text/baloo-node-idx", String(idx));
          d.style.opacity = "0.45";
        });
        d.addEventListener("dragend", () => { d.style.opacity = ""; });
        d.addEventListener("dragover", ev => { ev.preventDefault(); d.style.borderColor = "var(--gold)"; });
        d.addEventListener("dragleave", () => { d.style.borderColor = ""; });
        d.addEventListener("drop", ev => {
          ev.preventDefault();
          d.style.borderColor = "";
          const fromIdx = Number(ev.dataTransfer.getData("text/baloo-node-idx"));
          if (!Number.isNaN(fromIdx) && fromIdx !== idx) {
            authorHooks.onReorderRoomNode?.(fromIdx, idx);
          }
        });
        d.querySelector("span")?.addEventListener("dblclick", ev => {
          ev.stopPropagation();
          const next = window.prompt("Rename 360° room node label:", node.label);
          if (next && next.trim()) authorHooks.onRenameRoomNode?.(node.id, next.trim());
        });
      }
      d.addEventListener("click", () => {
        ui.roomNodeId = node.id;
        render();
      });
      strip.appendChild(d);
    });
  }

  function renderPinsRoomDom() {
    if (!roomState) return;
    pinLayer3d.innerHTML = "";
    roomState.pinEls.clear();
    project.pins.forEach(pin => {
      if (pin.anchor?.room360?.nodeId !== roomState.nodeId) return;
      const el = document.createElement("button");
      el.type = "button";
      const icon = pin.roomAction === "navigate" ? "➜" : (pin.roomAction === "object" ? "⬢" : String(pin.number));
      el.className = "pin" +
        (ui.viewedPinIds.has(pin.id) ? " viewed" : "") +
        (authorHooks && ui.selectedPinId === pin.id ? " selected" : "");
      el.innerHTML = `${icon}<span class="pin-label">${escapeHtml(pin.title)}</span>`;
      el.addEventListener("click", ev => {
        ev.stopPropagation();
        ui.selectedPinId = pin.id;
        if (authorHooks?.isAuthorMode?.()) {
          authorHooks.onSelectPin?.(pin.id);
        } else {
          activateRoomPin(pin);
        }
      });
      pinLayer3d.appendChild(el);
      roomState.pinEls.set(pin.id, el);
    });
  }

  function activateRoomPin(pin) {
    ui.viewedPinIds.add(pin.id);
    syncProgress();
    if (pin.roomAction === "navigate" && pin.targetNodeId) {
      ui.roomNodeId = pin.targetNodeId;
      render();
      return;
    }
    if (pin.roomAction === "object" && (pin.embeddedProject || pin.embeddedGlbAssetId)) {
      openEmbeddedObjectModal(pin);
      return;
    }
    openPinModal(pin.id);
  }

  function openEmbeddedObjectModal(pin) {
    const isEmbeddedProject = Boolean(pin.embeddedProject);
    q("objModalTitle").textContent = `${pin.number} · ${pin.title} (${isEmbeddedProject ? "Reusable Inspection Object" : "3D Object Inspection"})`;
    q("objModalBackdrop").classList.add("open");
    if (nestedObjViewer) { nestedObjViewer.dispose(); nestedObjViewer = null; }
    const subProject = isEmbeddedProject
      ? { ...pin.embeddedProject, assets: project.assets }
      : {
          schemaVersion: 1,
          app: "baloo-build",
          meta: { title: pin.title, organisation: project.meta.organisation, instructions: "Drag to orbit 360° · Scroll to zoom" },
          object: { mode: "glb", glbAssetId: pin.embeddedGlbAssetId, ringFrames: [] },
          pins: [],
          assets: project.assets
        };
    nestedObjViewer = mountViewer(q("objModalHost"), {
      project: subProject,
      resolveAssetUrl,
      resolveAssetBytes,
      courseMode: "standalone",
      threeLib: threeLib || window.BALOO_THREE,
      authorHooks: null
    });
  }

  // --- Pointer Gestures for Turntable (1x Spin -> 5x Pan + 6px Threshold) ---
  let drag = null;
  const DRAG_THRESHOLD = 6;
  const SPIN_PX_PER_FRAME = 38;

  viewport.addEventListener("pointerdown", ev => {
    if (project.object.mode !== "turntable") return;
    if (ev.target.closest(".hud-bottom") || ev.target.closest(".pin")) return;
    viewport.setPointerCapture(ev.pointerId);
    drag = { id: ev.pointerId, startX: ev.clientX, startY: ev.clientY, lastX: ev.clientX, lastY: ev.clientY, moved: false, accumX: 0 };
  });

  viewport.addEventListener("pointermove", ev => {
    if (!drag || drag.id !== ev.pointerId || project.object.mode !== "turntable") return;
    if (!drag.moved && Math.hypot(ev.clientX - drag.startX, ev.clientY - drag.startY) >= DRAG_THRESHOLD) {
      drag.moved = true;
      viewport.classList.add("dragging");
    }
    if (!drag.moved) return;
    const dx = ev.clientX - drag.lastX;
    const dy = ev.clientY - drag.lastY;
    drag.lastX = ev.clientX;
    drag.lastY = ev.clientY;
    if (ui.zoom > 1.02) {
      ui.panX += dx;
      ui.panY += dy;
      applyTransform();
    } else if (ui.viewSlot === "ring" && project.object.ringFrames.length > 1) {
      drag.accumX += dx;
      while (Math.abs(drag.accumX) >= SPIN_PX_PER_FRAME) {
        const step = drag.accumX > 0 ? -1 : 1;
        drag.accumX -= (drag.accumX > 0 ? SPIN_PX_PER_FRAME : -SPIN_PX_PER_FRAME);
        const n = project.object.ringFrames.length;
        ui.ringIndex = (ui.ringIndex + step + n) % n;
        renderTurntable();
      }
    }
  });

  viewport.addEventListener("pointerup", ev => {
    if (!drag || drag.id !== ev.pointerId) return;
    const wasClick = !drag.moved;
    drag = null;
    viewport.classList.remove("dragging");
    if (wasClick && project.object.mode === "turntable" && authorHooks?.isPlacingPin?.()) {
      const rect = frameImg.getBoundingClientRect();
      const x = (ev.clientX - rect.left) / rect.width;
      const y = (ev.clientY - rect.top) / rect.height;
      if (x < 0 || x > 1 || y < 0 || y > 1) return;
      const frame = getCurrentFrame();
      if (frame) authorHooks.onPlacePin2d?.(frame.id, Number(x.toFixed(4)), Number(y.toFixed(4)));
    }
  });

  viewport.addEventListener("wheel", ev => {
    if (project.object.mode !== "turntable") return;
    ev.preventDefault();
    zoomBy(ev.deltaY < 0 ? 1.18 : 1 / 1.18, ev.clientX, ev.clientY);
  }, { passive: false });

  viewport.addEventListener("dblclick", () => {
    if (project.object.mode !== "turntable") return;
    if (ui.zoom > 1.02) resetZoom(); else zoomBy(2.5);
  });

  // --- Evidence Gallery & Spot-Check Modal ---
  function getCompletionStats() {
    const totalPins = project.pins.length;
    const viewed = project.pins.filter(p => ui.viewedPinIds.has(p.id)).length;
    const spotPins = project.pins.filter(p => p.spotCheck?.enabled && p.evidence.length >= 2);
    const attempted = spotPins.filter(p => ui.spotAttempts[p.id]?.submitted).length;
    const correct = spotPins.filter(p => ui.spotAttempts[p.id]?.correct).length;
    const completed = totalPins > 0 && viewed === totalPins && attempted === spotPins.length;
    const hasScore = spotPins.length > 0 && attempted > 0;
    const scorePercent = hasScore ? Math.round((correct / spotPins.length) * 100) : 0;
    return { totalPins, viewed, spotCount: spotPins.length, attempted, correct, completed, hasScore, scorePercent };
  }

  function syncProgress() {
    const stats = getCompletionStats();
    if (!authorHooks) tracker.reportProgress(stats);
    authorHooks?.onProgressChange?.(stats);
  }

  function openPinModal(pinId) {
    const pin = project.pins.find(p => p.id === pinId);
    if (!pin) return;
    if (project.object.mode === "room360" && pin.roomAction === "object" && (pin.embeddedProject || pin.embeddedGlbAssetId)) {
      ui.viewedPinIds.add(pinId);
      syncProgress();
      openEmbeddedObjectModal(pin);
      return;
    }
    ui.modalPinId = pinId;
    ui.modalTab = "ref";
    ui.viewedPinIds.add(pinId);
    q("modalTitle").textContent = `${pin.number} · ${pin.title}`;
    q("modalSub").textContent = project.object.mode === "glb"
      ? "3D Surface Callout Pin"
      : (project.object.mode === "room360"
          ? "360° Room Inspection Callout"
          : `Pinned on angle(s): ${Object.keys(pin.anchor?.frameCoords || {}).join(", ")}`);
    act("tabSpot").style.display = (pin.spotCheck?.enabled && pin.evidence.length >= 2) ? "inline-block" : "none";
    q("modalBackdrop").classList.add("open");
    renderModalBody();
    render();
    syncProgress();
  }

  function renderModalBody() {
    const pin = project.pins.find(p => p.id === ui.modalPinId);
    if (!pin) return;
    act("tabRef").classList.toggle("active", ui.modalTab === "ref");
    act("tabSpot").classList.toggle("active", ui.modalTab === "spot");
    const body = q("modalBody");

    if (ui.modalTab === "ref") {
      body.innerHTML = `
        <p style="margin:0 0 8px;font-size:13.5px;line-height:1.55;">${escapeHtml(pin.notes || "")}</p>
        ${pin.evidence.length ? `
          <div class="gallery-grid">
            ${pin.evidence.map(ev => `
              <div class="ev-card">
                <img src="${resolveAssetUrl(ev.assetId)}" alt="${escapeHtml(ev.caption)}">
                <div class="ev-card-body">
                  <span class="tag ${ev.tag}">${ev.tag}</span>
                  <strong style="display:block;margin-bottom:2px;">${escapeHtml(ev.caption)}</strong>
                  <span style="color:var(--muted);">${escapeHtml(ev.explanation || "")}</span>
                </div>
              </div>
            `).join("")}
          </div>
        ` : `<p style="color:var(--muted);font-size:12.5px;">No evidence photos attached yet.</p>`}
      `;
    } else {
      const state = ui.spotAttempts[pin.id] || { picked: new Set(), submitted: false, correct: false, order: null };
      if (!state.order) {
        const ids = pin.evidence.map(e => e.id);
        if (pin.spotCheck.shuffle) ids.sort(() => Math.random() - 0.5);
        state.order = ids;
      }
      ui.spotAttempts[pin.id] = state;
      const ordered = state.order.map(id => pin.evidence.find(e => e.id === id)).filter(Boolean);
      const expected = new Set(pin.spotCheck.correctEvidenceIds || []);

      body.innerHTML = `
        <p style="margin:0 0 9px;font-size:14px;font-weight:600;">${escapeHtml(pin.spotCheck.prompt || "Select the matching image.")}</p>
        <div class="gallery-grid">
          ${ordered.map((ev, i) => {
            const isPicked = state.picked.has(ev.id);
            const isCorrect = expected.has(ev.id);
            let cls = "ev-card selectable";
            if (state.submitted) {
              if (isCorrect) cls += " correct";
              else if (isPicked) cls += " wrong";
            } else if (isPicked) {
              cls += " picked";
            }
            return `
              <div class="${cls}" data-ev="${ev.id}">
                <img src="${resolveAssetUrl(ev.assetId)}" alt="Option ${i + 1}">
                <div class="ev-card-body">
                  <strong>Option ${i + 1}</strong>
                  ${state.submitted
                    ? `<div style="margin-top:4px;color:var(--muted);"><span class="tag ${ev.tag}">${ev.tag}</span><br>${escapeHtml(ev.caption)} — ${escapeHtml(ev.explanation || "")}</div>`
                    : `<div style="color:var(--muted);">Click to select</div>`}
                </div>
              </div>`;
          }).join("")}
        </div>
        <div style="margin-top:12px;display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap;">
          <div style="font-size:12.5px;font-weight:600;color:${state.submitted ? (state.correct ? "var(--green)" : "var(--gold)") : "var(--muted)"};">
            ${state.submitted
              ? (state.correct ? "✓ Correct! Progress recorded." : "Review the highlighted notes and retry anytime.")
              : (pin.spotCheck.selectionMode === "multi" ? "Select all matching images, then check your answer." : "Select one image, then check your answer.")}
          </div>
          <div style="display:flex;gap:7px;">
            ${state.submitted ? `<button class="btn" type="button" data-spot="retry">Retry</button>` : ""}
            <button class="btn primary" type="button" data-spot="submit" ${state.picked.size === 0 ? "disabled" : ""}>Check Answer</button>
          </div>
        </div>
      `;

      body.querySelectorAll("[data-ev]").forEach(card => {
        card.addEventListener("click", () => {
          if (state.submitted) return;
          const id = card.getAttribute("data-ev");
          if (pin.spotCheck.selectionMode === "multi") {
            state.picked.has(id) ? state.picked.delete(id) : state.picked.add(id);
          } else {
            state.picked = new Set([id]);
          }
          renderModalBody();
        });
      });

      body.querySelector('[data-spot="submit"]')?.addEventListener("click", () => {
        state.submitted = true;
        state.correct = state.picked.size === expected.size && [...expected].every(id => state.picked.has(id));
        renderModalBody();
        syncProgress();
      });

      body.querySelector('[data-spot="retry"]')?.addEventListener("click", () => {
        state.picked = new Set();
        state.submitted = false;
        state.correct = false;
        renderModalBody();
      });
    }
  }

  // --- Controls ---
  act("prev").addEventListener("click", () => { ui.viewSlot = "ring"; ui.ringIndex--; render(); });
  act("next").addEventListener("click", () => { ui.viewSlot = "ring"; ui.ringIndex++; render(); });
  act("ring").addEventListener("click", () => { ui.viewSlot = "ring"; resetZoom(); render(); });
  act("top").addEventListener("click", () => { ui.viewSlot = "top"; resetZoom(); render(); });
  act("bottom").addEventListener("click", () => { ui.viewSlot = "bottom"; resetZoom(); render(); });
  act("zoomIn").addEventListener("click", () => zoomBy(1.35));
  act("zoomOut").addEventListener("click", () => zoomBy(1 / 1.35));
  act("reset").addEventListener("click", resetZoom);
  act("closeModal").addEventListener("click", () => q("modalBackdrop").classList.remove("open"));
  q("modalBackdrop").addEventListener("click", ev => { if (ev.target === q("modalBackdrop")) q("modalBackdrop").classList.remove("open"); });
  act("closeObjModal").addEventListener("click", () => {
    q("objModalBackdrop").classList.remove("open");
    if (nestedObjViewer) { nestedObjViewer.dispose(); nestedObjViewer = null; }
  });
  act("tabRef").addEventListener("click", () => { ui.modalTab = "ref"; renderModalBody(); });
  act("tabSpot").addEventListener("click", () => { ui.modalTab = "spot"; renderModalBody(); });

  function jumpToPin(pinId, openAfter = false) {
    const pin = project.pins.find(p => p.id === pinId);
    if (!pin) return;
    ui.selectedPinId = pinId;
    if (project.object.mode === "room360") {
      const rm = pin.anchor?.room360;
      if (rm) {
        ui.roomNodeId = rm.nodeId;
        render();
        if (roomState) {
          roomState.yaw = Math.atan2(rm.dir[0], rm.dir[2]);
          roomState.pitch = Math.asin(Math.max(-0.98, Math.min(0.98, rm.dir[1])));
        }
      }
      if (openAfter) activateRoomPin(pin);
      return;
    }
    if (project.object.mode === "glb") {
      if (pin.anchor?.camera3d) glideCamera(pin.anchor.camera3d.pos, pin.anchor.camera3d.target);
      renderPins3dDom();
    } else {
      const targetId = pin.anchor?.primaryFrameId;
      if (targetId === "top" && project.object.topFrame) ui.viewSlot = "top";
      else if (targetId === "bottom" && project.object.bottomFrame) ui.viewSlot = "bottom";
      else {
        ui.viewSlot = "ring";
        const idx = (project.object.ringFrames || []).findIndex(f => f.id === targetId);
        if (idx >= 0) ui.ringIndex = idx;
      }
      resetZoom();
      renderTurntable();
    }
    if (openAfter) openPinModal(pinId);
  }

  function render() {
    renderMeta();
    if (project.object.mode === "room360") {
      initRoom360Mode();
    } else if (project.object.mode === "glb") {
      init3dMode();
    } else {
      dispose3d();
      renderTurntable();
    }
  }

  if (!authorHooks) tracker.init();
  render();

  return {
    render,
    jumpToPin,
    openPinModal,
    getCurrentFrame,
    getRoomNodeId: () => ui.roomNodeId,
    setRoomNodeId: id => { ui.roomNodeId = id; render(); },
    getCompletionStats,
    setPlacingCursor: on => viewport.classList.toggle("placing", Boolean(on)),
    setSelectedPin: id => { ui.selectedPinId = id; render(); },
    dispose: dispose3d
  };
}

/**
 * Auto-boot entry point for exported Standalone HTML, SCORM 1.2, xAPI, and .ggpkg viewers.
 */
export async function bootExportedViewer(threeLib = null) {
  const courseMode = document.documentElement.getAttribute("data-course") || "auto";
  const projectEl = document.getElementById("baloo-project");
  const assetsEl = document.getElementById("baloo-assets");

  let project;
  let inlineAssets = null;
  if (projectEl) {
    project = JSON.parse(projectEl.textContent);
    if (assetsEl) inlineAssets = JSON.parse(assetsEl.textContent);
  } else {
    const res = await fetch("baloo/project.json");
    project = await res.json();
  }

  const blobUrls = new Map();
  const assetBytesCache = new Map();

  function resolveAssetUrl(assetId) {
    if (blobUrls.has(assetId)) return blobUrls.get(assetId);
    if (inlineAssets && inlineAssets[assetId]) {
      const bytes = base64ToUint8(inlineAssets[assetId].base64);
      assetBytesCache.set(assetId, bytes);
      const url = URL.createObjectURL(new Blob([bytes], { type: inlineAssets[assetId].mime }));
      blobUrls.set(assetId, url);
      return url;
    }
    return project.assets[assetId]?.path || "";
  }

  async function resolveAssetBytes(assetId) {
    if (assetBytesCache.has(assetId)) return assetBytesCache.get(assetId);
    if (inlineAssets && inlineAssets[assetId]) {
      const bytes = base64ToUint8(inlineAssets[assetId].base64);
      assetBytesCache.set(assetId, bytes);
      return bytes;
    }
    const res = await fetch(project.assets[assetId].path);
    const bytes = new Uint8Array(await res.arrayBuffer());
    assetBytesCache.set(assetId, bytes);
    return bytes;
  }

  document.title = project.meta.title || "Baloo Build Inspection";
  const stageHost = document.getElementById("viewer-stage");
  const pinListEl = document.getElementById("viewer-pins");
  const scormPinsEl = document.getElementById("scorm-pins");
  const scormChecksEl = document.getElementById("scorm-checks");
  const scormStatusEl = document.getElementById("scorm-status");
  const disclaimerEl = document.getElementById("viewer-disclaimer");
  if (disclaimerEl) disclaimerEl.textContent = project.meta.disclaimer || "";

  let viewer = null;

  function renderSidebar(stats) {
    if (!pinListEl) return;
    pinListEl.innerHTML = "";
    project.pins.forEach(pin => {
      const card = document.createElement("div");
      card.className = "pin-card";
      card.innerHTML = `
        <div class="pin-num">${pin.number}</div>
        <div class="pin-card-body">
          <strong>${escapeHtml(pin.title)}</strong>
          <small>${pin.evidence.length} evidence${pin.spotCheck?.enabled ? " · Spot-Check" : ""}</small>
        </div>`;
      card.addEventListener("click", () => viewer.jumpToPin(pin.id, true));
      pinListEl.appendChild(card);
    });
    if (stats && scormPinsEl) {
      scormPinsEl.textContent = `${stats.viewed} / ${stats.totalPins}`;
      scormChecksEl.textContent = `${stats.attempted} / ${stats.spotCount}`;
      scormStatusEl.textContent = stats.completed ? "completed" : "incomplete";
      scormStatusEl.className = "status-pill " + (stats.completed ? "done" : "inc");
    }
  }

  viewer = mountViewer(stageHost, {
    project,
    resolveAssetUrl,
    resolveAssetBytes,
    courseMode,
    threeLib,
    authorHooks: null
  });

  // Wire lightweight progress display polling via click/DOM updates
  const refreshStatus = () => renderSidebar(viewer.getCompletionStats());
  stageHost.addEventListener("click", () => setTimeout(refreshStatus, 20));
  refreshStatus();
}

function escapeHtml(s) {
  return String(s || "").replace(/[&<>"']/g, ch => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", "\"": "&quot;", "'": "&#39;" }[ch]));
}

function slugify(s) {
  return String(s || "inspection").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "") || "inspection";
}
