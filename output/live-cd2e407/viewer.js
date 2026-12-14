const models = {
  excavator: ["excavator","1.87","Change one joint at a time. Watch which parts follow the movement and which stay with the tracks."],
  toyota: ["toyota","2.16","The source contains 125 named mesh nodes. Inspect the guard bars, tread, controls and rear lamps."],
  reconstruction: ["reconstruction","3.80","The single generated mesh infers the hidden surfaces. Look at the rear lamps, edges and wheel faces."],
  hybrid: ["hybrid", "8.01", "The Blender refinement keeps the generated body. Compare the new steel blades and beacon with the repeat. Seven mesh groups support separate selection."],
  kubota: ["kubota", "5.01", "This single mesh contains 65,666 triangles. Inspect the underside, bucket and cab. Scale, pivots and hidden surfaces are unverified."],
  reference: ["forklift", "0.81", "The Blender source has 64 named mesh objects. Its length is 3,830 mm including the forks."],
  shape: ["shape", "24.83", "The shape pass reconstructed over 1.38 million triangles. Look for gaps in the panels and simplified carriage details."],
  texture: ["texture", "2.97", "Texturing reused the initial geometry. Rotate to inspect the wheel faces and softened fork tips."],
  repeat: ["reseed", "3.01", "The repeat is closer in overall proportions. The generated rear slots replace the original lights."]
};
const stage = document.querySelector("#stage");
const state = document.querySelector("#state");
const poster = document.querySelector("#poster");
const reset = document.querySelector("#reset");
const joints = document.querySelector("#joints");
const buttons = document.querySelectorAll("[data-id]");
const download = document.querySelector("#download");
let selectModel;
let selected = stage.dataset.initial || "repeat";
let revision = 0;

function select(id) {
  selected = id;
  if(joints) joints.hidden=true;
  const [image, size, note] = models[id];
  poster.src = "production/" + image + ".png";
  poster.alt = note;
  poster.hidden = false;
  download.href = id + ".glb";
  download.textContent = "Download GLB · " + size + " MB";
  document.querySelector("#details").textContent = note;
  buttons.forEach(button => button.setAttribute("aria-pressed", button.dataset.id === id));
  if (selectModel) selectModel(id, ++revision);
}
buttons.forEach(button => button.addEventListener("click", () => select(button.dataset.id)));

async function initialise() {
  const THREE = await import("./three.module.js");
  const renderer = new THREE.WebGLRenderer({alpha:true, antialias:true});
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(38, 1, 0.05, 80);
  const canvas = renderer.domElement;
  stage.append(canvas);
  const controls = new THREE.OrbitControls(camera, canvas);
  controls.enablePan = false;
  controls.minDistance = 1;
  controls.maxDistance = 16;
  const fill = new THREE.HemisphereLight(0xffffff, 0xc2ccdb, 2.1);
  const sun = new THREE.DirectionalLight(0xfff6ec, 2.3);
  sun.position.set(-3, 6, 4);
  scene.add(fill, sun);
  const render = () => renderer.render(scene, camera);
  controls.addEventListener("change", render);
  function home() {
    camera.position.set(-5.6, 3.2, 7.3).setLength(Math.max(5.7, 6.5 / camera.aspect));
    controls.update();
    render();
  }
  reset.addEventListener("click", home);
  new ResizeObserver(() => {
    camera.aspect = stage.clientWidth / stage.clientHeight;
    renderer.setSize(stage.clientWidth, stage.clientHeight, false);
    camera.updateProjectionMatrix();
    home();
  }).observe(stage);
  const loader = new THREE.GLTFLoader();
  let current;
  function release(root) {
    root.removeFromParent();
    root.traverse(obj => {
      obj.geometry?.dispose();
      if (!obj.material) return;
      for (const value of Object.values(obj.material)) {
        if (value?.isTexture) value.dispose();
      }
      obj.material.dispose();
    });
  }
  selectModel = async (id, token) => {
    state.textContent = "Loading 3D model…";
    canvas.hidden = true;
    reset.hidden = true;
    try {
      const {scene: model} = await loader.loadAsync(id + ".glb");
      if (token !== revision) return release(model);
      if (current) release(current);
      controls.target.set(0,0,0);
      home();
      if (id === "shape" || id === "texture" || id === "reconstruction") model.rotation.y = -Math.PI / 2;
      const box = new THREE.Box3().setFromObject(model, true);
      const scale = (id==="excavator" ? 3.1 : id==="kubota" ? 3.45 : 3.83) / box.getSize(new THREE.Vector3()).x;
      model.scale.setScalar(scale);
      model.position.copy(box.getCenter(new THREE.Vector3())).multiplyScalar(-scale);
      scene.add(model);
      current = model;
      if(id==="excavator" && joints){
        const {attachControls}=await import("./joints.js");
        if(token!==revision)return;
        attachControls(model,joints,()=>{
          const bounds=new THREE.Box3().setFromObject(model,true);
          const extent=bounds.getSize(new THREE.Vector3()).length();
          const direction=camera.position.clone().sub(controls.target);
          bounds.getCenter(controls.target);
          camera.position.copy(controls.target).add(direction.setLength(extent*1.68/Math.min(1,camera.aspect)));
          controls.update();
          render();
        });
      }
      render();
      poster.hidden = true;
      canvas.hidden = false;
      reset.hidden = false;
      state.textContent = "3D view ready · drag to rotate";
    } catch {
      if (token === revision) state.textContent = "Preview only. Download the GLB to inspect it.";
    }
  };
  select(selected);
}
initialise().catch(() => {
  state.textContent = "Static previews available. Enable WebGL 2 for 3D.";
});
