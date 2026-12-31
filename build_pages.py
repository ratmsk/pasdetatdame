#!/usr/bin/env python3
"""Génère une page par article (a/<id>.html en français, en/a/<id>.html en anglais) :
article complet lisible par les moteurs de recherche, avec son propre aperçu de partage
(titre, résumé, image), plus sitemap.xml, robots.txt et les flux RSS (a/feed.xml, en/feed.xml).
À relancer après chaque modification de posts.json : python3 build_pages.py"""
import json, os, re, html, shutil

SITE = 'https://pasdetatdame.org'
ROOT = os.path.dirname(os.path.abspath(__file__))
P = json.load(open(os.path.join(ROOT, 'posts.json'), encoding='utf-8'))
import sys
sys.path.insert(0, ROOT)
try:
    sys.path.insert(0, os.path.join(ROOT, 'tools'))
    import og as OG  # images de partage (nécessite Pillow ; sinon on garde la photo)
except Exception as e:
    OG = None
from themes import themes as _themes  # mêmes thèmes que le filtre du site (index.html)
TH_OF = {id(p): _themes(p) for p in P}

NAME = "Pas d'état d'âme"

# --- Montants, population, continents (mêmes règles que index.html) ---
FX = {'CHF': 1.1594, 'EUR': 1.0822, 'GBP': 1.2924, 'CAD': 0.6939, 'AUD': 0.645, 'RUB': 0.01211, 'USD': 1}
CUR = {'suisse': 'CHF', 'france': 'EUR', 'allemagne': 'EUR', 'angleterre': 'GBP', 'italie': 'EUR', 'espagne': 'EUR', 'portugal': 'EUR',
       'belgique': 'EUR', 'canada': 'CAD', 'usa': 'USD', 'argentine': 'USD', 'australie': 'AUD', 'russie': 'RUB'}
SYM = {'CHF': 'CHF', 'EUR': '€', 'GBP': '£', 'CAD': 'CA$', 'AUD': 'A$', 'RUB': '₽', 'USD': '$'}
ISO = {'suisse': 'ch', 'france': 'fr', 'allemagne': 'de', 'angleterre': 'gb', 'italie': 'it', 'espagne': 'es', 'portugal': 'pt',
       'belgique': 'be', 'canada': 'ca', 'usa': 'us', 'argentine': 'ar', 'australie': 'au', 'russie': 'ru'}
try:
    POP = {k: v for k, v in json.load(open(os.path.join(ROOT, 'data', 'pop.json'))).items() if not k.startswith('_')}
except Exception:
    POP = {}
try:
    CT = json.loads(re.search(r'const CT=(\{.*?\});', open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()).group(1))
except Exception:
    CT = {}


def pcur(p):
    c0 = (p.get('c') or [''])[0]
    return CUR.get(c0) or ('USD' if c0 == 'monde' else None)


def pcode(p):
    return p.get('mp') or ISO.get((p.get('c') or [''])[0])


def usd(p):
    return p['w'] * FX[pcur(p)] if p.get('w') and pcur(p) else 0


def nfmt(v, dec, lang):
    s = f"{v:,.{dec}f}"
    if lang == 'fr':
        s = s.replace(',', '\u202f').replace('.', ',')
    if dec:  # comme Intl.NumberFormat : pas de zéros inutiles (12,50 → 12,5 ; 12,0 → 12)
        s = re.sub(r'([.,]\d*?)0+$', r'\1', s).rstrip('.,')
    return s


def money(m, c, lang):
    big = m >= 1000
    v = m / 1000 if big else m
    n = nfmt(v, 0 if v >= 100 else 1, lang)
    u = {'fr': 'Md' if big else 'M', 'en': 'bn' if big else 'm'}[lang]
    y = SYM[c]
    if lang == 'en':
        return f"CHF {n}{u}" if c == 'CHF' else f"{y}{n}{u}"
    return f"{n} {u} CHF" if c == 'CHF' else f"{n} {u} {y}"


