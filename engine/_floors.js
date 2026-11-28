/* ---------- luxury floors: warm marble slabs, teak herringbone, limestone ---------- */
TEX.marbleWarm = ctex((g,S)=>{ const r=rng(808), n=2, w=S/n;
  for(let i=0;i<n;i++) for(let j=0;j<n;j++){ const l=72+r()*5; g.fillStyle=`hsl(33,${30+r()*8}%,${l}%)`; g.fillRect(i*w,j*w,w,w);
    for(let k=0;k<9;k++){ g.strokeStyle=`rgba(${150+r()*40|0},${120+r()*30|0},${90+r()*30|0},${.12+r()*.2})`; g.lineWidth=.8+r()*2.2; g.beginPath();
      let x=i*w+r()*w, y=j*w; g.moveTo(x,y); for(let s=0;s<6;s++){ x+=(r()-.5)*w*.35; y+=w/6; g.quadraticCurveTo(x+(r()-.5)*40,y-w/12,x,y); } g.stroke(); }
    for(let k=0;k<400;k++){ g.fillStyle=`rgba(255,250,240,${r()*.08})`; g.fillRect(i*w+r()*w,j*w+r()*w,2,2); } }
  g.fillStyle='rgba(120,100,80,.25)'; for(let i=0;i<=n;i++){ g.fillRect(i*w-1,0,2,S); g.fillRect(0,i*w-1,S,2); } },1024);
TEX.herring = ctex((g,S)=>{ const r=rng(909), cols=4, cw=S/cols, d=S/16;      // teak chevron: alternating 45° columns, tiles both ways
  for(let c=0;c<cols;c++){ const x0=c*cw, x1=x0+cw, dir=c%2?1:-1; g.save(); g.beginPath(); g.rect(x0,0,cw,S); g.clip();
    for(let k=-20;k<40;k++){ const y=k*d; g.fillStyle=`hsl(${25+r()*7},${42+r()*12}%,${34+r()*11}%)`;
      g.beginPath(); g.moveTo(x0,y); g.lineTo(x1,y+dir*cw); g.lineTo(x1,y+dir*cw+d); g.lineTo(x0,y+d); g.closePath(); g.fill();
      for(let q=0;q<3;q++){ g.strokeStyle=`rgba(60,30,10,${.05+r()*.07})`; const t=r()*d; g.beginPath(); g.moveTo(x0,y+t); g.lineTo(x1,y+dir*cw+t); g.stroke(); }
      g.strokeStyle='rgba(45,22,8,.45)'; g.lineWidth=1.2; g.beginPath(); g.moveTo(x0,y); g.lineTo(x1,y+dir*cw); g.stroke(); }
    g.restore(); g.fillStyle='rgba(45,22,8,.5)'; g.fillRect(x0-1,0,2,S); } },1024);
TEX.limestone = ctex((g,S)=>{ const r=rng(77), n=4, w=S/n; for(let i=0;i<n;i++) for(let j=0;j<n;j++){ g.fillStyle=`hsl(38,${22+r()*6}%,${78+r()*5}%)`; g.fillRect(i*w,j*w,w,w);
  for(let k=0;k<300;k++){ g.fillStyle=`rgba(140,115,85,${r()*.1})`; g.fillRect(i*w+r()*w,j*w+r()*w,2,2); } }
  g.fillStyle='rgba(110,90,70,.3)'; for(let i=0;i<=n;i++){ g.fillRect(i*w-1.5,0,3,S); g.fillRect(0,i*w-1.5,S,3); } },512);
