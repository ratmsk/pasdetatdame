"""Données du jeu « Devinez le gaspillage » : pour chaque article chiffré (champ w), le texte et les passages
à masquer (tous les montants), en français et en anglais. Appelé par build_pages.py ; écrit a/jeu.json.
Un article dont le texte masqué laisse encore deviner un montant est exclu du jeu."""
import re

NUM = r'(?:\d{1,3}(?:[ \u202f\u00a0.,’\']\d{3})+(?:[.,]\d+)?|\d+(?:[.,]\d+)?)'
WFR = r"(?:un|une|deux|trois|quatre|cinq|six|sept|huit|neuf|dix|onze|douze|quinze|vingt|trente|quarante|cinquante|soixante|cent|mille|plusieurs|quelques|des)"
WEN = r'(?:a(?=[\s\u202f\u00a0]+(?:million|billion|thousand|trillion|quarter|half))|half a|one|two|three|four|five|six|seven|eight|nine|ten|twelve|fifteen|twenty|thirty|forty|fifty|hundred|several|a few|tens of|hundreds of)'
SCALE = (r'(?:milliards?|millions?|crores?|lakhs?|milliers?|mrds?\.?|mds?\b|mio\.?|billions?|trillions?|bn\b|tn\b|m\b|k\b|'
         r'mille\b|thousand\b)')
CURW = (r'(?:€|\$|£|₽|¥|₹|₩|₦|euros?|dollars?|usd|eur|chf|gbp|aud|cad|nzd|rub|francs?|livres?|pounds?|sterling|'
        r'roubles?|rubles?|reais|réaux|real|ringgits?|pesos?|rands?|roupies?|rupees?|rupiahs?|yens?|yuans?|renminbi|wons?|'
        r'nairas?|shillings?|cedis?|kwachas?|dirhams?|dinars?|riyals?|livres? turques|lires?|liras?|zlotys?|forints?|'
        r'couronnes?|kronor|kroner|krona|leus?|lei|levs?|hryvnias?|bahts?|dongs?|pesos?|soles?|bolivianos?|guaranis?|'
        r'colones?|córdobas?|quetzales?|lempiras?|tālā|pa\'anga|vatu|kinas?|francs? cfa|fcfa|cfa|birrs?|ariarys?|'
        r'pulas?|meticais|kwanzas?|leones?|dalasis?|ouguiyas?|taka|kyats?|tugriks?|tengues?|soms?|manats?|laris?|drams?|'
        r'afghanis?|rials?|shekels?|piastres?)')
CURPRE = r'(?:€|£|₽|¥|₹|₩|₦|(?:a|ca|c|nz|us|r|hk|s|nt|fj|sbd|top|wst)?\$|chf|usd|eur|gbp|aud|cad|nzd|rs\.?)'
NB = r"(?![A-Za-zÀ-ÿ])"
SP = r'[\s\u202f\u00a0]*'
SPH = r'[\s\u202f\u00a0-]*'
NW = (r"(?:un|une|deux|trois|quatre|cinq|six|sept|huit|neuf|dix|onze|douze|treize|quinze|seize|vingt|trente|quarante|cinquante|soixante|"
      r"cent|cents|mille|demi|quarts?|dizaines|centaines|plusieurs|quelques|des|de|et|a|an|one|two|three|four|five|six|seven|eight|nine|ten|eleven|"
      r"twelve|thirteen|fifteen|twenty|thirty|forty|fifty|sixty|hundred|hundreds|half|quarter|quarters|several|tens|and|of|few|\d+(?:[.,]\d+)?)")

