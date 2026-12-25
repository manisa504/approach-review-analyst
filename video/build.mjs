// Render the video from video/scene.html and the files in video/out. Needs Chrome, ffmpeg and playwright-core.
// Run: node video/build.mjs            (add seconds, such as 5 20 35, to save only those frames)
import {createRequire} from 'module'
import {execFileSync, spawn, spawnSync} from 'child_process'
import {once} from 'events'
import fs from 'fs'
const {chromium} = createRequire(process.env.PLAYWRIGHT_FROM || import.meta.url)('playwright-core')
const root = new URL('..', import.meta.url).pathname, out = root + 'video/out/', read = f => JSON.parse(fs.readFileSync(root + f))
const ff = (...a) => execFileSync('ffmpeg', ['-loglevel', 'error', '-y', ...a], {stdio: 'inherit'})
if (!fs.existsSync(out + 'f')) {
  fs.mkdirSync(out + 'f')
  ff('-t', '8.2', '-i', out + 'open.mp4', '-vf', 'fps=30', '-q:v', '2', out + 'f/o%04d.jpg')
  // A mark that looks like a logo appears on the tail after about 4 seconds, so only the start is used, at a lower speed.
  ff('-t', '4', '-i', out + 'close.mp4', '-vf', 'setpts=1.78*PTS,minterpolate=fps=30:mi_mode=mci', '-q:v', '2', out + 'f/c%04d.jpg')
}
const args = process.argv.slice(2), part2 = args[0] === 'part2' // The silent second half of the full film.
const count = c => fs.readdirSync(out + 'f').filter(f => f[0] === c).length
const sec = s => s.split(/[:,]/).reduce((a, n, i) => a + n * [3600, 60, 1, .001][i], 0)
const caps = fs.readFileSync(out + (part2 ? 'part2.srt' : 'captions.srt'), 'utf8').trim().split(/\n\n+/).map(b => b.split('\n')).map(b => [...b[1].split(' --> ').map(sec), b[2]])
const timing = read('video/out/timing.json'), demo = read('demo/src/cases.json'), length = timing.at(-1).start + timing.at(-1).seconds
const data = {timing, caps, facts: read('reports/facts.json'), trace: demo.cases[2].traces.airspeed, band: demo.bands.airspeed, o: count('o'), c: count('c'),
  box: {bad: {x: 378, y: 218, width: 56, height: 32}, Approve: {x: 277, y: 573, width: 102, height: 44}}}
const browser = await chromium.launch({channel: 'chrome', args: ['--allow-file-access-from-files']})
const page = await browser.newPage({viewport: {width: 1920, height: 1080}})
page.on('pageerror', e => { throw e })
await page.goto('file://' + root + 'video/scene.html'); await page.evaluate(d => setup(d), data)
const frame = async t => { await page.evaluate(t => seek(t), t); return page.screenshot({type: 'jpeg', quality: 95}) }
if (part2) {
  const p = spawn('ffmpeg', ['-loglevel', 'error', '-y', '-f', 'image2pipe', '-framerate', '30', '-c:v', 'mjpeg', '-i', '-', '-c:v', 'libx264', '-crf', '16', '-pix_fmt', 'yuv420p', out + 'part2.mp4'], {stdio: ['pipe', 'inherit', 'inherit']})
  for (let i = 0; i < length * 30; i++) if (!p.stdin.write(await frame(i / 30))) await once(p.stdin, 'drain')
  p.stdin.end(); await once(p, 'close')
} else if (args.length) for (const t of args.filter(Number)) fs.writeFileSync(`${out}check${t}.jpg`, await frame(+t))
else {
  const voice = timing.flatMap(s => ['-i', out + s.file]), n = timing.length
  const mix = timing.map((s, i) => `[${i + 1}]adelay=${Math.round(s.start * 1000)}:all=1[v${i}]`).join(';') +
    `;${timing.map((_, i) => `[v${i}]`).join('')}amix=inputs=${n}:normalize=0[v];[${n + 1}]volume=0.16,afade=t=in:d=1,afade=t=out:st=${length - 2}:d=2[m];[v][m]amix=inputs=2:duration=longest:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000[a]`
  const p = spawn('ffmpeg', ['-loglevel', 'error', '-y', '-f', 'image2pipe', '-framerate', '30', '-c:v', 'mjpeg', '-i', '-', ...voice, '-i', out + 'music.mp3', '-filter_complex', mix,
    '-map', '0:v', '-map', '[a]', '-t', String(length), '-c:v', 'libx264', '-crf', '20', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', out + 'approach.mp4'], {stdio: ['pipe', 'inherit', 'inherit']})
  for (let i = 0; i < length * 30; i++) if (!p.stdin.write(await frame(i / 30))) await once(p.stdin, 'drain')
  p.stdin.end(); await once(p, 'close')
  fs.writeFileSync(out + 'poster.jpg', await frame(6))
}
if (process.argv.length < 3 || process.argv[2] === 'loud') {
  // Measure the loudness, then move it to minus 16 LUFS.
  const log = spawnSync('ffmpeg', ['-hide_banner', '-nostats', '-i', out + 'approach.mp4', '-af', 'ebur128', '-f', 'null', '-']).stderr.toString()
  const gain = -16 - +[...log.matchAll(/I:\s+(-[\d.]+) LUFS/g)].at(-1)[1]
  ff('-i', out + 'approach.mp4', '-c:v', 'copy', '-af', `volume=${gain.toFixed(2)}dB,alimiter=limit=0.84:level=false`, '-c:a', 'aac', '-b:a', '160k', '-ar', '48000', '-movflags', '+faststart', out + 'loud.mp4')
  fs.renameSync(out + 'loud.mp4', out + 'approach.mp4')
}
await browser.close()
