const $=q=>document.querySelector(q)
const {shots,assets,events}=window.production
const film=$('#film'), video=$('video'), range=$('input'), play=$('#play')
const reduced=matchMedia('(prefers-reduced-motion: reduce)')
const copies=[...document.querySelectorAll('.copy')]
const chapters=[...document.querySelectorAll('.chapters button')]
const starts=[]
let frames=0
for(const shot of shots){
  starts.push(frames)
  frames+=shot.frames
}
const cues=[
  [1,'Tracks stationary'],[9,'Upper structure turns'],[31,'Boom lifts'],
  [54,'Arm extends'],[90,'Linkage repositions'],[111,'Bucket curls']
]
const cue=$('#cue')
const clamp=x=>Math.max(0,Math.min(1,x))
let position=0,speed=0,last=0,desired=0,animation=0
function seek(){
  if(video.readyState && !video.seeking && Math.abs(video.currentTime-desired)>.001)video.currentTime=desired
}
video.onloadedmetadata=video.onseeked=seek
function draw(value){
  position=clamp(value)
  range.value=Math.round(position*1000)
  const frame=Math.round(position*(frames-1))
  const shot=starts.findLastIndex(start=>frame>=start)
  const local=frame-starts[shot]+1
  const action=shot===2?cues.findLast(([start])=>local>=start)[1]:''
  if(cue.textContent!==action){
    cue.textContent=action
    if(action&&!reduced.matches)cue.animate([{opacity:.5,transform:'translateX(-12px)'},{opacity:1,transform:'none'}],{duration:160})
  }
  range.setAttribute('aria-valuetext',shots[shot].label+' '+action+', frame '+local+' of '+shots[shot].frames)
  chapters.forEach((button,i)=>{
    button.setAttribute('aria-pressed',String(i===shot))
    button.style.setProperty('--played',100*clamp((frame-starts[i]+1)/shots[i].frames)+'%')
  })
  desired=frame/24
  seek()
  $('output').textContent=String(frame+1).padStart(3,'0')+' / '+frames
  $('#plate').textContent=speed?'Playing '+speed+'×':reduced.matches?'Use the timeline':'Scroll to explore ↓'
  $('#subject').textContent=shots[shot].label
  const dist=Math.min(shot===0?Infinity:local-1,shot===shots.length-1?Infinity:shots[shot].frames-local)
  copies.forEach((el,i)=>{
    el.hidden=i!==shot
    const reveal=reduced.matches?1:clamp(dist/8+.2)
    el.style.opacity=reveal
    el.style.transform='translateX('+((i%2?1:-1)*(1-reveal)*14)+'vw)'
  })
  const offset=reduced.matches?0:Math.max(0,1-dist/9)*75
  $('aside').style.transform='translateX('+offset+'%)'
}
function span(){return film.offsetHeight-$('.screen').offsetHeight}
function move(p){
  draw(p)
  if(span())scrollTo(0,Math.round(position*span()))
}
function stop(){
  cancelAnimationFrame(animation)
  speed=0
  play.textContent='▶'
  play.title='Play'
  play.setAttribute('aria-label','Play')
  draw(position)
}
function tick(now){
  if(!speed)return
  move(position+speed*Math.min(100,now-last)*24/(1000*frames))
  last=now
  if(position===1&&speed>0||position===0&&speed<0)stop()
  else animation=requestAnimationFrame(tick)
}
function run(rate){
  if(speed===rate||rate===1&&speed)return stop()
  if(!speed)animation=requestAnimationFrame(tick)
  speed=rate
  if(position>=1&&rate>0||position<=0&&rate<0)move(rate>0?0:1)
  play.textContent='Ⅱ'
  play.title='Pause'
  play.setAttribute('aria-label','Pause')
  last=performance.now()
}
document.querySelectorAll('a').forEach(a=>a.addEventListener('click',stop))
play.onclick=()=>run(1)
$('#fast').onclick=()=>run(2)
$('#back').onclick=()=>run(-1)
range.oninput=()=>{const pos=range.value/1000;stop();move(pos)}
for(const ev of ['wheel','touchstart','keydown'])addEventListener(ev,e=>{
  if(speed&&!e.target.closest?.('.tools'))stop()
},{passive:true})
function scrollFilm(){
  if(!speed&&span())draw(scrollY/span())
}
addEventListener('scroll',scrollFilm,{passive:true})
addEventListener('resize',scrollFilm)
document.addEventListener('visibilitychange',()=>{if(document.hidden)stop()})
function chapter(i,focus=false,offset=i?7:0){
  stop()
  if(!span())scrollTo(0,0)
  move((starts[i]+offset)/(frames-1))
  if(focus)play.focus({preventScroll:true})
}
chapters.forEach((button,i)=>button.onclick=()=>chapter(i))
draw(0);scrollFilm()
function openChapter(){
  if(location.hash==='#kubota')chapter(2,true)
}
addEventListener('hashchange',openChapter)
addEventListener('load',openChapter)
const observer=new IntersectionObserver(entries=>entries.forEach(e=>{
  if(e.isIntersecting)e.target.classList.add('seen')
}))
function node(parent,tag,txt='',cls=''){
  const el=document.createElement(tag)
  el.textContent=txt
  el.className=cls
  parent.append(el)
  if(cls==='reveal')observer.observe(el)
  return el
}
assets.forEach((a,i)=>{
  const card=node($('#assets'),'article','','reveal')
  node(card,'div','0'+(i+1)+'  /  '+a.height+' mm high','meta')
  const canvas=node(card,'canvas')
  canvas.setAttribute('aria-label',a.name+'. Use left and right arrows to rotate.')
  canvas.tabIndex=0
  node(card,'h3',a.name)
  node(card,'p',a.triangles.toLocaleString('en-AU')+' triangles · '+Math.round(a.bytes/1000)+' kB')
  const link=node(card,'a','Download GLB ↓')
  link.href=a.file
  link.download=a.file
  const entry=node(card,'button','Build notes ↓','notes')
  entry.onclick=()=>{
    const index=events.findIndex(e=>e.id===a.event)
    filter.value=''
    limit=Math.max(8,index+1)
    log()
    const row=document.querySelectorAll('details')[index]
    row.open=true
    row.querySelector('summary').focus({preventScroll:true})
    row.scrollIntoView({block:'center'})
  }
})
const bundle=node(document.body,'script')
bundle.src='models.js'
shots.forEach((s,i)=>{
  const fig=node($('#shots'),'figure','','reveal')
  const img=node(fig,'img')
  img.src=s.image
  img.alt=s.label
  node(fig,'div','Scene 0'+(i+1)+' / '+s.frames+' frames','meta')
  node(fig,'h3',s.label)
  node(fig,'p',s.description)
  const event=events.find(e=>e.id===s.event)
  if(event?.compute)node(fig,'p',event.compute+' s render time · 24 fps','meta')
  const jump=node(fig,'button','View scene ↑')
  jump.onclick=()=>chapter(i,true)
  for(const motion of s.movements||[]){
    const button=node($('#joints'),'button','','reveal')
    const still=node(button,'img')
    still.src=motion.image
    still.alt=''
    node(button,'span',motion.name)
    node(button,'span','Frame '+motion.frame+' ↑','meta')
    button.onclick=()=>chapter(i,true,motion.frame-1)
  }
})
const filter=$('select'),more=$('#more')
let limit=8
const stages=[...new Set(events.map(e=>e.stage))]
stages.forEach((stage,i)=>{
  const n=events.filter(e=>e.stage===stage).length
  filter.add(new Option(stage+' ('+n+')',stage))
  const bar=node($('#bars'),'button')
  bar.style.flex=n
  bar.style.background=['#ffbf35','#ed8355','#8fa4bc','#68bfb2','#d6d8db','#9688bc','#a1b562'][i%7]
  bar.title=stage+' · '+n
  bar.setAttribute('aria-label',bar.title)
  const key=node($('#keys'),'button',bar.title)
  key.style.setProperty('--stage',bar.style.background)
  key.onclick=bar.onclick=()=>{filter.value=stage;filter.onchange()}
})
function log(){
  const list=events.filter(e=>!filter.value||e.stage===filter.value)
  $('#count').textContent=list.length+' production entries'
  $('#events').replaceChildren()
  list.slice(0,limit).forEach(e=>{
    const row=node($('#events'),'details')
    const head=node(row,'summary')
    node(head,'span','#'+e.id.split('-')[0],'meta')
    node(head,'span',e.stage)
    node(head,'span',e.title)
    node(row,'p',e.date.split('-').reverse().join('/')+' · '+e.worker+' · '+e.status,'meta')
    node(row,'p',e.evidence)
    const times=[['elapsed','Elapsed'],['compute','Processing'],['labour','Hands-on']].filter(([key])=>e[key]!=null)
    if(times.length)node(row,'p',times.map(([key,label])=>label+' '+e[key]+' s').join(' · '))
  })
  more.hidden=list.length<=limit
}
filter.onchange=()=>{limit=8;log()}
more.onclick=()=>{limit+=12;log()}
log()