B = r"(?<![A-Za-zÀ-ÿ0-9])"
AMOUNT = re.compile(
    rf"{B}(?:(?:plus\s+d['’]|près\s+de\s+|environ\s+|about\s+|over\s+|more\s+than\s+|nearly\s+|almost\s+)?)"
    # « 1,4 milliard de reais », « 354 000 dollars », « 800 000 € »
    rf"(?:{NUM}{SPH}(?:{SCALE}(?:[\s-]+(?:de\s+|d['’]|of\s+)?{CURW}{NB})?|{CURW}{NB})"
    # « deux milliards », « a billion dollars »
    rf"|(?:{NW}[\s\u202f\u00a0-]+){{1,5}}(?:millions?|milliards?|billions?|trillions?|million|thousands?|mille){NB}(?:[\s-]+(?:de\s+|d['’]|of\s+)?{CURW}{NB})?"
    rf"|(?:{WFR}|{WEN}){SP}{SCALE}(?:\s+(?:de\s+|d['’]|of\s+)?{CURW}{NB})?"
    rf"|(?:millions?|milliards?|billions?|trillions?){NB}(?:\s+(?:de\s+|d['’]|of\s+)?{CURW}{NB})?)"
    rf"(?:\s+(?:us|américains|australiens|canadiens|néo-zélandais|fidjiens|zimbabwéens|namibiens|jamaïcains|sterling|suisses|cfa|"
    rf"de\s+singapour|de\s+hong\s+kong))?"
    # « $186 billion », « A$1.2bn », « CHF 12 million », « €3m »
    rf"|{B}{CURPRE}{SP}{NUM}(?:{SP}{SCALE})?"
    rf"|(?<=[€$£₽¥₹₩₦]){NUM}(?:{SP}{SCALE})?",
    re.I)
BEFORE = re.compile(rf'{B}({NUM})\s*(?:à|a|et|-|–|to|and)\s*$', re.I)
LEAK = re.compile(rf'(?<![A-Za-zÀ-ÿ])(?:millions?|milliards?|billions?|trillions?|bn)(?![A-Za-zÀ-ÿ])|\d[\d\s\u202f\u00a0.,]*{SP}(?:{SCALE}|{CURW}(?![A-Za-zÀ-ÿ]))|{B}{CURPRE}{SP}\d', re.I)


def body_end(t):
    """Le texte sans la ligne « Source » ni les liens (une adresse peut contenir un montant)."""
    m = re.search(r'\n\s*(?:Sources?\s*:|https?://)', t)
    return m.start() if m else len(t)


def spans(t):
    end = body_end(t)
    out = []
    for m in AMOUNT.finditer(t[:end]):
        s = m.group(0)
        if not re.search(r'\d', s) and not re.search(SCALE, s, re.I):
            continue  # « des euros » tout seul : rien à masquer
        if re.fullmatch(rf'{NUM}', s.strip()):
            continue
        a, b = m.start(), m.end()
        while b > a and t[b - 1] in ' \u202f\u00a0':
            b -= 1
        out.append([a, b])
    # les fourchettes : « de 2,5 à 3 milliards » → la première borne aussi
    for x, y in list(out):
        m = BEFORE.search(t[max(0, x - 40):x])
        if m:
            off = max(0, x - 40)
            out.append([off + m.start(1), off + m.end(1)])
    out.sort()
    return end, out


def apply(t, sp):
    r, last = [], 0
    for a, b in sorted(sp):
        if a < last:
            continue
        r.append(t[last:a]); r.append('█'); last = b
    r.append(t[last:])
    return ''.join(r)


def to_orig(sp, a, b):
    """Convertit une position du texte masqué en position du texte d'origine."""
    shift = 0
    for x, y in sorted(sp):
        mx = x - shift
        if mx >= b:
            break
        if mx < a:
            shift += (y - x) - 1
        else:
            return None
    return [a + shift, b + shift]


def masked(t):
    end, sp = spans(t)
    return apply(t[:end], sp).replace('█', '███')


def item(p, cur):
    out = {'id': p['id'], 'date': p['date'][:10], 'c': p.get('c'), 'w': p['w'], 'cur': cur}
    for k in ('mp', 'img', 'fl'):
        if p.get(k):
            out[k] = p[k]
    for lang, key in (('fr', 'text'), ('en', 'en')):
        t = p.get(key) or ''
        if not t:
            return None
        end, sp = spans(t)
        m = apply(t[:end], sp)
        if LEAK.search(m) or not sp:
            return None  # un montant resterait visible : article exclu du jeu
        out[lang] = t
        u = lambda i: len(t[:i].encode('utf-16-le')) // 2  # positions en unités UTF-16, comme en JavaScript
        out['m' + lang] = [u(end), [[u(a), u(b)] for a, b in sp]]
    return out
