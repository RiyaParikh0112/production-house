// Convert renders/<room>_photo.png to site/photos/<room>.webp (1600 px wide, quality 80).
// usage: node tools/towebp.mjs <renders dir> <photos dir>
import sharp from 'sharp'; import fs from 'fs'; import path from 'path';
const [src, dst] = process.argv.slice(2); fs.mkdirSync(dst, {recursive: true});
for (const f of fs.readdirSync(src).filter(f => f.endsWith('_photo.png'))) {
  const out = path.join(dst, f.replace('_photo.png', '.webp'));
  await sharp(path.join(src, f)).resize({width: 1600}).webp({quality: 80}).toFile(out);
  console.log(out, fs.statSync(out).size);
}
