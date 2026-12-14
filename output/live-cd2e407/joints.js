// Angles are visual offsets from the exported pose, not operating limits.
const joints = [
  ["upper","Upper structure", "y",-180,180],
  ["boom","Boom","z",-65,7],
  ["arm","Arm","z",0,125],
  ["bucket","Bucket","z",-69,36]
];

// Retain each barrel's measured length and solve the visible rod span between pins.
// Cylinder meshes in this GLB run along local Y. All endpoints use the carrier frame.
function cylinder(model,link) {
  const part=suffix=>model.getObjectByName(link+"_cylinder_"+suffix);
  const base=part("base_pin"),tip=part("rod_pin"),barrel=part("barrel");
  const rod=part("rod"),gland=part("gland"),clevis=part("clevis");
  const carrier=base.parent;
  function endpoint(){
    return carrier.worldToLocal(tip.getWorldPosition(tip.position.clone()));
  }
  const origin=base.position.clone();
  // The revised Blender export has separate frames for the rigid rod and
  // barrel. Aim both along the pin axis and translate the rod without scaling.
  const barrelFrame=part('barrel_frame'),rodFrame=part('rod_frame');
  if(barrelFrame&&rodFrame){
    const rest=barrelFrame.quaternion.clone();
    const axis=origin.clone().set(0,1,0).applyQuaternion(rest);
    return ()=>{
      const end=endpoint();
      const direction=end.clone().sub(origin).normalize();
      barrelFrame.quaternion.setFromUnitVectors(axis,direction).multiply(rest);
      rodFrame.quaternion.copy(barrelFrame.quaternion);
      rodFrame.position.copy(end);
    };
  }
  const initial=endpoint().sub(origin);
  const length=initial.length();
  const axis=initial.clone().normalize();
  const fixed=[barrel,gland,rod].map(mesh=>({
    mesh,position:mesh.position.clone().sub(origin),rotation:mesh.quaternion.clone()
  }));
  const restScale=rod.scale.y;
  return ()=>{
    const point=endpoint(),direction=point.clone().sub(origin);
    const span=direction.length();
    direction.normalize();
    const rotation=barrel.quaternion.clone().setFromUnitVectors(axis,direction);
    for(const {mesh,position,rotation:rest} of fixed){
      mesh.position.copy(position).applyQuaternion(rotation).add(origin);
      mesh.quaternion.copy(rotation).multiply(rest);
    }
    clevis.position.copy(point);
    rod.position.addScaledVector(direction,(span-length)/2);
    rod.scale.y=restScale*(span-.72*length)/(.28*length);
  };
}

export function attachControls(model,panel,render){
  const cylinders=["boom","arm","bucket"].map(link=>cylinder(model,link));
  // Keep the illustrated attachment above the model's floor. The root can be
  // translated and uniformly scaled by the comparison viewer.
  const moving=[];
  model.getObjectByName('boom').traverse(o=>{
    if(o.isMesh&&!o.name.includes('cylinder'))moving.push(o);
  });
  function belowFloor(){
    model.updateMatrixWorld(true);
    const floor=model.matrixWorld.elements[13]+0.025*model.scale.y;
    for(const o of moving){
      const m=o.matrixWorld.elements,p=o.geometry.attributes.position;
      for(let i=0;i<p.count;i++){
        if(m[1]*p.getX(i)+m[5]*p.getY(i)+m[9]*p.getZ(i)+m[13]<floor)return true;
      }
    }
    return false;
  }
  function update(){
    let lifted=false;
    const boom=bindings[1];
    if(belowFloor()){
      let low=+boom.slider.value,high=+boom.slider.min;
      while(low-high>1){
        const middle=Math.floor((low+high)/2);
        boom.slider.value=middle;
        boom.apply();
        if(belowFloor())low=middle;else high=middle;
      }
      boom.slider.value=high;
      boom.apply();
      lifted=true;
    }
    note.textContent=(lifted?'Boom raised to keep the attachment above the display floor. ':'')+
      'In Reach, slide Bucket left to point the teeth down. Moving the boom or arm changes their direction. Model offsets only. No collision or load simulation.';
    model.updateMatrixWorld(true);
    cylinders.forEach(sync=>sync());
    render();
  }
  const bindings=[];
  panel.replaceChildren();
  for(const [name,title,axis,min,max] of joints){
    const joint=model.getObjectByName(name);
    if(!joint)throw new Error("Missing pivot "+name);
    const start=joint.quaternion.clone();
    const label=document.createElement("label");
    label.textContent=title;
    const slider=document.createElement("input");
    const readout=document.createElement("output");
    Object.assign(slider,{type:"range",min,max,step:1,value:0,id:"pose-"+name});
    slider.setAttribute("aria-label",title);
    readout.setAttribute("for",slider.id);
    function apply(){
      joint.quaternion.copy(start);
      joint["rotate"+axis.toUpperCase()]((name==="arm"?-1:1)*Number(slider.value)*Math.PI/180);
      readout.value=slider.value+"°";
    }
    slider.oninput=()=>{stop();apply();update();};
    apply();
    label.append(readout,slider);
    panel.append(label);
    bindings.push({slider,apply});
  }
  const reset=document.createElement("button");
  reset.textContent="Restore pose";
  reset.onclick=()=>{
    stop();
    for(const {slider,apply} of bindings){slider.value=0;apply();}
    update();
  };
  const note=document.createElement("p");
  note.textContent="Choose Play movement or adjust a joint. Angles are offsets from folded. Arm shows outward travel. These are model examples, not operating limits.";
  const presets=document.createElement("div");
  presets.className="poses";
  const raised=[0,-65,110,0],reach=[0,-30,103,0],open=[0,-30,103,0];
  const turn=[28,-30,103,0],curl=[0,-45,105,36];
  const play=document.createElement('button');
  let frame;
  function stop(){
    cancelAnimationFrame(frame);
    frame=null;
    play.textContent='Play movement';
  }
  function setPose(values){
    bindings.forEach(({slider,apply},i)=>{slider.value=values[i];apply();});
    update();
  }
  for(const [title,values] of [['Raised',raised],['Reach',reach],['Turned',turn],['Curl',curl],['Teeth down',[0,-30,103,-69]]]){
    const button=document.createElement("button");
    button.textContent=title;
    button.onclick=()=>{
      stop();
      setPose(values);
    };
    presets.append(button);
  }
  const high=[0,-55,110,0],mid=[0,-45,105,0];
  const path=[[0,0,0,0],[0,-28,0,0],[0,-28,60,0],open,[0,-30,103,-69],open,raised,mid,curl];
  stop();
  play.onclick=()=>{
    if(frame){stop();return;}
    play.textContent='Stop movement';
    const start=performance.now();
    function tick(now){
      if(!play.isConnected){stop();return;}
      const phase=Math.max(0,(now-start)/1050);
      const n=Math.floor(phase);
      if(n>=path.length-1){setPose(curl);stop();return;}
      const f=(1-Math.cos(Math.PI*(phase-n)))/2;
      setPose(path[n].map((x,i)=>Math.round(x+(path[n+1][i]-x)*f)));
      frame=requestAnimationFrame(tick);
    }
    frame=requestAnimationFrame(tick);
  };
  presets.append(play);
  panel.append(reset,note,presets);
  panel.hidden=false;
}
