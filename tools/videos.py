#!/usr/bin/env python3
"""Ajoute à data/videos.json les nouvelles vidéos de la chaîne YouTube (flux RSS public de la chaîne).
Titre et description sont repris tels quels (champs t et d) ; les versions anglaises (te, de)
sont ajoutées ensuite par la tâche quotidienne du site. Les vidéos déjà présentes ne sont jamais modifiées.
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
have = {v.get('id') for v in D.get('videos', [])}
new = []
for e in root.findall('a:entry', NS):
    vid = (e.findtext('yt:videoId', '', NS) or '').strip()
    if len(vid) != 11 or vid in have:
        continue
    g = e.find('media:group', NS)
    title = (e.findtext('a:title', '', NS) or '').strip()
    desc = ((g.findtext('media:description', '', NS) if g is not None else '') or '').strip()
    pub = (e.findtext('a:published', '', NS) or '')[:10]
    new.append({'id': vid, 'date': pub, 't': title, 'd': desc, 'auto': True})

if not new:
    print('vidéos : rien de nouveau')
    sys.exit(0)
D.setdefault('videos', []).extend(new)
with open(VJ, 'w', encoding='utf-8') as f:
    json.dump(D, f, ensure_ascii=False, indent=1)
print('vidéos ajoutées :', ', '.join(v['id'] + ' ' + v['t'] for v in new))
