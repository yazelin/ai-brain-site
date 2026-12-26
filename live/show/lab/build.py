"""把素材和程式併成一支可直接用瀏覽器打開的 HTML。"""
import json, base64, os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
A = json.load(open('assets/assets.json'))
A['img'] = {k: 'data:image/webp;base64,' + base64.b64encode(open('assets/' + v, 'rb').read()).decode() for k, v in A['img'].items() if os.path.exists('assets/' + v)}
html = open('page.html').read().replace('/*ASSETS*/', 'const ASSETS=' + json.dumps(A) + ';').replace('/*JS*/', open('lab.js').read())
out = os.environ.get('LAB_OUT', '/home/ct/Downloads/格莉奇試玩台.html')
open(out, 'w').write(html); print(out, round(os.path.getsize(out) / 1e6, 2), 'MB')
