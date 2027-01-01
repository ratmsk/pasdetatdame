#!/usr/bin/env python3
"""Copie sur le site les photos des articles qui viennent encore d'Unsplash :
img/<photo>.jpg (1200 px de large) et img/s/<photo>.jpg (800 px, pour les cartes),
puis fait pointer posts.json sur https://pasdetatdame.org/img/<photo>.jpg.
Tourne dans l'action GitHub « Entretien du site » (le serveur de Claude n'a pas accès à Unsplash)."""
import io, json, os, re, sys, time, urllib.request
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = 'https://pasdetatdame.org'
PJ = os.path.join(ROOT, 'posts.json')
P = json.load(open(PJ, encoding='utf-8'))
os.makedirs(os.path.join(ROOT, 'img', 's'), exist_ok=True)


def get(url):
    for i in range(3):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'pasdetatdame.org (maintenance)'})
            b = urllib.request.urlopen(req, timeout=60).read()
            Image.open(io.BytesIO(b)).verify()
            return b
        except Exception as e:
            err = e
            time.sleep(3)
    print('  échec', url, err)
    return None


def size(url, w):
    u = re.sub(r'([?&])w=\d+', r'\1w=%d' % w, url)
    u = re.sub(r'([?&])q=\d+', r'\1q=75', u)
    if 'w=' not in u:
        u += ('&' if '?' in u else '?') + 'w=%d' % w
    return u


done, fail, changed = 0, 0, False

# Posts X dont l'image a été téléversée dans Buffer (adresse buffer-media-uploads) :
# data/img-map.json donne l'adresse Unsplash d'origine (id du post -> adresse).
MAP = os.path.join(ROOT, 'data', 'img-map.json')
if os.path.exists(MAP):
    M = json.load(open(MAP, encoding='utf-8'))
    for p in P:
        u = M.get(p.get('id'))
        if u:
            m = re.match(r'https://images\.unsplash\.com/(photo-[A-Za-z0-9_-]+)', u)
            if m and p.get('img') != f'{SITE}/img/{m.group(1)}.jpg' and p.get('img') != u:
                p['img'] = u
                changed = True
for p in P:
    img = p.get('img') or ''
    m = re.match(r'https://images\.unsplash\.com/(photo-[A-Za-z0-9_-]+)', img)
    if not m:
        continue
    name = m.group(1)
    big = os.path.join(ROOT, 'img', name + '.jpg')
    small = os.path.join(ROOT, 'img', 's', name + '.jpg')
    if not os.path.exists(big):
        b = get(size(img, 1200))
        if not b:
            fail += 1
            continue
        open(big, 'wb').write(b)
    if not os.path.exists(small):
        b = get(size(img, 800))
        if b:
            open(small, 'wb').write(b)
        else:
            Image.open(big).convert('RGB').resize((800, round(800 * Image.open(big).height / Image.open(big).width))).save(small, quality=75)
    p['img'] = f'{SITE}/img/{name}.jpg'
    done += 1
    changed = True

if changed:
    with open(PJ, 'w', encoding='utf-8') as f:
        json.dump(P, f, ensure_ascii=False, separators=(',', ':'))
print(f'photos : {done} articles repointés, {fail} échecs')
