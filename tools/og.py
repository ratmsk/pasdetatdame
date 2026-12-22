"""Image de partage (1200 × 630) d'un article : titre, pays, date, montant et montant par habitant.
Appelé par build_pages.py ; écrit og/fr/<id>.png et og/en/<id>.png, seulement si le contenu a changé."""
import hashlib, json, os, re
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = os.path.join(ROOT, 'fonts')
W, H = 1200, 630
BG, INK, MUT, YEL, RED, DARK = (17, 17, 20), (243, 241, 232), (185, 185, 194), (255, 212, 0), (255, 59, 47), (17, 17, 20)
_fc = {}
VERSION = '3'


def font(w, s):
    k = (w, s)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(os.path.join(F, f'Inter-{w}.otf'), s)
    return _fc[k]


EMOJI = re.compile('[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200D\u2190-\u21FF\u2B00-\u2BFF]')


def clean(s):
    return re.sub(r'\s+', ' ', EMOJI.sub('', s or '')).strip(' :–-')


def wrap(d, text, f, width, maxl):
    words, lines, cur = text.split(' '), [], ''
    for w in words:
        t = (cur + ' ' + w).strip()
        if d.textlength(t, font=f) <= width:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
        if len(lines) == maxl:
            break
    if len(lines) < maxl and cur:
        lines.append(cur)
    used = ' '.join(lines)
    if len(used) < len(text.strip()):
        last = lines[-1]
        while last and d.textlength(last + '…', font=f) > width:
            last = last.rsplit(' ', 1)[0] if ' ' in last else last[:-1]
        lines[-1] = last.rstrip(' ,;:.') + '…'
    return lines


def mark(d, x, y):
    d.ellipse((x - 26, y - 26, x + 26, y + 26), fill=YEL, outline=INK, width=4)
    for dy, w in ((-8, 22), (0, 30), (8, 24)):
        d.line((x - 14, y + dy, x - 14 + w, y + dy), fill=DARK, width=5)
    d.polygon([(x + 18, y - 40), (x + 40, y - 18), (x + 14, y - 8)], fill=RED)


def render(path, lang, title, lead, meta, amount, head):
    key = hashlib.sha1(json.dumps([VERSION, lang, title, lead, meta, amount, head]).encode()).hexdigest()[:16]
    rel = os.path.relpath(path, ROOT)
    if os.path.exists(path) and INDEX.get(rel) == key:
        return False
    im = Image.new('RGB', (W, H), BG)
    d = ImageDraw.Draw(im)
    d.rectangle((0, H - 14, W, H), fill=YEL)
    mark(d, 106, 92)
    a, b, c = ("PAS D'", 'ÉTAT', " D'ÂME") if lang == 'fr' else ('NO ', 'STATE', ' OF MIND')
    fx, x = font('Black', 34), 150
    for part, col in ((a, INK), (b, YEL), (c, INK)):
        d.text((x, 74), part, font=fx, fill=col)
        x += d.textlength(part, font=fx)
    d.text((80, 150), meta.upper(), font=font('Bold', 24), fill=MUT)
    title = clean(title)
    for size in (84, 76, 68, 60, 52):
        ft = font('Black', size)
        tl = wrap(d, title, ft, W - 160, 2 if amount else 3)
        if not tl[-1].endswith('…') or size == 52:
            break
    y = 192
    for l in tl:
        d.text((80, y), l, font=ft, fill=INK)
        y += int(size * 1.12)
    room = (455 if amount else 530) - y
    lead = clean(lead)
    if lead and room > 46:
        fl = font('Medium', 30)
        for l in wrap(d, lead, fl, W - 160, max(1, room // 40)):
            d.text((80, y + 12), l, font=fl, fill=(214, 212, 204))
            y += 40
    if amount:
        fa = font('Black', 56)
        aw = d.textlength(amount, font=fa)
        d.rounded_rectangle((80, 478, 80 + aw + 48, 568), radius=18, fill=YEL)
        d.text((104, 488), amount, font=fa, fill=DARK)
        if head:
            fh = font('Bold', 28)
            hl = wrap(d, head, fh, W - 80 - (80 + aw + 48) - 36, 2)
            yy = 523 - len(hl) * 18
            for l in hl:
                d.text((80 + aw + 48 + 28, yy), l, font=fh, fill=INK)
                yy += 36
    fs = font('Bold', 24)
    site = 'pasdetatdame.org'
    d.text((W - 80 - d.textlength(site, font=fs), 586 - 30 if not amount else 74 + 6), site, font=fs, fill=MUT)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im.quantize(colors=64, method=Image.Quantize.MEDIANCUT).save(path, optimize=False)
    INDEX[rel] = key
    return True


IDX = os.path.join(ROOT, 'og', 'index.json')
try:
    INDEX = json.load(open(IDX))
except Exception:
    INDEX = {}


def save():
    os.makedirs(os.path.dirname(IDX), exist_ok=True)
    json.dump(dict(sorted(INDEX.items())), open(IDX, 'w'), indent=0)
