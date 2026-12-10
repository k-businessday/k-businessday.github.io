"""English labels for the public catalog: product codes, business types, export countries, certification terms.
Used by catalog_build.py. Anything that cannot be mapped is dropped rather than shown in Korean.
"""
import re

CODE = {
 'BAB-01-01': 'Baby hygiene, skincare & diapers', 'BAB-01-02': 'Strollers, car seats & outing goods', 'BAB-01-03': 'Baby care goods',
 'BAB-02-01': "Children's & baby clothing, swimwear", 'BAB-02-02': 'Toys, educational toys & blocks', 'BAB-02-03': 'Baby food',
 'BEA-01-01': 'Creams, lotions, essences & serums', 'BEA-01-02': 'Toners, mists & cleansers', 'BEA-01-03': 'Sun care',
 'BEA-01-04': 'Functional & derma skincare', 'BEA-01-99': 'Skincare (general)',
 'BEA-02-01': 'Sheet & hydrogel masks', 'BEA-02-02': 'Color cosmetics (cushion, lip, eye)', 'BEA-02-03': 'Fragrance, nail, lashes & beauty tools',
 'BEA-03-01': 'Shampoo, scalp & hair care', 'BEA-03-02': 'Body wash, body care, soap & hand care', 'BEA-03-03': 'Oral care',
 'BEA-03-04': 'Hygiene products (wipes, pads, shaving)', 'BEA-04-01': 'Home beauty devices', 'BEA-04-02': 'Beauty & hair tools',
 'BEA-04-03': 'Skin & scalp analyzers', 'BEA-05-01': 'Fillers, toxins, skin boosters', 'BEA-05-02': 'Lifting threads & microneedle patches',
 'BEA-06-01': 'Cosmetic ingredients',
 'FOD-01-01': 'Tteokbokki & rice cakes', 'FOD-01-02': 'Noodles & rice noodles', 'FOD-01-03': 'Frozen & ready meals',
 'FOD-01-04': 'Other processed foods', 'FOD-02-01': 'Liquid, traditional & flower teas', 'FOD-02-02': 'Juices & soft drinks',
 'FOD-02-03': 'Coffee & tea beans, powders & bases', 'FOD-02-04': 'Beverages', 'FOD-03-01': 'Red ginseng & ginseng',
 'FOD-03-02': 'Collagen & inner beauty', 'FOD-03-03': 'Probiotics, vitamins & supplements', 'FOD-03-04': 'Traditional health foods',
 'FOD-04-01': 'Kimchi & pickles', 'FOD-04-02': 'Traditional fermented pastes (jang)', 'FOD-04-03': 'Sauces, dressings, seasonings & salt',
 'FOD-05-02': 'Laver (gim) & seaweed', 'FOD-05-03': 'Seafood & processed seafood', 'FOD-06-01': 'Rice snacks, snacks & chips',
 'FOD-06-02': 'Bakery & cakes', 'FOD-06-03': 'Jelly, candy, chocolate & yakgwa', 'FOD-07-01': 'Food ingredients',
 'FUR-01-01': 'Office furniture & chairs', 'FUR-01-02': 'Home furniture, mattresses & bedding', 'FUR-01-03': 'Safes, storage & partitions',
 'FUR-02-01': 'Interior decor & crafts',
 'LIF-01-01': 'Cookware & tableware', 'LIF-01-02': 'Storage containers, tumblers & silicone', 'LIF-02-01': 'Detergents & cleaning',
 'LIF-02-02': 'Household goods, fragrance & small appliances', 'LIF-02-03': 'Heating & massage home devices (non-medical)',
 'LIF-03-01': 'Character goods & gifts', 'LIF-04-01': 'Pet food & treats', 'LIF-04-02': 'Pet supplies',
 'LIF-05-02': 'Camping & outdoor gear', 'LIF-05-03': 'Sports goods & tapes',
 'MED-01-01': 'Laser, HIFU, RF & plasma aesthetic devices', 'MED-02-02': 'Digital health & wearables',
 'MED-02-03': 'Home health, massage & supports (certified)',
 'STA-01-01': 'Writing instruments', 'STA-01-02': 'Office & school stationery', 'STA-02-01': 'Art supplies',
 'TEX-01-01': 'Synthetic wovens', 'TEX-01-02': 'Knits & jersey', 'TEX-01-03': 'Natural fibers (cotton, wool, silk, linen)',
 'TEX-01-04': 'Jacquard, lace, embroidery & prints', 'TEX-01-05': 'Leather, faux leather & fur',
 'TEX-02-01': 'Functional fabrics', 'TEX-02-02': 'Yarns, nonwovens & industrial materials', 'TEX-02-03': 'Recycled & sustainable materials',
 'TEX-03-01': "Women's wear", 'TEX-03-02': "Men's, casual, sportswear & uniforms", 'TEX-03-03': 'Shoes, bags & goods',
 'TEX-03-04': 'Scarves, mufflers & accessories', 'TEX-04-01': 'Trims & finishing',
}

