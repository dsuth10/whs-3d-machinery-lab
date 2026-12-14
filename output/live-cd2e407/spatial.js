import * as T from './three.module.js';
const $=id=>document.getElementById(id);

export function pathLab(scene,model,pivot,camera,controls,draw,reset,{room,cartons,person,eye}){
  const lab=new T.Group();
  scene.add(lab);
  const height=new T.Box3().setFromObject(model).max.y;
  const start=pivot.position.clone();
  const blue=new T.MeshBasicMaterial({color:0x087b83});
  const amber=new T.MeshBasicMaterial({color:0xc55518});
  const unit=new T.BoxGeometry(1,1,1);
  function bar(x,y,z,w,h,d,material){
    const obj=new T.Mesh(unit,material);
    obj.position.set(x,y,z);
    obj.scale.set(w,h,d);
    lab.add(obj);
    return obj;
  }
  const panel=$('labPanel'),slider=$('parameter');
  let frame,place,running=false,seat=false,shifted=false,reveal=false;
  function pause(){
    cancelAnimationFrame(frame);
    running=false;
    $('play').textContent='Run illustration';
  }
  function close(){
    if(panel.hidden)return;
    pause();
    room.visible=false;
    controls.enabled=true;
    panel.hidden=true;
    $('lab').setAttribute('aria-pressed',false);
    lab.clear();
    $('hint').textContent='Drag to rotate · tap a number';
    pivot.position.copy(start);
    pivot.rotation.y=0;
    draw();
  }
  function update(){
    pause();
    lab.clear();
    const kind=$('experiment').value,value=Number(slider.value);
    const corner=kind==='corner',turning=kind==='curve'||corner,gate=kind==='height';
    $('cornerControls').hidden=!corner;
    $('evidence').textContent='';
    room.visible=corner;
    controls.enabled=true;
    if(corner){
      cartons.position.set(-2.9,0,shifted?-1.65:.75);
      $('shift').setAttribute('aria-pressed',shifted);
      $('trace').setAttribute('aria-pressed',reveal);
      $('trace').textContent=reveal?'Hide sweep':'Reveal sweep';
      $('perspective').textContent=seat?'View from above':'View from seat';
    }
    const metres=gate?2:turning?value:value+value*value/4;
    $('measure').value=value.toFixed(1)+(kind==='stop'?' m/s':' m');
    $('result').textContent=turning?'The teal line traces the model’s pivot. A full circle at this radius has a diameter of '+(2*value).toFixed(1)+' m. Compare the tail with the line.':
      gate?'The model is '+height.toFixed(2)+' m high. The beam is '+Math.abs(height-value).toFixed(2)+' m '+(value>=height?'above':'below')+' its highest point. Change the beam height to compare.':
      'At constant speed for 1 s the marker travels '+value.toFixed(2)+' m in teal. With an invented deceleration of 2 m/s² it travels another '+(value*value/4).toFixed(2)+' m in orange. Total '+metres.toFixed(2)+' m.';
    function pose(t){
      const a=turning?t*Math.PI/2:0;
      return [start.x-(turning?value*Math.sin(a):t*metres),turning?value*(1-Math.cos(a)):0,a];
    }
    const overhead=()=>{
      camera.position.set(-2.1,Math.max(13,14/camera.aspect),.8);
      camera.lookAt(-2.1,0,.799);
    };
    if(corner){
      $('result').textContent='Predict where the rear and fork tips will travel. Scrub the path, then reveal the sweep. Compare the seat view with the stack in each position.';
    }
    const stackBox=new T.Box3().setFromObject(cartons);
    const ray=new T.Raycaster();
    const origin=new T.Vector3(),direction=new T.Vector3();
    place=t=>{
      $('progress').value=Math.round(t*100);
      const [x,z,a]=pose(t);
      pivot.position.set(x,0,z);
      pivot.rotation.y=a;
      if(corner){
        model.updateWorldMatrix(true,true);
        model.localToWorld(origin.set(...eye));
        let blocked=0;
        for(const h of [.55,1.18,1.72]){
          direction.copy(person.position);
          direction.y=h;
          direction.sub(origin);
          ray.far=direction.length();
          ray.set(origin,direction.normalize());
          if(ray.intersectObject(cartons,true).length)blocked++;
        }
        let contact=false;
        model.traverse(obj=>{
          if(obj.isMesh&&!contact&&stackBox.intersectsBox(new T.Box3().setFromObject(obj)))contact=true;
        });
        $('evidence').textContent='Cartons interrupt '+blocked+' of 3 sample lines to the pedestrian. Other obstructions are excluded. '+(contact?'A model bounding box overlaps the stack.':'No stack overlap detected in this pose.')+(reveal?' Orange follows the rear. Teal follows the forks.':'');
        if(seat){
          camera.position.copy(origin);
          camera.lookAt(model.localToWorld(direction.set(-4,1,.4)));
        }else overhead();
      }
      draw();
    };
    if(corner){
      if(reveal)for(let n=0;n<=32;n++){
        const [x,z,a]=pose(n/32);
        for(const [offset,width,mat] of [[1.95,1.1,amber],[-1.45,.95,blue]]){
          bar(x+offset*Math.cos(a),.025,z-offset*Math.sin(a),.12,.035,width,mat).rotation.y=a;
        }
      }
    }else if(gate){
      for(const z of [-1.6,1.6])bar(-2.5,value/2,z,.1,value, .1,blue);
      bar(-2.5,value+.07,0,.15,.14,3.3,amber);
    }else for(let n=0;n<=64;n++){
      const [x,z,a]=pose(n/64);
      bar(x,.03,z,.16,.04,.085,turning||n*metres/64<=value?blue:amber).rotation.y=a;
    }
    const centre=new T.Vector3(-.8-metres/2,gate?1.25:0,turning?value/2:0);
    controls.target.copy(centre);
    camera.position.copy(centre).add(new T.Vector3(0,gate?.09:1,gate?1:.001).setLength(
      Math.max(7,turning?2*(value+3):6,(metres+5)*1.65/camera.aspect)));
    controls.maxDistance=Math.max(16,camera.position.distanceTo(centre)+1);
    controls.update();
    if(corner)controls.enabled=false;
    place(Number($('progress').value)/100);
  }
  function setup(){
    seat=shifted=reveal=false;
    $('progress').value=0;
    const [name,min,max,value]={
      corner:['Path radius',1.5,4,2.5],
      curve:['Path radius',1.5,4,2.5],
      stop:['Starting speed',.5,3,2],
      height:['Beam underside',1.6,3,2.4]
    }[$('experiment').value];
    $('quantity').textContent=name;
    Object.assign(slider,{min,max,step:.1,value});
    update();
  }
  $('lab').onclick=()=>{
    const open=panel.hidden;
    reset();
    if(!open)return;
    panel.hidden=false;
    $('hint').textContent='Drag to rotate · sample path';
    $('lab').setAttribute('aria-pressed',true);
    setup();
  };
  $('play').onclick=()=>{
    if(running){pause();return;}
    running=true;
    $('play').textContent='Pause';
    const startTime=performance.now();
    const reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;
    const current=Number($('progress').value)/100;
    const initial=current===1?0:current;
    function tick(now){
      const t=reduced?1:Math.min(1,(now-startTime)/3200);
      const speed=Number(slider.value);
      const elapsed=t*(1+speed/2),braking=Math.max(0,elapsed-1);
      const fraction=$('experiment').value==='stop'?(speed*elapsed-braking*braking)/(speed+speed*speed/4):t;
      place(initial+(1-initial)*fraction);
      if(t<1)frame=requestAnimationFrame(tick);else pause();
    }
    tick(startTime);
  };
  $('progress').oninput=()=>{pause();place(Number($('progress').value)/100);};
  $('perspective').onclick=()=>{seat=!seat;update();};
  $('shift').onclick=()=>{shifted=!shifted;update();};
  $('trace').onclick=()=>{reveal=!reveal;update();};
  slider.oninput=update;
  $('experiment').onchange=setup;
  return {close,update};
}

