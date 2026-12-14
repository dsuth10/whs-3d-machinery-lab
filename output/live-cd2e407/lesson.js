import {createScene} from './workshop.js';
const $ = id => document.getElementById(id);
const panel = $('panel');
let mode = 0, selected = 0, step = 0, score = 0, scene;
import {author,resources} from './author.js';
import {course} from './tracking.js';
const kind=document.documentElement.dataset.course;
const original=kind?null:document.cloneNode(true);
const report=course(kind);
let syncEditor;
const packages=JSON.parse($('machines').textContent);
const data=packages[new URLSearchParams(location.search).get('machine')==='toyota'?'toyota':'forklift'] || packages.forklift || packages.toyota;
const { parts, scenarios, sequence } = data;
document.title=data.title+' · Douglas Sutherland';
document.querySelector('h1').textContent=data.title;
document.querySelector('.title small').textContent=data.label;

if(!kind&&!document.documentElement.dataset.portable&&location.protocol!=='file:'){
  $('swap').hidden=false;
  if(data.model==='toyota.glb'){
    $('swap').textContent='Generic forklift';
    $('swap').href='lesson.html';
  }
}

function action(parent, label, fn, style='') {
  const button = document.createElement('button');
  button.textContent = label;
  button.className = style;
  button.onclick = fn;
  parent.append(button);
  return button;
}
// Anchor the callout to the projected position of the selected part.
const stage=$('stage');
const bubble=document.createElement('aside');
bubble.id='part-label';
bubble.hidden=true;
bubble.setAttribute('aria-live','polite');
bubble.innerHTML='<strong></strong><span></span><button aria-label="Close part label">×</button>';
const leader=document.createElement('div');
leader.id='leader';
leader.hidden=true;
stage.append(leader,bubble);
let dismissed=false;
function label(index,x,y,visible){
  bubble.hidden=leader.hidden=dismissed||!visible;
  if(bubble.hidden)return;
  if(bubble.dataset.index!==String(index)){
    bubble.dataset.index=index;
    bubble.querySelector('strong').textContent=(index+1)+' · '+parts[index].name;
    bubble.querySelector('span').textContent=parts[index].info.split('. ')[0].replace(/\.$/,'')+'.';
  }
  const w=stage.clientWidth,h=stage.clientHeight,bw=bubble.offsetWidth,bh=bubble.offsetHeight;
  const px=x*w,py=y*h;
  const left=Math.min(w-bw-9,Math.max(9,px<w*.5?px+46:px-bw-46));
  const above=py>bh+105;
  const top=above?Math.max(64,py-bh-47):Math.min(h-bh-38,py+48);
  const dx=left+bw/2-px,dy=top+bh/2-py;
  Object.assign(bubble.style,{left:left+'px',top:top+'px'});
  Object.assign(leader.style,{left:px+'px',top:py+'px',width:Math.hypot(dx,dy)+'px',transform:'rotate('+Math.atan2(dy,dx)+'rad)'});
}
function dismiss(){dismissed=true;label(0,0,0,false);}
bubble.querySelector('button').onclick=dismiss;
document.addEventListener('keydown',e=>{if(e.key==='Escape')dismiss();});

