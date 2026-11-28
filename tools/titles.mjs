// Render title cards as transparent PNGs (ffmpeg builds without drawtext overlay them).
// usage: node tools/titles.mjs spec.json   spec: [{out,w,h,bg?,shadow?,items:[{text,x,y,size,font,color,anchor?,spacing?}]}]
import sharp from 'sharp'; import fs from 'fs';
const spec = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const esc = s => s.replace(/&/g,'&amp;').replace(/</g,'&lt;');
for (const c of spec) {
  const t = c.items.map(i => `<text x="${i.x}" y="${i.y}" font-family="${i.font}" font-size="${i.size}" fill="${i.color}" text-anchor="${i.anchor||'start'}" letter-spacing="${i.spacing||0}" style="filter:url(#s)">${esc(i.text)}</text>`).join('');
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${c.w}" height="${c.h}"><defs><filter id="s" x="-20%" y="-50%" width="140%" height="200%"><feDropShadow dx="0" dy="2" stdDeviation="${c.shadow??4}" flood-color="#000" flood-opacity="${c.shadow===0?0:.45}"/></filter></defs>${c.bg?`<rect width="100%" height="100%" fill="${c.bg}"/>`:''}${t}</svg>`;
  await sharp(Buffer.from(svg)).png().toFile(c.out);
}
console.log('titles', spec.length);
