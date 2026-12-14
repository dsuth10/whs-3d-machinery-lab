const $=id=>document.getElementById(id);
const clone=x=>JSON.parse(JSON.stringify(x));
const textFields=['name','info','prompt','review','source'];
function check(ok){if(!ok)throw Error('Check the machine, fields, sequence, answers and media in this draft.');}
function plain(value){check(typeof value==='string' && value.trim() && value.length<=1600);return value;}
function vector(value){
  check(Array.isArray(value)&&value.length===3&&value.every(n=>Number.isFinite(n)&&Math.abs(n)<=10));
  return value;
}
// Copy known fields only. Keep geometry and the mesh identity of each part fixed.
function validate(input,base){
  const out=clone(base);
  check(input.model===base.model&&input.parts.length===base.parts.length);
  out.title=plain(input.title);
  check(out.title.length<=100);
  out.parts.forEach((p,i)=>{
    const src=input.parts[i];
    check(src.node===p.node);
    for(const key of textFields)p[key]=plain(src[key]);
    check(p.name.length<=60);
    p.view=vector(src.view);
    check(Math.hypot(...p.view)>.4);
    p.anchor=vector(src.anchor);
    for(const key of ['image','audio','video']){
      delete p[key];
      if(!src[key])continue;
      const type={image:'image/(png|jpeg|webp)',audio:'audio/(mpeg|wav|ogg)',video:'video/(mp4|webm)'}[key];
      check(typeof src[key]==='string'&&new RegExp('^data:'+type+';base64,').test(src[key]));
      atob(src[key].split(',')[1]);
      p[key]=src[key];
    }
    p.alt=p.image?plain(src.alt):'';
  });
  check(Array.isArray(input.sequence)&&input.sequence.length===out.parts.length&&out.parts.every((_,i)=>input.sequence.includes(i)));
  out.sequence=input.sequence;
  check(input.scenarios.length===out.scenarios.length);
  out.scenarios.forEach((s,i)=>{
    const src=input.scenarios[i];
    check(Array.isArray(src.options)&&src.options.length===3&&[0,1,2].includes(src.answer));
    for(const key of ['title','story','feedback'])s[key]=plain(src[key]);
    s.options=src.options.map(plain);
    s.answer=src.answer;
  });
  return out;
}

