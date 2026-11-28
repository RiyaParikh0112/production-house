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
"""
marker = "renderer.setAnimationLoop(frame);"
i = html.rfind(marker)
html = html[:i] + HOOK + html[i:]
(site / '_film.html').write_text(html)
print('wrote', site / '_film.html')
