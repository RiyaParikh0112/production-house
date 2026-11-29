/* ---------- auto-furnish: furniture from the plan alone, by room type ---------- */
// Frames: at(x,z,rot,fn) builds fn's pieces in a local frame whose -z faces the wall and +z faces the room.
let CUR=null, TAGN=0; const MODEL_JOBS=[], OCC=[], DOORZ=[];
let MANDIR=null, ROOMI=-1; const HERO=[];
// LAYOUT: what goes where, for the Blender bake (frame = wall frame: origin on the wall face, local +z into the room)
const LAYOUT=[]; function rec(kind,g,p={}){ LAYOUT.push({kind, room:(ROOMS[ROOMI]||{}).name||'', x:g?g.position.x:p.x, z:g?g.position.z:p.z, rot:g?g.rotation.y:(p.rot||0), ...p}); return g; }
const curtain=(x,z,alongX,h=8.2)=>box(alongX?1.4:.3,h,alongX?.3:1.4,x,.35,z,MAT.linen,{round:.14,cast:true});
function at(x,z,rot,fn){ const g=new THREE.Group(); g.position.set(x,0,z); g.rotation.y=rot; (CUR||scene).add(g); const prev=CUR; CUR=g; try{ fn(g); } finally { CUR=prev; } return g; }
function toWorld(g,lx,lz){ const c=Math.cos(g.rotation.y), s=Math.sin(g.rotation.y); return [g.position.x+lx*c+lz*s, g.position.z-lx*s+lz*c]; }
function footprint(g,lx0,lz0,lx1,lz1,collide=true){
  const pts=[[lx0,lz0],[lx1,lz0],[lx0,lz1],[lx1,lz1]].map(([x,z])=>toWorld(g,x,z));
  const r=[Math.min(...pts.map(p=>p[0])),Math.min(...pts.map(p=>p[1])),Math.max(...pts.map(p=>p[0])),Math.max(...pts.map(p=>p[1]))];
  OCC.push(r); if(collide) coll(...r); return r; }
function swap(name,scale,code,x,y,z,rot){ const tag='m'+(++TAGN); tagged(tag,code); MODEL_JOBS.push([tag,name,CUR,x,y,z,rot,scale]); }
const hit=(a,b,m=0)=>a[0]<b[2]+m&&a[2]>b[0]-m&&a[1]<b[3]+m&&a[3]>b[1]-m;
const free=r=>!OCC.some(o=>hit(o,r,.3))&&!DOORZ.some(o=>hit(o,r,.1));
const ROOM_TYPE = rm => rm.type || (/kitchen/i.test(rm.name)?'kitchen':/dining/i.test(rm.name)?'dining':/living|great|lounge|family/i.test(rm.name)?'living':/master|primary/i.test(rm.name)&&/bed/i.test(rm.name)?'master':/bed/i.test(rm.name)?'bedroom':/toilet|bath|wc/i.test(rm.name)?'bath':/pooja|puja|mandir/i.test(rm.name)?'pooja':/foyer|entry|entrance/i.test(rm.name)?'entry':/utility|laundry/i.test(rm.name)?'utility':/passage|hall|corridor/i.test(rm.name)?'passage':/verandah|veranda|patio|deck|balcony|sit.?out|terrace/i.test(rm.name)?'outdoor':/garage|parking/i.test(rm.name)?'garage':/study|office/i.test(rm.name)?'study':'other');

// ---- walls around a room: tall solid spans, low spans (under windows), openings ----
function edgesOf(r){ const [x0,z0,x1,z1]=r; return [
  {side:'N',horiz:true, f:z0,a:x0,b:x1,n:[0,1]}, {side:'S',horiz:true, f:z1,a:x0,b:x1,n:[0,-1]},
  {side:'W',horiz:false,f:x0,a:z0,b:z1,n:[1,0]}, {side:'E',horiz:false,f:x1,a:z0,b:z1,n:[-1,0]} ]; }
