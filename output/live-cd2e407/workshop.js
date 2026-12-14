import {pathLab,headset} from './spatial.js';
import * as T from './three.module.js';

// Software path for devices without WebGL 2. Draw the same untextured lesson
// meshes with perspective projection, flat lighting and a per-pixel depth buffer.
export function softwareRenderer(){
  const canvas=document.createElement('canvas'), ctx=canvas.getContext('2d');
  let frame,depth;
  function setSize(w,h){
    const scale=Math.min(1,900/w,700/h);
    canvas.width=Math.max(1,Math.round(w*scale));
    canvas.height=Math.max(1,Math.round(h*scale));
    frame=ctx.createImageData(canvas.width,canvas.height);
    depth=new Float32Array(canvas.width*canvas.height);
  }
  setSize(300,150);
  function render(scene,camera){
    scene.updateMatrixWorld(true);
    camera.updateMatrixWorld(true);
    const matrix=camera.projectionMatrix.clone().multiply(camera.matrixWorldInverse);
    const pixels=frame.data,W=canvas.width,H=canvas.height;
    depth.fill(Infinity);
    pixels.fill(0);
    function draw(obj){
      if(!obj.isMesh)return;
      const mat=obj.material, geo=obj.geometry, points=geo.attributes.position;
      const ix=geo.index?.array, n=points.count;
      if(mat.opacity<.1)return;
      const m=matrix.clone().multiply(obj.matrixWorld).elements;
      const v=new Float32Array(3*n);
      for(let i=0;i<n;i++){
        const x=points.getX(i),y=points.getY(i),z=points.getZ(i),j=i*3;
        const w=m[3]*x+m[7]*y+m[11]*z+m[15];
        v[j]=(1+(m[0]*x+m[4]*y+m[8]*z+m[12])/w)*W*.5;
        v[j+1]=(1-(m[1]*x+m[5]*y+m[9]*z+m[13])/w)*H*.5;
        v[j+2]=w>.025?(m[2]*x+m[6]*y+m[10]*z+m[14])/w:Infinity;
      }
      const c=mat.color.clone();
      if(mat.emissive)c.add(mat.emissive.clone().multiplyScalar(mat.emissiveIntensity));
      c.convertLinearToSRGB();
      const light=new T.Vector3(-.46,.81,.36).transformDirection(obj.matrixWorld.clone().invert());
      const norm=geo.attributes.normal,alpha=mat.opacity;
      for(let k=0;k<(ix?ix.length:n);k+=3){
        const a=3*(ix?ix[k]:k),b=3*(ix?ix[k+1]:k+1),d=3*(ix?ix[k+2]:k+2);
        const ax=v[a],ay=v[a+1],az=v[a+2], bx=v[b],by=v[b+1],bz=v[b+2], cx=v[d],cy=v[d+1],cz=v[d+2];
        if(!Number.isFinite(az+bz+cz))continue;
        const det=(bx-ax)*(cy-ay)-(cx-ax)*(by-ay);
        if(Math.abs(det)<.01)continue;
        const x0=Math.max(0,Math.ceil(Math.min(ax,bx,cx))),x1=Math.min(W-1,Math.floor(Math.max(ax,bx,cx)));
        const y0=Math.max(0,Math.ceil(Math.min(ay,by,cy))),y1=Math.min(H-1,Math.floor(Math.max(ay,by,cy)));
        if(x0>x1||y0>y1)continue;
        const j=a/3;
        const lum=norm?.count ? .69+.36*Math.max(0,light.x*norm.getX(j)+light.y*norm.getY(j)+light.z*norm.getZ(j)):1;
        const r=c.r*255*lum,g=c.g*255*lum,blue=c.b*255*lum;
        const ux=(cy-ay)/det,uy=(ax-cx)/det,vx=(ay-by)/det,vy=(bx-ax)/det;
        for(let y=y0;y<=y1;y++){
          let u=(x0-ax)*ux+(y-ay)*uy,t=(x0-ax)*vx+(y-ay)*vy;
          for(let x=x0;x<=x1;x++,u+=ux,t+=vx){
            if(u<-.00001||t<-.00001||u+t>1.00001)continue;
            const z=az+u*(bz-az)+t*(cz-az),p=y*W+x;
            if(z>=depth[p])continue;
            depth[p]=z;
            const q=p*4;
            pixels[q]=r;pixels[q+1]=g;pixels[q+2]=blue;pixels[q+3]=alpha*255;
          }
        }
      }
    }
    scene.traverseVisible(draw);
    ctx.putImageData(frame,0,0);
  }
  return {domElement:canvas,render,setSize,setPixelRatio(){},software:true};
}