TYPE = {'자사 브랜드 완제품': 'Own-brand finished goods', 'OEM·ODM 생산 가능': 'OEM / ODM', '원료·소재 공급': 'Raw materials & ingredients'}

COUNTRY = {
 '미국': 'USA', 'USA': 'USA', 'U.S.A': 'USA', '미주': 'Americas', '북미': 'North America', '일본': 'Japan', '베트남': 'Vietnam',
 '배트남': 'Vietnam', '베트만': 'Vietnam', '중국': 'China', 'China': 'China', '대만': 'Taiwan', 'Taiwan': 'Taiwan', '홍콩': 'Hong Kong',
 '마카오': 'Macau', '호주': 'Australia', '태국': 'Thailand', '캐나다': 'Canada', '러시아': 'Russia', '말레이시아': 'Malaysia',
 '말레이지아': 'Malaysia', '싱가포르': 'Singapore', '싱가폴': 'Singapore', '프랑스': 'France', 'France': 'France', 'FRANCE': 'France',
 '인도네시아': 'Indonesia', '인도네이시아': 'Indonesia', '영국': 'UK', 'UK': 'UK', '독일': 'Germany', '필리핀': 'Philippines',
 '유럽': 'Europe', 'EU': 'EU', 'E.U': 'EU', 'UAE': 'UAE', '아랍에미리트': 'UAE', '두바이': 'UAE (Dubai)', '인도': 'India',
 '스페인': 'Spain', 'Sapin': 'Spain', '폴란드': 'Poland', '몽골': 'Mongolia', '몽고': 'Mongolia', '몽공': 'Mongolia', '중동': 'Middle East',
 '캄보디아': 'Cambodia', '캄포디아': 'Cambodia', '이탈리아': 'Italy', '이태리': 'Italy', '뉴질랜드': 'New Zealand', '뉴질렌드': 'New Zealand',
 '멕시코': 'Mexico', '터키': 'Türkiye', '튀르키예': 'Türkiye', '튀르키에': 'Türkiye', '터어키': 'Türkiye', '사우디아라비아': 'Saudi Arabia',
 '사우디': 'Saudi Arabia', '사우디 아라비아': 'Saudi Arabia', '쿠웨이트': 'Kuwait', '카자흐스탄': 'Kazakhstan', '체코': 'Czech Republic',
 '네덜란드': 'Netherlands', '우크라이나': 'Ukraine', '칠레': 'Chile', '미얀마': 'Myanmar', '우즈베키스탄': 'Uzbekistan', '불가리아': 'Bulgaria',
 '스웨덴': 'Sweden', 'CIS': 'CIS', 'CIS 국가': 'CIS', '브라질': 'Brazil', 'BRAZIL': 'Brazil', '오스트리아': 'Austria', '그리스': 'Greece',
 '탄자니아': 'Tanzania', '헝가리': 'Hungary', '이스라엘': 'Israel', '덴마크': 'Denmark', '벨기에': 'Belgium', '스위스': 'Switzerland',
 '모로코': 'Morocco', '남아공': 'South Africa', '남아프리카공화국': 'South Africa', '루마니아': 'Romania', '에콰도르': 'Ecuador',
 '카타르': 'Qatar', '노르웨이': 'Norway', '가나': 'Ghana', '나이지리아': 'Nigeria', '포르투갈': 'Portugal', '포루투갈': 'Portugal',
 '남미': 'South America', '중남미': 'Latin America', '방글라데시': 'Bangladesh', '동남아': 'Southeast Asia', '동남아시아': 'Southeast Asia',
 '아르헨티나': 'Argentina', '리투아니아': 'Lithuania', '라오스': 'Laos', '알바니아': 'Albania', '스리랑카': 'Sri Lanka',
 '콜롬비아': 'Colombia', '콜럼비아': 'Colombia', 'COLOMBIA': 'Colombia', '오만': 'Oman', '이라크': 'Iraq', '과테말라': 'Guatemala',
 '에스토니아': 'Estonia', '아시아': 'Asia', '키르기스스탄': 'Kyrgyzstan', '파라과이': 'Paraguay', '베네수엘라': 'Venezuela',
 '핀란드': 'Finland', '베네룩스': 'Benelux', '이란': 'Iran', 'IRAN': 'Iran', '슬로바키아': 'Slovakia', '케냐': 'Kenya', '베냉': 'Benin',
 '엘살바도르': 'El Salvador', '이집트': 'Egypt', '바레인': 'Bahrain', '시리아': 'Syria', '몰도바': 'Moldova', '네팔': 'Nepal',
 '중앙아시아': 'Central Asia', '아프리카': 'Africa',
}
NONE = re.compile(r'^(없음|수출\s*경험\s*없음|수출경험없음|N/?A|-|해당\s*없음)')