def per_head(p):
    """Montant de l'article rapporté à la population du pays, dans la monnaie de l'article (None si impossible)."""
    c, cu = pcode(p), pcur(p)
    if not p.get('w') or not cu or not c or not POP.get(c):
        return None
    return p['w'] * 1e6 / POP[c], cu


def head_txt(p, lang):
    r = per_head(p)
    if not r:
        return ''
    v, cu = r
    if v < 0.01:
        return ''
    n = nfmt(v, 0 if v >= 100 else (1 if v >= 10 else 2), lang)
    y = SYM[cu]
    if lang == 'en':
        a = f"CHF {n}" if cu == 'CHF' else f"{y}{n}"
        return f"≈ {a} per person nationwide"
    a = f"{n} CHF" if cu == 'CHF' else f"{n} {y}"
    return f"≈ {a} par habitant du pays"

DEF_IMG = SITE + '/og-2026.jpg'
FL = {'suisse':'🇨🇭','france':'🇫🇷','allemagne':'🇩🇪','angleterre':'🇬🇧','italie':'🇮🇹','espagne':'🇪🇸','portugal':'🇵🇹','belgique':'🇧🇪','canada':'🇨🇦','usa':'🇺🇸','argentine':'🇦🇷','australie':'🇦🇺','russie':'🇷🇺'}
URL_RE = re.compile(r'https?://\S+')
SRC_RE = re.compile(r'^\s*Sources?\s*:', re.I)


def parts(text):
    lines = [l.strip() for l in (text or '').split('\n')]
    lines = [l for l in lines if l]
    if not lines:
        return NAME, ''
    title = lines[0]
    body = []
    m = re.match(r'^(.{30,110}?)\s?:\s(.{60,})$', title)
    if m:  # « 🇦🇺 Qualificatif : le fait… » → titre = qualificatif, le fait passe dans le résumé
        title, first = m.group(1), m.group(2)
        body.append(first[:1].upper() + first[1:])
    for l in lines[1:]:
        if SRC_RE.match(l) or URL_RE.fullmatch(l) or l.startswith('#'):
            continue
        body.append(URL_RE.sub('', l).strip())
    desc = ' '.join(b for b in body if b)
    return title, desc


def cut(s, n):
    s = re.sub(r'\s+', ' ', s).strip()
    if len(s) <= n:
        return s
    s = s[:n].rsplit(' ', 1)[0]
    return s.rstrip(' ,;:.') + '…'


MOIS = ['janvier','février','mars','avril','mai','juin','juillet','août','septembre','octobre','novembre','décembre']
MONTHS = ['January','February','March','April','May','June','July','August','September','October','November','December']
PAYS = {'fr': {'suisse':'Suisse','france':'France','allemagne':'Allemagne','angleterre':'Royaume-Uni','italie':'Italie','espagne':'Espagne','portugal':'Portugal','belgique':'Belgique','canada':'Canada','usa':'États-Unis','argentine':'Argentine','australie':'Australie','russie':'Russie','monde':'Monde'},
        'en': {'suisse':'Switzerland','france':'France','allemagne':'Germany','angleterre':'United Kingdom','italie':'Italy','espagne':'Spain','portugal':'Portugal','belgique':'Belgium','canada':'Canada','usa':'United States','argentine':'Argentina','australie':'Australia','russie':'Russia','monde':'World'}}
CAT = {'fr': {'actualite':'Actualité','chiffres':'Chiffres','idees':'Pédagogie','quiz':'Quiz'},
       'en': {'actualite':'News','chiffres':'Figures','idees':'Explainers','quiz':'Quiz'}}
TXT = {'fr': dict(home='Accueil', all='Voir tous les articles', on='Voir cet article sur le site', other='English version',
                  related='À lire aussi', answer='Voir la réponse', src='Source', tag='Vous payez, ils gaspillent. Vous votez, ils dérapent.'),
       'en': dict(home='Home', all='See all posts', on='See this post on the site', other='Version française',
                  related='Also worth reading', answer='Show the answer', src='Source', tag='You pay, they waste. You vote, they go off the rails.')}
