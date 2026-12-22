import re, json, collections
L = 'a-zà-ÿœæāēīōū'
# token "=x" : mot entier (pluriel en s accepté) ; sinon préfixe
TH = [
 ('sante', 'Santé', 'Health', "hôpita|hospital|santé|health|médic|medic|soins|clinique|clinic|vaccin|covid|patient|infirmi|nurse|pharma|ehpad|maternité|urgences"),
 ('transports', 'Transports', 'Transport', "=train|rail|ferrovi|=tram|=métro|=metro|=bus|autobus|=route|=road|autoroute|motorway|highway|=pont|bridge|tunnel|aéroport|airport|avion|aircraft|airline|aérien|vélo|cycl|ferry|ferries|=gare|parking|transport|traffic|ralentisseur|speed|navette|=port|harbour|maserati|véhicule|vehicle"),
 ('informatique', 'Informatique', 'IT & digital', "informatique|logiciel|software|numérique|digital|application mobile|=appli|=app|site web|site internet|website|=cloud|ordinateur|computer|intelligence artificielle|artificial intelligence|cyber|données|database|payroll|biométri|biometric|plateforme|platform"),
 ('defense', 'Défense', 'Defence', "armée|=army|=armies|militaire|military|défense|defence|defense|armement|weapon|soldat|soldier|sous-marin|submarine|frégate|frigate|caserne|barracks|munition|=navy|bundeswehr|=drone"),
 ('energie', 'Énergie', 'Energy', "énergi|energy|électricité|electricity|nucléaire|nuclear|éolien|wind farm|solaire|=solar|hydrogène|hydrogen|=gaz|=gas|pétrol|barrage|=dam|centrale|power plant|carburant|=fuel|hydroélectr|hydroelectr"),
 ('logement', 'Logement', 'Housing', "logement|housing|immobili|=loyer|=hlm|kāinga|habitation"),
 ('education', 'Éducation', 'Education', "=école|school|enseign|teacher|éducation|education|universit|étudiant|student|lycée|=collège|élève|=pupil|apprenti|scolaire"),
 ('social', 'Aides sociales', 'Welfare', "allocation|aide sociale|welfare|chômage|unemploy|retraite|pension|prestation|=benefit|minima sociaux|subvention|subsid"),
 ('etat', "Train de vie de l'État", 'Running the state', "consultant|cabinet de conseil|consulting|=frais|expenses|déplacement|=travel|=voyage|=trip|=fête|=party|=parties|réception|reception|communicant|communications staff|=logo|rebrand|indemnit|allowance|fonctionnaire|civil servant|=député|cérémonie|ceremony|=bureau|=bureaux"),
 ('culture', 'Culture et sport', 'Culture & sport', "stade|stadium|=sport|olympi|=jeux|=games|musée|museum|festival|théâtre|theatre|piscine|=pool|concert|=culture|culturel|cultural|fresque|=mural|sculpture|patinoire|bibliothèque|library|cinéma|=film"),
 ('environnement', 'Environnement', 'Environment', "climat|climate|environnement|environment|=eau|=water|wastewater|déchet|recycl|biodiversit|pollution|assainissement|sewage|forêt|forest|carbone|carbon|émission|emission|plastique|plastic"),
 ('securite', 'Police et justice', 'Police & justice', "police|policier|prison|justice|tribunal|pompier|gendarmerie|douane|customs|frontière|=border|migrant|immigr|criminal|criminel"),
]


def tok(x):
    return x[1:] + '(?:s|x)?(?![' + L + '])' if x.startswith('=') else x


RX = [(k, re.compile('(?<![' + L + '])(?:' + '|'.join(tok(x) for x in p.split('|')) + ')', re.I)) for k, _, _, p in TH]


def themes(p):
    if isinstance(p.get('thx'), list):  # thème fixé à la main (prioritaire sur le classement automatique)
        return p['thx']
    t = ((p.get('text') or '') + '\n' + (p.get('en') or '')).lower()
    t = re.sub(r'https?://\S+', '', t)
    c = [(len(r.findall(t)), i, k) for i, (k, r) in enumerate(RX)]
    c = [x for x in c if x[0] > 0]
    c.sort(key=lambda x: (-x[0], x[1]))
    if p.get('cat') != 'actualite' or not c:
        return []
    return [c[0][2]] + ([c[1][2]] if len(c) > 1 and c[1][0] >= 2 else [])


if __name__ == "__main__":
    P = json.load(open('/home/claude/pasdetatdame/posts.json'))
    cnt = collections.Counter(); none = 0
    for p in P:
        th = themes(p); cnt.update(th); none += not th
    print(cnt, none)
    import random; random.seed(3)
    for p in random.sample(P, 30): print(themes(p), '|', p['text'][:95].replace('\n', ' '))
