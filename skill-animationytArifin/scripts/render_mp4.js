// Render file HTML video jadi MP4 1080x1920 30 fps (suara narasi + efek suara).
// Pakai: node render_mp4.js VIDEO.html KELUAR.mp4 [FOLDER_FONT]
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const fs = require('fs'), path = require('path'), os = require('os');
const [html, outMp4, fontDir] = process.argv.slice(2);
(async () => {
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'rend-'));
  const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 600, height: 1100 } });
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.goto('file://' + path.resolve(html));
  if (fontDir) await p.addStyleTag({ content: [700, 800].map(w => `@font-face{font-family:Poppins;font-weight:${w};src:url(file://${path.resolve(fontDir)}/poppins-latin-${w}-normal.woff2)}`).join('') });
  await p.evaluate(() => document.fonts.load('800 74px Poppins'));
  await p.waitForFunction(() => /Suara dipakai|Belum ada suara|gagal/i.test(document.getElementById('status').textContent), null, { timeout: 90000 });
  console.log('Status:', await p.$eval('#status', e => e.textContent), '| karakter:', await p.evaluate(() => CHAR.ok));
  const au = await p.evaluate(async () => {
    const fx = await buildFX();
    const enc = buf => { const ch = buf.numberOfChannels, n = buf.length, sr = buf.sampleRate, ab = new ArrayBuffer(44 + n * ch * 2), v = new DataView(ab), ws = (o, s) => { for (let i = 0; i < s.length; i++) v.setUint8(o + i, s.charCodeAt(i)); };
      ws(0, 'RIFF'); v.setUint32(4, 36 + n * ch * 2, true); ws(8, 'WAVE'); ws(12, 'fmt '); v.setUint32(16, 16, true); v.setUint16(20, 1, true); v.setUint16(22, ch, true); v.setUint32(24, sr, true); v.setUint32(28, sr * ch * 2, true); v.setUint16(32, ch * 2, true); v.setUint16(34, 16, true); ws(36, 'data'); v.setUint32(40, n * ch * 2, true);
      const d = []; for (let c = 0; c < ch; c++) d.push(buf.getChannelData(c)); let o = 44;
      for (let i = 0; i < n; i++) for (let c = 0; c < ch; c++) { const s = Math.max(-1, Math.min(1, d[c][i])); v.setInt16(o, s < 0 ? s * 0x8000 : s * 0x7fff, true); o += 2; }
      let bin = ''; const u8 = new Uint8Array(ab); for (let i = 0; i < u8.length; i += 0x8000) bin += String.fromCharCode.apply(null, u8.subarray(i, i + 0x8000)); return btoa(bin); };
    return { fx: enc(fx), vo: VO ? enc(VO) : null, dur: TM.dur };
  });
  fs.writeFileSync(tmp + '/fx.wav', Buffer.from(au.fx, 'base64'));
  const ain = ['-i', tmp + '/fx.wav'];
  let fil = '[1:a]alimiter=limit=0.95[a]';
  if (au.vo) { fs.writeFileSync(tmp + '/vo.wav', Buffer.from(au.vo, 'base64')); ain.push('-i', tmp + '/vo.wav'); fil = '[1:a][2:a]amix=inputs=2:normalize=0:duration=longest,alimiter=limit=0.95[a]'; }
  const FPS = 30, N = Math.ceil(au.dur * FPS), raw = tmp + '/raw.mp4';
  await p.evaluate(() => setRes(1));
  const ff = spawn('ffmpeg', ['-y', '-hide_banner', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'mjpeg', '-i', '-', ...ain, '-filter_complex', fil, '-map', '0:v', '-map', '[a]',
    '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '23', '-pix_fmt', 'yuv420p', '-r', String(FPS), '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', raw], { stdio: ['pipe', 'inherit', 'inherit'] });
  for (let i = 0; i < N; i++) {
    const d = await p.evaluate(t => { tNow = t; renderFrame(t); return cv.toDataURL('image/jpeg', .93).split(',')[1]; }, Math.min(i / FPS, au.dur - .001));
    if (!ff.stdin.write(Buffer.from(d, 'base64'))) await new Promise(r => ff.stdin.once('drain', r));
    if (i % 300 === 0) console.log(`frame ${i}/${N}`);
  }
  ff.stdin.end(); await new Promise(r => ff.on('close', r)); await b.close();
  fs.copyFileSync(raw, outMp4); fs.rmSync(tmp, { recursive: true, force: true });
  console.log(`SELESAI ${outMp4} ${(fs.statSync(outMp4).size / 1e6).toFixed(1)} MB, ${au.dur.toFixed(1)} dtk, narasi: ${au.vo ? 'ada' : 'TIDAK ADA'}${errs.length ? ' | error halaman: ' + errs.slice(0, 3).join(' ; ') : ''}`);
})();
