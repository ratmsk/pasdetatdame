#!/usr/bin/env python3
"""Vérification hebdomadaire des liens vers les sources (texte FR, EN et réponses de quiz).
- Lien qui répond : rien à faire.
- Lien mort (404, 410, domaine introuvable, deux essais) : remplacé par sa copie archivée
  sur web.archive.org quand elle existe, sinon signalé.
- Réponse ambiguë (403, 429, 5xx, délai dépassé : souvent un site qui bloque les robots) : laissé tel quel.
Rapport : data/sources.json. Tourne dans l'action GitHub « Entretien du site »."""
import json, os, re, socket, time, datetime, urllib.request, urllib.error, urllib.parse
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PJ = os.path.join(ROOT, 'posts.json')
OUT = os.path.join(ROOT, 'data', 'sources.json')
P = json.load(open(PJ, encoding='utf-8'))
FIELDS = ('text', 'en', 'answer', 'aen')
URL_RE = re.compile(r'https?://[^\s<>"]+')
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36'


def clean(u):
    return u.rstrip('.,;:)!?»”\'"')


urls = {}
for p in P:
    for f in FIELDS:
        for m in URL_RE.finditer(p.get(f) or ''):
            u = clean(m.group(0))
            if 'web.archive.org/' in u or 'pasdetatdame.org' in u:
                continue
            urls.setdefault(u, set()).add(p['id'])


def status(u):
    try:
        return _status(u)
    except Exception:
        return 'err'


def _status(u):
    u = urllib.parse.quote(u, safe=":/?&=%#+,;@!$'()*~[]")  # adresses avec accents ou symboles
    for meth in ('HEAD', 'GET'):
        try:
            req = urllib.request.Request(u, method=meth, headers={'User-Agent': UA, 'Accept': '*/*', 'Accept-Language': 'fr,en;q=0.8'})
            with urllib.request.urlopen(req, timeout=25) as r:
                return r.status
        except urllib.error.HTTPError as e:
            if meth == 'HEAD' and e.code in (403, 404, 405, 400, 501):
                continue  # certains serveurs refusent HEAD : on réessaie en GET
            return e.code
        except (urllib.error.URLError, socket.timeout, ConnectionError, OSError) as e:
            reason = getattr(e, 'reason', e)
            if isinstance(reason, socket.gaierror):
                return 'dns'
            if meth == 'HEAD':
                continue
            return 'err'
    return 'err'


def check(u):
    s = status(u)
    if s in (404, 410, 'dns'):
        time.sleep(5)
        s = status(u)  # deuxième essai avant de déclarer mort
    return u, s


def archive(u):
    try:
        q = 'https://archive.org/wayback/available?url=' + urllib.parse.quote(u, safe='')
        d = json.load(urllib.request.urlopen(urllib.request.Request(q, headers={'User-Agent': UA}), timeout=40))
        s = (d.get('archived_snapshots') or {}).get('closest') or {}
        if s.get('available') and str(s.get('status', '200')).startswith('2'):
            return s['url'].replace('http://', 'https://', 1)
    except Exception:
        pass
    return None


with ThreadPoolExecutor(12) as ex:
    res = dict(ex.map(check, sorted(urls)))

dead = [u for u, s in res.items() if s in (404, 410, 'dns')]
unsure = [u for u, s in res.items() if not (isinstance(s, int) and s < 400) and u not in dead]
fixed, left = [], []
for u in dead:
    a = archive(u)
    ids = sorted(urls[u])
    if a:
        for p in P:
            if p['id'] in urls[u]:
                for f in FIELDS:
                    if p.get(f) and u in p[f]:
                        p[f] = re.sub(re.escape(u) + r'(?![A-Za-z0-9/_\-%?=&#~+])', a, p[f])
        fixed.append({'url': u, 'archive': a, 'articles': ids, 'statut': res[u]})
    else:
        left.append({'url': u, 'articles': ids, 'statut': res[u]})

if fixed:
    with open(PJ, 'w', encoding='utf-8') as f:
        json.dump(P, f, ensure_ascii=False, separators=(',', ':'))
os.makedirs(os.path.dirname(OUT), exist_ok=True)
rep = {'date': datetime.date.today().isoformat(), 'liens': len(urls), 'ok': len(urls) - len(dead) - len(unsure),
       'incertains': len(unsure), 'remplaces': fixed, 'morts_sans_archive': left}
json.dump(rep, open(OUT, 'w'), ensure_ascii=False, indent=1)
print(f"sources : {len(urls)} liens, {rep['ok']} ok, {len(unsure)} incertains, {len(fixed)} remplacés par une archive, {len(left)} morts sans archive")
