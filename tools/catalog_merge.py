"""Merge the PCO product list (737, polished text) with the master sheet by 관리번호.

Columns are found by header name, never by letter. Output:
  catalog.json  - one record per company, in 관리번호 order (what the site will read)
  checks.json   - per-company issues, classified for the 카탈로그 점검표
Usage: python3 merge.py plist.json master.json
"""
import json, re, sys
from collections import Counter

plist = json.load(open(sys.argv[1], encoding='utf-8'))
master = json.load(open(sys.argv[2], encoding='utf-8'))

def table(rows):
    hdr = [h.strip() for h in rows[0]]
    out = []
    for r in rows[1:]:
        if not any(str(x).strip() for x in r):
            continue
        r = list(r) + [''] * (len(hdr) - len(r))
        out.append({h: str(v).strip() for h, v in zip(hdr, r)})
    return hdr, out

ph, P = table(plist)
mh, M = table(master)
need_p = ['관리번호', '주 산업군', '접수번호 (참고용)', '회사명(국문)', '회사명(영문)', '회사 주소 (전체)', '홈페이지', '브랜드명',
          '회사 소개 (국문)', '회사 소개 (영문)', '대표 제품 1 (국문)', '대표 제품 1 (영문)', '제품 1 품목코드', '제품 1 소개 (국문)',
          '제품 1 소개 (영문)', '대표 제품 2 (국문)', '대표 제품 2 (영문)', '제품 2 품목코드', '제품 2 소개 (국문)', '제품 2 소개 (영문)',
          '대표 로고 파일', '대표 제품 1 사진 파일', '대표 제품 2 사진 파일']
need_m = ['관리번호', '선정여부', '카탈로그가능', '동의_카탈로그', '보유인증', '주요수출국', '비즈니스형태(합)',
          '제품1_인증', '제품1_차별성_영문', '제품1_차별성_국문', '제품1_URL', '제품1_동영상URL', '제품1_HS',
          '제품2_인증', '제품2_차별성_영문', '제품2_차별성_국문', '제품2_URL', '제품2_동영상URL', '제품2_HS', '회사소개_영문']
for n in need_p:
    assert n in ph, f'product list header missing: {n}'
for n in need_m:
    assert n in mh, f'master header missing: {n}'

Mby = {r['관리번호']: r for r in M if r.get('관리번호')}

HANGUL = re.compile('[가-힣]')
YT = re.compile(r'(?:youtu\.be/|youtube\.com/(?:watch\?(?:.*&)?v=|shorts/|live/|embed/))([A-Za-z0-9_-]{11})')
PLACEHOLDER = re.compile(r'^\s*(e\.g\.|예\s*[:：]|예시|N/A\s*$|해당\s*없음\s*$)', re.I)
MARKERS = re.compile('[①②③④⑤⑥⑦⑧⑨⑩]')
LIMITS = {'company': 150, 'intro': 80, 'why': 60}  # words, from the application form

def words(t):
    return len(re.findall(r"[A-Za-z0-9][A-Za-z0-9'’\-.%/&+]*", t))

def video(u):
    if not u:
        return None
    m = YT.search(u)
    return {'url': u, 'yt': m.group(1) if m else None, 'shorts': bool(m and '/shorts/' in u)}