function subtract(spans,cut){ const out=[]; spans.forEach(([a,b])=>{ if(cut[1]<=a||cut[0]>=b){out.push([a,b]);return} if(cut[0]>a) out.push([a,cut[0]]); if(cut[1]<b) out.push([cut[1],b]); }); return out; }
function analyse(rm){
  const E=edgesOf(rm.r);
  E.forEach(e=>{ e.tall=[]; e.low=[]; e.ops=[];
    WALLS.forEach(w=>{ const p=wallParts(w); if(p.horiz!==e.horiz) return; const fx=p.horiz?p.z1:p.x1; if(Math.abs(fx-e.f)>.05) return;
      const st=p.horiz?p.x1:p.z1;
      p.solids.forEach(([s,t])=>{ const a=Math.max(e.a,st+s), b=Math.min(e.b,st+t); if(b-a>.3) e.tall.push([a,b]); });
      p.ops.forEach(o=>{ const a=Math.max(e.a,st+o.s), b=Math.min(e.b,st+o.e); if(b-a>.3){ e.ops.push({t:o.t,a,b,slide:o.slide});
        if(o.t==='window') e.low.push([a,b]); } }); });
    e.ops.filter(o=>o.t==='door'||o.t==='front'||o.t==='garage').forEach(o=>{ e.tall=subtract(e.tall,[o.a-.6,o.b+.6]); e.low=subtract(e.low,[o.a-.6,o.b+.6]);
      // keep a clear zone in front of every door, both sides of the wall
      const d=4; const z=e.horiz?[o.a-.4,e.f-d,o.b+.4,e.f+d]:[e.f-d,o.a-.4,e.f+d,o.b+.4]; DOORZ.push(z); });
    e.low=e.low.concat(e.tall).sort((p,q)=>p[0]-q[0]);
    e.depth = e.horiz ? rm.r[3]-rm.r[1] : rm.r[2]-rm.r[0];
  });
  return E;
}
function best(E,kind,min,avoid=[]){ let r=null; E.forEach(e=>{ if(avoid.includes(e)) return; e[kind].forEach(([a,b])=>{ const L=b-a; if(L>=min&&(!r||L>r.L)) r={e,a,b,L,t:(a+b)/2}; }); }); return r; }
// world frame at a wall: origin on the inner wall face at position t, local +z into the room
function wallFrame(e,t,inset=0,fn){ const o=T/2+inset; const x=e.horiz?t:e.f+e.n[0]*o, z=e.horiz?e.f+e.n[1]*o:t; return at(x,z,Math.atan2(e.n[0],e.n[1]),fn); }
const roomFrame=(rm,fn)=>at(0,0,0,fn);

