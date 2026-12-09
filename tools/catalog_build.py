"""Build the public catalog data from the PCO product list (선정 737개사).

Usage: python3 tools/catalog_build.py plist.json master.json
  plist.json  - values of 「00_참여기업 제품 목록 (선정 737개사)」 tab 「참여기업 제품 목록」 (row 1 = headers)
  master.json - values of 통합시트 「기업정보」 (row 1 = headers); used only for 카탈로그 게재 동의
Writes (relative to the repo root):
  catalog/index.json      - light list for the card grid
  catalog/c/<관리번호>.json - one detail file per company
Columns are read by header name. Public scope (D1): no contact person, PCO, 사업자번호, 대표자.
"""
import json, sys, os, re, sys
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from catalog_en import code_label, btype, exports, certs, no_hangul, region, NAME_FIX, legal_form

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
plist = json.load(open(sys.argv[1], encoding='utf-8'))
master = json.load(open(sys.argv[2], encoding='utf-8'))
images = json.load(open(os.path.join(ROOT, 'catalog/img/images.json'), encoding='utf-8'))


def table(rows):
    hdr = [str(h).strip() for h in rows[0]]
    out = []
    for r in rows[1:]:
        r = list(r) + [''] * (len(hdr) - len(r))
        d = {h: str(v).strip() for h, v in zip(hdr, r)}
        if d.get('관리번호'):
            out.append(d)
    return out


P = table(plist)
consent = {r['관리번호']: r.get('동의_카탈로그', '') for r in table(master)}
# Rows the product list does not hold yet (e.g. 보완 forms); filled only where the list is blank.
SUPP = json.load(open(os.path.join(ROOT, 'tools/catalog_supplement.json'), encoding='utf-8'))
for p in P:
    for h, v in SUPP.get(p['관리번호'], {}).items():
        if h == '동의_카탈로그':
            consent[p['관리번호']] = v
        elif not p.get(h):
            p[h] = v

VOL = {'BEA': 'BEAUTY & HEALTH', 'MED': 'BEAUTY & HEALTH', 'TEX': 'FASHION & TEXTILE',
       'LIF': 'LIVING & LIFE', 'FUR': 'LIVING & LIFE', 'STA': 'LIVING & LIFE', 'BAB': 'LIVING & LIFE', 'FOD': 'FOOD'}
# Product codes that belong to each volume. A product coded in another volume's industry
# (e.g. a shampoo from a food company) stays on the company page and in search,
# but is not listed among this volume's product categories.
VOLP = {'BEAUTY & HEALTH': ('BEA', 'MED'), 'FASHION & TEXTILE': ('TEX',),
        'LIVING & LIFE': ('LIF', 'FUR', 'STA', 'BAB'), 'FOOD': ('FOD',)}
CH = {'BEA': 'Beauty', 'MED': 'Medical devices', 'TEX': 'Textile & fashion', 'LIF': 'Living',
      'FUR': 'Furniture & interior', 'STA': 'Stationery', 'BAB': 'Baby & maternity', 'FOD': 'Food'}
YT = re.compile(r'(?:youtu\.be/|youtube\.com/(?:watch\?(?:.*&)?v=|shorts/|live/|embed/))([A-Za-z0-9_-]{11})')
MARK = re.compile(r'\s*[①②③④⑤⑥⑦⑧⑨⑩]\s*')
PLACEHOLDER = re.compile(r'^\s*(e\.g\.|예\s*[:：]|예시|N/A|해당\s*없음|없음|-|x)\s*$', re.I)


def clean(t):
    t = MARK.sub(' ', t or '').strip()
    t = re.sub(r'[​-‍﻿]', '', t)
    t = re.sub(r'[ \t]+', ' ', t)
    return '' if PLACEHOLDER.match(t) else t


