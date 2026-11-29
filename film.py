#!/usr/bin/env python3
"""Make a film build of a project's tour: site/_film.html.

The film build exposes window.FILM so a script can set the camera, render one frame
on a fixed clock and post it to capture_server.py. The normal frame loop pauses while
window.FILM_ON is true. Usage: python3 film.py projects/<name>
"""
import sys, pathlib

site = pathlib.Path(sys.argv[1]) / 'site'
html = (site / 'index.html').read_text()

html = html.replace("new THREE.WebGLRenderer({canvas, antialias:true,",
                    "new THREE.WebGLRenderer({canvas, antialias:true, preserveDrawingBuffer:true,", 1)
html = html.replace("function frame(){\n",
                    "function frame(){\n  if(window.FILM_ON) return;\n", 1)

HOOK = r"""
/* ---------- film hooks (film build only) ---------- */
window.FILM = {
  ROOMS, EYE,
  start(w,h){ window.FILM_ON=true; renderer.setPixelRatio(1);
    Object.assign(canvas.style,{position:'fixed',left:'0',top:'0',width:w+'px',height:h+'px',right:'auto',bottom:'auto'});
    resize(); document.querySelectorAll('body > *:not(canvas)').forEach(e=>{ if(e!==canvas) e.style.visibility='hidden'; }); },
  // plan rises into the house while the orbit turns; t in 0..1
  rise(t, theta0, theta1){ if(mode!=='doll') setMode('doll');
    const r=Math.min(1,Math.max(0,t*1.25)); riseE=r<.5?4*r*r*r:1-Math.pow(-2*r+2,3)/2; rise.scale.y=Math.max(.002,riseE);
    orbit.theta=theta0+(theta1-theta0)*t; orbit.last=-1e9; dollCam(0,0); },
  // stand at x,z looking along yaw/pitch
  at(x,z,y,p){ if(mode!=='walk') setMode('walk'); pos.set(x,z); yaw=y; pitch=p;
    camera.position.set(x,EYE,z); camera.rotation.set(p,y,0);
    const ri=roomAt(x,z), out=ri<0||ROOMS[ri].outdoor; dollHide.forEach(o=>o.visible=true); },
  pose(i){ const s=ROOMS[i].sp; return {x:s[0],z:s[1],yaw:Math.atan2(-(s[2]-s[0]),-(s[3]-s[1])),pitch:s[4]??-.06}; },
  blocked,
  draw(dt){ FANS.forEach(f=>f.rotation.y+=dt*4.2); sky.position.copy(camera.position);
    if(composer) composer.render(dt); else renderer.render(scene,camera); },
  // multi-view: camera intrinsics + a grid of z-depths (ft) by ray casting, for aligning photo splats
  cam(){ return {fov:camera.fov, aspect:camera.aspect, pos:camera.position.toArray(), quat:camera.quaternion.toArray(), eye:EYE}; },
  depth(nx,ny){ const rc=new THREE.Raycaster(), out=[], fwd=new THREE.Vector3(); camera.updateMatrixWorld(); camera.getWorldDirection(fwd);
    const objs=[rise]; for(let j=0;j<ny;j++){ const row=[]; for(let i=0;i<nx;i++){ const u=(i+.5)/nx*2-1, v=-((j+.5)/ny*2-1);
      rc.setFromCamera(new THREE.Vector2(u,v),camera); const h=rc.intersectObjects(objs,true).find(x=>x.object.visible&&x.object.material&&!x.object.material.transparent);
      row.push(h? +(h.point.clone().sub(camera.position).dot(fwd)).toFixed(3) : null); } out.push(row); } return out; },
  freeCorners(i,ins){ const [x0,z0,x1,z1]=ROOMS[i].r; ins=ins||2.2; return [[x0+ins,z0+ins],[x1-ins,z0+ins],[x0+ins,z1-ins],[x1-ins,z1-ins],[(x0+x1)/2,z0+ins],[(x0+x1)/2,z1-ins],[x0+ins,(z0+z1)/2],[x1-ins,(z0+z1)/2]].filter(([x,z])=>!blocked(x,z)&&roomAt(x,z)===i); },
  async save(name){ const r=await fetch('http://127.0.0.1:8767/save?name='+name,{method:'POST',body:canvas.toDataURL('image/jpeg',.9)}); return r.status; }
};
// ?auto=room1,room2,... : capture the opening rise and a move into each room, then post done.jpg
if(/[?&]auto=/.test(location.search)) (async()=>{
  await new Promise(r=>setTimeout(r,9000)); const F=window.FILM; F.start(1800,1200);
  const pad=n=>String(n).padStart(4,'0'), ease=t=>1-Math.pow(1-t,3), dt=1/30;
  const want=decodeURIComponent(location.search.match(/auto=([^&]*)/)[1]).split(',');
  for(let f=0;f<120;f++){ F.rise(f/119,-1.25,-.55); F.draw(dt); await F.save(`rise_${pad(f)}.jpg`); }
  for(const slug of want){ const i=F.ROOMS.findIndex(r=>r.name.toLowerCase().replace(/[^a-z0-9]+/g,'_')===slug); if(i<0) continue;
    const p=F.pose(i), fx=-Math.sin(p.yaw), fz=-Math.cos(p.yaw), [x0,z0,x1,z1]=F.ROOMS[i].r, small=(x1-x0)*(z1-z0)<120;
    let d=small?1.2:3.5; while(d>.4 && F.blocked(p.x+fx*d,p.z+fz*d)) d-=.4;
    for(let f=0;f<39;f++){ const k=1-ease(f/38); F.at(p.x+fx*d*k,p.z+fz*d*k,p.yaw+.1*k,p.pitch); F.draw(dt); await F.save(`${slug}_${pad(f)}.jpg`); } }
  await F.save('done.jpg');
})();
"""
marker = "renderer.setAnimationLoop(frame);"
i = html.rfind(marker)
html = html[:i] + HOOK + html[i:]
(site / '_film.html').write_text(html)
print('wrote', site / '_film.html')