// ---- builders per room type ----
function furnishBedroom(rm,E,master){
  const W=master?6:5, L=7, need=W+(master?3.4:1.8);
  const s=best(E,'tall',need)||best(E,'low',need)||best(E,'tall',W+.4)||best(E,'low',W+.4); if(!s||s.e.depth<L+2.5) return;
  const [cx,cz]=[(rm.r[0]+rm.r[2])/2,(rm.r[1]+rm.r[3])/2]; let ns_=[1];
  const g=wallFrame(s.e,s.t,0,()=>{
    at(0,L/2,-Math.PI/2,()=>bed(0,0,L,W,true,master?MAT.duvetA:MAT.duvetB,master?MAT.headA:MAT.headB));
    const ns=(s.L>=W+3.4)?[-1,1]:[1]; ns_=ns;
    ns.forEach(k=>{ const x=k*(W/2+1.05); swap('ClassicNightstand_01',1,()=>nightstand(x,.9),x,0,.6,0);
      cyl(.08,.08,.6,x,2.3,.6,MAT.brass); cyl(.42,.5,.6,x,2.85,.6,MAT.shade,{cast:false}); });
    plane(-W/2-1.5,1.2,W/2+1.5,L+2.2,.035,MAT.dhurrie);
    if(master && s.e.depth>=L+4) box(W-.6,1.5,1.5,0,0,L+1.15,MAT.linen,{round:.25});
  });
  footprint(g,-W/2-.3,0,W/2+.3,L+(master?2:0)); footprint(g,-W/2-1.9,0,W/2+1.9,1.6); HERO[ROOMI]=toWorld(g,0,L*.45);
  rec('bed',g,{W,L,master,ns:ns_,bench:!!(master&&s.e.depth>=L+4)});
  if(s.e.tall.some(([a,b])=>a<=s.t-2&&b>=s.t+2)) wallFrame(s.e,s.t,0,()=>frameArt(0,5.4,.08,3.4,2.2,true,master?MAT.pichwai:MAT.art2));
  // wardrobe on another solid wall
  const w=best(E,'tall',6,[s.e]); if(w){ const len=Math.min(w.L-.4,10); const g2=wallFrame(w.e,w.t,0,()=>wardrobe(0,1,len,2,1)); const r2=footprint(g2,-len/2,0,len/2,2,false);
    if(!free(r2)){ g2.removeFromParent(); OCC.pop(); } else { coll(...r2); rec('wardrobe',g2,{len}); } }
  // desk under a window in the second bedroom
  if(!master){ const d=best(E,'low',4,[s.e]); if(d){ const g3=wallFrame(d.e,d.t,0,()=>{ box(4,2.5,1.8,0,0,.9,MAT.oak); deskProps(0,2.5,.7,true); chair(0,2.4,0); }); const r3=footprint(g3,-2,0,2,1.8,false); if(!free(r3)){ g3.removeFromParent(); OCC.pop(); } else { coll(...r3); rec('desk',g3,{}); } } }
  fan(cx,cz); rec('fan',null,{x:cx,z:cz}); warm(cx,7,cz,.3,16);
}
function furnishLiving(rm,E){
  const s=best(E,'tall',7)||best(E,'low',7); const [cx,cz]=[(rm.r[0]+rm.r[2])/2,(rm.r[1]+rm.r[3])/2];
  if(s && s.e.depth>=10){
    const D=Math.min(s.e.depth-2.4,11), w=Math.min(8,s.L-1);
    const g=wallFrame(s.e,s.t,0,()=>{
      box(Math.min(7,s.L-.6),1.8,1.6,0,0,.8,MAT.teak); box(Math.min(5.2,s.L-1.5),2.9,.12,0,3.1,.08,MAT.tv,{cast:false});
      tagged('m'+(++TAGN),()=>sofa(0,D,0,w));
      plane(-w/2-1,D-6.2,w/2+1,D+.4,.035,MAT.dhurrie);
      box(4.2,1.25,2.2,0,0,D-3.4,MAT.teak,{round:.1});
      cyl(.75,.5,.26,0,1.29,D-3.4,MAT.brassHi); cyl(.68,.68,.02,0,1.5,D-3.4,MAT.water,{cast:false});
      for(let i=0;i<7;i++){ const p=new THREE.Mesh(new THREE.SphereGeometry(.08,8,6),i%2?MAT.marigold:M(0xe05a7a)); p.scale.y=.4; p.position.set(Math.cos(i)*.3,1.53,D-3.4+Math.sin(i)*.3); CUR.add(p); }
      if(s.e.depth>=13) MODEL_JOBS.push(['', 'mid_century_lounge_chair', CUR, w/2+2.2, 0, D-3.6, -Math.PI*.7, 1]);
      lamp(-w/2-1.3,D+.6);
    });
    footprint(g,-3.6,0,3.6,1.6); footprint(g,-w/2,D-1.6,w/2,D+1.6); footprint(g,-2.1,D-4.5,2.1,D-2.3); HERO[ROOMI]=toWorld(g,0,D-2.2);
    rec('living',g,{D,w,console:Math.min(7,s.L-.6),tv:Math.min(5.2,s.L-1),chair:s.e.depth>=13});
  }
  corners(rm,['potted_plant_01','potted_plant_02']); fan(cx,cz); rec('fan',null,{x:cx,z:cz}); warm(cx,7.2,cz,.5,24);
}
function furnishDining(rm,E){
  const [x0,z0,x1,z1]=rm.r, cx=(x0+x1)/2, cz=(z0+z1)/2, alongX=(x1-x0)>=(z1-z0), long=Math.max(x1-x0,z1-z0), short=Math.min(x1-x0,z1-z0);
  if(short<8) return; const tl=long>=13?7:5, n=tl===7?3:2;
  const g=at(cx,cz,alongX?Math.PI/2:0,()=>{
    box(3.4,.2,tl,0,2.4,0,MAT.teak); for(const [lx,lz] of [[-1.4,-tl/2+.4],[1.4,-tl/2+.4],[-1.4,tl/2-.4],[1.4,tl/2-.4]]) box(.2,2.4,.2,lx,0,lz,MAT.teakDark);
    for(let i=0;i<n;i++){ const z=-tl/2+tl*(i+.5)/n;
      swap('dining_chair_02',1,()=>chair(-2.6,z,-Math.PI/2),-2.6,0,z,Math.PI/2);
      swap('dining_chair_02',1,()=>chair(2.6,z,Math.PI/2),2.6,0,z,-Math.PI/2); }
    swap('modern_ceiling_lamp_01',1,()=>pendant(0,0,.9),0,H-1.173*3.28084,0,0);
    swap('potted_plant_04',1.4,()=>cyl(.4,.3,.3,0,2.6,0,MAT.ceramic),0,2.6,0,0);
  });
  footprint(g,-1.8,-tl/2-.1,1.8,tl/2+.1); footprint(g,-3.4,-tl/2,3.4,tl/2,false); HERO[ROOMI]=[cx,cz]; rec('dining',g,{tl,n});
  if(Math.min(x1-x0,z1-z0)>=10) fan(cx+(alongX?0:0),cz); warm(cx,6,cz,.45,16);
}
function furnishKitchen(rm,E){
  const s=best(E,'tall',6)||best(E,'low',6); if(!s) return;
  const len=Math.min(s.L-.4,16), hasFridge=len>=9, runL=hasFridge?len-2.8:len;
  const g=wallFrame(s.e,s.t,0,()=>{
    const x0=-len/2;
    if(hasFridge){ box(2.6,7.4,2.4,x0+1.3,0,1.2,MAT.steel); box(.04,4.6,.02,x0+1.3,2.65,2.42,MAT.black,{cast:false}); for(const hx of [x0+1.05,x0+1.55]) box(.08,2.3,.08,hx,3.6,2.48,MAT.steel,{cast:false}); }
    const r0=hasFridge?x0+2.8:x0; baseRun(r0,0,r0+runL,2,'+z');
    box(runL,3,.04,r0+runL/2,2.99,.02,MAT.subway,{cast:false});
    const hob=r0+runL*.62; box(2.8,.03,1.9,hob,2.99,1,MAT.black,{cast:false});
    { const k=new THREE.Mesh(new THREE.SphereGeometry(.55,20,10,0,Math.PI*2,Math.PI/2,Math.PI/2),MAT.steel); k.position.set(hob-.7,3.6,.9); CUR.add(k); }
    cyl(.38,.38,.7,hob+.8,3.06,.9,MAT.steel); cyl(.12,.12,.25,hob+.8,3.76,.9,MAT.black);
    box(2.8,1.5,1.7,hob,5.2,.85,MAT.black,{round:.04}); box(1.2,2.3,1,hob,6.7,.5,MAT.steel);
    const sink=r0+runL*.22; box(1.9,.04,1.3,sink,2.985,1,MAT.charcoal,{cast:false}); cyl(.06,.06,1.1,sink,2.99,.35,MAT.steel,{cast:false});
    cyl(.45,.45,.3,r0+runL*.42,2.99,.9,MAT.steel);
    for(const y of [5.0,6.4]) box(Math.min(3,runL*.25),.12,1,r0+runL*.4,y,.5,MAT.teak);
  });
  footprint(g,-len/2,0,len/2,2.4); HERO[ROOMI]=toWorld(g,0,1.5); rec('kitchen',g,{len,hasFridge,runL});
  // island when there is room for two 3.5 ft aisles
  const inward=s.e.depth, along=Math.min(len,12);
  if(inward>=12.5 && along>=8){ const iw=Math.min(along-2,7);
    const g2=wallFrame(s.e,s.t,0,()=>{ const z=2+3.8+1.25;
      box(iw,2.5,2.5,0,.35,z,MAT.cab); box(iw+.6,.14,3.4,0,2.85,z+.45,MAT.marble); for(const ex of [-iw/2-.23,iw/2+.23]) box(.14,2.85,3.4,ex,0,z+.45,MAT.marble);
      for(let i=0;i<Math.floor(iw/2.2);i++){ const x=-iw/2+1.1+i*2.2; swap('bar_chair_round_01',1.08,()=>stool(x,z+2.6),x,0,z+2.6,Math.PI); pendant(x,z+.4); }
      cyl(.6,.35,.35,iw/2-1,2.99,z+.6,MAT.brassHi); });
    footprint(g2,-iw/2-.3,2+3.8,iw/2+.3,2+3.8+3.4); rec('island',g2,{iw,z:2+3.8+1.25}); }
  const [cx,cz]=[(rm.r[0]+rm.r[2])/2,(rm.r[1]+rm.r[3])/2]; warm(cx,6,cz,.45,16);
}
function furnishBath(rm,E){
  const s=best(E,'tall',4)||best(E,'low',4); if(!s) return;
  const vl=Math.min(5,s.L-.6);
  const g=wallFrame(s.e,s.t,0,()=>{ counter(0,.9,vl,1.8); box(vl-.6,2.6,.06,0,4.2,.04,MAT.mirror,{cast:false}); cyl(.15,.12,.5,vl/2-.5,3,.6,MAT.ceramic); });
  footprint(g,-vl/2,0,vl/2,1.8); HERO[ROOMI]=toWorld(g,0,1); rec('vanity',g,{vl});
  const t=best(E,'tall',3,[s.e])||best(E,'low',3,[s.e]);
  if(t){ const g2=wallFrame(t.e,t.t,0,()=>{ box(1.4,1.4,2,0,0,1.3,MAT.white,{round:.4}); box(1.6,1.6,.6,0,1.4,.35,MAT.white,{round:.15}); }); footprint(g2,-.8,0,.8,2.3); rec('wc',g2,{}); }
  const big=best(E,'tall',6.5,[s.e,t&&t.e].filter(Boolean));
  if(big&&big.e.depth>=6){ const g3=wallFrame(big.e,big.t,0,()=>box(5.6,1.8,2.6,0,0,1.35,MAT.white,{round:.45})); const r3=footprint(g3,-2.8,0,2.8,2.7,false); if(!free(r3)){ g3.removeFromParent(); OCC.pop(); } else { coll(...r3); rec('shower',g3,{}); } }
}
function furnishPooja(rm,E){
  const s=best(E,'tall',3.5)||best(E,'low',3.5); if(!s) return;
  const g=wallFrame(s.e,s.t,0,()=>{
    box(3.6,2.7,1.7,0,0,.85,MAT.teak,{round:.05}); box(3.6,3.4,1.5,0,3.2,.75,MAT.teakDark,{round:.05}); box(3.1,2.9,.06,0,3.45,1.52,MAT.jaali,{cast:false});
    cyl(.18,.24,.55,0,3.3,.6,MAT.brassHi);
    for(const x of [-.8,.8]){ cyl(.12,.16,.08,x,3.3,1.25,MAT.brassHi); const fl=new THREE.Mesh(new THREE.SphereGeometry(.07,10,8),MAT.flame); fl.position.set(x,3.42,1.25); fl.scale.y=1.8; CUR.add(fl); }
    for(let i=0;i<14;i++){ const t=i/13, x=-1.7+t*3.4, y=6.55-Math.sin(t*Math.PI)*.55; const m=new THREE.Mesh(new THREE.SphereGeometry(.11,8,6),i%3?MAT.marigold:M(0xd6332a)); m.position.set(x,y,1.57); CUR.add(m); }
    const r=new THREE.Mesh(new THREE.CircleGeometry(1.2,40),MAT.rangoli); r.rotation.x=-Math.PI/2; r.position.set(0,.035,3.2); r.renderOrder=2; CUR.add(r);
  });
  footprint(g,-1.8,0,1.8,1.7); MANDIR=toWorld(g,0,1.4); HERO[ROOMI]=toWorld(g,0,.8); rec('mandir',g,{});
}
function furnishEntry(rm,E){
  const s=best(E,'tall',4); const [cx,cz]=[(rm.r[0]+rm.r[2])/2,(rm.r[1]+rm.r[3])/2];
  if(s){ const g=wallFrame(s.e,s.t,0,()=>{ box(4,2.6,1.2,0,0,.6,MAT.walnut); HERO[ROOMI]=toWorld(CUR,0,.6); frameArt(0,4.3,.08,3,2.4,true,MAT.pichwai); swap('ceramic_vase_01',1.5,()=>cyl(.28,.2,1.1,1.2,2.6,.6,MAT.ceramic),1.2,2.6,.6,0); }); footprint(g,-2,0,2,1.2); rec('console',g,{}); }
  if(free([cx-1.4,cz-1.4,cx+1.4,cz+1.4])||true){ const r=new THREE.Mesh(new THREE.CircleGeometry(1.4,40),MAT.rangoli); r.rotation.x=-Math.PI/2; r.position.set(cx,.035,cz); r.renderOrder=2; scene.add(r); }
  if(!MANDIR){ const p=best(E,'tall',3.6,[s&&s.e].filter(Boolean)); if(p){ const g=wallFrame(p.e,p.t,0,()=>{ box(3.6,2.7,1.7,0,0,.85,MAT.teak); box(3.6,3.4,1.5,0,3.2,.75,MAT.teakDark); box(3.1,2.9,.06,0,3.45,1.52,MAT.jaali,{cast:false}); }); footprint(g,-1.8,0,1.8,1.7); MANDIR=toWorld(g,0,1.4); } }
}
function furnishOutdoor(rm,E){
  const [x0,z0,x1,z1]=rm.r, w=x1-x0, d=z1-z0, cx=(x0+x1)/2, cz=(z0+z1)/2;
  if(Math.min(w,d)>=5.5 && Math.max(w,d)>=10){ const alongX=w>=d;
    const g=at(cx-(alongX?w*.22:0),cz-(alongX?0:d*.22),alongX?0:Math.PI/2,()=>{
      box(4.4,.22,1.8,0,1.55,0,MAT.teak,{round:.05}); box(4.4,1.2,.18,0,1.77,-.8,MAT.teak,{round:.05});
      box(4,.3,1.5,0,1.77,.05,MAT.cushion,{round:.12});
      for(const sx of [-2.9,2.9]) for(const sz of [-1.1,1.1]){ const l=box(.3,8.4,.3,sx,0,sz,MAT.teak); l.rotation.x=sz>0?-.13:.13; }
      box(6.4,.35,.35,0,8,0,MAT.teak);
      for(const cxx of [-2.1,2.1]) for(const czz of [-.4,.4]){ const c=new THREE.Mesh(new THREE.CylinderGeometry(.03,.03,6.4,6),MAT.brass); c.position.set(cxx,4.8,czz); CUR.add(c); } });
    footprint(g,-3.1,-1.4,3.1,1.4); HERO[ROOMI]=[g.position.x,g.position.z]; rec('jhoola',g,{}); rec('patio_set',null,{x:cx+(alongX?w*.25:0),z:cz+(alongX?0:d*.25)});
    MODEL_JOBS.push(['','outdoor_table_chair_set_01',null,cx+(alongX?w*.25:0),0,cz+(alongX?0:d*.25),0,1]);
  }
  corners(rm,['potted_plant_01','potted_plant_02'],1.4);
  const tz=[x1-2,z1-2]; box(1.8,1.8,1.8,tz[0],0,tz[1],MAT.terracotta,{round:.06}); { const t=new THREE.Mesh(blob(.8,7),MAT.leaf2); t.position.set(tz[0],2.6,tz[1]); scene.add(t); }
}
function furnishGarage(rm){ const [x0,z0,x1,z1]=rm.r, w=x1-x0, d=z1-z0; const n=Math.max(1,Math.min(2,Math.floor((w)/9))); for(let i=0;i<n;i++) car(x0+w*(i+.5)/n,(z0+z1)/2,i?MAT.carB:MAT.carA); }
function furnishUtility(rm,E){ const s=best(E,'tall',3.5)||best(E,'low',3.5); if(!s) return; const g=wallFrame(s.e,s.t,0,()=>{ box(2.3,2.9,2.2,-1,0,1.1,MAT.white,{round:.1}); cyl(.7,.7,.05,-1,1.6,2.22,MAT.black); box(2,.9,1.8,1.4,2,.9,MAT.steel); }); footprint(g,-2.2,0,2.4,2.3); rec('laundry',g,{}); }
function furnishPassage(rm,E){ const [x0,z0,x1,z1]=rm.r, alongX=(x1-x0)>=(z1-z0); plane(x0+.8,z0+.8,x1-.8,z1-.8,.03,M(0xffffff,{map:rep(TEX.dhurrie,alongX?3:.6,alongX?.6:3),bumpMap:TEX.fabric,bumpScale:.02,roughness:1})); rec('runner',null,{x:x0,z:z0,x1,z1});
  const s=best(E,'tall',4); if(s) rec('art',wallFrame(s.e,s.t,0,()=>frameArt(0,4.4,.08,3,2.4,true,MAT.art3)),{}); }
