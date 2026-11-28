// Run in the tour page (preview build with preserveDrawingBuffer:true) while
// room-photo-render/scripts/capture_server.py listens on 127.0.0.1:8767.
// Saves <room>_3d.jpg at 3:2 for every room's start view.
(async () => {
  await new Promise(r => setTimeout(r, 7000));
  const cv = document.querySelector('#scene');
  Object.assign(cv.style, {width: '1200px', height: '800px', right: 'auto', bottom: 'auto'});
  dispatchEvent(new Event('resize'));
  const names = [...document.querySelectorAll('.chip')].map(b => b.textContent), out = [];
  for (const n of names) {
    [...document.querySelectorAll('.chip')].find(b => b.textContent === n).click();
    await new Promise(r => setTimeout(r, 1800));
    document.querySelector('#hud').style.visibility = 'hidden';
    document.querySelector('#vig').style.display = 'none';
    await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
    const slug = n.toLowerCase().replace(/[^a-z0-9]+/g, '_').replace(/^_|_$/g, '');
    const res = await fetch(`http://127.0.0.1:8767/save?name=${slug}_3d.jpg`, {method: 'POST', body: cv.toDataURL('image/jpeg', .92)});
    out.push(`${slug}:${res.status}`);
  }
  console.log(out.join(' '));
  return out;
})();
