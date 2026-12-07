"""Build catalog/i18n/<lang>.json (UI strings + glossary) from tools/i18n/*.py.
Country names come from CLDR (babel); everything else from the hand-checked lists."""
import json, os, sys, glob, importlib
from babel import Locale
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'i18n'))
import ui_keys as K
LANGS = {'zh-Hans': ('zh_Hans', 'zh_Hans'), 'zh-Hant': ('zh_Hant', 'zh_Hant_TW'), 'vi': ('vi', 'vi'), 'th': ('th', 'th'),
         'tr': ('tr', 'tr'), 'id': ('id', 'id'), 'ru': ('ru', 'ru'), 'ja': ('ja', 'ja')}
ALIAS = {'USA': 'US', 'UK': 'GB', 'UAE': 'AE', 'Türkiye': 'TR', 'Czech Republic': 'CZ', 'Hong Kong': 'HK', 'Macau': 'MO',
         'Russia': 'RU', 'Iran': 'IR', 'Syria': 'SY', 'Laos': 'LA', 'Vietnam': 'VN', 'Taiwan': 'TW', 'South Africa': 'ZA',
         'Moldova': 'MD', 'Myanmar': 'MM', 'South Korea': 'KR'}
en = Locale('en').territories
byname = {v: k for k, v in en.items() if len(k) == 2}
# every country/region term used in the data
C = json.load(open(os.path.join(ROOT, 'catalog/index.json')))['companies']
terms = set()
for c in C:
    d = json.load(open(os.path.join(ROOT, f"catalog/c/{c['id']}.json")))
    terms |= set(d['exports'])
gl_keys = set(K.GLOSS)
SHORT = {'Hong Kong': {'zh-Hans':'香港','zh-Hant':'香港','vi':'Hồng Kông','th':'ฮ่องกง','tr':'Hong Kong','id':'Hong Kong','ru':'Гонконг','ja':'香港'},
         'Macau': {'zh-Hans':'澳门','zh-Hant':'澳門','vi':'Ma Cao','th':'มาเก๊า','tr':'Makao','id':'Makau','ru':'Макао','ja':'マカオ'}}
missing = []
os.makedirs(os.path.join(ROOT, 'catalog/i18n'), exist_ok=True)
for lang, (mod, loc) in LANGS.items():
    m = importlib.import_module(mod)
    assert len(m.UI) == len(K.UI), (lang, len(m.UI), len(K.UI))
    assert len(m.GLOSS) == len(K.GLOSS), (lang, len(m.GLOSS), len(K.GLOSS))
    ui = dict(zip(K.UI, m.UI)); g = dict(zip(K.GLOSS, m.GLOSS))
    for k, v in ui.items():  # placeholders must survive translation
        for ph in ('{n}', '{m}', '{q}', '{r}'):
            assert (ph in k) == (ph in v), (lang, k, v)
    terr = Locale.parse(loc).territories
    for t in sorted(terms):
        if t in g: continue
        if t in SHORT: g[t] = SHORT[t][lang]; continue
        code = ALIAS.get(t) or byname.get(t)
        if code and code in terr: g[t] = terr[code]
        elif lang == 'zh-Hans': missing.append(t)
    json.dump({'ui': ui, 'g': g}, open(os.path.join(ROOT, f'catalog/i18n/{lang}.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
    print(lang, 'ui', len(ui), 'glossary', len(g))
print('country terms without a translation (shown in English):', missing)