function furnishStudy(rm,E){ const d=best(E,'low',4)||best(E,'tall',4); if(!d) return; const g=wallFrame(d.e,d.t,0,()=>{ box(5,2.5,2,0,0,1,MAT.oak); deskProps(0,2.5,.8,true); chair(0,2.6,0); }); footprint(g,-2.5,0,2.5,2); rec('desk',g,{}); }
function corners(rm,models,inset=1.3){ const [x0,z0,x1,z1]=rm.r; let k=0;
  [[x0+inset,z0+inset],[x1-inset,z1-inset],[x1-inset,z0+inset],[x0+inset,z1-inset]].forEach(([x,z])=>{ if(k>=2) return; const r=[x-.8,z-.8,x+.8,z+.8]; if(!free(r)) return;
    const tag='m'+(++TAGN); tagged(tag,()=>plant(x,z,.9)); MODEL_JOBS.push([tag,models[k%models.length],null,x,0,z,k*1.3,.9]); OCC.push(r); coll(...r); rec('plant',null,{x,z,rot:k*1.3}); k++; }); }
function curtainsFor(rm,E){ E.forEach(e=>e.ops.filter(o=>o.t==='window'||o.t==='glass').forEach(o=>{
  for(const [p,dir] of [[o.a,-1],[o.b,1]]){ const t=p+dir*.75; if(t<e.a+.3||t>e.b-.3) continue;
    const x=e.horiz?t:e.f+e.n[0]*(T/2+.2), z=e.horiz?e.f+e.n[1]*(T/2+.2):t; curtain(x,z,e.horiz); } })); }


