import * as T from './three.module.js';
import {softwareRenderer} from './workshop.js';
import {attachControls} from './joints.js';
import {attachYard} from './yard.js';

const $ = id => document.getElementById(id);
const v = (...xyz) => new T.Vector3(...xyz);
const parts = [
  ['Tracks','track_frame_left',/track|tread|idler|drive_sprocket|carbody/,
    'The tracks form the base of the model. Watch them as the upper structure turns.',
    'Choose Above. Move Upper structure from one end to the other. Which way do the tracks point afterwards?'],
  ['Blade','dozer_blade',/blade|dozer/,
    'The blade is attached to the lower frame. Its position is fixed in this study.',
    'Try the upper structure slider again. Compare the edge of the blade with the bucket teeth.'],
  ['Cab','cab_roof',/cab|seat|glass|windscreen|wiper|joystick|console|travel_/,
    'The cab sits on the upper structure. It turns with the boom assembly.',
    'Choose Above and turn the upper structure. Follow the roof relative to the tracks.'],
  ['Counterweight','rear_counterweight',/rear_|engine|tail_|radiator|vent|turntable/,
    'The counterweight sits behind the cab on the rotating structure.',
    'Look from above. Watch the tail as you turn the upper structure. Compare its movement with the tip of the boom.'],
  ['Boom','boom_weldment',/^boom|^swing|^slew/,
    'The boom is the first long section extending from the machine body.',
    'Choose Side. Move Boom and watch the arm and bucket follow it.'],
  ['Arm','arm_weldment',/^arm/,
    'The arm connects the end of the boom to the bucket.',
    'Move Arm. Follow the bucket and look back at the boom. Which joint stays in place?'],
  ['Bucket','bucket_cutting_edge',/^bucket/,
    'The bucket turns about the pin at the end of the arm.',
    'Choose Close up. Move Bucket and compare the cutting edge with the pin above it.']
];
const questions = [
  [2,'What turns with the cab?', 'Choose Above and move Upper structure.', ['The blade','The counterweight','The tracks'],1,
    'The counterweight and cab share the upper structure. The lower frame stays still.'],
  [6,'Which slider moves the teeth while the arm stays still?', 'Compare the last two sliders from the side.', ['Bucket','Arm','Boom'],0,
    'The bucket rotates around its own pin. Moving the arm also moves that pin.'],
  [4,'Can the slider endpoints tell you the real machine’s full reach?', 'Consider what the model actually demonstrates.', ['Yes, from the side','Yes, with all sliders at maximum','No, they only show sample poses'],2,
    'These offsets illustrate movement. They do not represent measured travel limits.']
];
function button(parent,text,action) {
  const el=document.createElement('button');
  el.textContent=text;
  el.onclick=action;
  $(parent).append(el);
  return el;
}