E_ = lambda s: html.escape(s or '', quote=True)


def fdate(d, lang):
    y, m, j = int(d[:4]), int(d[5:7]), int(d[8:10])
    return f"{j} {MOIS[m-1]} {y}" if lang == 'fr' else f"{j} {MONTHS[m-1]} {y}"


def ptext(p, lang):
    text = p.get('text') if lang == 'fr' else (p.get(lang) or p.get('text'))
    if text and text.startswith('📊'):
        text = (p.get('fl') or FL.get((p.get('c') or [''])[0]) or '🌍') + text[1:]
    if p.get('cat') == 'quiz' and text:
        text = re.sub(r'(?im)^\s*(Répondez en commentaire|Answer in the comments)[^\n]*$', '', text)
        text = re.sub(r'(?im)^\s*#QuizLibre\s*$', '', text)
    return text or ''


def link(s):
    out, last = [], 0
    for m in URL_RE.finditer(s):
        u = m.group(0).rstrip('.,);')
        out.append(E_(s[last:m.start()]))
        out.append(f'<a href="{E_(u)}" rel="nofollow noopener" target="_blank">{E_(u)}</a>')
        last = m.start() + len(u)
    out.append(E_(s[last:]))
    return ''.join(out)


def body_html(text):
    lines = [l.strip() for l in text.split('\n')]
    blocks, cur = [], []
    for l in lines:
        if not l:
            if cur: blocks.append(cur); cur = []
        else:
            cur.append(l)
    if cur: blocks.append(cur)
    if not blocks:
        return ''
    first = blocks[0][0]
    m = re.match(r'^(.{30,110}?)\s?:\s(.{60,})$', first)
    lead = (m.group(2)[:1].upper() + m.group(2)[1:]) if m else None
    blocks[0] = ([lead] if lead else []) + blocks[0][1:]
    h = []
    for b in blocks:
        if not b: continue
        if SRC_RE.match(b[0]):
            h.append('<p class="src">' + '<br>'.join(link(x) for x in b) + '</p>')
        else:
            h.append('<p>' + '<br>'.join(link(x) for x in b) + '</p>')
    return '\n'.join(h)


def country(p):
    c = (p.get('c') or [''])[0]
    return c


def related(p, lang, n=5):
    """Même pays d'abord (2 points), même thème ensuite (1 point), puis les plus récents."""
    c = p.get('mp') or country(p)
    t0 = set(TH_OF.get(id(p), []))
    def score(q):
        cq = q.get('mp') or country(q)
        return (2 if c and c != 'monde' and cq == c else 0) + (1 if t0 & set(TH_OF.get(id(q), [])) else 0)
    r = [(score(q), q) for q in P if q is not p and q.get('id') and re.fullmatch(r'[A-Za-z0-9_-]+', str(q['id']))
         and q.get('cat') == 'actualite']
    r = [x for x in r if x[0] > 0]
    r.sort(key=lambda x: (-x[0], x[1].get('date', '')), reverse=False)
    r.sort(key=lambda x: x[1].get('date', ''), reverse=True)
    r.sort(key=lambda x: -x[0])
    return [q for _, q in r[:n]]


FLAG_RE = re.compile('[\U0001F1E6-\U0001F1FF]{2}')
FLAG_CDN = 'https://cdn.jsdelivr.net/npm/flag-icons@7.2.3/flags/4x3/'


def _flag_img(m):
    c = ''.join(chr(ord(ch) - 0x1F1E6 + 97) for ch in m.group(0))
    return f'<img class="fl" src="{FLAG_CDN}{c}.svg" alt="{c.upper()}" width="20" height="15">'