// ---- editorial layer (AD India luxe): limewash walls, hero art, styled shelves, statement lanterns, vessels ----
TEX.limewash = ctex((g,S)=>{ const r=rng(303); g.fillStyle='#e9dfcf'; g.fillRect(0,0,S,S);
  for(let k=0;k<260;k++){ const x=r()*S,y=r()*S,rad=20+r()*90, gr=g.createRadialGradient(x,y,0,x,y,rad); const l=r()>.5?'255,250,240':'170,150,120';
    gr.addColorStop(0,`rgba(${l},${.05+r()*.07})`); gr.addColorStop(1,`rgba(${l},0)`); g.fillStyle=gr; g.fillRect(x-rad,y-rad,rad*2,rad*2); } },512);
MAT.wall.map=TEX.limewash; MAT.wall.color.set(0xffffff); MAT.wall.needsUpdate=true;
TEX.heroArt = ctex((g,S)=>{ const r=rng(17); g.fillStyle='#2a2320'; g.fillRect(0,0,S,S);
  const cs=['#b5643c','#d9a05a','#e8dcc4','#5b3a2a','#8f2f2a','#c9b48e'];
  for(let k=0;k<18;k++){ g.fillStyle=cs[k%cs.length]; g.globalAlpha=.75+r()*.25; g.beginPath(); const x=r()*S,y=r()*S; g.moveTo(x,y);
    for(let j=0;j<5;j++) g.quadraticCurveTo(r()*S,r()*S,r()*S,r()*S); g.fill(); }
  g.globalAlpha=1; g.strokeStyle='#e8dcc4'; g.lineWidth=3; for(let k=0;k<6;k++){ g.beginPath(); g.arc(S*(.2+r()*.6),S*(.2+r()*.6),20+r()*60,0,Math.PI*1.4); g.stroke(); } },512);
