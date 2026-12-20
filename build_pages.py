#!/usr/bin/env python3
"""Génère une petite page de partage par article (a/<id>.html en français,
en/a/<id>.html en anglais), avec son propre aperçu (titre, résumé, image).
La page renvoie aussitôt le visiteur vers l'article sur le site.
À relancer après chaque modification de posts.json : python3 build_pages.py"""
import json, os, re, html, shutil

SITE = 'https://pasdetatdame.org'
ROOT = os.path.dirname(os.path.abspath(__file__))
P = json.load(open(os.path.join(ROOT, 'posts.json'), encoding='utf-8'))

NAME = "Pas d'état d'âme"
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


def page(p, lang):
    text = p.get('text') if lang == 'fr' else (p.get(lang) or p.get('text'))
    if text and text.startswith('📊'):
        text = (p.get('fl') or FL.get((p.get('c') or [''])[0]) or '🌍') + text[1:]
    if p.get('cat') == 'quiz' and text:
        text = re.sub(r'(?im)^\s*(Répondez en commentaire|Answer in the comments)[^\n]*$', '', text)
        text = re.sub(r'(?im)^\s*#QuizLibre\s*$', '', text)
    title, desc = parts(text)
    if p.get('cat') == 'quiz':
        desc = ''  # ne rien dévoiler, la question est dans le titre
    title = cut(title, 110)
    desc = cut(desc, 220) or ("Vous payez, ils gaspillent. Vous votez, ils dérapent." if lang == 'fr'
                              else "You pay, they waste. You vote, they go off the rails.")
    img = p.get('img') or DEF_IMG
    if not (img.startswith('https://images.unsplash.com/') or img.startswith('https://upload.wikimedia.org/')
            or img.startswith(SITE)):
        img = DEF_IMG
    pre = '' if lang == 'fr' else '/en'
    url = f"{SITE}{pre}/a/{p['id']}.html"
    target = f"/?lang={lang}#a-{p['id']}"
    e = lambda s: html.escape(s, quote=True)
    locale = 'fr_FR' if lang == 'fr' else 'en_GB'
    more = 'Lire l’article' if lang == 'fr' else 'Read the post'
    return f"""<!DOCTYPE html>
<html lang="{lang}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)} | {e(NAME)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{e(url)}">
<meta property="og:type" content="article">
<meta property="og:site_name" content="{e(NAME)}">
<meta property="og:locale" content="{locale}">
<meta property="og:url" content="{e(url)}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:image" content="{e(img)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{e(title)}">
<meta name="twitter:description" content="{e(desc)}">
<meta name="twitter:image" content="{e(img)}">
<script>location.replace({json.dumps(target)})</script>
</head><body style="font:16px/1.5 system-ui,sans-serif;max-width:640px;margin:40px auto;padding:0 16px">
<h1 style="font-size:1.3em">{e(title)}</h1><p>{e(desc)}</p>
<p><a href="{e(target)}">{more} →</a></p>
</body></html>
"""


def main():
    for d in ('a', os.path.join('en', 'a')):
        full = os.path.join(ROOT, d)
        if os.path.isdir(full):
            shutil.rmtree(full)
        os.makedirs(full)
    n = 0
    for p in P:
        pid = str(p.get('id', ''))
        if not re.fullmatch(r'[A-Za-z0-9_-]+', pid):
            continue
        for lang, d in (('fr', 'a'), ('en', os.path.join('en', 'a'))):
            with open(os.path.join(ROOT, d, pid + '.html'), 'w', encoding='utf-8') as f:
                f.write(page(p, lang))
        n += 1
    print('pages', n)


if __name__ == '__main__':
    main()