HANGUL = re.compile('[가-힣]')
SHOP_NAMES = [('instagram.', 'Instagram'), ('tiktok.', 'TikTok'), ('youtube.', 'YouTube'), ('youtu.be', 'YouTube'),
    ('facebook.', 'Facebook'), ('amazon.', 'Amazon'), ('amzn.', 'Amazon'), ('a.co/', 'Amazon'), ('xiaohongshu.', 'Xiaohongshu'), ('xhslink.', 'Xiaohongshu'), ('oy.run', 'Olive Young'), ('shopee.', 'Shopee'), ('qoo10.', 'Qoo10'),
    ('lazada.', 'Lazada'), ('tokopedia.', 'Tokopedia'), ('alibaba.', 'Alibaba'), ('aliexpress.', 'AliExpress'),
    ('tmall.', 'Tmall'), ('rakuten.', 'Rakuten'), ('smartstore.naver', 'Naver Store'), ('brand.naver', 'Naver Store'),
    ('coupang.', 'Coupang'), ('oliveyoung.', 'Olive Young'), ('musinsa.', 'Musinsa'), ('ebay.', 'eBay'), ('etsy.', 'Etsy'),
    ('linkedin.', 'LinkedIn'), ('x.com', 'X'), ('twitter.', 'X'), ('pinterest.', 'Pinterest'), ('blog.naver', 'Naver Blog'),
    ('yesstyle.', 'YesStyle'), ('stylekorean.', 'Stylekorean'), ('walmart.', 'Walmart'), ('wadiz.', 'Wadiz'),
    ('kakao.', 'Kakao'), ('11st.', '11st'), ('gmarket.', 'Gmarket'), ('29cm.', '29CM'), ('wconcept.', 'W Concept')]
URL_TOKEN = re.compile(r'(?:https?://|www\.)[^\s,;()<>]+|\b[a-z0-9][a-z0-9-]*(?:\.[a-z0-9-]+)*\.(?:com|net|org|co|kr|jp|cn|vn|me|io|shop|store|biz|asia|in|th|id|my|sg|tw|hk|us|uk|de|fr|ru|tr|ae|sa|au|ca|br|mx|ph)(?:\.[a-z]{2})?(?:/[^\s,;()<>]*)?', re.I)


def shop_links(u, home=''):
    """All links in the SNS / online-shop answer (companies often list several), labelled by site."""
    out, seen = [], set()
    h = re.sub(r'^https?://(www\.)?', '', (home or '').lower()).rstrip('/')
    for tok in URL_TOKEN.findall(clean(u)):
        tok = tok.rstrip('.,/:;\'"`')
        if '@' in tok.split('/')[0] or HANGUL.search(tok):
            continue
        full = tok if re.match(r'https?://', tok, re.I) else 'https://' + tok
        key = re.sub(r'^https?://(www\.)?', '', full.lower()).rstrip('/')
        if key in seen or (h and key == h):
            continue
        seen.add(key)
        host = key.split('/')[0]
        name = next((n for d, n in SHOP_NAMES if d in key), None)
        out.append({'u': full, 'n': name or host})
        if len(out) == 6:
            break
    cnt = {}
    for x in out:
        cnt[x['n']] = cnt.get(x['n'], 0) + 1
    seen_n = {}
    for x in out:  # same site twice: tell them apart by country domain, else by number
        if cnt[x['n']] > 1:
            host = re.sub(r'^https?://', '', x['u']).split('/')[0].lower()
            cc = host.rsplit('.', 1)[-1]
            seen_n[x['n']] = seen_n.get(x['n'], 0) + 1
            x['n'] += ' ' + (cc.upper() if len(cc) == 2 else str(seen_n[x['n']]))
    return out


def url(u):
    u = clean(u)
    if not u or ' ' in u or '.' not in u:
        return ''
    return u if re.match(r'https?://', u, re.I) else 'https://' + u


# Videos confirmed not to play (checked by the secretariat); hidden until the company sends a new link.
DEAD_VIDEOS = set()  # (FOD-K-022 uwuT6sxiUs8 exists; embedding is blocked by the owner -> page shows 'Watch on YouTube')

def video(u):
    u = clean(u)
    if not u:
        return None
    m = YT.search(u)
    if m:
        return {'yt': m.group(1), 'shorts': '/shorts/' in u}
    return {'link': url(u)} if url(u) else None



def hs_codes(v):
    """Company-declared HS codes -> [{'hs6': '3304.99', 'full': '3304.99-1000'}]; text that is not a code is dropped."""
    out = []
    for part in re.split(r'[\n/,;]+|\s{2,}', clean(v)):
        d = re.sub(r'\D', '', part)
        if len(d) < 6 or re.search(r'[A-Z]{3}-\d', part):
            continue
        hs6 = d[:4] + '.' + d[4:6]
        full = hs6 + ('.' + d[6:] if len(d) > 6 else '')
        if all(x['hs6'] != hs6 for x in out):
            out.append({'hs6': hs6, 'full': full if len(d) > 6 else ''})
    return out[:2]