MAT.heroArt = M(0xffffff,{map:TEX.heroArt,roughness:.85});
MAT.paper = new THREE.MeshStandardMaterial({color:0xfff6e6,roughness:1,emissive:0xffd9a8,emissiveIntensity:.55});
MAT.vessel = [M(0x2b2522,{roughness:.6}),M(0xb5643c,{roughness:.9}),M(0xd8cdb9,{roughness:.7})];
function lantern(x,z,r=1.3,y=H-2.4){ cyl(.02,.02,H-(y+r),x,y+r,z,MAT.charcoal,{cast:false}); const m=new THREE.Mesh(new THREE.SphereGeometry(r,28,18),MAT.paper); m.position.set(x,y,z); (CUR||scene).add(m); }
function vessels(x,z){ [[0,0,.55,1.9],[.7,.2,.42,1.2],[-.55,.35,.35,.8]].forEach(([dx,dz,r,h],i)=>{ cyl(r*.7,r,h,x+dx,0,z+dz,MAT.vessel[i%3]); const t=new THREE.Mesh(new THREE.SphereGeometry(r*1.02,16,10),MAT.vessel[i%3]); t.scale.y=.6; t.position.set(x+dx,h*.55,z+dz); (CUR||scene).add(t); }); }
function heroArt(e,t,w=5,h=3.6){ wallFrame(e,t,0,()=>{ box(w+.25,h+.25,.12,0,4.3-h/2-.12,.07,MAT.teakDark,{cast:false}); box(w,h,.14,0,4.3-h/2,.1,MAT.heroArt,{cast:false}); cyl(.05,.05,w*.6,0,4.3+h/2+.2,.4,MAT.brassHi,{cast:false}); }); }
function styledShelves(e,t,len){ wallFrame(e,t,0,()=>{ box(len,7.4,1.2,0,.4,.6,MAT.teak,{cast:true}); box(len+.2,.4,1.3,0,0,.65,MAT.teakDark);
  for(const y of [2.2,3.9,5.6]) for(let i=0;i<Math.floor(len/1.6);i++){ const x=-len/2+.8+i*1.6, k=(i+Math.round(y))%3;
    if(k===0) for(let b=0;b<4;b++) box(.18,1.1-b*.08,.8,x-.3+b*.2,y+.1,.6,[MAT.book1,MAT.book2,MAT.book3][b%3],{cast:false});
    else if(k===1) cyl(.25,.18,.8,x,y+.1,.6,MAT.vessel[i%3]); else { const s=new THREE.Mesh(new THREE.SphereGeometry(.28,14,10),MAT.brassHi); s.position.set(x,y+.38,.6); CUR.add(s); } } }); }