async function start(){
  const stage=$('stage'), scene=new T.Scene(), camera=new T.PerspectiveCamera(36,1,.03,90);
  let renderer;
  try {
    const canvas=document.createElement('canvas');
    const context=canvas.getContext('webgl2',{alpha:true,antialias:true});
    renderer=context?new T.WebGLRenderer({canvas,context}):softwareRenderer();
  } catch {renderer=softwareRenderer();}
  renderer.setPixelRatio(Math.min(devicePixelRatio,2));
  const canvas=renderer.domElement;
  const controls=new T.OrbitControls(camera,canvas);
  controls.enablePan=false;
  controls.maxPolarAngle=Math.PI*.49;
  controls.minDistance=1.6;
  controls.maxDistance=44;
  const sun=new T.DirectionalLight(0xfff4df,2.3);
  sun.position.set(-5,9,4);
  scene.add(sun,new T.HemisphereLight(0xffffff,0xa8b8b3,2));
  const data=JSON.parse($('machines').textContent);
  const bytes=Uint8Array.from(atob(data.geometry),c=>c.charCodeAt(0));
  const {scene:model}=await new T.GLTFLoader().parseAsync(bytes.buffer,'');
  scene.add(model);
  const grid=new T.GridHelper(26,52,0x78958b,0x9db6af);
  grid.material.transparent=true;
  grid.material.opacity=.45;
  grid.position.y=-.015;
  scene.add(grid);
  const base=new T.Mesh(new T.BoxGeometry(3.1,.012,2.24),new T.MeshStandardMaterial({color:0x80958d}));
  base.position.y=-.007;
  scene.add(base);
  const meshes=[];
  model.traverse(obj=>{
    if(!obj.isMesh)return;
    obj.userData.index=parts.findIndex(part=>part[2].test(obj.name));
    obj.material=obj.material.clone();
    meshes.push(obj);
  });
  let active=4, question=-1, view='home';
  const anchors=parts.map(([name,key],i)=>{
    button('parts',name,()=>choose(i));
    const obj=model.getObjectByName(key);
    obj.geometry.computeBoundingBox();
    // Use a point on the surface, even for a curved weldment with an empty centre.
    const centre=obj.geometry.boundingBox.getCenter(v());
    const positions=obj.geometry.attributes.position;
    const point=v(),temp=v();
    let best=Infinity;
    for(let n=0;n<positions.count;n++){
      temp.fromBufferAttribute(positions,n);
      const distance=temp.distanceToSquared(centre);
      if(distance<best){best=distance;point.copy(temp);}
    }
    return ()=>obj.localToWorld(point.clone());
  });
  const line=stage.querySelector('line');
  function draw(){
    renderer.render(scene,camera);
    const w=stage.clientWidth,h=stage.clientHeight;
    const pos=anchors[active]().project(camera);
    const x=(1+pos.x)*w/2,y=(1-pos.y)*h/2;
    const hidden=Math.abs(pos.z)>1||x<6||x>w-6||y<6||y>h-6;
    $('pin').hidden=$('tag').hidden=hidden;
    line.style.display=hidden?'none':'';
    if(hidden)return;
    const labelX=Math.max(84,Math.min(w-84,x+(x>w/2?-72:72)));
    $('tag').style.left=labelX+'px';
    $('pin').style.left=x+'px';
    $('pin').style.top=y+'px';
    for(const [key,value] of Object.entries({x1:labelX,y1:34,x2:x,y2:y}))line.setAttribute(key,value);
  }
  function look(next){
    view=next;
    const target=next==='close'?new T.Box3().setFromObject(model.getObjectByName(
      active===6?'bucket_curved_shell':parts[active][1])).getCenter(v()):v(-1.76,1.17,0);
    const direction={home:v(-.48,.38,1),side:v(0,.09,1),top:v(0,1,.001),close:v(-.35,.22,1)}[next];
    const distance=next==='close'? [6,5,5,5,8,5,3.5][active]*Math.max(1,1.35/camera.aspect):Math.max(7.2,12/camera.aspect);
    controls.target.copy(target);
    camera.position.copy(target).add(direction.setLength(distance));
    for(const id of ['cab-view','overhead-view'])$(id).setAttribute('aria-pressed','false');
    if(next==='top'||(next!=='close'&&[...$('joints').querySelectorAll('input')].some(s=>Number(s.value)))){
      followPose();
      return;
    }
    controls.update();
    draw();
  }
  controls.addEventListener('change',draw);
  function resize(){
    camera.aspect=stage.clientWidth/stage.clientHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(stage.clientWidth,stage.clientHeight,false);
    look(view);
  }
  for(const id of ['home','side','top','close'])$(id).onclick=()=>look(id);
  for(const id of ['left','right'])$(id).onclick=()=>{
    camera.position.sub(controls.target).applyAxisAngle(v(0,1,0),id==='left'?-.45:.45).add(controls.target);
    controls.update();
  };
  function focus(i){
    active=i;
    $('tag').textContent=parts[i][0];
    for(const obj of meshes)obj.material.emissive.setHex(obj.userData.index===i?0x9b5300:0);
    Array.from($('parts').children).forEach((el,n)=>el.setAttribute('aria-pressed',n===i));
    if($('cab-view').getAttribute('aria-pressed')==='true')look('home');
    if(view==='close'||anchors[i]().project(camera).toArray().some(a=>Math.abs(a)>1))look(view);
    draw();
  }
  function mode(test){
    $('explore').setAttribute('aria-pressed',!test);
    $('quiz').setAttribute('aria-pressed',test);
    $('study').hidden=test;
    $('feedback').textContent='';
    $('answers').replaceChildren();
  }
  function choose(i){
    question=-1;
    $('yard-task').hidden=true;
    mode(false);
    focus(i);
    $('step').textContent='Part '+(i+1)+' of '+parts.length;
    $('title').textContent=parts[i][0];
    $('description').textContent=parts[i][3];
    $('task').textContent=parts[i][4];
    $('next').hidden=false;
    $('next').textContent=i===parts.length-1?'Test yourself →':'Next part →';
  }
  function ask(i){
    $('yard-task').hidden=true;
    mode(true);
    question=i;
    const [part,title,task,answers,correct,why]=questions[i];
    $('joints').querySelector('button').click();
    look(i===0?'top':'side');
    focus(part);
    $('step').textContent='Question '+(i+1)+' of '+questions.length;
    $('title').textContent=title;
    $('description').textContent='';
    $('task').textContent=task;
    $('next').hidden=true;
    answers.forEach((answer,n)=>button('answers',answer,()=>{
      if(n!==correct){
        $('feedback').textContent='Try again. '+task;
        return;
      }
      $('feedback').textContent='Correct. '+why;
      for(const el of $('answers').children)el.disabled=true;
      $('next').hidden=false;
      $('next').textContent=i===questions.length-1?'Complete · Explore again':'Next question →';
    }));
  }
  $('explore').onclick=()=>choose(active);
  $('quiz').onclick=()=>ask(0);
  $('next').onclick=()=>{
    if(question===questions.length-1){look('home');choose(0);}
    else if(question>=0)ask(question+1);
    else if(active===parts.length-1)ask(0);
    else choose(active+1);
  };
  let down;
  canvas.addEventListener('pointerdown',e=>{down=[e.clientX,e.clientY];});
  canvas.addEventListener('click',e=>{
    if(question>=0||!down||Math.hypot(e.clientX-down[0],e.clientY-down[1])>5)return;
    const r=canvas.getBoundingClientRect(),ray=new T.Raycaster();
    ray.setFromCamera(new T.Vector2(2*(e.clientX-r.left)/r.width-1,1-2*(e.clientY-r.top)/r.height),camera);
    const hit=ray.intersectObjects(meshes,false)[0];
    if(hit?.object.userData.index>=0)choose(hit.object.userData.index);
  });
  function followPose(){
    syncYard();
    const offset=camera.position.clone().sub(controls.target);
    if($('cab-view').getAttribute('aria-pressed')==='true'){
      $('cab-view').click();
      return;
    }
    if($('overhead-view').getAttribute('aria-pressed')==='true'){draw();return;}
    if(view==='top'){
      controls.target.set(0,0,0);
      offset.setLength(25/Math.min(camera.aspect,1));
    }else if(view==='close'){
      controls.target.copy(anchors[active]());
    }else{
      const bounds=new T.Box3().setFromObject(model,true);
      const size=bounds.getSize(v());
      bounds.getCenter(controls.target);
      offset.setLength(Math.max(7.2,1.85*size.y+2,1.83*Math.hypot(size.x,size.z)/camera.aspect));
    }
    camera.position.copy(controls.target).add(offset);
    controls.update();
    draw();
  }
  attachControls(model,$('joints'),followPose);
  const syncYard=attachYard(T,{scene,model,camera,controls,draw});
  stage.append(canvas);
  resize();
  if(['#bucket','#teeth-down'].includes(location.hash)){
    choose(6);
    look('side');
    const down=location.hash==='#teeth-down';
    document.querySelectorAll('.poses button')[down?4:1].click();
    if(!down)look('close');
  }else choose(0);
  new ResizeObserver(resize).observe(stage);
}
start().catch(error=>{
  $('tag').style.left='50%';
  $('tag').textContent='Model unavailable. Reload or try the offline copy.';
  console.error(error);
});
