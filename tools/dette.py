#!/usr/bin/env python3
"""Dette publique de chaque pays (FMI, World Economic Outlook), pour la page « Dette » du site.
Indicateurs : GGXWDG_NGDP (dette brute des administrations publiques, % du PIB), NGDPD (PIB, milliards de dollars courants),
LP (population, millions), PPPGDP x PPPEX (PIB en monnaie nationale, milliards) pour la dette en monnaie locale (code de monnaie : tools/monnaies.json). Dette en milliards de dollars = % du PIB x PIB. Les valeurs sont celles de fin d'année ; la page
fait avancer le compteur entre la fin de l'année passée et la prévision de fin d'année en cours.
Écrit data/dette.json. Ne refait la requête que si le fichier a plus de 7 jours (ou avec --force). Tourne dans l'action « Entretien du site »."""
import json, os, sys, time, datetime, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'data', 'dette.json')
V = 3  # à augmenter quand le format du fichier change
if os.path.exists(OUT) and time.time() - os.path.getmtime(OUT) < 7 * 86400 and '--force' not in sys.argv:
    try:
        if json.load(open(OUT)).get('_v') == V:
            print('dette : à jour'); sys.exit(0)
    except ValueError:
        pass

ISO = json.load(open(os.path.join(ROOT, 'tools', 'iso3.json')))
Y0 = datetime.date.today().year - 2
YS = list(range(Y0, Y0 + 5))
BASE = 'https://www.imf.org/external/datamapper/api/v1/'

def get(ind):
    url = BASE + ind + '?periods=' + ','.join(map(str, YS))
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (pasdetatdame.org maintenance)', 'Accept': 'application/json'})
    d = json.load(urllib.request.urlopen(req, timeout=90))
    return d['values'][ind]

pct, gdp, pop = get('GGXWDG_NGDP'), get('NGDPD'), get('LP')
# PIB en monnaie nationale = PIB en parité de pouvoir d'achat (PPPGDP) x taux de conversion PPA (PPPEX, monnaie nationale par dollar international)
try:
    ppg, ppx = get('PPPGDP'), get('PPPEX')
    ngdp = {a: {y: ppg[a][y] * ppx[a][y] for y in ppg[a] if ppg[a].get(y) is not None and ppx.get(a, {}).get(y) is not None} for a in ppg if a in ppx}
except Exception as e:
    print('dette : pas de PIB en monnaie nationale', e); ngdp = {}
CUR = json.load(open(os.path.join(ROOT, 'tools', 'monnaies.json')))
out = {}
for a3, s in pct.items():
    a2 = ISO.get(a3)
    if not a2 or a3 not in gdp:
        continue
    row = []
    for y in YS:
        p, g = s.get(str(y)), gdp[a3].get(str(y))
        row.append(round(p / 100 * g, 3) if p is not None and g is not None else None)
    if sum(v is not None for v in row) < 2:
        continue
    pc = [round(s[str(y)], 1) if s.get(str(y)) is not None else None for y in YS]
    lp = next((pop.get(a3, {}).get(str(y)) for y in reversed(YS) if pop.get(a3, {}).get(str(y))), None)
    loc = [round(s[str(y)] / 100 * ngdp[a3][str(y)], 3) if s.get(str(y)) is not None and ngdp.get(a3, {}).get(str(y)) is not None else None for y in YS]
    out[a2] = {'d': row, 'p': pc, 'l': lp}
    out[a2]['g'] = [round(gdp[a3][str(y)], 3) if gdp[a3].get(str(y)) is not None else None for y in YS]
    cu = CUR.get(a2)
    if cu and cu != 'USD' and any(v is not None for v in loc):
        out[a2]['n'] = loc
        out[a2]['cu'] = cu
        out[a2]['ng'] = [round(ngdp[a3][str(y)], 3) if ngdp.get(a3, {}).get(str(y)) is not None else None for y in YS]
if len(out) < 120 or 'ch' not in out or 'us' not in out:
    sys.exit('dette : réponse inattendue du FMI (%d pays)' % len(out))
res = {'_v': V, '_source': 'FMI, World Economic Outlook (GGXWDG_NGDP, NGDPD, LP)', '_maj': datetime.date.today().isoformat(), 'y': YS, 'c': dict(sorted(out.items()))}
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(res, open(OUT, 'w'), ensure_ascii=False, separators=(',', ':'))
print('dette :', len(out), 'pays, années', YS[0], '-', YS[-1])