function choose(index, zoom=true) {
  dismissed=!zoom;
  if(zoom && stage.getBoundingClientRect().top< -60)stage.scrollIntoView({block:'start'});
  selected = index;
  scene?.focus(index, zoom);
  if (mode === 0) {
    $('name').textContent = parts[index].name;
    $('info').textContent = parts[index].info;
    $('media').replaceChildren();
    resources($('media'),parts[index]);
    syncEditor?.(index);
    document.querySelectorAll('.list button').forEach((b,i)=>b.setAttribute('aria-pressed',i===index));
  }
}
function start(next) {
  mode = next;
  step = score = 0;
  document.querySelectorAll('[data-mode]').forEach((b,i)=>b.setAttribute('aria-pressed',i===mode));
  scene?.reset();
  show();
}
function show() {
  if (!mode) {
    panel.innerHTML = '<small>Explore · Select a part</small><div class="list"></div><div aria-live="polite"><h2 id="name"></h2><p id="info"></p><div id="media"></div></div><div class="actions"></div>';
    parts.forEach((part,i)=>action(panel.querySelector('.list'),(i+1)+'  '+part.name,()=>choose(i)));
    action(panel.lastElementChild,'Start inspection →',()=>start(1),'primary');
    choose(0,false);
    return;
  }
  const total = mode===1 ? sequence.length : scenarios.length;
  const label = mode===1 ? 'Guided inspection' : 'Scenario';
  if (step === total) {
    scene?.reset();
    panel.innerHTML = '<small>'+label+' · Complete</small><h2>'+(mode===1?'Eight checks explored':score+' of '+total+' decisions correct')+'</h2><p>'+(mode===1?'These examples cover only part of a pre-start check. Now try three situations where you need to make a decision.':'Discuss what you could see and what needed a separate check. This practice result is temporary and does not certify competence.')+'</p><div class="actions"></div>';
    if(mode===2)report(score,total);
    const actions=panel.lastElementChild;
    action(actions,'Try again',()=>start(mode));
    action(actions,mode===1?'Try scenarios →':'Explore again',()=>start(mode===1?2:0),'primary');
    return;
  }
  const task=mode===1 ? parts[sequence[step]] : scenarios[step];
  choose(mode===1 ? sequence[step] : task.part);
  scene?.effect(task.effect);
  panel.innerHTML='<small>'+label+' · '+(step+1)+' of '+total+'</small><progress aria-label="Current activity" max="'+total+'" value="'+(step+1)+'"></progress><h2></h2><p></p><div class="answers"></div><div role="status"></div><div class="actions"></div>';
  panel.querySelector('h2').textContent=task.name || task.title;
  panel.querySelector('p').textContent=task.prompt || task.story;
  const answers=panel.querySelector('.answers');
  function reveal(message) {
    const feedback=answers.nextElementSibling;
    feedback.textContent=message;
    feedback.className='feedback';
    if(mode===1)resources(feedback,task);
    action(panel.lastElementChild,step===total-1?'Finish':'Next →',()=>{step++;show();const heading=panel.querySelector('h2');heading.tabIndex=-1;heading.focus({preventScroll:true});if(innerWidth<901)$('stage').scrollIntoView();},'primary');
  }
  if(mode===1) {
    action(answers,'Reveal inspection notes',()=>{answers.hidden=true;reveal(task.review);});
  } else {
    task.options.forEach((option,i)=>action(answers,option,()=>{
      const correct=i===task.answer;
      if(correct)score++;
      [...answers.children].forEach((b,j)=>{
        b.disabled=true;
        if(j===task.answer){b.className='right';b.textContent='✓ '+b.textContent;}
        else if(j===i){b.className='wrong';b.textContent='× '+b.textContent;}
      });
      reveal((correct?'Correct. ':'Review this choice. ')+task.feedback);
    }));
  }
}
document.querySelectorAll('[data-mode]').forEach((b,i)=>b.onclick=()=>start(i));
if(!kind)syncEditor=author(data,original,data.geometry,(clean,i)=>{
  if(clean){
    for(const key of ['parts','scenarios','sequence'])data[key].splice(0,data[key].length,...clean[key]);
    document.querySelector('h1').textContent=data.title=clean.title;
    document.title=clean.title;
    delete bubble.dataset.index;
    scene?.refresh();
  }
  start(0);
  choose(i);
},()=>scene.viewpoint());
else $('authorTools').hidden=true;
start(0);
async function mount(){
  try {
    scene = await createScene(data,i=>{if(mode===0)choose(i);},()=>mode===0,label);
    scene.focus(selected,mode!==0 || !dismissed);
    if(mode===2)scene.effect(scenarios[step]?.effect);
  } catch(error) {
    console.error(error);
    $('hint').textContent='The 3D viewer could not start. ';
    action($('hint'),'Reload lesson',()=>location.reload());
    $('hint').style.pointerEvents='auto';
  }
}
mount();