export async function createScene(data, select, exploring, label) {
  const $ = id => document.getElementById(id);
  const v = (...args)=>new T.Vector3(...args);
  const stage=$('stage'), scene=new T.Scene();
  let renderer;
  try {
    const surface=document.createElement('canvas');
    const context=surface.getContext('webgl2',{alpha:true,antialias:true});
    renderer=context?new T.WebGLRenderer({canvas:surface,context}):softwareRenderer();
  }catch{renderer=softwareRenderer();}
  renderer.setPixelRatio(Math.min(devicePixelRatio,2));
  const canvas=renderer.domElement;
  const camera=new T.PerspectiveCamera(38,1,.025,90);
  const controls=new T.OrbitControls(camera,canvas);
  controls.enablePan=false;
  controls.maxPolarAngle=Math.PI*.49;
  controls.minDistance=.7;
  controls.maxDistance=16;
  const sun=new T.DirectionalLight(0xfff4df,2.35);
  sun.position.set(-5,9,4);
  scene.add(sun,new T.HemisphereLight(0xffffff,0xa8b8b3,2));
  // Parse the GLB bytes directly. No secondary web request, including on file URLs.
  const bytes=Uint8Array.from(atob(data.geometry),c=>c.charCodeAt(0));
  const {scene:model}=await new T.GLTFLoader().parseAsync(bytes.buffer,'');
  delete data.geometry;
  const pivot=new T.Group(), truck=new T.Group();
  pivot.position.x=-.79;
  truck.position.x=.79;
  pivot.add(truck);
  truck.add(model);
  scene.add(pivot);
  const room=new T.Group(), cartons=new T.Group(), person=new T.Group();
  scene.add(room); room.add(cartons,person);
  function mesh(group,geometry,colour,x,y,z,alpha=1) {
    const material=alpha===1?new T.MeshStandardMaterial({color:colour}):
      new T.MeshBasicMaterial({color:colour,transparent:true,opacity:alpha,side:T.DoubleSide,depthWrite:false});
    const item=new T.Mesh(geometry,material);
    item.position.set(x,y,z);group.add(item);return item;
  }
  function box(group,x,y,z,w,h,d,colour) {
    return mesh(group,new T.BoxGeometry(w,h,d),colour,x,y,z);
  }
  const grid=new T.GridHelper(34,68,0x8da19a,0xb2c3bc);
  grid.material.transparent=true;
  grid.material.opacity=.4;
  grid.position.y=-.012;
  scene.add(grid);
  // Soft contact beneath the chassis and wheels.
  function shadow(x,z,w,d) {
    for(let i=0;i<12;i++){
      const disc=mesh(truck,new T.CircleGeometry(1,48),0x183330,x,.002,z,.046);
      disc.rotation.x=-Math.PI/2;
      disc.scale.set(w*(1-i*.045),d*(1-i*.045),1);
    }
  }
  shadow(.05,0,1.87,.95);
  for(const x of [-.79,data.rearAxle])for(const z of [-data.axleZ,data.axleZ])shadow(x,z,.36,.23);
  function carton(group,x,y,z) {
    box(group,x,y,z,.82,.59,.78,0xc79862);
    box(group,x,y,z,.12,.594,.787,0xe2bf8c);
    box(group,x+.412,y+.06,z-.17,.007,.15,.21,0xfff6db);
  }
  for(let i=-3;i<=3;i++) {
    const x=i*1.9;
    box(room,x,1.85,-4.3,.09,3.7,.1,0x255365);
    if(i===3)break;
    for(const y of [.12,1.42,2.72]) {
      box(room,x+.95,y,-4.8,1.9,.12,1,0xd66625);
      for(const offset of [.49,1.41])carton(room,x+offset,y+.36,-4.8);
    }
  }
  for(const z of [-2.7,2.7])box(room,0,.004,z,16,.008,.08,0xe8a819);
  for(let i=0;i<3;i++)for(let j=0;j<2;j++)carton(cartons,0,.305+i*.6,j*.8-.4);
  person.position.set(-4.65,0,.45);
  for(const side of [-1,1]) {
    box(person,0,.4,side*.11,.17,.8,.16,0x263952);
    box(person,0,.99,side*.26,.13,.54,.12,0x263952);
  }
  box(person,0,1.08,0,.3,.65,.41,0xffaf08);
  box(person,0,1.05,0,.31,.09,.42,0xffffff);
  mesh(person,new T.SphereGeometry(.16),0x954d32,0,1.57,0);
  mesh(person,new T.CylinderGeometry(.15,.2,.12),0xffc733,0,1.72,0);
  const dock=new T.Group(),trailer=new T.Group(),walker=person.clone();
  scene.add(dock);
  dock.add(trailer,walker);
  walker.position.set(-6.5,0,0);
  box(dock,-2,-.04,0,16,.07,11,0xc9d0cd);
  for(const z of [-2,2]){
    box(dock,-4,.009,z,11,.016,.09,0xee9914);
    for(const x of [-1,-2,-3])box(dock,x,.45,z,.13,.9,.13,0xee9914);
  }
  for(const z of [-4.5,4.5]){
    box(dock,1.2,1.6,z,4,3.2,.18,0x456470);
    for(let i=0;i<4;i++)carton(dock,-2.6+i,.3,z);
  }
  box(trailer,0,1.82,0,2.2,2.4,4.4,0x436381);
  for(let i=-9;i<10;i++)box(trailer,1.11,1.82,i*.22,.03,2.35,.045,0x7a99aa);
  box(trailer,0,1.23,-3,2,1.85,1.6,0xe4a333);
  box(trailer,0,1.72,-3.1,2.03,.7,1.45,0x233e48);
  for(const z of [-3,1.6])for(const x of [-1,1]){
    const wheel=mesh(trailer,new T.CylinderGeometry(.43,.43,.22,20),0x263335,x,.43,z);
    wheel.rotation.z=Math.PI/2;
  }
  let truckMoved=false;
  dock.visible=false;
  const swing=mesh(scene,new T.RingGeometry(1.53,2.52,80,1,-.94,1.88),0xe26914,-.79,.022,0,.52);
  swing.rotation.x=-Math.PI/2;
  const blind=mesh(scene,new T.RingGeometry(.3,6,48,1,Math.PI,.48),0x1d6da1,.28,.024,0,.32);
  blind.rotation.x=-Math.PI/2;
  const fault=new T.Group();truck.add(fault);
  const cut=box(fault,...data.tyreMark,.055,.105,.028,0xf54920);
  cut.rotation.z=.35;
  const crack=box(fault,...data.heelMark,.113,.013,.006,0xf54920);
  crack.rotation.z=.28;
  let active=0,view='home',moved=false;
  const pins=data.parts.map((part,i)=>{
    const pin=document.createElement('button');
    pin.textContent=i+1;pin.title=part.name;
    pin.setAttribute('aria-label','Locate '+part.name);
    pin.onclick=()=>select(i);
    $('pins').append(pin);
    return pin;
  });
  const groups=[/^fork_(left|right)_/,/^(tyre|tread|hub|rim)_front_/,/^mast_/,/^overhead_guard_/,/^seat_/,/^counterweight/,/^beacon/,/^side_step/];
  const selectable=[];
  model.traverse(obj=>{
    if(!obj.isMesh)return;
    const match=data.parts.findIndex(p=>p.node===obj.name);
    const id=match<0?groups.findIndex(re=>re.test(obj.name)):match;
    if(id<0)return;
    obj.userData.partId=id;
    obj.material=obj.material.clone();
    selectable.push(obj);
  });
  function highlight(){
    for(const obj of selectable){
      obj.material.emissive.setHex(obj.userData.partId===active && view==='part' && !fault.visible?0x974100:0);
    }
  }
  function draw(){
    if(renderer.xr?.isPresenting)return;
    highlight();
    renderer.render(scene,camera);
    pins.forEach((pin,i)=>{
      const pos=v(...data.parts[i].anchor).project(camera);
      if (view==='home' && i===3)pos.x-=.22;
      pin.hidden=!$('labPanel').hidden||pivot.rotation.y!==0||view==='cab'||view==='top'||(view==='part'&&i!==active)||(!exploring()&&i!==active)||pos.z>1||pos.z< -1||Math.abs(pos.x)>.96||Math.abs(pos.y)>.94||fault.visible;
      if(i===active)label(i,(pos.x+1)/2,(1-pos.y)/2,!pin.hidden && (view==='part'||!exploring()));
      pin.style.left=(pos.x+1)*50+'%';
      pin.style.top=(1-pos.y)*50+'%';
      pin.setAttribute('aria-pressed',i===active);
    });
  }
  function turn(degrees){
    pivot.rotation.y=degrees*Math.PI/180;
    $('angle').value=degrees;
    $('degrees').textContent=degrees+'°';
  }
  $('angle').oninput=()=>{
    if(view!=='top')look('top');
    turn(Number($('angle').value));
    draw();
  };
  const lab=pathLab(scene,model,pivot,camera,controls,draw,reset,{room,cartons,person,eye:data.eye});
  headset(renderer,model,data.parts,draw);
  function look(next) {
    lab.close();
    $('orbit').hidden=next==='top'||next==='cab';
    if(next!=='top')turn(0);
    view=next;
    controls.enabled=view!=='cab';
    camera.fov=view==='cab'?74:38;
    camera.updateProjectionMatrix();
    const part=data.parts[active];
    const narrow=Math.max(1,1.18/camera.aspect);
    if(next==='cab'){
      camera.position.set(...data.eye);
      camera.lookAt(-4,1,.4);
    } else {
      const target=next==='part'?v(...part.anchor).lerp(v(-.5,1,0),.11):next==='top'?v(dock.visible?-2.8:room.visible?-1.75:-.48,0,0):v(-.5,1,0);
      const delta=next==='part'?v(...part.view).multiplyScalar(1.28*narrow):
        next==='top'?v(0,(dock.visible?16:room.visible?10.9:7.6)*narrow,.001):v(-.66,.4,1).setLength(5.75*narrow);
      controls.target.copy(target);
      camera.position.copy(target).add(delta);
      controls.update();
    }
    for(const id of ['cab','top'])$(id).setAttribute('aria-pressed',next===id);
    $('hint').textContent=next==='cab'?'Illustrative eye position · switch to overhead to compare':'Drag to rotate · tap a number';
    draw();
  }
  function layers(){
    $('turn').hidden=!swing.visible;
    if(!swing.visible)turn(0);
    cartons.position.set(-2.9,0,moved?-1.65:.75);
    for(const [key,on] of Object.entries({setting:room.visible,move:moved,swing:swing.visible,blind:blind.visible})){
      $(key).setAttribute('aria-pressed',on);
    }
    $('move').hidden=!room.visible;
    $('lorry').hidden=!dock.visible;
    $('dock').setAttribute('aria-pressed',dock.visible);
    $('lorry').setAttribute('aria-pressed',truckMoved);
    trailer.position.set(-4.5,0,truckMoved?4.3:0);
    const notes=[];
    if(dock.visible)notes.push('From the driver’s seat, can you tell who is on the far side of the truck? Choose Overhead, then Move truck and compare both views.');
    if(swing.visible)notes.push('Move the slider to see the rear swing across the orange area. The model pivots about a fixed point for illustration. Real steering follows a curved path.');
    if(blind.visible)notes.push('Blue marks a viewing direction to investigate. Compare the driver’s seat with the overhead view.');
    if(room.visible)notes.push('Find the pedestrian. Move the cartons and compare the view.');
    if(notes.length)notes.push('Illustrative only. No measured clearance or safe distance is implied.');
    $('spatial').textContent=notes.join(' ');
    $('spatial').hidden=!notes.length;
    draw();
  }
  function reset(){
    dock.visible=truckMoved=false;
    room.visible=swing.visible=blind.visible=moved=fault.visible=false;
    layers();look('home');
  }
  function effect(type){
    dock.visible=truckMoved=false;
    room.visible=type==='person';
    moved=blind.visible=swing.visible=false;
    fault.visible=type==='tyre'||type==='fork';
    cut.visible=type==='tyre';crack.visible=type==='fork';
    layers();
    if(room.visible)look('cab');
    if(fault.visible){
      controls.target.copy(type==='tyre'?v(-.79,.46,.56):v(...data.heelMark));
      camera.position.copy(controls.target).add(v(-.46,.41,1.55));
      controls.update();draw();
      $('hint').textContent='Red mark · simulated damage';
    }
  }
  for(const id of ['home','top','cab'])$(id).onclick=()=>look(id);
  $('dock').onclick=()=>{
    const on=!dock.visible;
    reset();
    dock.visible=on;
    layers();
    if(on)look('cab');
  };
  $('lorry').onclick=()=>{truckMoved=!truckMoved;layers();};
  $('setting').onclick=()=>{lab.close();dock.visible=false;room.visible=!room.visible;moved=blind.visible=false;layers();look(room.visible?'top':'home');};
  $('move').onclick=()=>{moved=!moved;layers();};
  $('swing').onclick=()=>{lab.close();swing.visible=!swing.visible;layers();if(swing.visible)look('top');};
  $('blind').onclick=()=>{lab.close();dock.visible=false;blind.visible=!blind.visible;if(blind.visible)room.visible=true;layers();if(blind.visible)look('top');};
  controls.addEventListener('change',draw);
  let press;
  canvas.onpointerdown=e=>{press=[e.clientX,e.clientY];};
  canvas.onpointerup=e=>{
    if(!$('labPanel').hidden||pivot.rotation.y!==0||!exploring()||!press||Math.hypot(e.clientX-press[0],e.clientY-press[1])>5)return;
    const rect=canvas.getBoundingClientRect(), ray=new T.Raycaster();
    ray.setFromCamera(new T.Vector2((e.clientX-rect.left)*2/rect.width-1,1-(e.clientY-rect.top)*2/rect.height),camera);
    const hit=ray.intersectObject(model,true)[0];
    if(!hit)return;
    const index=hit.object.userData.partId??data.parts.findIndex(p=>p.node===hit.object.name);
    const distances=data.parts.map(p=>v(...p.anchor).distanceTo(hit.point));
    select(index>=0?index:distances.indexOf(Math.min(...distances)));
  };
  stage.append(canvas);
  function orbit(sign){
    const offset=camera.position.clone().sub(controls.target);
    offset.applyAxisAngle(v(0,1,0),sign*Math.PI/4);
    camera.position.copy(controls.target).add(offset);
    controls.update();
    draw();
  }
  $('left').onclick=()=>orbit(-1);
  $('right').onclick=()=>orbit(1);
  $('layers').hidden=$('tools').hidden=false;
  new ResizeObserver(()=>{
    camera.aspect=stage.clientWidth/stage.clientHeight;
    renderer.setSize(stage.clientWidth,stage.clientHeight,false);
    if($('labPanel').hidden)look(view);else lab.update();
  }).observe(stage);
  reset();
  return {reset,effect,refresh(){pins.forEach((pin,i)=>{pin.title=data.parts[i].name;pin.setAttribute('aria-label','Locate '+pin.title);});},
    viewpoint(){return camera.position.clone().sub(controls.target).normalize().multiplyScalar(2.4).toArray().map(n=>+n.toFixed(3));},focus(i,zoom){active=i;look(zoom?'part':'home');}};
}
