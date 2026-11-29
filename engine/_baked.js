/* ---------- baked rooms: rooms with a Blender light bake open in baked.html (true 3D, baked light, VR) ---------- */
(()=>{
  if(!BAKED.length) return;
  const slug=i=>ROOMS[i].name.toLowerCase().replace(/[^a-z0-9]+/g,'_');
  const b=document.createElement('button'); b.type='button'; b.className='sunchip panel'; b.id='bakedBtn'; b.hidden=true;
  b.innerHTML='<i></i><span>Realistic 3D</span>'; b.title='Walk this room with baked, realistic light';
  b.onclick=()=>{ const i=curRoom>=0?curRoom:roomIdx; location.href=`baked.html?r=${slug(i)}`; };
  $('#photoBtn').parentElement.appendChild(b);
  setInterval(()=>{ const i=curRoom>=0?curRoom:roomIdx; b.hidden=!(mode==='walk'&&i>=0&&BAKED.includes(slug(i))); },400);
})();