// ---- run it ----
const FURNISH={bedroom:(r,E)=>furnishBedroom(r,E,false),master:(r,E)=>furnishBedroom(r,E,true),living:furnishLiving,dining:furnishDining,kitchen:furnishKitchen,bath:furnishBath,
  pooja:furnishPooja,entry:furnishEntry,outdoor:furnishOutdoor,garage:furnishGarage,utility:furnishUtility,passage:furnishPassage,study:furnishStudy,other:()=>{}};
const ANALYSIS = ROOMS.map(rm=>analyse(rm));
['pooja','kitchen','bath','master','bedroom','living','dining','study','utility','entry','passage','outdoor','garage','other'].forEach(type=>
  ROOMS.forEach((rm,i)=>{ if(ROOM_TYPE(rm)!==type) return; ROOMI=i; try{ FURNISH[type](rm,ANALYSIS[i]); }catch(err){ console.warn('furnish',rm.name,err); }
    if(['living','bedroom','master','dining','study'].includes(type)) curtainsFor(rm,ANALYSIS[i]); }));
// editorial pieces per room
ROOMS.forEach((rm,i)=>{ const t=ROOM_TYPE(rm), E=ANALYSIS[i], [x0,z0,x1,z1]=rm.r, cx=(x0+x1)/2, cz=(z0+z1)/2;
  try{
  if(t==='living'){ lantern(cx,cz,1.5);
    const used=[]; const a=best(E,'tall',7); if(a) used.push(a.e);
    const b=best(E,'tall',6,used); if(b){ const len=Math.min(b.L-1,9), r=footprint(wallFrame(b.e,b.t,0,()=>{}),-len/2,0,len/2,1.2,false); if(free(r)){ coll(...r); styledShelves(b.e,b.t,len); used.push(b.e);} else OCC.pop(); }
    const c=best(E,'tall',5,used); if(c) heroArt(c.e,c.t,Math.min(6,c.L-1),3.8);
    [[x0+1.6,z1-1.6],[x1-1.6,z0+1.6]].forEach(([x,z])=>{ if(free([x-1,z-1,x+1,z+1])){ vessels(x,z); OCC.push([x-1,z-1,x+1,z+1]); } }); }
  if(t==='dining'){ const c=best(E,'tall',5); if(c) heroArt(c.e,c.t,Math.min(6,c.L-1),3.4); }
  if(t==='entry'){ lantern(cx,cz,1,H-2.2); }
  }catch(err){ console.warn('editorial',rm.name,err); } });
