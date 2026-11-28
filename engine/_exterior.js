/* ---------- roof, ground, garden (sized from the plan) ---------- */
const roof = box(BB[2]-BB[0]+3,.8,BB[3]-BB[1]+3,(BB[0]+BB[2])/2,H,(BB[1]+BB[3])/2,MAT.roof); dollHide.push(roof);
const ground = plane(BB[0]-230,BB[1]-230,BB[2]+230,BB[3]+230,0,M(0xffffff,{map:rep(TEX.grass,(BB[2]-BB[0]+460)/14,(BB[3]-BB[1]+460)/14),roughness:1}));
const waterTex = rep(TEX.water,3,1);
if(POOL){ box(POOL[2]-POOL[0]+2.4,.3,POOL[3]-POOL[1]+2.4,(POOL[0]+POOL[2])/2,0,(POOL[1]+POOL[3])/2,MAT.coping,{cast:false});
  plane(POOL[0],POOL[1],POOL[2],POOL[3],.32,M(0xffffff,{map:waterTex,roughness:.03,metalness:.35,envMapIntensity:1.4})); coll(POOL[0]-1.2,POOL[1]-1.2,POOL[2]+1.2,POOL[3]+1.2); }
// path from each front door out to the garden
WALLS.forEach(w=>{ const p=wallParts(w); p.ops.filter(o=>o.t==='front').forEach(o=>{ const m=(p.horiz?p.x1:p.z1)+(o.s+o.e)/2;
  if(p.horiz){ const out=p.z1<=BB[1]+.1?-1:1; plane(m-2,out<0?p.z1-24:p.z1,m+2,out<0?p.z1:p.z1+24,.016,M(0xffffff,{map:rep(TEX.stone,.5,3),roughness:.8})); }
  else { const out=p.x1<=BB[0]+.1?-1:1; plane(out<0?p.x1-24:p.x1,m-2,out<0?p.x1:p.x1+24,m+2,.016,M(0xffffff,{map:rep(TEX.stone,3,.5),roughness:.8})); } }); });