def wa_number(flag, num):
    """WhatsApp only when the company said it uses it; Korean mobile -> international form."""
    if '미사용' in clean(flag) or '사용' not in clean(flag):
        return ''
    d = re.sub(r'\D', '', clean(num))
    if d.startswith('0'):
        d = '82' + d[1:]
    elif d.startswith('820'):  # "+82 010-…" written with the trunk zero
        d = '82' + d[3:]
    return d if 10 <= len(d) <= 15 else ''


def email(v):
    v = clean(v).split()[0] if clean(v) else ''
    return v if re.fullmatch(r'[^@\s]+@[^@\s]+\.[A-Za-z]{2,}', v) else ''


# 12/8 decisions: WhatsApp "사용" with no usable number -> the contact's mobile, then the portal registrant's
# mobile when the registrant is the same person; no contact e-mail -> the portal registrant's e-mail
# (TEX-K-074: only the CEO's address exists, secretariat chose to show it); missing English titles.
# Homepage left blank in the application (12/9). (1) the company's own site, taken from the same
# company's SNS / online-shop or product URL answer; (2) the company e-mail domain, used only when the
# site was checked to open on 12/9.
HOME_FIX = {
    'BEA-K-153': 'https://drgraft.imweb.me', 'BEA-K-158': 'https://en.oukorea.com', 'BEA-K-196': 'https://www.eitherand.co.kr',
    'BEA-K-209': 'https://mayisland.co', 'BEA-K-216': 'https://eighth-room.com/en', 'BEA-K-238': 'https://78doc.co.kr',
    'BEA-K-274': 'https://www.babaco.kr', 'BEA-K-284': 'https://www.zeroset.co.kr', 'FOD-K-011': 'https://www.damtuh.com',
    'FOD-K-047': 'https://seryboxofficial.com', 'FOD-K-056': 'https://hanggibanchan.my.canva.site/hankki-banchan',
    'FOD-K-088': 'https://www.kchup.co.kr', 'FOD-K-107': 'http://www.jangheungfood.co.kr', 'FOD-K-128': 'https://innerflo.co.kr',
    'FOD-K-138': 'https://dooy.co.kr', 'FUR-K-005': 'http://www.harachair.co.kr', 'FUR-K-015': 'https://www.autogagu.com',
    'FUR-K-040': 'http://www.buromax.net', 'LIF-K-036': 'https://mercurymart.com', 'LIF-K-085': 'https://www.saso.shop',
    'MED-K-022': 'http://www.acmedikorea.com', 'STA-K-010': 'https://sangsang7.co.kr', 'TEX-K-025': 'https://goodtrust.co.kr',
    'TEX-K-059': 'https://en.project1907.com', 'TEX-K-067': 'https://www.ventexkorea.com',
    # (2) e-mail domain, opened on 12/9
    'BEA-K-053': 'https://bueno-bio.com', 'BEA-K-095': 'https://www.tonextchapter.com', 'BEA-K-115': 'https://make-soul.co.kr',
    'BEA-K-171': 'https://blended.co.kr', 'BEA-K-182': 'https://welcomesgroup.com', 'BEA-K-297': 'https://lucalab.com',
    'FOD-K-029': 'https://foodrella.com', 'FOD-K-062': 'https://tteurakfnb.com', 'FOD-K-121': 'https://goodpokki.kr',
    'TEX-K-011': 'https://j-landkorea.com', 'TEX-K-015': 'https://frog.co.kr',
}
TITLE_FIX = {'LIF-K-056': 'Vice President'}
# 12/9 contact confirmed by the company (secretariat call log / supplement form); replaces the form's contact
CONTACT_FIX = {
    'BEA-K-220': {'name': 'Hye-ri LEE', 'title': 'CEO', 'email': 'tijikr@afterology.co.kr', 'wa': '821042697107'},
    'TEX-K-003': {'name': 'Hye-rim CHOI', 'title': 'CEO'},
    'BEA-K-249': {'name': 'Henny', 'title': 'Overseas Sales Team', 'wa': '821076589129'},
}
WA_PORTAL_SAME = {'BEA-K-227'}


def contact_email(p):
    return email(p['담당자 이메일']) or email(p['포털 등록 담당자 이메일'])


