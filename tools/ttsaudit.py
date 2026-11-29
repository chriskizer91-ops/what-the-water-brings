# Which lines go to the browser's robot voice? Plays the game with reading aloud on and records every line that is not
# covered by one of David's recordings. usage: ttsaudit.py <out dir with index.html and voice/> [watch]
import sys, os, json, time, subprocess
from playwright.sync_api import sync_playwright
root = os.path.abspath(sys.argv[1]); watch = len(sys.argv) > 2
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8770', '--bind', '127.0.0.1'], cwd=root, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
HOOK = r"""
window.__tts = []; window.__rec = [];
const _speak = speechSynthesis.speak.bind(speechSynthesis);
speechSynthesis.speak = function (u) { __tts.push(u.text); setTimeout(() => { u.onend && u.onend(); }, 50); };
const _Audio = window.Audio;
window.Audio = function (src) { const a = new _Audio(src); if (src && /voice\//.test(src)) { __rec.push(src.split('/').pop()); a.play = function () { setTimeout(() => a.onended && a.onended(), 30); return Promise.resolve(); }; } return a; };
"""
PLAY = r"""
(async () => {
  const W = window.WWB, $ = id => document.getElementById(id), wait = ms => new Promise(r => setTimeout(r, ms));
  const close = () => { document.dispatchEvent(new KeyboardEvent('keydown', {key:'Escape'})); ['poemClose','studioClose','journalClose','doneClose','menuClose','mapClose','restClose'].forEach(id => { const b=$(id); if (b && b.offsetParent) b.click(); }); };
  const step = async (s) => { W.tick(s); await wait(120); };
  W.start(); W.pause(true); await step(2);
  // the menu: reading aloud on, then Easy to see on and off
  document.querySelector('#segVoice [data-v=on]').click(); await step(1);
  $('bEasy').click(); await step(2); $('bEasy').click(); await step(1);
  W.voice(true);
  // Ponder at the start, and the guide twice
  W.ponder(); await step(3); close();
  for (let g = 0; g < 3; g++) { W.guide.go(); await step(4); W.guide.go(); await step(1); W.guide.go(); await step(6); W.guide.stop(); await step(1); }
  const grab = async () => { for (const f of W.items) if (W.available(f)) { const o = W.findObj[f.id]; W.teleport(o.x + 0.3, o.z + 0.3); W.pickUp(f); await step(3); close(); await step(1); } };
  await grab();
  for (const pm of W.poems) { const s = W.world.spots.poems[pm.id]; W.teleport(s.x + 0.4, s.z + 0.4); await step(0.5); W.act(); await step(2); close(); await step(1); }
  W.openStudio(); await step(2); close(); await step(1);
  W.ponder(); await step(3); close();
  W.startStorm(); await step(15); W.endStorm(); W.setHour(8); await step(4);
  await grab(); W.ponder(); await step(3); close();
  W.guide.go(); await step(3); W.guide.stop();
  W.setHour(22); await step(3); W.ponder(); await step(3); close(); W.guide.go(); await step(3); W.guide.stop(); await grab();
  W.openStudio(); await step(2); close(); await step(2); close(); await step(2);
  // the journal: open a box; the character card: turn it over
  W.journal(); await step(1); const d = document.querySelector('#jBook details'); if (d) { d.open = true; await step(1); } close();
  const cb = $('bCard') || $('cardBtn'); if (cb) { cb.click(); await step(1); const t = $('cardTurn'); if (t) t.click(); await step(1); close(); }
  W.ponder(); await step(3); close();
  const c = W.world.spots.cave; W.teleport(c.x, c.z); await step(1); W.ending.start();
  for (let i = 0; i < 120 && $('endVeil').hidden; i++) await step(1);
  await step(3);
  return { tts: __tts, recordings: __rec.length };
})()
"""
WATCH = r"""
(async () => {
  const W = window.WWB, wait = ms => new Promise(r => setTimeout(r, ms));
  W.pause(true); W.watch.start();
  for (let k = 0; k < 900 && W.watch.state.on; k++) { W.tick(4, 8); await wait(10); }
  return { tts: __tts, recordings: __rec.length, done: !W.watch.state.on };
})()
"""
try:
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox', '--autoplay-policy=no-user-gesture-required'])
        pg = b.new_context(viewport={'width': 960, 'height': 540}).new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append('PAGEERROR ' + str(e)[:200]))
        pg.add_init_script(HOOK)
        pg.route('**/*', lambda r: r.continue_() if r.request.url.startswith('http://127.0.0.1') else r.abort())
        pg.goto('http://127.0.0.1:8770/index.html?fresh&q=low'); pg.wait_for_function('window.WWB && window.WWB.ready', timeout=180000)
        pg.mouse.click(20, 500)
        r = pg.evaluate(WATCH if watch else PLAY)
        seen = []
        for t in r['tts']:
            if t not in seen: seen.append(t)
        print(('WATCH' if watch else 'PLAY'), 'David recordings played:', r['recordings'], '| robot-voice lines:', len(r['tts']), '| different:', len(seen), '| watch done' if r.get('done') else '')
        for t in seen: print('  ROBOT:', t[:150])
        print('ERRORS', errs[:4] if errs else 'none')
        b.close()
finally:
    srv.terminate()
