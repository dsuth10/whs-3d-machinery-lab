const stage = document.querySelector('#stage');
const explore = document.querySelector('#explore');
const status = document.querySelector('#status');
const views = document.querySelector('#views');

explore.onclick = async () => {
  explore.disabled = true;
  status.textContent = 'Loading the wheel loader…';
  try {
    const T = await import('./three.module.js');
    const {scene: model} = await new T.GLTFLoader().loadAsync('cat-950.glb');
    const renderer = new T.WebGLRenderer({alpha:true, antialias:true});
    renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
    const scene = new T.Scene();
    const camera = new T.PerspectiveCamera(36, 1, 0.04, 100);
    const controls = new T.OrbitControls(camera, renderer.domElement);
    controls.minDistance = 2;
    controls.maxDistance = 32;
    const bounds = new T.Box3().setFromObject(model, true);
    const size = bounds.getSize(new T.Vector3());
    const mm = n => Math.round(n * 1000).toLocaleString('en-AU') + ' mm';
    document.querySelector('#measured').textContent =
      mm(size.x) + ' long · ' + mm(size.z) + ' wide · ' + mm(size.y) + ' high';
    model.position.sub(bounds.getCenter(new T.Vector3()));
    const key = new T.DirectionalLight(0xfff5e4, 2.3);
    key.position.set(-4, 7, 5);
    const rim = new T.DirectionalLight(0xddeeff, 1.8);
    rim.position.set(4, 3, -5);
    scene.add(model, key, rim, new T.HemisphereLight(0xffffff, 0xbac6d2, 1.9));
    const render = () => renderer.render(scene, camera);
    controls.addEventListener('change', render);
    const angles = {home:[-7,3,8], side:[0,0,1], front:[-1,0,0]};
    function frame(view) {
      const front = view === 'front';
      controls.target.set(0,view === 'home' ? -0.46 : 0,0);
      camera.position.set(...angles[view]).setLength(
        Math.max(front ? 11.6 : view === 'home' ? 12.3 : 9.5, (front ? 6 : 15.6) / camera.aspect)).add(controls.target);
      controls.update();
      render();
    }
    function resize() {
      camera.aspect = stage.clientWidth / stage.clientHeight;
      renderer.setSize(stage.clientWidth, stage.clientHeight, false);
      camera.updateProjectionMatrix();
      frame('home');
    }
    resize();
    stage.replaceChildren(renderer.domElement);
    new ResizeObserver(resize).observe(stage);
    views.onclick = e => { if (e.target.dataset.view) frame(e.target.dataset.view); };
    views.hidden = false;
    explore.hidden = true;
    status.textContent = 'Drag to rotate · Pinch or scroll to zoom';
    views.querySelector('button').focus({preventScroll:true});
  } catch (error) {
    console.error(error);
    status.textContent = '3D unavailable. The Blender render is still here.';
    explore.disabled = false;
  }
};
