// A diagrammatic yard layer for observation exercises; no operational geometry.
export function attachYard(T, {scene,model,camera,controls,draw}) {
  const $=id=>document.getElementById(id), v=(x,y,z)=>new T.Vector3(x,y,z);
  const bounds=new T.Box3().setFromObject(model), centre=bounds.getCenter(v(0,0,0));
  const yard=new T.Group(); yard.name='Illustrative construction yard'; scene.add(yard);
  const ground=new T.Mesh(new T.BoxGeometry(22,.04,16),new T.MeshStandardMaterial({color:0xd9dfd4,roughness:1}));
  ground.position.set(centre.x,-.045,centre.z); yard.add(ground);
  const stripeMat=new T.MeshStandardMaterial({color:0xf0bf45,roughness:1});
  function box(name,x,y,z,sx,sy,sz,color){
    const m=new T.Mesh(new T.BoxGeometry(sx,sy,sz),new T.MeshStandardMaterial({color,roughness:.86}));
    m.name=name; m.position.set(centre.x+x,y,centre.z+z); yard.add(m); return m;
  }
  function line(x,z,length,alongX=true){
    const m=new T.Mesh(new T.BoxGeometry(alongX?length:.055,.012,alongX?.055:length),stripeMat);
    m.position.set(centre.x+x,.002,centre.z+z); yard.add(m);
  }
  // Marked aisle, storage stacks, a barrier and a plainly illustrative person.
  for(let i=-2;i<=2;i++) line(i*.68,-5.5,1.05,false);
  for(const z of [-4.7,5.45])line(0,z,18);
  for(let i=-8;i<=8;i+=2)line(i,3.6,1.25);
  for(let i=-3;i<=3;i++){
    box('Fence post',i*3,.73,6.25,.1,1.46,.1,0x556869);
    if(i<3)for(const y of [.4,1.15])box('Fence rail',i*3+1.5,y,6.25,3,.07,.07,0x758789);
  }
  box('Pallet load A',-5,.58,-2.2,1.45,1.16,1.05,0xa96f42);
  box('Pallet load B',-5,.42,-.95,1.45,.84,1.05,0xc58a54);
  box('Crate',4.4,.72,-3.0,1.35,1.44,1.35,0x64867c);
  box('Barrier rail',3.4,.48,3.0,2.8,.12,.14,0xd7952e);
  for(const x of [2.1,4.7]){
    box('Barrier foot',x,.08,3,.24,.16,.51,0x455e59);
    box('Barrier post',x,.3,3,.09,.53,.11,0x455e59);
  }
  for(let i=0;i<7;i++)box('Barrier stripe',2.2+i*.4,.48,3,.19,.123,.144,0xfff2da);
  const person=new T.Group(); person.name='Illustrative pedestrian figure';
  person.position.set(centre.x+2.65,0,centre.z+4.15); yard.add(person);
  const cloth=new T.MeshStandardMaterial({color:0xe29c26,roughness:.8}), dark=new T.MeshStandardMaterial({color:0x334c49,roughness:.9});
  const torso=new T.Mesh(new T.CylinderGeometry(.15,.19,.72,10),cloth); torso.position.y=.92; person.add(torso);
  const head=new T.Mesh(new T.SphereGeometry(.16,12,8),new T.MeshStandardMaterial({color:0xc89170})); head.position.y=1.38; person.add(head);
  for(const x of [-.09,.09]){const leg=new T.Mesh(new T.CylinderGeometry(.065,.075,.48,8),dark);leg.position.set(x,.25,0);person.add(leg);}
  for(const x of [-.235,.235]){
    const arm=new T.Mesh(new T.CylinderGeometry(.052,.064,.54,10),dark);
    arm.position.set(x,.94,0);person.add(arm);
  }
  const hat=new T.Mesh(new T.CylinderGeometry(.158,.193,.14,18),cloth);
  hat.position.y=1.51;person.add(hat);
  const tape=new T.Mesh(new T.CylinderGeometry(.18,.18,.075,14),new T.MeshStandardMaterial({color:0xf2efdd}));
  tape.position.y=.88;person.add(tape);
  // Project the attachment onto the ground to show the current radius.
  const sweep=new T.Group(); sweep.name='Illustrative sweep layer'; scene.add(sweep);
  const radius=1, pivot=model.getObjectByName('upper')||model;
  const fan=new T.Mesh(new T.RingGeometry(radius-.018,radius,64),new T.MeshBasicMaterial({color:0xe88721,transparent:true,opacity:.8,side:T.DoubleSide,depthWrite:false}));
  fan.rotation.x=-Math.PI/2;
  const p=pivot.getWorldPosition(v(0,0,0)); sweep.position.set(p.x,.018,p.z); sweep.add(fan);
  const trace=new T.Mesh(new T.BoxGeometry(.07,.035,3.6),new T.MeshBasicMaterial({color:0xb95214}));
  sweep.add(trace);
  const rear=new T.Mesh(new T.RingGeometry(1.39,1.44,80),new T.MeshBasicMaterial({color:0x13786d,side:T.DoubleSide}));
  rear.rotation.x=-Math.PI/2;
  sweep.add(rear);
  function sync(){
    const end=new T.Box3().setFromObject(model.getObjectByName('bucket_cutting_edge'),true).getCenter(v(0,0,0));
    const dx=end.x-p.x,dz=end.z-p.z,length=Math.hypot(dx,dz);
    fan.scale.set(length,length,1);
    trace.position.set(dx/2,.016,dz/2);
    trace.rotation.y=Math.atan2(dx,dz);
    trace.scale.z=length/3.6;
  }
  sync();
  const toggle=(id,group,label)=>{const b=$(id);b.onclick=()=>{group.visible=!group.visible;b.setAttribute('aria-pressed',String(group.visible));b.textContent=label+': '+(group.visible?'on':'off');draw();};};
  toggle('yard-toggle',yard,'Yard'); toggle('sweep-toggle',sweep,'Sweep layer');
  yard.visible=sweep.visible=false;
  function setView(mode){
    if(mode==='cab'){
      controls.target.copy(pivot.localToWorld(v(.35,.15,4.6)));
      camera.position.copy(pivot.localToWorld(v(-.21,1.4,.52)));
    } else {
      controls.target.set(centre.x,Math.max(.65,centre.y*.2),centre.z);
      camera.position.set(centre.x,Math.max(21,23/camera.aspect),centre.z+.001);
    }
    controls.update(); draw();
    $('cab-view').setAttribute('aria-pressed',String(mode==='cab'));
    $('overhead-view').setAttribute('aria-pressed',String(mode==='overhead'));
  }
  function ensureYard(){if(!yard.visible)$('yard-toggle').click();}
  $('cab-view').onclick=()=>{ensureYard();setView('cab');};
  $('overhead-view').onclick=()=>{ensureYard();setView('overhead');};
  $('home').addEventListener('click',()=>{
    $('cab-view').setAttribute('aria-pressed','false');$('overhead-view').setAttribute('aria-pressed','false');
  });
  $('yard-quiz').onclick=()=>{
    ensureYard();
    $('yard-task').hidden=false; $('yard-feedback').textContent='';
    const answers=$('yard-answers'); answers.replaceChildren();
    for(const [i,text] of ['Overhead view','Cab view','Neither view'].entries()){
      const b=document.createElement('button');b.type='button';b.textContent=text;
      b.onclick=()=>{
        for(const q of answers.children)q.disabled=true;
        $('yard-feedback').textContent=i===0
          ?'That view shows more of the surrounding layout in this illustration. It does not establish what a real operator can see.'
          :'Compare the camera framing: the overhead view shows more of this diagrammatic layout. Neither view establishes real-world visibility.';
      };answers.append(b);
    }
  };
  for(const id of ['side','top','close','left','right'])$(id).addEventListener('click',()=>{
    $('cab-view').setAttribute('aria-pressed','false');$('overhead-view').setAttribute('aria-pressed','false');
  });
  return sync;
}