def flagify(html):
    """Les drapeaux emoji ne s'affichent pas sous Windows : dans le corps de la page,
    on les remplace par de petites images (comme sur l'accueil). Les attributs et le <head> ne changent pas."""
    i = html.find('<body>')
    head, body = html[:i], html[i:]
    body = re.sub(r'>([^<]+)<', lambda m: '>' + FLAG_RE.sub(_flag_img, m.group(1)) + '<', body)
    return head + body


def page(p, lang):
    text = ptext(p, lang)
    title, desc = parts(text)
    if p.get('cat') == 'quiz':
        desc = ''
    h1 = re.sub(r'\s+', ' ', title).strip()
    title = cut(title, 110)
    desc = cut(desc, 220) or TXT[lang]['tag']
    img = p.get('img') or DEF_IMG
    if not (img.startswith('https://images.unsplash.com/') or img.startswith('https://upload.wikimedia.org/')
            or img.startswith(SITE)):
        img = DEF_IMG
    pid = p['id']
    ogp = os.path.join(ROOT, 'og', lang, pid + '.png')
    share = f"{SITE}/og/{lang}/{pid}.png" if os.path.exists(ogp) else img
    url_fr, url_en = f"{SITE}/a/{pid}.html", f"{SITE}/en/a/{pid}.html"
    url = url_fr if lang == 'fr' else url_en
    other = url_en if lang == 'fr' else url_fr
    home = f"/?lang={lang}"
    target = f"/?lang={lang}#a-{pid}"
    T = TXT[lang]
    locale = 'fr_FR' if lang == 'fr' else 'en_GB'
    c = country(p)
    where = PAYS[lang].get(c, '') if c and c != 'monde' else ''
    meta = ' · '.join(x for x in [CAT[lang].get(p.get('cat'), ''), where, fdate(p['date'], lang)] if x)
    ld = {"@context": "https://schema.org", "@type": "NewsArticle", "headline": title[:110], "description": desc,
          "image": [img], "datePublished": p['date'], "dateModified": p['date'], "inLanguage": lang,
          "mainEntityOfPage": url, "url": url,
          "author": {"@type": "Organization", "name": NAME, "url": SITE + '/'},
          "publisher": {"@type": "Organization", "name": NAME, "logo": {"@type": "ImageObject", "url": SITE + '/og.png'}}}
    money_html = ''
    if p.get('w') and pcur(p):
        hd = head_txt(p, lang)
        money_html = f'<p class="cash"><b>{E_(money(p["w"], pcur(p), lang))}</b>' + (f' <span>{E_(hd)}</span>' if hd else '') + '</p>'
    quiz = ''
    if p.get('cat') == 'quiz':
        ans = p.get('answer') if lang == 'fr' else (p.get('aen') or p.get('answer'))
        if ans:
            quiz = f'<details><summary>{E_(T["answer"])}</summary>{body_html(ans)}</details>'
    rel = related(p, lang)
    pre = '' if lang == 'fr' else '/en'
    rel_html = ''
    if rel:
        items = ''.join(f'<li><a href="{pre}/a/{q["id"]}.html">{E_(cut(parts(ptext(q, lang))[0], 110))}</a></li>' for q in rel)
        rel_html = f'<h2>{E_(T["related"])}</h2><ul>{items}</ul>'
    return f"""<!DOCTYPE html>
<html lang="{lang}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E_(title)} | {E_(NAME)}</title>
<link rel="icon" href="/favicon.svg" type="image/svg+xml"><link rel="icon" href="/favicon.ico" sizes="any"><link rel="apple-touch-icon" href="/apple-touch-icon.png">
<meta name="description" content="{E_(desc)}">
<link rel="canonical" href="{E_(url)}">
<link rel="alternate" hreflang="fr" href="{E_(url_fr)}">
<link rel="alternate" hreflang="en" href="{E_(url_en)}">
<link rel="alternate" hreflang="x-default" href="{E_(url_fr)}">
<link rel="alternate" type="application/rss+xml" title="{E_(NAME)}" href="{pre or '/a'}/feed.xml">
<meta property="og:type" content="article">
<meta property="og:site_name" content="{E_(NAME)}">
<meta property="og:locale" content="{locale}">
<meta property="og:url" content="{E_(url)}">
<meta property="og:title" content="{E_(title)}">
<meta property="og:description" content="{E_(desc)}">
<meta property="og:image" content="{E_(share)}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="article:published_time" content="{E_(p['date'])}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{E_(title)}">
<meta name="twitter:description" content="{E_(desc)}">
<meta name="twitter:image" content="{E_(share)}">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False).replace('</', '<\\/')}</script>
<style>
:root{{color-scheme:light dark;--bg:light-dark(#f4f2ea,#0c0c0e);--ink:light-dark(#111114,#f3f1e8);--mut:light-dark(#55555e,#b9b9c2);--yel:#ffd400;--red:#ff3b2f}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:17px/1.6 system-ui,-apple-system,"Segoe UI",sans-serif}}
header{{background:#111114;color:#f3f1e8;padding:14px 20px;display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap}}
header a{{color:#f3f1e8;text-decoration:none;font-weight:900;letter-spacing:.02em}}header a b{{color:var(--yel)}}header nav a{{font-weight:700;font-size:14px;margin-left:14px}}
main{{max-width:720px;margin:0 auto;padding:28px 20px 60px}}
.meta{{font-size:13px;font-weight:700;text-transform:uppercase;letter-spacing:.06em;color:var(--mut)}}
h1{{font-size:clamp(26px,5vw,38px);line-height:1.15;margin:.3em 0 .6em}}
img.hero{{width:100%;height:auto;aspect-ratio:16/9;object-fit:cover;border-radius:14px;margin-bottom:12px}}
.cash{{margin:10px 0 0}}.cash b{{background:var(--yel);color:#111114;padding:2px 10px;border-radius:8px;font-weight:900}}.cash span{{font-size:14px;font-weight:700;color:var(--mut);margin-left:6px}}
p.src{{font-size:14px;color:var(--mut);word-break:break-word}}a{{color:inherit}}
.cta{{display:inline-block;margin:18px 0;background:var(--yel);color:#111114;font-weight:800;padding:10px 18px;border-radius:999px;text-decoration:none}}
h2{{font-size:20px;margin-top:36px}}ul{{padding-left:20px}}li{{margin:.4em 0}}
details{{margin:16px 0;padding:12px 16px;border:2px solid var(--ink);border-radius:12px}}summary{{font-weight:800;cursor:pointer}}
img.fl{{display:inline-block;width:1.15em;height:auto;aspect-ratio:4/3;vertical-align:-.1em;border-radius:2px;box-shadow:0 0 0 1px rgba(0,0,0,.15);margin-right:.1em}}
footer{{max-width:720px;margin:0 auto;padding:0 20px 40px;font-size:14px;color:var(--mut)}}
</style>
</head><body>
<header><a href="{home}">{E_("Pas d'état ")}<b>{E_("d'âme")}</b>.org</a><nav><a href="{home}">{E_(T['home'])}</a><a href="{E_(other)}" hreflang="{'en' if lang == 'fr' else 'fr'}">{E_(T['other'])}</a></nav></header>
<main><article>
<div class="meta">{E_(meta)}</div>{money_html}
<h1>{E_(h1)}</h1>
<img class="hero" src="{E_(img)}" alt="{E_(title)}" width="1200" height="675">
{body_html(text)}
{quiz}
</article>
<a class="cta" href="{E_(target)}">{E_(T['on'])} →</a>
{rel_html}
<p><a href="{home}">{E_(T['all'])} →</a></p>
</main>
<footer>{E_(NAME)} · {E_(T['tag'])}</footer>
</body></html>
"""