// toran over the front door
WALLS.forEach(w=>{ const p=wallParts(w); p.ops.filter(o=>o.t==='front').forEach(o=>{ for(let i=0;i<16;i++){ const t=o.s+(o.e-o.s)*i/15, sag=Math.sin(i/15*Math.PI)*.25;
  const x=p.horiz?p.x1+t:p.x1+.42, z=p.horiz?p.z1+.42:p.z1+t; const m=new THREE.Mesh(new THREE.SphereGeometry(.1,8,6),MAT.marigold); m.position.set(x,7.3-sag,z); scene.add(m); } }); });

// ---- a start point per room: the free corner farthest from the room's main piece, looking at it ----
ROOMS.forEach((rm,i)=>{ if(rm.sp) return; const [x0,z0,x1,z1]=rm.r, cx=(x0+x1)/2, cz=(z0+z1)/2, hero=HERO[i]||[cx,cz];
  const ins=Math.min(2.4,(x1-x0)/3,(z1-z0)/3), cands=[[x0+ins,z0+ins],[x1-ins,z0+ins],[x0+ins,z1-ins],[x1-ins,z1-ins],[cx,z0+ins],[cx,z1-ins],[x0+ins,cz],[x1-ins,cz]];
  let bestP=null, bd=-1; cands.forEach(([x,z])=>{ if(blocked(x,z)||roomAt(x,z)!==i) return; const d=Math.hypot(x-hero[0],z-hero[1]); if(d>bd){bd=d;bestP=[x,z];} });
  if(!bestP){ bestP=[cx,cz]; for(let k=0;k<12&&blocked(...bestP);k++){ bestP=[bestP[0]+(x0+ins-bestP[0])*.3,bestP[1]+(z0+ins-bestP[1])*.3]; } }
  const dx=hero[0]-bestP[0], dz=hero[1]-bestP[1], L=Math.hypot(dx,dz)||1;
  rm.sp=[bestP[0],bestP[1],bestP[0]+dx/L*10,bestP[1]+dz/L*10, L<6?-.22:-.12]; });
// ---- garden: trees and grass in a ring around the house ----
{ const q=rng(11), cx=(BB[0]+BB[2])/2, cz=(BB[1]+BB[3])/2, rx=(BB[2]-BB[0])/2+16, rz=(BB[3]-BB[1])/2+16;
  for(let i=0;i<9;i++){ const a=i/9*Math.PI*2+q()*.4, k=1+q()*.5; tree(cx+Math.cos(a)*rx*k, cz+Math.sin(a)*rz*k, .9+q()*.35); } }
{ const blade=new THREE.ConeGeometry(.045,.6,3); blade.translate(0,.3,0);
  const N=matchMedia('(pointer: coarse)').matches?9000:16000, im=new THREE.InstancedMesh(blade,M(0xffffff,{roughness:1}),N);
  const d=new THREE.Object3D(), col=new THREE.Color(), q=rng(77); let n=0, guard=0;
  while(n<N&&guard++<N*8){ const x=BB[0]-14+q()*(BB[2]-BB[0]+28), z=BB[1]-14+q()*(BB[3]-BB[1]+28);
    if(x>BB[0]-1&&x<BB[2]+1&&z>BB[1]-1&&z<BB[3]+1) continue; if(ROOMS.some(rm=>x>rm.r[0]-1&&x<rm.r[2]+1&&z>rm.r[1]-1&&z<rm.r[3]+1)) continue; if(POOL&&x>POOL[0]-1.5&&x<POOL[2]+1.5&&z>POOL[1]-1.5&&z<POOL[3]+1.5) continue;
    d.position.set(x,0,z); d.rotation.set((q()-.5)*.6,q()*6.28,(q()-.5)*.6); const s=.6+q()*.9; d.scale.set(s,s*(.6+q()*.9),s); d.updateMatrix();
    im.setMatrixAt(n,d.matrix); col.setHSL(.22+q()*.07,.42+q()*.18,.2+q()*.14); im.setColorAt(n,col); n++; }
  im.count=n; im.receiveShadow=true; scene.add(im); }

// ---- covered outdoor rooms (verandah): a roof slab and corner posts ----
ROOMS.forEach(rm=>{ if(!rm.outdoor||!rm.ceil) return; const [x0,z0,x1,z1]=rm.r;
  const rf=box(x1-x0+1.5,.7,z1-z0+1.5,(x0+x1)/2,H,(z0+z1)/2,MAT.roof); dollHide.push(rf);
  const out=[[x0+.6,z1-.6],[x1-.6,z1-.6],[(x0+x1)/2,z1-.6]]; if(z0<=BB[1]) out.push([x0+.6,z0+.6],[x1-.6,z0+.6]);
  out.forEach(([x,z])=>box(1.1,H,1.1,x,0,z,MAT.teak,{collide:true})); });