def contact_wa(p):
    flag = p['WhatsApp 사용 여부']
    n = wa_number(flag, p['WhatsApp 번호']) or wa_number(flag, p['담당자 휴대전화'])
    same = clean(p['담당자 성명 (국문)']) and clean(p['담당자 성명 (국문)']) in clean(p['포털 등록 담당자 성명'])
    if not n and (same or p['관리번호'] in WA_PORTAL_SAME):  # BEA-K-227: 김혜지 / 김헤지 (typo, same person)
        n = wa_number(flag, p['포털 등록 담당자 휴대전화'])
    return n


# Rows from the company intake page (sheet tabs 「제품 정보」 and 「회사 정보」, saved as JSON row arrays incl. header).
# Only public columns are used; FOB prices, attendees, samples on site and requests never reach the catalog.
SUPPLY, COMPANY = {}, {}
_dir = os.path.dirname(os.path.abspath(sys.argv[1]))
if os.path.exists(os.path.join(_dir, 'supply_products.json')):
    for r in json.load(open(os.path.join(_dir, 'supply_products.json'), encoding='utf-8'))[1:]:  # later rows win
        r = [str(x).strip() for x in (r + [''] * 30)[:30]]
        SUPPLY[(r[1], r[3])] = r
if os.path.exists(os.path.join(_dir, 'supply_company.json')):
    for r in json.load(open(os.path.join(_dir, 'supply_company.json'), encoding='utf-8'))[1:]:
        r = [str(x).strip() for x in (r + [''] * 24)[:24]]
        COMPANY[r[1]] = r

def unit_en(u):
    u = clean(u)
    m = re.search(r'\(([^)]+)\)', u)
    return m.group(1) if m else no_hangul(u)

SAMPLE = {'무료 제공': 'free', '유료 제공': 'paid', '제공 불가': 'none'}
STORAGE = {'상온': 'ambient', '냉장': 'chilled', '냉동': 'frozen'}

def logi(k, n):
    r = SUPPLY.get((k, str(n)))
    if not r:
        return None
    num = lambda v: re.sub(r'[^0-9.]', '', str(v).replace(',', ''))
    o = {'unit': unit_en(r[5]), 'moq': num(r[6]), 'l': num(r[7]), 'w': num(r[8]), 'h': num(r[9]), 'kg': num(r[10]),
         'perBox': num(r[11]), 'box20': num(r[12]), 'box40': num(r[13]),
         'lead': num(r[15]), 'cap': num(r[16]), 'sample': SAMPLE.get(r[18], ''), 'sampleNote': no_hangul(clean(r[19])),
         'shelf': num(r[20]), 'storage': STORAGE.get(r[21], ''), 'certs': no_hangul(clean(r[22])), 'material': no_hangul(clean(r[23]))}
    try:
        o['cbm'] = f"{float(o['l']) * float(o['w']) * float(o['h']) / 1e6:.3f}"
    except ValueError:
        pass
    o = {a: b for a, b in o.items() if b}
    return o if set(o) - {'unit'} else None

def hs_override(k, n):
    r = SUPPLY.get((k, str(n)))
    return hs_codes(r[14]) if r and clean(r[14]) else None

def trade(k):
    r = COMPANY.get(k)
    if not r:
        return None
    sp = lambda v: [x.strip() for x in v.split(',') if x.strip()]
    pay = [{'PayPal·카드': 'PayPal / card'}.get(x, x) for x in sp(r[4])]
    oem = [{'PB (바이어 상표)': 'Private label'}.get(x, x) for x in sp(r[5])]
    o = {'incoterms': sp(r[3]), 'payment': [no_hangul(x) for x in pay if no_hangul(x)], 'production': oem}
    o = {a: b for a, b in o.items() if b}
    return o or None

