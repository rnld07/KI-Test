const { chromium } = require('playwright'); const fs = require('fs'), path = require('path'); const { spawn } = require('child_process');
const D = __dirname;
(async () => {
  const mode = process.argv[2];
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  p.on('console', m => console.log('[page]', m.text())); p.on('pageerror', e => console.log('[pageerror]', e.message));
  await p.goto('file://' + path.join(D, 'scene.html'));
  const info = await p.evaluate(([c, tm]) => window.init(c, tm), [ JSON.parse(fs.readFileSync(path.join(D, 'caps.json'))), JSON.parse(fs.readFileSync(path.join(D, 'timing.json')))]);
  console.log('init', JSON.stringify(info));
  if (mode === 'test') {
    fs.mkdirSync(path.join(D, 'test'), { recursive: true });
    for (const t of process.argv.slice(3).map(Number)) { const t0 = Date.now(); await p.evaluate(t => window.renderFrame(t), t); await p.screenshot({ path: path.join(D, 'test', `t${t.toFixed(2)}.jpg`), type: 'jpeg', quality: 85 }); console.log('t', t, Date.now() - t0); }
  } else if (mode === 'events') {
    fs.writeFileSync(path.join(D, 'events.json'), JSON.stringify(await p.evaluate(() => window.events())));
  } else if (mode === 'full') {
    const fps = 30, start = +process.argv[3], end = +process.argv[4], out = process.argv[5];
    const ff = spawn('ffmpeg', ['-y', '-v', 'error', '-f', 'image2pipe', '-framerate', '30', '-c:v', 'mjpeg', '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '15', '-pix_fmt', 'yuv420p', '-r', '30', out], { stdio: ['pipe', 'inherit', 'inherit'] });
    for (let f = start; f < end; f++) { await p.evaluate(t => window.renderFrame(t), f / fps); const buf = await p.screenshot({ type: 'jpeg', quality: 94 }); if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r)); if (f % 150 === 0) console.log(out, f); }
    ff.stdin.end(); await new Promise(r => ff.on('close', r));
  }
  await b.close();
})();