def code_label(c):
    m = re.match(r'([A-Z]{3}-\d\d-\d\d)', c or '')
    if not m or m.group(1).endswith('99-99') or m.group(1).endswith('-99'):
        return '', ''
    return m.group(1), CODE.get(m.group(1), '')


def btype(t):
    return [TYPE[x.strip()] for x in re.split(r'[;,]', t or '') if x.strip() in TYPE]


def exports(t):
    t = (t or '').strip()
    if not t or NONE.match(t):
        return [], False
    more = bool(re.search(r'등|외|etc|다수|개국', t))
    t = re.sub(r'\([^)]*\)?', ' ', t)          # drop notes in brackets
    out = []
    for tok in re.split(r'[;,/·、.\n]|\s+및\s+|\s+', t):
        tok = re.sub(r'(등지|등|외)$', '', tok.strip())
        tok = re.sub(r'^(약|총)\s*', '', tok)
        en = COUNTRY.get(tok)
        if en and en not in out:
            out.append(en)
    return out, more


CERT = [  # Korean phrase -> English, applied in order
 (r'미국\s*FDA\s*MoCRA\s*등록(\s*완료)?', 'US FDA MoCRA registration'), (r'미국\s*MoCRA(\s*등록(\s*완료)?)?', 'US MoCRA registration'),
 (r'MoCRA\(미국\)', 'US MoCRA'), (r'FDA\s*MoCRA\(미국\)', 'US FDA MoCRA'), (r'EU\s*CPNP\s*등록', 'EU CPNP registration'),
 (r'유럽\s*CPNP', 'EU CPNP'), (r'CPNP\(유럽\)', 'EU CPNP'), (r'UK\s*SCPN\s*등록', 'UK SCPN registration'), (r'영국\s*SCPN?P?', 'UK SCPN'),
 (r'NMPA\(중국\)', 'China NMPA'), (r'중국\s*NMPA', 'China NMPA'), (r'중국\s*위생허가', 'China hygiene license'),
 (r'일본\s*후생성(\s*등록)?', 'Japan MHLW registration'), (r'후생성\s*등록', 'Japan MHLW registration'), (r'일본\s*MHLW', 'Japan MHLW'),
 (r'PMDA\(일본\)', 'Japan PMDA'), (r'대만\s*TFDA', 'Taiwan TFDA'), (r'인도네시아\s*BPOM', 'Indonesia BPOM'), (r'태국\s*FDA', 'Thai FDA'),
 (r'FDA\(태국\)', 'Thai FDA'), (r'FDA\(필리핀\)', 'Philippines FDA'), (r'SFDA\(사우디\)', 'Saudi SFDA'), (r'HSA\(싱가포르\)', 'Singapore HSA'),
 (r'말레이시아\s*NPRA\s*등록', 'Malaysia NPRA registration'), (r'베트남\s*위생허가', 'Vietnam hygiene license'),
 (r'US\s*FDA\s*식품시설등록', 'US FDA food facility registration'), (r'FDA\s*(공장|시설)\s*등록', 'US FDA facility registration'),
 (r'미국\s*FDA\s*화장품\s*리스팅', 'US FDA cosmetic listing'), (r'미국\s*FDA\s*Device\s*Listing', 'US FDA device listing'),
 (r'KC\s*인증(\s*보유)?', 'KC certification'), (r'비건\s*인증', 'Vegan certification'), (r'PETA\s*비건', 'PETA Vegan'),
 (r'WeVegan\s*비건\s*인증', 'WeVegan certification'), (r'eveVEGAN\(비건인증\)', 'EVE VEGAN'), (r'Vegan\(비건 인증\)', 'Vegan certification'),
 (r'비동물실험\s*인증', 'Cruelty-free certification'), (r'환경표지(인증)?', 'Korea Eco-label'), (r'벤처기업(\s*확인)?', 'Venture company'),
 (r'이노비즈', 'Inno-Biz'), (r'메인비즈', 'Main-Biz'), (r'여성기업(\s*확인)?', "Women's enterprise"), (r'유기가공식품', 'Organic processed food'),
 (r'단체표준인증', 'Group standard certification'), (r'CGMP\s*인증\s*제조시설\s*생산', 'Made in a CGMP-certified facility'),
 (r'화장품책임판매업\s*등록', 'Registered cosmetics distributor (Korea)'), (r'식약처', 'MFDS'), (r'MFDS\s*허가', 'MFDS approval'),
 (r'HACCP\s*인증', 'HACCP'), (r'특허', 'Patent'), (r'할랄', 'Halal'), (r'코셔', 'Kosher'), (r'유기농', 'Organic'),
 (r'피부자극\s*(테스트|시험)\s*완료', 'Skin irritation tested'), (r'인체적용시험', 'Human application test'),
]


