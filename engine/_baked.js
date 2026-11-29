/* ---------- baked rooms: rooms with a Blender light bake open in baked.html (true 3D, baked light, VR) ---------- */
(()=>{
  if(!BAKED.length) return;
  const HOUSE=BAKED[0]==='__house__';
  // realism first: the main "Walk through it" opens the baked rooms; the simple live tour stays one tap away
  const sb=$('#startBtn'); if(sb){ const first=BAKED.includes('living')?'living':BAKED[0];
    sb.onclick=()=>{ location.href=HOUSE?'house.html':`baked.html?r=${first}`; };
    const q=document.createElement('button'); q.type='button'; q.className='btn btn-ghost'; q.textContent='Quick 3D (all rooms)'; q.onclick=()=>goRoom(0); sb.after(q); }
  const slug=i=>ROOMS[i].name.toLowerCase().replace(/[^a-z0-9]+/g,'_');
  const b=document.createElement('button'); b.type='button'; b.className='sunchip panel'; b.id='bakedBtn'; b.hidden=true;
  b.innerHTML='<i></i><span>Realistic 3D</span>'; b.title='Walk this room with baked, realistic light';
  b.onclick=()=>{ const i=curRoom>=0?curRoom:roomIdx; location.href=HOUSE?`house.html?r=${slug(i)}`:`baked.html?r=${slug(i)}`; };
  $('#photoBtn').parentElement.appendChild(b);
  setInterval(()=>{ const i=curRoom>=0?curRoom:roomIdx; b.hidden=!(mode==='walk'&&i>=0&&(HOUSE||BAKED.includes(slug(i)))); },400);
})();
