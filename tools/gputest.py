# Weak graphics and a lost picture: does the game start light on Rick's kind of chip, and does it come back instead of strobing?
import sys, os, json, time
from urllib.parse import quote
from PIL import Image, ImageStat
from playwright.sync_api import sync_playwright
page = os.path.abspath(sys.argv[1]); outdir = sys.argv[2]; os.makedirs(outdir, exist_ok=True)
UHD = quote('ANGLE (Intel, Intel(R) UHD Graphics (0x000046B3) Direct3D11 vs_5_0 ps_5_0, D3D11)')
IRIS = quote('ANGLE (Intel, Intel(R) Iris(R) Xe Graphics Direct3D11 vs_5_0 ps_5_0, D3D11)')
NV = quote('ANGLE (NVIDIA, NVIDIA GeForce RTX 3060 Laptop GPU Direct3D11 vs_5_0 ps_5_0, D3D11)')
ARGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox']
STATE = "(() => ({ quality: WWB.save.quality, picked: !!WWB.save.qPicked, safe: !!WWB.save.gpuSafe, lost: WWB.gpu.lost, weak: WWB.gpu.weak, k: WWB.view.k, target: WWB.view.w + ' x ' + WWB.view.h, refl: PKToon.FX.uReflOn.value, note: document.getElementById('gpuLost').hidden ? '' : document.getElementById('gpuLostTxt').textContent.slice(0, 40), reload: !document.getElementById('gpuReload').hidden, stored: JSON.parse(localStorage.getItem('pk-wwb-v1') || '{}').quality }))()"
def bright(path):
    st = ImageStat.Stat(Image.open(path).convert('L')); return round(st.mean[0], 1)
def shot(pg, name):
    path = os.path.join(outdir, name + '.png'); pg.screenshot(path=path); return bright(path)
def load(ctx, q):
    pg = ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append('PAGEERROR ' + str(e)[:200]))
    pg.route('**/*', lambda r: r.continue_() if r.request.url.startswith('file:') else r.abort())
    pg.goto('file://' + page + q); pg.wait_for_function('window.WWB && window.WWB.ready', timeout=180000)
    return pg, errs
def frames(pg, n=6):
    for i in range(n): pg.evaluate('WWB.step(1/30)')
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=ARGS)
    # 1. which chip starts on what
    for name, g in [('Intel UHD (Rick)', UHD), ('Intel Iris Xe', IRIS), ('NVIDIA', NV)]:
        ctx = b.new_context(viewport={'width': 1920, 'height': 1080}); pg, errs = load(ctx, '?fresh&gpu=' + g)
        print(('starts: ' + name).ljust(26), json.dumps(pg.evaluate(STATE))); ctx.close()
    # 2. how much Lightest draws, against Medium, at the same four spots
    LOAD = r"""(() => { const W = WWB; W.start(); W.pause(true); W.tick(3); const r = W.renderer, info = r.info; info.autoReset = false; const o = {};
      for (const [n, x, z, h] of [['trail, day', -30, 7, 10], ['Blue Hole', 46.9, 10.8, 11], ['pond, evening', -56, 33, 18.6], ['night, lantern', 12, 3, 22]]) {
        W.setHour(h); if (n.includes('lantern')) W.save.tools.lantern = true; W.teleport(x, z); W.tick(2); W.snap(); info.reset(); W.render(); o[n] = [info.render.calls, info.render.triangles]; }
      o.target = W.view.w + ' x ' + W.view.h; return o; })()"""
    for name, q in [('Medium', '?fresh&q=medium&shots'), ('Lightest', '?fresh&q=light&shots')]:
        ctx = b.new_context(viewport={'width': 1920, 'height': 1080}); pg, errs = load(ctx, q)
        print(('load: ' + name).ljust(26), json.dumps(pg.evaluate(LOAD)))
        pg.evaluate('WWB.setHour(10); WWB.teleport(-28, -3); WWB.tick(2); WWB.snap()'); frames(pg); shot(pg, 'look_' + name.lower()); ctx.close()
    # 3. the picture is lost and given back, twice (starting on Medium, as Rick's did)
    ctx = b.new_context(viewport={'width': 1280, 'height': 720}); pg, errs = load(ctx, '?gpu=' + NV + '&nowatchdog')
    pg.evaluate("WWB.start(); WWB.pause(true); WWB.setQuality('medium'); WWB.tick(2); window.__lc = WWB.renderer.getContext().getExtension('WEBGL_lose_context')"); frames(pg)
    print('before'.ljust(26), json.dumps(pg.evaluate(STATE)), 'brightness', shot(pg, 'c0_before'))
    for n in (1, 2):
        pg.evaluate('__lc.loseContext()'); pg.wait_for_timeout(500); frames(pg, 3)
        print(('lost #%d' % n).ljust(26), json.dumps(pg.evaluate(STATE)), 'brightness', shot(pg, 'c%d_lost' % n))
        pg.evaluate('__lc.restoreContext()'); pg.wait_for_timeout(1500); frames(pg, 8)
        print(('given back #%d' % n).ljust(26), json.dumps(pg.evaluate(STATE)), 'brightness', shot(pg, 'c%d_back' % n))
    print('errors so far', errs[:3] if errs else 'none')
    # 4. lost and never given back: the Reload button, and after reloading it starts on Lightest
    pg.evaluate('__lc.loseContext()'); pg.wait_for_timeout(7000)
    print('not given back, 7 s'.ljust(26), json.dumps(pg.evaluate(STATE)), 'brightness', shot(pg, 'c3_reload_note'))
    pg.click('#gpuReload'); pg.wait_for_function('window.WWB && window.WWB.ready', timeout=180000)
    pg.evaluate('WWB.start(); WWB.pause(true); WWB.tick(2)'); frames(pg, 8)
    print('after Reload'.ljust(26), json.dumps(pg.evaluate(STATE)), 'brightness', shot(pg, 'c4_after_reload'))
    print('ERRORS', errs[:4] if errs else 'none')
    b.close()