def certs(t):
    t = (t or '').strip()
    if not t or NONE.match(t):
        return ''
    t = re.sub(r'^\s*(예|e\.g\.)\s*[:：]\s*', '', t)
    for k, v in CERT:
        t = re.sub(k, v, t)
    t = re.sub(r'\(([^)]*[가-힣][^)]*)\)', '', t)  # Korean notes in brackets
    out = []
    for tok in re.split(r'[;,/、\n]', t):
        tok = re.sub(r'\s+', ' ', tok).strip(' .')
        tok = re.sub(r'\s*(등|외)$', '', tok)
        if tok and not re.search('[가-힣]', tok) and tok not in out and len(tok) > 1:
            out.append(tok)
    return ', '.join(out)


def no_hangul(t):
    return '' if re.search('[가-힣]', t or '') else (t or '')


REGION = {'서울': 'Seoul', '경기': 'Gyeonggi-do', '인천': 'Incheon', '대구': 'Daegu', '충남': 'Chungcheongnam-do', '경북': 'Gyeongsangbuk-do',
 '부산': 'Busan', '대전': 'Daejeon', '경남': 'Gyeongsangnam-do', '전남광주': 'Gwangju & Jeollanam-do', '강원': 'Gangwon-do',
 '충북': 'Chungcheongbuk-do', '전북': 'Jeonbuk-do', '제주': 'Jeju-do', '울산': 'Ulsan', '세종': 'Sejong', '전남': 'Jeollanam-do', '광주': 'Gwangju'}
# 12/9: English names whose legal form was written irregularly and that the rule below can't fix alone.
NAME_FIX = {
    'BEA-K-007': 'HANAMOA CO., LTD.', 'BEA-K-120': 'iCELmedi Co., Ltd.', 'BEA-K-139': 'Thelifestory Co., Ltd.',
    'BEA-K-143': 'Healthybio Co., Ltd.', 'LIF-K-076': 'Ebenezel Co., Ltd.', 'MED-K-017': 'JINNYS CO., LTD.',
    'TEX-K-008': 'BELLO CO., LTD.', 'BEA-K-148': 'KIM HWASA CO., LTD.', 'BEA-K-133': 'DRAGON REPUBLIC INC.',
    'FOD-K-015': 'Global in the Morning Inc.', 'BEA-K-228': 'YDCOSMETICS CO., LTD.', 'BEA-K-237': 'INERTIA Inc.',
    'BEA-K-107': 'Hearim Cosmetic Inc.', 'BEA-K-044': "I'll Global Inc.", 'BEA-K-159': 'ahro Corporation Co., Ltd.',
    'LIF-K-015': 'GRIP POWER TECH CO.', 'TEX-K-066': 'LEE & CO., LTD.',
    'BEA-K-077': 'THE COSRISE CO., LTD.', 'TEX-K-031': 'SJ WIN CO., LTD.', 'TEX-K-009': 'WOODA Co., Ltd.', 'BEA-K-202': 'J&G COSMETICS CO., LTD.',  # 12/9 secretariat decision
}

_LEGAL = [  # (pattern at the end of the name, form for mixed-case names, form for all-caps names)
    (r'[\s,]*\bco\s*[.,]?\s*[.,]?\s*,?\s*ltd\b\s*\.?\s*,?', ' Co., Ltd.', ' CO., LTD.'),
    (r'\s*,?\s*\binc\b\s*\.?', ' Inc.', ' INC.'),
    (r'\s+\bcorp\b\s*\.?', ' Corp.', ' CORP.'),
    (r'\s+\bltd\b\s*\.?', ' Ltd.', ' LTD.'),
    (r'\s+\bco\b\s*[.,]?', ' Co.', ' CO.'),
]


def legal_form(n):
    """One spelling for the legal form at the end of an English company name: 'Co., Ltd.' / 'Inc.' /
    'Corp.' / 'Ltd.' / 'Co.'. Capitals are kept when the company wrote the legal form in capitals
    (CO., LTD.), and the name itself is left as the company wrote it."""
    n = re.sub(r'\s+', ' ', n or '').strip().rstrip(',').strip()
    for pat, mixed, caps in _LEGAL:
        m = re.search(pat + r'\s*$', n, re.I)
        if m and m.start() > 0:
            body = n[:m.start()].rstrip(' .,')
            if not body:
                continue
            tail = re.sub('[^A-Za-z]', '', m.group(0))
            form = caps if tail.isupper() else mixed
            if 'inc' in tail.lower() and ',' in m.group(0):
                form = ',' + form  # "Shift4, Inc." keeps its comma
            return body + form
    return n


def region(t):
    k = (t or '').split(' ')[0]
    return REGION.get(k, '')
