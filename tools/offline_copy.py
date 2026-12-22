"""Build a single-file offline copy of the online catalog (does not touch the live site).
Usage: python3 tools/offline_copy.py OUT.html [--large]
  default : list + detail photos from img/s (360px)  -> small file
  --large : detail photos from img/l (800px)         -> much bigger file
"""
import os, sys, json, base64, glob, re
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
CAT = os.path.join(ROOT, 'catalog')
out = sys.argv[1]; large = '--large' in sys.argv

def b64(p):
    ext = p.rsplit('.', 1)[1].lower(); mt = {'webp': 'image/webp', 'png': 'image/png', 'jpg': 'image/jpeg', 'jpeg': 'image/jpeg'}[ext]
    return f'data:{mt};base64,' + base64.b64encode(open(p, 'rb').read()).decode()

html = open(os.path.join(CAT, 'index.html'), encoding='utf-8').read()

# ---- data files served to the page's fetch()
D = {}
for rel in ['index.json', 'config.json']:
    D[rel] = open(os.path.join(CAT, rel), encoding='utf-8').read()
for p in glob.glob(os.path.join(CAT, 'c', '*.json')):
    D['c/' + os.path.basename(p)] = open(p, encoding='utf-8').read()
for p in glob.glob(os.path.join(CAT, 'i18n', '**', '*.json'), recursive=True):
    D[os.path.relpath(p, CAT).replace(os.sep, '/')] = open(p, encoding='utf-8').read()

# ---- product photos and logos
IMG = {}
for p in glob.glob(os.path.join(CAT, 'img', 's', '*.webp')):
    IMG[os.path.basename(p)[:-5]] = b64(p)
IMGL = {}
if large:
    for p in glob.glob(os.path.join(CAT, 'img', 'l', '*.webp')):
        IMGL[os.path.basename(p)[:-5]] = b64(p)

# ---- page images (key visual, banners, marks)
for name in ['hanji-chj6.webp', 'k-mark-64.png']:
    ap = os.path.join(ROOT, 'assets', 'kv', name)
    if os.path.exists(ap): html = html.replace('/assets/kv/' + name, b64(ap))
KV = {os.path.basename(p): b64(p) for p in glob.glob(os.path.join(CAT, 'kv', '*.*'))}
# static references "kv/name" in markup/CSS
for name, uri in KV.items():
    html = html.replace('kv/' + name, uri)
# dynamic banner references url(kv/${x.bg}-banner.webp) etc.
html = html.replace('url(kv/${x.bg}-banner-m.webp)', "url(${KVD[x.bg+'-banner-m.webp']})")
html = html.replace('url(kv/${x.bg}-banner.webp)', "url(${KVD[x.bg+'-banner.webp']})")
html = html.replace('url(kv/${x.bg}-card.webp)', "url(${KVD[x.bg+'-card.webp']})")
leftover = sorted(set(re.findall(r'kv/[A-Za-z0-9_${}.+\-\[\]\']+', html)))
leftover = [x for x in leftover if not x.startswith('kv/org')]

# photo path helper -> embedded data
old = "const img=(id,k,size)=>`img/${size}/${id}_${k}.webp`;"
assert old in html
html = html.replace(old, "const img=(id,k,size)=>(size==='l'&&IMGL[id+'_'+k])||IMG[id+'_'+k]||'';")

# site navigation points to the live portal (needs internet); catalog link stays here
html = html.replace('href="/catalog/"', 'href="#"')
html = re.sub(r'href="/([a-z/]*)"', r'href="https://www.k-businessday.com/\1"', html)

boot = ('<script>window.OFFLINE_COPY=true;'
        'const OFFD=' + json.dumps(D, ensure_ascii=False, separators=(',', ':')) + ';'
        'const IMG=' + json.dumps(IMG, separators=(',', ':')) + ';'
        'const IMGL=' + json.dumps(IMGL, separators=(',', ':')) + ';'
        'const KVD=' + json.dumps({k: v for k, v in KV.items() if re.match(r'v\d-', k)}, separators=(',', ':')) + ';'
        '(function(){const nf=window.fetch.bind(window);window.fetch=function(u,o){const k=String(u).split("?")[0].replace(/^\\.\\//,"");'
        'if(Object.prototype.hasOwnProperty.call(OFFD,k))return Promise.resolve(new Response(OFFD[k],{status:200,headers:{"Content-Type":"application/json"}}));'
        'if(/^(c|i18n)\\//.test(k)||/\\.json$/.test(k))return Promise.resolve(new Response("",{status:404}));'
        'return nf(u,o)};})();</script>\n')
# insert before the first inline script of the page
i = html.index('<script')
html = html[:i] + boot + html[i:]
html = html.replace('<title>', '<title>[Offline copy] ', 1)
open(out, 'w', encoding='utf-8').write(html)
print('written', out, round(os.path.getsize(out) / 1e6, 1), 'MB', '| data files', len(D), '| photos', len(IMG), len(IMGL), '| unresolved kv refs:', leftover)
