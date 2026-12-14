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
  box('Pallet load A',-5,.58,-2.2,1.45,1.16,1.05,0xa96f42);
  box('Pallet load B',-5,.42,-.95,1.45,.84,1.05,0xc58a54);
  box('Crate',4.4,.72,-3.0,1.35,1.44,1.35,0x64867c);
  box('Barrier rail',3.4,.48,3.0,2.8,.12,.14,0xd7952e);
  box('Barrier foot',3.4,.12,3.0,.25,.24,.55,0x455e59);
  const person=new T.Group(); person.name='Illustrative pedestrian figure';
  person.position.set(centre.x+2.65,0,centre.z+4.15); yard.add(person);
  const cloth=new T.MeshStandardMaterial({color:0xe29c26,roughness:.8}), dark=new T.MeshStandardMaterial({color:0x334c49,roughness:.9});
  const torso=new T.Mesh(new T.CylinderGeometry(.15,.19,.72,10),cloth); torso.position.y=.92; person.add(torso);
  const head=new T.Mesh(new T.SphereGeometry(.16,12,8),new T.MeshStandardMaterial({color:0xc89170})); head.position.y=1.38; person.add(head);
  for(const x of [-.09,.09]){const leg=new T.Mesh(new T.CylinderGeometry(.065,.075,.48,8),dark);leg.position.set(x,.25,0);person.add(leg);}
  // Schematic swept footprint, independent of the articulated machinery pose.
  const sweep=new T.Group(); sweep.name='Illustrative sweep layer'; scene.add(sweep);
  const radius=3.15, pivot=model.getObjectByName('upper')||model;
  const fan=new T.Mesh(new T.RingGeometry(radius-.12,radius,64),new T.MeshBasicMaterial({color:0xe88721,transparent:true,opacity:.8,side:T.DoubleSide,depthWrite:false}));
  fan.rotation.x=-Math.PI/2;
  const p=pivot.getWorldPosition(v(0,0,0)); sweep.position.set(p.x,.018,p.z); sweep.add(fan);
  const trace=new T.Mesh(new T.BoxGeometry(.07,.035,3.6),new T.MeshBasicMaterial({color:0xb95214}));
  trace.name='Moving upper structure trace'; trace.position.set(0,.08,1.8); pivot.add(trace);
  const toggle=(id,group,label)=>{const b=$(id);b.onclick=()=>{group.visible=!group.visible;b.setAttribute('aria-pressed',String(group.visible));b.textContent=label+': '+(group.visible?'on':'off');draw();};};
  toggle('yard-toggle',yard,'Yard'); toggle('sweep-toggle',sweep,'Sweep layer');
  $('sweep-toggle').addEventListener('click',()=>{trace.visible=sweep.visible;});
  function setView(mode){
    if(mode==='cab'){
      const cab=model.getObjectByName('cab_roof');
      const cabBox=cab?new T.Box3().setFromObject(cab):bounds;
      const eye=cabBox.getCenter(v(0,0,0));
      controls.target.set(centre.x+.25,centre.y*.18,centre.z+4.8);
      camera.position.set(eye.x,Math.max(.75,eye.y-.48),eye.z+.12);
    } else {
      controls.target.set(centre.x,Math.max(.65,centre.y*.2),centre.z);
      camera.position.set(centre.x,centre.y+17,centre.z+.001);
    }
    controls.update(); draw();
    $('cab-view').setAttribute('aria-pressed',String(mode==='cab'));
    $('overhead-view').setAttribute('aria-pressed',String(mode==='overhead'));
  }
  $('cab-view').onclick=()=>setView('cab'); $('overhead-view').onclick=()=>setView('overhead');
  $('home').addEventListener('click',()=>{
    $('cab-view').setAttribute('aria-pressed','false');$('overhead-view').setAttribute('aria-pressed','false');
  });
  $('yard-quiz').onclick=()=>{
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
  draw();
}
