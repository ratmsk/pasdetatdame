#!/usr/bin/env python3
"""Population de chaque pays (Banque mondiale, indicateur SP.POP.TOTL), pour le calcul « par habitant ».
Écrit data/pop.json : {"_source": ..., "_annee": ..., "ch": 9005582, ...} (codes ISO à deux lettres, en minuscules).
Ne refait la requête que si le fichier a plus de 90 jours. Tourne dans l'action GitHub « Entretien du site »."""
import json, os, sys, time, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'data', 'pop.json')

if os.path.exists(OUT) and time.time() - os.path.getmtime(OUT) < 90 * 86400 and '--force' not in sys.argv:
    try:
        if json.load(open(OUT)).get('_annee'):
            print('population : à jour'); sys.exit(0)
    except Exception:
        pass

URL = 'https://api.worldbank.org/v2/country/all/indicator/SP.POP.TOTL?format=json&per_page=20000&mrnev=1'
req = urllib.request.Request(URL, headers={'User-Agent': 'pasdetatdame.org (maintenance)'})
data = json.load(urllib.request.urlopen(req, timeout=60))
rows = data[1]
pop, years = {}, {}
for r in rows:
    cid = (r.get('country') or {}).get('id') or ''
    v = r.get('value')
    if len(cid) == 2 and cid.isalpha() and v:
        pop[cid.lower()] = int(v)
        years[cid.lower()] = r.get('date')
if len(pop) < 150 or 'ch' not in pop:
    sys.exit('population : réponse inattendue de la Banque mondiale')
y = max(set(years.values()), key=list(years.values()).count)
out = {'_source': 'Banque mondiale, SP.POP.TOTL', '_annee': y}
out.update(dict(sorted(pop.items())))
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(out, open(OUT, 'w'), ensure_ascii=False, indent=0)
print('population :', len(pop), 'pays, année', y)