export function resources(parent,p){
  if(p.source){
    const source=document.createElement('p');
    source.className='source';
    source.textContent='Reference · '+p.source;
    parent.append(source);
  }
  for(const key of ['image','audio','video']){
    if(!p[key])continue;
    const el=document.createElement(key==='image'?'img':key);
    if(key==='image')el.alt=p.alt;
    else {el.controls=true;el.preload='none';}
    el.src=p[key];
    parent.append(el);
  }
}
function download(name,content,type){
  const a=document.createElement('a');
  a.href=URL.createObjectURL(new Blob([content],{type}));
  a.download=name;
  a.click();
  setTimeout(()=>URL.revokeObjectURL(a.href),30000);
}
export function author(data,original,geometry,preview,viewpoint){
  const {geometry:ignored,...meta}=data;
  const base=clone(meta);
  base.parts.forEach(p=>p.source||='Draft · confirm applicable manual and site procedure');
  let draft=clone(base),part=0,scenario=0,busy=false;
  const fields=$('fields'),status=$('editStatus');
  function field(title,value,change,options){
    const label=document.createElement('label');
    label.textContent=title;
    const input=document.createElement(options?'select':'textarea');
    if(options)options.forEach((name,i)=>input.add(new Option(name,i)));
    else {input.rows=value.length>65?3:1;input.maxLength=1600;}
    input.value=value;
    input.oninput=()=>change(options?Number(input.value):input.value);
    label.append(input);
    fields.append(label);
    return input;
  }
  function render(){
    fields.replaceChildren();
    const p=draft.parts[part],s=draft.scenarios[scenario];
    field('Lesson title',draft.title,x=>draft.title=x);
    field('Component',part,i=>{part=i;render();preview(null,i);},draft.parts.map(x=>x.name));
    const names=['Part name','Explore text','Inspection prompt','Inspection feedback','Source, edition and page'];
    textFields.forEach((k,i)=>field(names[i],p[k],x=>p[k]=x));
    field('Inspection order · part numbers',draft.sequence.map(x=>x+1).join(', '),
      value=>draft.sequence=value.split(',').map(x=>Number(x)-1));
    field('Anchor X, Y, Z (m)',p.anchor.join(', '),value=>p.anchor=value.split(',').map(Number));
    const capture=document.createElement('button');
    capture.textContent='Use current camera direction';
    capture.onclick=()=>{p.view=viewpoint();status.textContent='Direction captured for '+p.name;};
    fields.append(capture);
    field('Image description',p.alt||'',x=>p.alt=x);
    for(const key of ['image','audio','video']){
      const label=document.createElement('label');
      label.textContent='Local '+key+' · 8 MB maximum';
      const input=document.createElement('input');
      input.type='file';
      input.accept={image:'.png,.jpg,.jpeg,.webp',audio:'.mp3,.wav,.ogg',video:'.mp4,.webm'}[key];
      input.onchange=()=>{
        const file=input.files[0];
        if(!file||busy)return;
        if(file.size>8000000){status.textContent='File too large.';return;}
        const reader=new FileReader();
        busy=true;
        reader.onload=()=>{p[key]=reader.result;render();};
        reader.onloadend=()=>{busy=false;};
        reader.readAsDataURL(file);
      };
      label.append(input);
      if(p[key]){
        const clear=document.createElement('button');
        clear.textContent='Remove '+key;
        clear.onclick=e=>{e.preventDefault();delete p[key];render();};
        label.append(clear);
      }
      fields.append(label);
    }
    field('Decision',scenario,i=>{scenario=i;render();},draft.scenarios.map(x=>x.title));
    field('Scenario title',s.title,x=>s.title=x);
    field('Situation',s.story,x=>s.story=x);
    s.options.forEach((o,i)=>field('Choice '+(i+1),o,x=>s.options[i]=x));
    field('Correct choice',s.answer,i=>s.answer=i,['1','2','3']);
    field('Decision feedback',s.feedback,x=>s.feedback=x);
  }
  function run(fn){
    try{
      check(!busy);
      const clean=validate(draft,base);
      fn(clean);
    }catch{status.textContent='Cannot use this draft. Check required text, image descriptions, media formats, camera, part numbers and answers.';}
  }
  $('edit').onclick=()=>{
    $('editor').hidden=!$('editor').hidden;
    $('edit').textContent=$('editor').hidden?'Edit a lesson':'Hide editor';
    if(!$('editor').hidden){render();$('editor').scrollIntoView();}
  };
  $('apply').onclick=()=>run(clean=>{
    preview(clean,part);
    status.textContent='Preview updated. Export a lesson to keep a portable copy.';
    $('stage').scrollIntoView();
  });
  $('save').onclick=()=>run(clean=>{
    download('lesson-draft.json',JSON.stringify(clean,null,2),'application/json');
    status.textContent='Draft exported. Import it with the same machine.';
  });
  $('standalone').onclick=()=>run(clean=>{
    const page=original.cloneNode(true);
    page.querySelector('#machines').textContent=JSON.stringify({forklift:{...clean,geometry}}).replaceAll('<','\\u003c');
    page.querySelector('header')?.remove();
    page.querySelector('html').dataset.portable='true';
    download('index.html','<!doctype html>'+page.documentElement.outerHTML,'text/html');
    status.textContent='Portable lesson exported. Review draft content and media before sharing.';
  });
  $('import').onchange=async e=>{
    const file=e.target.files[0];
    e.target.value='';
    if(!file||busy)return;
    try{
      check(file.size<96000000);
      draft=validate(JSON.parse(await file.text()),base);
      render();
      status.textContent='Draft loaded. Preview changes to apply it.';
    }catch{status.textContent='Import rejected. Choose a valid draft for this machine.';}
  };
  return i=>{part=i;if(!$('editor').hidden)render();};
}
