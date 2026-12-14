// Only the privately packaged builds enable course reporting.
export function course(kind){
  if(!kind)return ()=>{};
  const note=document.createElement('p');
  note.setAttribute('role','status');
  document.querySelector('.title').after(note);
  function find(key){
    for(const root of [window,window.opener]){
      try{
        let host=root;
        for(let i=0;host&&i<12;i++){
          if(host[key])return host;
          if(host===host.parent)break;
          host=host.parent;
        }
      }catch{/* A host on another origin cannot expose its player. */}
    }
  }
  if(kind==='storyline')return (score,total)=>{
    try{
      const player=find('GetPlayer').GetPlayer();
      player.SetVar('WHSScore',Math.round(100*score/total));
      player.SetVar('WHSComplete',true);
      note.textContent='Result sent to Storyline.';
    }catch{note.textContent='Storyline player unavailable. Result remains on screen.';}
  };
  const api=find('API')?.API;
  const ok=result=>String(result)==='true';
  let active=false;
  try{active=ok(api?.LMSInitialize(''));}catch{}
  if(!active){
    note.textContent='No LMS connection. Practice only.';
    return ()=>{};
  }
  note.textContent='Connected to LMS. Finish Decide to record a practice result.';
  addEventListener('pagehide',()=>{
    if(active){active=false;api.LMSFinish('');}
  },{once:true});
  return (score,total)=>{
    try{
      if(!active)throw Error();
      for(const [key,value] of [['score.min',0],['score.max',100],['score.raw',Math.round(100*score/total)],['lesson_status','completed']]){
        if(!ok(api.LMSSetValue('cmi.core.'+key,String(value))))throw Error();
      }
      if(!ok(api.LMSCommit('')))throw Error();
      note.textContent='Practice score and completion saved to LMS.';
    }catch{note.textContent='LMS did not confirm the result. Keep this screen open and check with the facilitator.';}
  };
}
