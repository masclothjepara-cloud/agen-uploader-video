// Cek video HTML: status suara, karakter & rig, error halaman, lalu lembar tangkapan layar.
// Pakai: node snap.js VIDEO.html LEMBAR.jpg [waktu,...|scenes|moods] [crop]
//   scenes = satu gambar per adegan (default), moods = satu per kalimat (cek ekspresi & pose)
//   crop   = x0,y0,x1,y1 di kanvas 1080x1920 (mis. 140,700,940,1600 untuk memeriksa karakter dari dekat)
const { chromium } = require('playwright'); const path = require('path'); const { execFileSync } = require('child_process'); const fs = require('fs'), os = require('os');
const [html, outJpg, which = 'scenes', crop] = process.argv.slice(2);
(async () => {
  const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 600, height: 1100 } }); const errs = [];
  p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error' && !/ERR_|Failed to load resource/.test(m.text())) errs.push(m.text()); });
  await p.goto('file://' + path.resolve(html));
  await p.waitForFunction(() => /Suara dipakai|Belum ada suara|gagal/i.test(document.getElementById('status').textContent), null, { timeout: 90000 });
  await p.waitForTimeout(300); errs.length = 0;
  const info = await p.evaluate(() => ({ status: document.getElementById('status').textContent, char: CHAR.ok, rig: !!CHAR.rig, dur: TM.dur, sent: TM.sent.length, sp: SP.map(s => s[0]), mid: TM.sent.map(s => (s.s + s.e) / 2) }));
  console.log('Status:', info.status, '| karakter:', info.char, '| rig:', info.rig, '| durasi:', info.dur.toFixed(1), 'dtk');
  let ts = which === 'moods' ? info.mid : which === 'scenes' ? info.sp.map((s, i) => s + ((info.sp[i + 1] ?? info.dur) - s) * .6) : which.split(',').map(Number);
  await p.evaluate(() => setRes(1));
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'snap-')), files = [];
  for (let i = 0; i < ts.length; i++) { const d = await p.evaluate(t => { tNow = t; renderFrame(t); return cv.toDataURL('image/jpeg', .9).split(',')[1]; }, ts[i]); const f = `${tmp}/${String(i).padStart(3, '0')}.jpg`; fs.writeFileSync(f, Buffer.from(d, 'base64')); files.push(f); }
  // pindai seluruh video untuk error adegan
  const bad = await p.evaluate(() => { const out = []; const ce = console.error; setRes(.25); for (let t = 0; t < TM.dur; t += .25) { let e = null; console.error = x => { e = x; }; renderFrame(t); if (e) out.push(t.toFixed(2) + ': ' + String(e && e.message || e).slice(0, 120)); } console.error = ce; return out; });
  await b.close();
  const py = `from PIL import Image\nimport sys\nfs=sys.argv[3:];c=sys.argv[2]\nims=[Image.open(f) for f in fs]\nif c!='-':\n  x0,y0,x1,y1=map(int,c.split(','));ims=[i.crop((x0,y0,x1,y1)) for i in ims]\nw=300;h=round(w*ims[0].height/ims[0].width);ims=[i.resize((w,h)) for i in ims]\ncols=min(6,len(ims));rows=(len(ims)+cols-1)//cols\ns=Image.new('RGB',(cols*w,rows*h),'white')\nfor i,im in enumerate(ims):s.paste(im,((i%cols)*w,(i//cols)*h))\ns.save(sys.argv[1],quality=85)`;
  execFileSync('python3', ['-I', '-c', py, outJpg, crop || '-', ...files]); fs.rmSync(tmp, { recursive: true, force: true });
  console.log(`Lembar: ${outJpg} (${ts.length} gambar) | error halaman: ${errs.length ? errs.slice(0, 3).join(' ; ') : 'tidak ada'} | error adegan: ${bad.length ? bad.slice(0, 5).join(' ; ') : 'tidak ada'}`);
})();
