#!/usr/bin/env python3
"""Ajoute à data/videos.json les nouvelles vidéos de la chaîne YouTube (flux RSS public de la chaîne).
Titre et description sont repris tels quels (champs t et d) ; les versions anglaises (te, de)
sont ajoutées ensuite (et, au besoin, tf / dfr : titre et description affichés sur le site en français). Si le titre ou la description change sur YouTube, le site suit : t et d sont mis à jour
et la vidéo est marquée "auto" pour que sa version anglaise soit refaite.
Tourne dans l'action GitHub « Vidéos YouTube »."""
import json, os, sys, urllib.request
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VJ = os.path.join(ROOT, 'data', 'videos.json')
CHANNEL_ID = 'UClOyNIo14BMlyhWLXZwN-Yg'
FEED = 'https://www.youtube.com/feeds/videos.xml?channel_id=' + CHANNEL_ID
NS = {'a': 'http://www.w3.org/2005/Atom', 'yt': 'http://www.youtube.com/xml/schemas/2015',
      'media': 'http://search.yahoo.com/mrss/'}

try:
    req = urllib.request.Request(FEED, headers={'User-Agent': 'pasdetatdame.org (maintenance)'})
    xml = urllib.request.urlopen(req, timeout=60).read()
    root = ET.fromstring(xml)
except Exception as e:
    print('flux YouTube illisible :', e)
    sys.exit(0)

D = json.load(open(VJ, encoding='utf-8'))
have = {v.get('id'): v for v in D.get('videos', [])}
new, upd = [], []
for e in root.findall('a:entry', NS):
    vid = (e.findtext('yt:videoId', '', NS) or '').strip()
    if len(vid) != 11:
        continue
    g = e.find('media:group', NS)
    title = (e.findtext('a:title', '', NS) or '').strip()
    desc = ((g.findtext('media:description', '', NS) if g is not None else '') or '').strip()
    pub = (e.findtext('a:published', '', NS) or '')[:10]
    if vid in have:
        v = have[vid]
        if title and (v.get('t') != title or (desc and v.get('d') != desc)):
            v['t'] = title
            if desc:
                v['d'] = desc
            v['auto'] = True
            upd.append(v)
        continue
    new.append({'id': vid, 'date': pub, 't': title, 'd': desc, 'auto': True})

if not new and not upd:
    print('vidéos : rien de nouveau')
    sys.exit(0)
D.setdefault('videos', []).extend(new)

# Langue de la vidéo d'après le préfixe du titre (« FR - » / « EN - ») et appariement des versions
# française et anglaise d'une même vidéo (publiées à 3 jours d'écart au plus, mêmes noms propres).
# Le site n'affiche alors que la version dans sa langue (décidé le 02.01.2027) ; une vidéo sans autre version reste sur les deux sites.
import re
from datetime import date
def lang(v):
    m = re.match(r'\s*(FR|EN)\s*[-–—:]\s', v.get('t', ''))
    return m.group(1).lower() if m else None
def names(v):
    return set(re.findall(r'\b[A-ZÀ-Ý][a-zà-ÿ]{2,}(?:\s+(?:von\s+)?[A-ZÀ-Ý][a-zà-ÿ]{2,})+', v.get('d', '')))
def day(v):
    try: return date.fromisoformat(v.get('date', ''))
    except Exception: return None
V = D['videos']
for v in V:
    l = lang(v)
    if l: v['l'] = l
for a in V:
    if a.get('l') != 'fr' or a.get('tw') or a.get('notw'): continue  # notw : vidéo à ne jamais associer
    for b in V:
        if b.get('l') != 'en' or b.get('tw') or b.get('notw'): continue
        da, db = day(a), day(b)
        if da and db and abs((da - db).days) <= 3 and len(names(a) & names(b)) >= 2:
            a['tw'], b['tw'] = b['id'], a['id']
            break
if upd:
    print('vidéos modifiées :', ', '.join(v['id'] + ' ' + v['t'] for v in upd))
with open(VJ, 'w', encoding='utf-8') as f:
    json.dump(D, f, ensure_ascii=False, indent=1)
if new:
    print('vidéos ajoutées :', ', '.join(v['id'] + ' ' + v['t'] for v in new))
