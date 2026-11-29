/* ---------- export (?export=1): send the furnished house to the local capture server as house.glb for Blender ---------- */
Object.entries(MAT).forEach(([k,m])=>{ if(m && !m.name) m.name=k; });
[[MAT_AO,'ao'],[MAT_AO_CEIL,'ao'],[MAT_BLOB,'ao'],[MAT_DOWN,'downlight']].forEach(([m,n])=>m.name=n);
if(/[?&]export=\d+/.test(location.search)) (async()=>{
  const PORT=(location.search.match(/export=(\d+)/)||[])[1]; const URLB=`http://127.0.0.1:${PORT==='1'?8768:PORT}/save?name=`;
  const st=document.createElement('div'); st.id='exportState'; st.textContent='exporting'; document.body.appendChild(st);
  try{
    await new Promise(r=>setTimeout(r,9000));                        // let the models (Poly Haven swaps) load
    riseT=1; riseE=1; rise.scale.y=1; dollHide.forEach(o=>o.visible=true);
    const { GLTFExporter } = await import('three/addons/exporters/GLTFExporter.js');
    const keep=[]; rise.traverse(o=>{ if(o.isMesh && o.material && /^(ao|downlight)$/.test(o.material.name||'')){ keep.push(o); o.visible=false; } });
    const glb=await new GLTFExporter().parseAsync(rise,{binary:true,onlyVisible:true,maxTextureSize:1024});
    const b64=await new Promise(r=>{ const fr=new FileReader(); fr.onload=()=>r(fr.result); fr.readAsDataURL(new Blob([glb])); });
    await fetch(URLB+'layout.json',{method:'POST',body:JSON.stringify(LAYOUT)});
    const res=await fetch(URLB+'house.glb',{method:'POST',body:b64});
    st.textContent='exported '+res.status;
  }catch(e){ st.textContent='export failed '+e; console.error(e); }
})();