// Keep the desktop scene intact. Render a separate tabletop copy in immersive mode.
export function headset(renderer,model,parts,draw){
  const button=$('vr'),message=$('xrStatus');
  function status(text){message.hidden=false;message.textContent=text;}
  button.onclick=async()=>{
    if(!renderer.xr||!navigator.xr){
      status('Headset mode needs WebXR, HTTPS and a compatible browser. Use the rotation controls on this screen.');
      return;
    }
    let session;
    try{
      session=await navigator.xr.requestSession('immersive-vr');
      const world=new T.Scene(),cam=new T.PerspectiveCamera(60,1,.01,50);
      world.background=new T.Color(0xdcece6);
      world.add(new T.HemisphereLight(0xffffff,0xa1b5b2,2.5));
      const key=new T.DirectionalLight(0xffffff,2);
      key.position.set(-3,6,4);
      world.add(key);
      const stand=new T.Group(),copy=model.clone();
      copy.position.x=.48;
      stand.position.set(0,-.45,-1.55);
      stand.scale.setScalar(.32);
      stand.add(copy);
      world.add(stand);
      const table=new T.GridHelper(5,10,0x30544d,0x758c87);
      stand.add(table);
      const card=document.createElement('canvas');
      card.width=1024;card.height=160;
      const ctx=card.getContext('2d'),texture=new T.CanvasTexture(card);
      const label=new T.Mesh(new T.PlaneGeometry(1.6,.25),new T.MeshBasicMaterial({map:texture}));
      label.position.set(0,.44,-1.55);
      world.add(label);
      const pin=new T.Mesh(new T.SphereGeometry(.115),new T.MeshBasicMaterial({color:0xffb800}));
      copy.add(pin);
      let i=0;
      function show(){
        pin.position.set(...parts[i].anchor);
        ctx.fillStyle='#143934';ctx.fillRect(0,0,1024,160);
        ctx.fillStyle='white';ctx.textAlign='center';ctx.font='bold 54px sans-serif';
        ctx.fillText((i+1)+'  '+parts[i].name,512,66,980);
        ctx.font='34px sans-serif';
        ctx.fillText('Select for next part  •  Squeeze to rotate',512,129);
        texture.needsUpdate=true;
      }
      show();
      const next=()=>{i=(i+1)%parts.length;show();};
      const rotate=()=>{stand.rotation.y+=Math.PI/4;};
      session.addEventListener('select',next);
      session.addEventListener('squeeze',rotate);
      session.addEventListener('end',()=>{
        renderer.setAnimationLoop(null);
        renderer.xr.enabled=false;
        for(const o of [pin,label,table]){o.geometry.dispose();o.material.dispose();}
        texture.dispose();
        button.disabled=false;
        status('Headset session ended.');
        draw();
      },{once:true});
      renderer.xr.enabled=true;
      renderer.xr.setReferenceSpaceType('local');
      await renderer.xr.setSession(session);
      button.disabled=true;
      renderer.setAnimationLoop(()=>renderer.render(world,cam));
    }catch{
      if(session)await session.end().catch(()=>{});
      status('Headset session unavailable. Check device pairing and immersive permissions, or continue on screen.');
    }
  };
}
