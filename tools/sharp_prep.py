# Copy multiview photos to JPEG with the true focal length in EXIF (camera: vertical fov from views.json).
import json, math, pathlib, sys
from PIL import Image
mv = pathlib.Path(sys.argv[1]); out = pathlib.Path(sys.argv[2]); out.mkdir(exist_ok=True)
for vj in mv.glob('*_views.json'):
    room = vj.name[:-11]; views = json.loads(vj.read_text())
    for k, v in enumerate(views):
        src = mv / f'{room}_v{k}_photo.png'
        if not src.exists(): continue
        im = Image.open(src).convert('RGB').resize((1536, 1024), Image.LANCZOS)
        fpx = 512 / math.tan(math.radians(v['cam']['fov'] / 2))
        f35 = fpx * math.hypot(36, 24) / math.hypot(1536, 1024)
        ex = Image.Exif(); ifd = ex.get_ifd(0x8769); ifd[0x920A] = round(f35, 3)
        im.save(out / f'{room}_v{k}.jpg', quality=95, exif=ex)
        print(room, k, f'f_px={fpx:.1f} f35={f35:.2f}')
