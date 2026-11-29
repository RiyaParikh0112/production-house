/* ---------- VR (WebXR): same tour in a headset. Quest / Vision Pro browser, no install. ----------
   Left stick walks (with walls and furniture as colliders), right stick snaps 30° turns,
   right stick down / B button jumps to the next room. Units are feet, so the rig is scaled ×3.28. */
renderer.xr.enabled = true;
renderer.xr.setReferenceSpaceType('local-floor');
renderer.xr.setFramebufferScaleFactor(1);
const rig = new THREE.Group(); rig.scale.setScalar(3.28084); scene.add(rig);
const _head = new THREE.Vector3(), _fwd = new THREE.Vector3(), _Y = new THREE.Vector3(0,1,0);
let vrTurnLock = false, vrNextLock = false, vrStepDist = 0;
function vrHead(){ camera.getWorldPosition(_head); return _head; }
function vrStep(dt){
  const s = renderer.xr.getSession(); if(!s) return;
  let mx=0, mz=0, turn=0, next=false;
  for(const src of s.inputSources){ const gp=src.gamepad; if(!gp) continue;
    const ax=gp.axes.length>=4?[gp.axes[2],gp.axes[3]]:[gp.axes[0]||0,gp.axes[1]||0];
    if(src.handedness==='right'){ turn=ax[0]; if(ax[1]>.8||gp.buttons[5]?.pressed) next=true; }
    else { mx=ax[0]; mz=ax[1]; } }
  // walk along where the head looks, flattened to the floor
  if(Math.hypot(mx,mz)>.15){
    camera.getWorldDirection(_fwd); _fwd.y=0; _fwd.normalize();
    const rx=-_fwd.z, rz=_fwd.x, sp=5.2*dt;                     // ft per second
    const dx=(_fwd.x*-mz+rx*mx)*sp, dz=(_fwd.z*-mz+rz*mx)*sp, h=vrHead();
    const stuck=blocked(h.x,h.z);
    if(stuck||!blocked(h.x+dx,h.z)) rig.position.x+=dx;
    if(stuck||!blocked(h.x,h.z+dz)) rig.position.z+=dz;
    vrStepDist+=Math.hypot(dx,dz); if(vrStepDist>2.4){ vrStepDist=0; stepSound(); }
  }
  // snap turn around the head, so the view does not swing
  if(Math.abs(turn)>.7 && !vrTurnLock){ vrTurnLock=true; const a=-Math.sign(turn)*Math.PI/6, h=vrHead().clone();
    const p=rig.position.clone().sub(h); p.y=0; p.applyAxisAngle(_Y,a); rig.position.set(h.x+p.x,0,h.z+p.z); rig.rotation.y+=a; }
  if(Math.abs(turn)<.3) vrTurnLock=false;
  if(next && !vrNextLock){ vrNextLock=true; vrPlace((roomIdx+1)%ROOMS.length); play('whoosh_soft',.4); }
  if(!next) vrNextLock=false;
  // keep the plan, room name and sound in step with where the viewer stands
  const h=vrHead(); pos.set(h.x,h.z);
  const ri=roomAt(h.x,h.z); if(ri!==curRoom){ curRoom=ri; if(ri>=0) roomIdx=ri; audioMode(); }
}
function vrPlace(i){ const s=ROOMS[i].sp; roomIdx=i;
  rig.position.set(s[0],0,s[1]); rig.rotation.y=Math.atan2(-(s[2]-s[0]),-(s[3]-s[1])); }
renderer.xr.addEventListener('sessionstart',()=>{
  if(mode!=='walk') setMode('walk');
  vrPlace(roomIdx>=0?roomIdx:0);
  rig.add(camera); camera.position.set(0,0,0); camera.rotation.set(0,0,0);
  document.body.classList.add('in-vr'); audioMode();
  // Vision Pro has no sticks: gaze + pinch (or a controller trigger) on the floor teleports there, walls and furniture permitting
  renderer.xr.getSession().addEventListener('select', e=>{
    const pose=e.frame.getPose(e.inputSource.targetRaySpace, renderer.xr.getReferenceSpace()); if(!pose) return;
    const m=new THREE.Matrix4().fromArray(pose.transform.matrix), o=new THREE.Vector3().setFromMatrixPosition(m).applyMatrix4(rig.matrixWorld);
    const d=new THREE.Vector3(0,0,-1).transformDirection(m).transformDirection(rig.matrixWorld);
    if(d.y>-0.05) return; const t=-o.y/d.y, tx=o.x+d.x*t, tz=o.z+d.z*t;
    if(blocked(tx,tz)) return; const h=vrHead(); rig.position.x+=tx-h.x; rig.position.z+=tz-h.z; stepSound();
  });
});
renderer.xr.addEventListener('sessionend',()=>{
  const h=vrHead(); scene.add(camera); pos.set(h.x,h.z); yaw=rig.rotation.y; pitch=-.06;
  document.body.classList.remove('in-vr'); resize();
});
async function enterVR(){
  try{ const s=await navigator.xr.requestSession('immersive-vr',{optionalFeatures:['local-floor','bounded-floor','hand-tracking']});
    await renderer.xr.setSession(s); }
  catch(e){ console.warn('VR', e); alert('Could not start VR on this device.'); }
}
(async()=>{
  const ok = navigator.xr && await navigator.xr.isSessionSupported('immersive-vr').catch(()=>false);
  if(!ok && !/[?&]vr=1/.test(location.search)) return;          // show only where a headset can use it (?vr=1 forces it for testing)
  const mk=(cls,html)=>{ const b=document.createElement('button'); b.type='button'; b.className=cls; b.innerHTML=html; b.onclick=enterVR; return b; };
  const icon='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" aria-hidden="true"><path d="M3 8h18v8.5a1.5 1.5 0 0 1-1.5 1.5H15l-2-3h-2l-2 3H4.5A1.5 1.5 0 0 1 3 16.5z"/><circle cx="8" cy="12" r="1.6"/><circle cx="16" cy="12" r="1.6"/></svg>';
  const hud=$('#photoBtn').parentElement; const v=mk('icon-btn panel',icon); v.id='vrBtn'; v.title='View in VR'; v.setAttribute('aria-label','View in VR'); hud.insertBefore(v,$('#photoBtn'));
  const intro=$('#introPhotos'); if(intro){ const b=mk('btn btn-ghost','View in VR'); b.id='introVR'; intro.after(b); }
})();