index, skipped = [], []
os.makedirs(os.path.join(ROOT, 'catalog/c'), exist_ok=True)
for p in P:
    k = p['관리번호']
    if consent.get(k) != '동의함':
        skipped.append(k)
        continue
    ind = k[:3]
    img = images.get(k, {})
    prods = []
    for n in (1, 2):
        name = clean(p[f'대표 제품 {n} (영문)'])
        if not name:
            continue
        prods.append({
            'n': n, 'name': no_hangul(name),
            'code': code_label(p[f'제품 {n} 품목코드'])[0], 'cat': code_label(p[f'제품 {n} 품목코드'])[1],
            'brand': no_hangul(clean(p[f'제품 {n} 브랜드명'])),
            'intro': no_hangul(clean(p[f'제품 {n} 소개 (영문)'])), 'why': no_hangul(clean(p[f'제품 {n} 차별성·경쟁력 (영문)'])),
            'certs': certs(clean(p[f'제품 {n} 해외규격인증'])), 'url': url(p[f'제품 {n} 제품 페이지 URL']),
            'video': (lambda v: None if v and v.get('yt') in DEAD_VIDEOS else v)(video(p[f'제품 {n} 제품 동영상 URL'])),
            'moq': no_hangul(clean(p[f'제품 {n} MOQ (최소 주문 수량)'])), 'unit': no_hangul(clean(p[f'제품 {n} 판매 단위'])),
            'pack': no_hangul(clean(p[f'제품 {n} 포장 1개당 수량'])),
            'hs': hs_override(k, n) or hs_codes(p.get(f'제품 {n} HS Code', '')),
            'logi': logi(k, n),
            'photo': ({'w': img[f'P{n}']['l'][0], 'h': img[f'P{n}']['l'][1], 'tr': img[f'P{n}']['alpha']}
                      if f'P{n}' in img else None),
        })
    detail = {
        'id': k, 'vol': VOL[ind], 'ch': CH[ind],
        'name': NAME_FIX.get(k) or legal_form(no_hangul(clean(p['회사명(영문)']))),
        'brand': no_hangul(clean(p['브랜드명 (영문)'])) or no_hangul(clean(p['브랜드명'])),
        'about': no_hangul(clean(p['회사 소개 (영문)'])),
        'region': region(clean(p['소재지 (시·도 시·군·구)']) or clean(p['회사 주소 (전체)'])),
        'homepage': url(p['홈페이지']) or HOME_FIX.get(p['관리번호'], ''), 'shop': shop_links(p['SNS·온라인몰 링크'], url(p['홈페이지']) or HOME_FIX.get(p['관리번호'], '')),
        'type': btype(p['비즈니스 형태']), 'certs': certs(clean(p['보유 인증'])),
        'exports': exports(clean(p['주요 수출국']))[0], 'exports_more': exports(clean(p['주요 수출국']))[1],
        'logo': ({'tr': img['LOGO']['alpha'], 'light': img['LOGO'].get('light', False)} if 'LOGO' in img else None),
        'contact': {k2: v2 for k2, v2 in {
            'name': no_hangul(clean(p['담당자 성명 (영문)'])), 'title': no_hangul(clean(p['담당자 직함 (영문)'])) or TITLE_FIX.get(k, ''),
            'email': contact_email(p), 'wa': contact_wa(p), **CONTACT_FIX.get(k, {})}.items() if v2},
        'trade': trade(k),
        'products': prods,
    }
    json.dump(detail, open(os.path.join(ROOT, f'catalog/c/{k}.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, separators=(',', ':'))
    thumb = next((f'P{x["n"]}' for x in prods if x['photo']), 'LOGO' if 'LOGO' in img else None)
    index.append({
        'id': k, 'vol': VOL[ind], 'ch': CH[ind], 'name': detail['name'],
        'p': [x['name'] for x in prods], 'codes': sorted({x['code'] for x in prods if x['code']}),
        'cats': list(dict.fromkeys(x['cat'] for x in prods if x['cat'] and x['code'][:3] in VOLP[VOL[ind]])),
        'ac': list(dict.fromkeys(x['cat'] for x in prods if x['cat'])),
        'th': thumb, 'tr': (img[thumb]['alpha'] if thumb else False),
        'v': sum(1 for x in prods if x['video'] and x['video'].get('yt')),
        'x': detail['exports'],
    })

json.dump({'updated': '2026-12-07', 'companies': index},
          open(os.path.join(ROOT, 'catalog/index.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print('companies', len(index), 'skipped (no catalog consent)', skipped)
print('by volume', Counter(c['vol'] for c in index))
print('thumb', Counter(c['th'] or 'none' for c in index))
vids = [x['video'] for c in index for x in json.load(open(os.path.join(ROOT, f"catalog/c/{c['id']}.json")))['products'] if x['video']]
print('videos', len(vids), 'youtube', sum(1 for v in vids if 'yt' in v), 'links', sum(1 for v in vids if 'link' in v))