def sitemap(ids):
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">']
    last = max((p['date'][:10] for p in P), default='')
    out.append(f'<url><loc>{SITE}/</loc><lastmod>{last}</lastmod><changefreq>daily</changefreq></url>')
    for pid, d in ids:
        fr, en = f"{SITE}/a/{pid}.html", f"{SITE}/en/a/{pid}.html"
        alt = (f'<xhtml:link rel="alternate" hreflang="fr" href="{fr}"/>'
               f'<xhtml:link rel="alternate" hreflang="en" href="{en}"/>'
               f'<xhtml:link rel="alternate" hreflang="x-default" href="{fr}"/>')
        for u in (fr, en):
            out.append(f'<url><loc>{u}</loc><lastmod>{d}</lastmod>{alt}</url>')
    out.append('</urlset>')
    with open(os.path.join(ROOT, 'sitemap.xml'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(out) + '\n')
    with open(os.path.join(ROOT, 'robots.txt'), 'w', encoding='utf-8') as f:
        f.write(f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n")

def rss_date(d):
    import datetime
    try:
        dt = datetime.datetime.fromisoformat(d.replace('Z', '+00:00'))
    except ValueError:
        dt = datetime.datetime.strptime(d[:10], '%Y-%m-%d').replace(tzinfo=datetime.timezone.utc)
    return dt.strftime('%a, %d %b %Y %H:%M:%S +0000')


def feeds(n=50):
    import xml.sax.saxutils as X
    for lang, path in (('fr', os.path.join('a', 'feed.xml')), ('en', os.path.join('en', 'feed.xml'))):
        pre = '' if lang == 'fr' else '/en'
        self_url = f"{SITE}{pre or '/a'}/feed.xml"
        items = []
        for p in sorted(P, key=lambda q: q.get('date', ''), reverse=True):
            pid = str(p.get('id', ''))
            if not re.fullmatch(r'[A-Za-z0-9_-]+', pid):
                continue
            text = ptext(p, lang)
            title, desc = parts(text)
            if p.get('cat') == 'quiz':
                desc = ''
            title = re.sub(r'\s+', ' ', title).strip()
            url = f"{SITE}{pre}/a/{pid}.html"
            img = p.get('img') or ''
            enc = ''
            if img.startswith('https://images.unsplash.com/') or img.startswith('https://upload.wikimedia.org/'):
                enc = f'<enclosure url="{X.escape(img, {chr(34): "&quot;"})}" type="image/jpeg" length="0"/>'
            cat = CAT[lang].get(p.get('cat'), '')
            items.append(f"<item><title>{X.escape(title)}</title><link>{url}</link><guid isPermaLink=\"true\">{url}</guid>"
                         f"<pubDate>{rss_date(p['date'])}</pubDate>" + (f"<category>{X.escape(cat)}</category>" if cat else '') +
                         f"<description>{X.escape(cut(desc, 500))}</description>{enc}</item>")
            if len(items) >= n:
                break
        T = TXT[lang]
        ch_title = NAME if lang == 'fr' else 'No State of Mind'
        out = ('<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel>'
               f"<title>{X.escape(ch_title)}</title><link>{SITE + '/?lang=fr' if lang == 'fr' else 'https://nostateofmind.org/'}</link>"
               f"<description>{X.escape(T['tag'])}</description><language>{'fr' if lang == 'fr' else 'en-gb'}</language>"
               f'<atom:link href="{self_url}" rel="self" type="application/rss+xml"/>'
               f"<image><url>{SITE}/og.png</url><title>{X.escape(ch_title)}</title><link>{SITE}/?lang={lang}</link></image>"
               + ''.join(items) + '</channel></rss>\n')
        with open(os.path.join(ROOT, path), 'w', encoding='utf-8') as f:
            f.write(out)


def share_images():
    if OG is None:
        print('images de partage : Pillow absent, ignoré')
        return
    n = 0
    for p in P:
        pid = str(p.get('id', ''))
        if not re.fullmatch(r'[A-Za-z0-9_-]+', pid):
            continue
        for lang in ('fr', 'en'):
            title, desc = parts(ptext(p, lang))
            first = next((l.strip() for l in ptext(p, lang).split('\n') if l.strip()), '')
            m = re.match(r'^(.{3,70}?)\s?:\s(.{20,})$', first)
            if m:  # « Qualificatif : le fait » → qualificatif en grand, le fait en dessous
                title, desc = m.group(1), m.group(2)[:1].upper() + m.group(2)[1:]
            c = country(p)
            where = PAYS[lang].get(c, '') if c and c != 'monde' else ''
            meta = ' · '.join(x for x in [CAT[lang].get(p.get('cat'), ''), where, fdate(p['date'], lang)] if x)
            amount = money(p['w'], pcur(p), lang) if p.get('w') and pcur(p) else ''
            n += OG.render(os.path.join(ROOT, 'og', lang, pid + '.png'), lang, title, desc, meta,
                           amount, head_txt(p, lang) if amount else '')
    OG.save()
    print('images de partage :', n, 'nouvelles ou modifiées')


def game_json():
    """Données du jeu « Devinez le gaspillage » (a/jeu.json) : articles chiffrés, montants masqués."""
    try:
        import jeu
    except Exception:
        return
    items = [it for it in (jeu.item(p, pcur(p)) for p in P if p.get('w') and pcur(p)) if it]
    for it in items:
        it['k'] = CT.get(pcode(it), 'as') if pcode(it) else ''
    with open(os.path.join(ROOT, 'a', 'jeu.json'), 'w', encoding='utf-8') as fh:
        json.dump(items, fh, ensure_ascii=False, separators=(',', ':'))
    print('jeu :', len(items), 'affaires')


def home_json(n=30):
    """Petit fichier chargé en premier par la page d'accueil : 30 derniers articles + chiffres globaux.
    Le fichier complet (posts.json) n'est chargé que si le visiteur filtre, cherche ou va plus loin."""
    import random, datetime
    first = P[:n]
    seen = {p['id'] for p in first}
    pool = [p for p in P if p.get('dec') and p['id'] not in seen]
    # « Absurdité au hasard » : une vingtaine de décisions absurdes tirées au sort, sélection renouvelée chaque jour
    decs = random.Random(datetime.date.today().isoformat()).sample(pool, min(24, len(pool)))
    decs = [{k: p[k] for k in ('id', 'date', 'text', 'en', 'cat', 'c', 'mp', 'fl', 'dec') if k in p} for p in decs]
    cont, th = {}, {}
    for p in P:
        c = pcode(p)
        if c:
            k = CT.get(c, 'as')
            cont[k] = cont.get(k, 0) + 1
        for t in TH_OF.get(id(p), []):
            th[t] = th.get(t, 0) + 1
    out = {'n': len(P), 'usd': round(sum(usd(p) for p in P), 3), 'cont': cont, 'th': th, 'pop': POP, 'posts': first, 'decs': decs}
    with open(os.path.join(ROOT, 'a', 'home.json'), 'w', encoding='utf-8') as fh:
        json.dump(out, fh, ensure_ascii=False, separators=(',', ':'))


def main():
    for d in ('a', os.path.join('en', 'a')):
        full = os.path.join(ROOT, d)
        if os.path.isdir(full):
            shutil.rmtree(full)
        os.makedirs(full)
    share_images()
    n = 0
    ids = []
    for p in P:
        pid = str(p.get('id', ''))
        if not re.fullmatch(r'[A-Za-z0-9_-]+', pid):
            continue
        for lang, d in (('fr', 'a'), ('en', os.path.join('en', 'a'))):
            with open(os.path.join(ROOT, d, pid + '.html'), 'w', encoding='utf-8') as f:
                f.write(flagify(page(p, lang)))
        ids.append((pid, p['date'][:10]))
        n += 1
    sitemap(ids)
    feeds()
    home_json()
    game_json()
    print('pages', n)


if __name__ == '__main__':
    main()