catalog, checks = [], []
for p in P:
    k = p['관리번호']
    m = Mby.get(k, {})
    rec = {
        'id': k,
        'receipt': p['접수번호 (참고용)'],
        'industry': p['주 산업군'],
        'name_ko': p['회사명(국문)'], 'name': p['회사명(영문)'],
        'address': p['회사 주소 (전체)'], 'homepage': p['홈페이지'], 'brand': p['브랜드명'],
        'exports': m.get('주요수출국', ''), 'business_type': m.get('비즈니스형태(합)', ''), 'certs': m.get('보유인증', ''),
        'about': p['회사 소개 (영문)'], 'about_ko': p['회사 소개 (국문)'],
        'logo_file': p['대표 로고 파일'],
        'products': [],
    }
    for n in (1, 2):
        name = p[f'대표 제품 {n} (영문)']
        if not name:  # rule: no product-2 name -> no product-2 card or photo
            continue
        rec['products'].append({
            'n': n, 'name': name, 'name_ko': p[f'대표 제품 {n} (국문)'], 'code': p[f'제품 {n} 품목코드'],
            'intro': p[f'제품 {n} 소개 (영문)'], 'intro_ko': p[f'제품 {n} 소개 (국문)'],
            'why': m.get(f'제품{n}_차별성_영문', ''), 'why_ko': m.get(f'제품{n}_차별성_국문', ''),
            'certs': m.get(f'제품{n}_인증', ''), 'hs': m.get(f'제품{n}_HS', ''), 'url': m.get(f'제품{n}_URL', ''),
            'video': video(m.get(f'제품{n}_동영상URL', '')),
            'photo_file': p[f'대표 제품 {n} 사진 파일'],
        })
    catalog.append(rec)

    # ---- checks: ask = 기업에 보완 요청, office = 사무국·Claude가 정리, note = 참고
    ask, office, note = [], [], []
    if not m:
        office.append('통합시트에서 관리번호를 찾지 못함')
    elif m.get('선정여부') != '선정':
        office.append(f"통합시트 선정여부 = {m.get('선정여부') or '빈칸'}")
    if m and m.get('동의_카탈로그') != '동의함':
        ask.append('카탈로그 게재 동의 없음')
    if not rec['about']:
        ask.append('회사 소개(영문) 없음')
    if not rec['logo_file']:
        ask.append('로고 파일 없음')
    if not rec['products']:
        ask.append('대표 제품 1 없음')
    texts = [('회사 소개', rec['about'], 'company')]
    for pr in rec['products']:
        t = f"제품{pr['n']}"
        if not pr['intro']:
            ask.append(f'{t} 소개(영문) 없음')
        if not pr['why']:
            ask.append(f'{t} 차별성(영문) 없음')
        if not pr['photo_file'] or '보완' in pr['photo_file'] and '요청' in pr['photo_file']:
            ask.append(f'{t} 사진 없음')
        if pr['code'].endswith('-99-99') or '99-99' in pr['code']:
            office.append(f'{t} 품목코드 없음(-99-99)')
        v = pr['video']
        if v and not v['yt']:
            ask.append(f'{t} 영상 링크가 유튜브 개별 영상이 아님')
        texts += [(f'{t} 소개', pr['intro'], 'intro'), (f'{t} 차별성', pr['why'], 'why')]
    for label, t, kind in texts:
        if not t:
            continue
        if HANGUL.search(t):
            office.append(f'{label}(영문)에 한글 섞임')
        if PLACEHOLDER.search(t):
            office.append(f'{label}(영문) 예시문 흔적')
        if MARKERS.search(t):
            office.append(f'{label}(영문) ①②③ 기호')
        w = words(t)
        if w > LIMITS[kind] * 1.2:
            note.append(f'{label}(영문) {w}단어(기준 {LIMITS[kind]})')
        elif w < LIMITS[kind] * 0.3:
            note.append(f'{label}(영문) {w}단어로 짧음')
    hp = rec['homepage']
    if hp and not re.match(r'https?://', hp, re.I):
        office.append('홈페이지 주소에 http(s):// 없음')
    if m.get('카탈로그가능') and m.get('카탈로그가능') != '○':
        note.append(f"통합시트 카탈로그가능 = {m.get('카탈로그가능')}")
    checks.append({'id': k, 'receipt': rec['receipt'], 'name_ko': rec['name_ko'], 'industry': rec['industry'],
                   'ask': ask, 'office': office, 'note': note})

json.dump(catalog, open('catalog.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump(checks, open('checks.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

print('companies', len(catalog), 'master matched', sum(1 for c in catalog if c['id'] in Mby))
print('industry', Counter(c['industry'].split()[0] for c in catalog))
print('products', Counter(len(c['products']) for c in catalog))
vids = [p['video'] for c in catalog for p in c['products'] if p['video']]
print('videos', len(vids), 'playable', sum(1 for v in vids if v['yt']))
print('companies needing ask', sum(1 for c in checks if c['ask']), '| office', sum(1 for c in checks if c['office']), '| clean', sum(1 for c in checks if not c['ask'] and not c['office']))
for key in ('ask', 'office', 'note'):
    cnt = Counter(re.sub(r'\d+단어.*', '단어 수', re.sub(r'^제품\d', '제품', i)) for c in checks for i in c[key])
    print(key, cnt.most_common())
