"""finish.py: the 2D pass. One grade for the whole film (grade.json), bloom, vignette, grain, big labels, the CCTV
look and fades, then ffmpeg.
  finish.py PROJECT              out/frames -> out/picture.mp4
  finish.py PROJECT --stills     out/stills/SHOT_NN.png -> out/look/SHOT_NN.png  (same look, for judging)
  finish.py PROJECT --from 3 --to 9   (seconds) only that part, -> out/part.mp4"""
import glob, json, math, os, random, re, subprocess, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1920, 1080, 30
F = '/System/Library/Fonts/Supplemental/'
BIG = F + 'DIN Condensed Bold.ttf'
MID = F + 'DIN Alternate Bold.ttf'
MONO = '/System/Library/Fonts/SFNSMono.ttf'
INK, PAPER, RED, GOLD = (22, 20, 18), (238, 232, 216), (214, 46, 30), (255, 196, 84)
_fonts = {}


def font(path, size):
    k = (path, int(size))
    if k not in _fonts:
        _fonts[k] = ImageFont.truetype(path, int(size))
    return _fonts[k]


def ease(u):
    u = max(0.0, min(1.0, u))
    return 1 - (1 - u) ** 3


# ------------------------------------------------------------ grade
def load_grade(project):
    g = json.load(open(os.path.join(HERE, '..', 'engine', 'grade.json')))
    p = os.path.join(project, 'grade.json')
    if os.path.exists(p):
        g.update(json.load(open(p)))
    return g


class Grade:
    def __init__(self, g):
        self.g = g
        x = np.linspace(0, 1, 1024)
        self.lut = []
        for c in range(3):
            v = np.clip((x * g['gain'][c]) ** (1 / g['gamma'][c]), 0, 1)
            v = v + g['lift'][c] * (1 - v) ** 2
            s = v * v * (3 - 2 * v)
            v = v * (1 - g['contrast']) + s * g['contrast']
            sh, hi = (1 - x) ** 3, x ** 2
            v = v + g['shadows'][c] * sh * (x > 0.004) * np.minimum(x * 20, 1) + g['highlights'][c] * hi
            self.lut.append((np.clip(v, 0, 1) * 255).astype(np.float32))
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) / math.sqrt(2)
        self.vig = (1 - g['vignette'] * np.clip((r - 0.35) / 0.65, 0, 1) ** 1.6)[..., None].astype(np.float32)
        rnd = np.random.default_rng(7)
        self.grain = [(rnd.standard_normal((H // 2, W // 2)).astype(np.float32) * g['grain']) for _ in range(8)]
        self.grain = [np.repeat(np.repeat(n, 2, 0), 2, 1)[..., None] for n in self.grain]

    def __call__(self, img, i):
        g = self.g
        a = np.asarray(img)
        idx = a.astype(np.uint16) * 4
        out = np.stack([self.lut[c][idx[..., c]] for c in range(3)], -1)
        lum = out @ np.array([0.2126, 0.7152, 0.0722], np.float32)
        out = lum[..., None] + (out - lum[..., None]) * g['saturation']
        np.clip(out, 0, 255, out=out)
        # bloom: what is brighter than the threshold, blurred small
        small = Image.fromarray(out.astype(np.uint8)).resize((W // 4, H // 4), Image.BILINEAR)
        s = np.asarray(small).astype(np.float32)
        br = np.clip((s.max(-1) - g['bloom_at']) / (255 - g['bloom_at']), 0, 1)[..., None]
        bright = Image.fromarray((s * br).astype(np.uint8))
        b1 = np.asarray(bright.filter(ImageFilter.GaussianBlur(5)).resize((W, H), Image.BILINEAR)).astype(np.float32)
        b2 = np.asarray(bright.filter(ImageFilter.GaussianBlur(22)).resize((W, H), Image.BILINEAR)).astype(np.float32)
        glow = (b1 * 0.6 + b2 * 0.9) * g['bloom']
        out = 255 - (255 - out) * (1 - np.clip(glow, 0, 255) / 255)
        out = out * self.vig + self.grain[i % 8] * (1.0 - lum[..., None] / 400)
        return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


# ------------------------------------------------------------ labels
def tw(f, t):
    return f.getlength(t)


def tracked(d, xy, text, f, fill, track=0):
    x, y = xy
    for ch in text:
        d.text((x, y), ch, font=f, fill=fill)
        x += f.getlength(ch) + track


def tracked_w(f, text, track):
    return sum(f.getlength(c) + track for c in text) - track


def paper(w, h, seed, col=PAPER):
    """a torn paper strip with a soft shadow"""
    r = random.Random(seed)
    pad = 34
    im = Image.new('RGBA', (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    pts = []
    for x in range(0, w + 1, 18):
        pts.append((pad + x, pad + r.uniform(-4, 3)))
    for y in range(0, h + 1, 11):
        pts.append((pad + w + r.uniform(-9, 9), pad + y))
    for x in range(w, -1, -18):
        pts.append((pad + x, pad + h + r.uniform(-3, 4)))
    for y in range(h, -1, -11):
        pts.append((pad + r.uniform(-9, 9), pad + y))
    sh = Image.new('L', im.size, 0)
    ImageDraw.Draw(sh).polygon([(x + 6, y + 10) for x, y in pts], fill=150)
    sh = sh.filter(ImageFilter.GaussianBlur(10))
    im.paste((0, 0, 0, 255), (0, 0), sh)
    ImageDraw.Draw(im).polygon(pts, fill=col + (255,))
    n = np.asarray(im).astype(np.int16)
    nz = np.random.default_rng(seed).integers(-9, 9, (im.height, im.width, 1))
    n[..., :3] += nz
    return Image.fromarray(np.clip(n, 0, 255).astype(np.uint8), 'RGBA'), pad


def put(base, layer, x, y, alpha=1.0, angle=0.0, scale=1.0):
    """layer centred on x, y"""
    if alpha <= 0:
        return
    if scale != 1.0:
        layer = layer.resize((max(1, int(layer.width * scale)), max(1, int(layer.height * scale))), Image.BICUBIC)
    if angle:
        layer = layer.rotate(angle, Image.BICUBIC, expand=True)
    if alpha < 1:
        layer = layer.copy()
        layer.putalpha(layer.getchannel('A').point(lambda v: int(v * alpha)))
    base.paste(layer, (int(x - layer.width / 2), int(y - layer.height / 2)), layer)


def strip(text, size, col=PAPER, ink=INK, seed=1, fpath=BIG, track=4, reveal=1.0):
    f = font(fpath, size)
    w = int(tracked_w(f, text, track) + size * 0.7)
    h = int(size * 1.08)
    im, pad = paper(w, h, seed, col)
    d = ImageDraw.Draw(im)
    n = int(math.ceil(len(text) * reveal))
    tracked(d, (pad + size * 0.35, pad + size * 0.17), text[:n], f, ink + (255,), track)
    return im, w


def soft_text(base, x, y, text, f, fill, alpha=1.0, track=0, center=True, shadow=14):
    """big type centred on x, y by the box of its glyphs, never outside the frame"""
    w = int(tracked_w(f, text, track))
    x0, y0, x1, y1 = f.getbbox('H0$')
    h = y1 - y0
    m = 70
    im = Image.new('RGBA', (w + m * 2, h + m * 2), (0, 0, 0, 0))
    sh = Image.new('L', im.size, 0)
    tracked(ImageDraw.Draw(sh), (m, m - y0), text, f, 255, track)
    sh = sh.filter(ImageFilter.GaussianBlur(shadow)).point(lambda v: min(255, int(v * 2.4)))
    im.paste((0, 0, 0, 255), (0, 0), sh)
    tracked(ImageDraw.Draw(im), (m, m - y0), text, f, fill + (255,), track)
    cx = x if center else x + w / 2
    cx = min(max(cx, w / 2 + 60), W - w / 2 - 60)
    y = min(max(y, h / 2 + 60), H - h / 2 - 60)
    put(base, im, cx, y, alpha)


def draw_label(img, L, t, seed):
    d = t - L['at']
    if d < 0 or t > L['until'] + 0.001:
        return
    k = ease(d / 0.28)
    a = min(1.0, d / 0.12)
    kind, text, sub = L['kind'], L['text'], L.get('sub', '')
    px, py = L.get('pos', [0.5, 0.5])
    x, y = px * W, py * H
    if kind == 'date':
        im, w = strip(text, 108, seed=seed, reveal=min(1.0, d / 0.45))
        x0 = 110 + w / 2
        put(img, im, x0 - (1 - k) * 90, H - 205, a, angle=1.2)
        if sub:
            im2, w2 = strip(sub, 56, col=RED, ink=(255, 244, 232), seed=seed + 1, reveal=min(1.0, max(0, d - 0.2) / 0.4))
            put(img, im2, 150 + w2 / 2 - (1 - k) * 140, H - 103, min(1.0, max(0, d - 0.15) / 0.15), angle=-0.8)
    elif kind in ('tag', 'pin'):
        size = 92 if kind == 'tag' else 116
        im, w = strip(text, size, seed=seed, reveal=min(1.0, d / 0.35))
        x = min(max(x, w / 2 + 50), W - w / 2 - 50)
        put(img, im, x, y + (1 - k) * 36, a, angle=-1.0)
        if sub:
            im2, w2 = strip(sub.upper(), 46, col=INK, ink=PAPER, seed=seed + 3, reveal=min(1.0, max(0, d - 0.15) / 0.35))
            put(img, im2, x, y + size * 0.93, min(1.0, max(0, d - 0.1) / 0.15), angle=0.6)
    elif kind == 'stamp':
        im, w = strip(text, 118, col=RED, ink=(255, 246, 236), seed=seed, track=6)
        put(img, im, W / 2, H - 170, a, angle=-1.6, scale=1.0 + 0.45 * (1 - ease(d / 0.16)))
        if sub:
            im2, w2 = strip(sub, 52, seed=seed + 2)
            put(img, im2, W / 2, H - 72, a, angle=0.8)
    elif kind == 'big':
        f = font(BIG, 270)
        soft_text(img, x, y - (1 - k) * 40, text, f, (255, 246, 230), a, track=4, shadow=22)
        if sub:
            im2, w2 = strip(sub.upper(), 56, col=RED, ink=(255, 246, 236), seed=seed)
            put(img, im2, x, y + 180, min(1.0, max(0, d - 0.15) / 0.15), angle=-1.0)
    elif kind == 'counter':
        u = ease(d / L.get('count', 1.5))
        n = int(round(L.get('start', 0) + (float(text) - L.get('start', 0)) * u))
        soft_text(img, x, y - 30, f"{n}{L.get('suffix', '')}", font(BIG, 250), (255, 246, 230), a, track=4, shadow=22)
        if sub:
            im2, w2 = strip(sub, 60, col=RED, ink=(255, 246, 236), seed=seed)
            put(img, im2, x, y + 112, a, angle=-0.8)
    elif kind == 'money':
        u = ease(d / L.get('count', 1.5))
        n = int(L['value'] * u)
        f = font(BIG, 230)
        full = text
        shown = full if u >= 0.999 else f"{re.match(r'[^0-9]*', full).group(0)}{n:,}"
        soft_text(img, x, y, shown, f, GOLD, a, track=4, shadow=26)
        if sub:
            im2, w2 = strip(sub.upper(), 50, seed=seed)
            put(img, im2, x, y + 150, min(1.0, max(0, d - 0.3) / 0.2), angle=-0.8)
    elif kind == 'card':
        # an evidence card: heading in text, one line per '|' in sub
        lines = [s for s in sub.split('|') if s]
        hf, lf = font(BIG, 86), font(MID, 44)
        w = int(max([tracked_w(hf, text, 4)] + [tw(lf, s) for s in lines]) + 90)
        h = 150 + 62 * len(lines)
        im, pad = paper(w, h, seed)
        dr = ImageDraw.Draw(im)
        dr.rectangle((pad + 40, pad + 30, pad + 190, pad + 42), fill=RED + (255,))
        tracked(dr, (pad + 40, pad + 54), text, hf, INK + (255,), 4)
        for n, line in enumerate(lines):
            if d > 0.25 + 0.2 * n:
                dr.text((pad + 42, pad + 150 + 62 * n), line, font=lf, fill=INK + (255,))
        x = min(max(x, w / 2 + 60), W - w / 2 - 60)
        y = min(max(y, h / 2 + 60), H - h / 2 - 60)
        put(img, im, x, y + (1 - k) * 60, a, angle=-2.2)
    elif kind == 'title':
        dim = Image.new('RGBA', (W, H), (0, 0, 0, int(95 * min(1, d / 0.4))))
        img.paste(dim, (0, 0), dim)
        soft_text(img, W / 2, H * 0.44 + (1 - k) * 30, text, font(BIG, 190), (255, 246, 230), a, track=6, shadow=24)
        if sub:
            im2, w2 = strip(sub.upper(), 62, col=RED, ink=(255, 246, 236), seed=seed)
            put(img, im2, W / 2, H * 0.44 + 150, min(1.0, max(0, d - 0.25) / 0.2), angle=-0.8)


# ------------------------------------------------------------ effects
def cctv(img, name, t, clock='', note=''):
    """clock: 'DD/MM/YYYY  HH:MM' as the story has it; note: a red line bottom right"""
    a = np.asarray(img).astype(np.float32)
    lum = a @ np.array([0.3, 0.6, 0.1], np.float32)
    g = np.stack([lum * 0.72, lum * 1.02, lum * 0.93], -1) * 1.12 + 6
    g[::4] *= 0.66; g[1::4] *= 0.82
    bar = int((t * 420) % (H + 200)) - 100
    g[max(0, bar):max(0, min(H, bar + 90))] += 16
    rnd = np.random.default_rng(int(t * FPS))
    g += np.repeat(np.repeat(rnd.standard_normal((H // 3, W // 3)).astype(np.float32) * 9, 3, 0), 3, 1)[..., None]
    jit = 3 if int(t * FPS) % 23 < 2 else 0
    img = Image.fromarray(np.clip(np.roll(g, jit, 1), 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    f = font(MONO, 46)
    for pts in (((60, 140), (60, 60), (140, 60)), ((W - 140, 60), (W - 60, 60), (W - 60, 140)),
                ((60, H - 140), (60, H - 60), (140, H - 60)), ((W - 140, H - 60), (W - 60, H - 60), (W - 60, H - 140))):
        d.line(pts, fill=(235, 245, 240), width=5)
    d.text((100, 90), name, font=f, fill=(240, 250, 245))
    if int(t * 2) % 2 == 0:
        d.ellipse((W - 330, 102, W - 298, 134), fill=(235, 40, 30))
    d.text((W - 280, 92), 'LIVE', font=f, fill=(240, 250, 245))
    if clock:
        d.text((100, H - 140), f'{clock}:{2 + int(t):02d}', font=f, fill=(240, 250, 245))
    if note:
        d.text((W - 100 - f.getlength(note), H - 140), note, font=f, fill=(255, 90, 70))
    return img


def compose(img, meta, t, grade, i):
    """img: a raw rendered frame. t: seconds into the shot"""
    if img.size != (W, H):
        img = img.resize((W, H), Image.LANCZOS)
    img = grade(img.convert('RGB'), i)
    fx = meta.get('fx') or {}
    if 'cctv' in fx:
        img = cctv(img, fx['cctv'], t, fx.get('cctv_time', ''), fx.get('cctv_note', ''))
    for n, L in enumerate(meta['labels']):
        draw_label(img, L, t, seed=len(L['text']) * 7 + n)
    dur = meta['t1'] - meta['t0']
    k = 1.0
    if fx.get('fade_in'):
        k = min(k, 0.25 + 0.75 * t / fx['fade_in'])
    if fx.get('fade_out'):
        k = min(k, (dur - t) / fx['fade_out'])
    if k < 1:
        img = img.point(lambda v: int(v * max(0, k)))
    return img


def metas(project):
    m = [json.load(open(p)) for p in glob.glob(os.path.join(project, 'out', 'meta', '*.json'))]
    return sorted(m, key=lambda x: x['t0'])


def main():
    a = sys.argv[1:]
    project = os.path.abspath(a[0])
    grade = Grade(load_grade(project))
    ms = metas(project)
    if '--stills' in a:
        out = os.path.join(project, 'out', 'look'); os.makedirs(out, exist_ok=True)
        by = {m['id']: m for m in ms}
        for p in sorted(glob.glob(os.path.join(project, 'out', 'stills', '*.png'))):
            sid, u = os.path.basename(p)[:-4].rsplit('_', 1)
            q = os.path.join(out, os.path.basename(p))
            if sid not in by or (os.path.exists(q) and os.path.getmtime(q) > os.path.getmtime(p) and '--all' not in a):
                continue
            m = by[sid]
            compose(Image.open(p), m, (m['t1'] - m['t0']) * int(u) / 100, grade, 0).save(q)
        print('looks in', out)
        return
    lo = float(a[a.index('--from') + 1]) if '--from' in a else 0.0
    hi = float(a[a.index('--to') + 1]) if '--to' in a else 1e9
    out = os.path.join(project, 'out', 'part.mp4' if ('--from' in a or '--to' in a) else 'picture.mp4')
    missing = []
    for m in ms:
        for i in range(m['n']):
            p = os.path.join(project, 'out', 'frames', m['id'], f'f{i + 1:04d}.png')
            if lo <= m['t0'] + i / FPS < hi and not os.path.exists(p):
                missing.append(p)
    if missing:
        raise SystemExit(f'{len(missing)} frames are not rendered yet, first: {missing[0]}')
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                           '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'slow', '-crf', '17',
                           '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    total = 0
    for m in ms:
        for i in range(round((m['t1'] - m['t0']) * FPS)):
            t = m['t0'] + i / FPS
            if not lo <= t < hi:
                continue
            p = os.path.join(project, 'out', 'frames', m['id'], f'f{min(i, m["n"] - 1) + 1:04d}.png')
            ff.stdin.write(compose(Image.open(p), m, i / FPS, grade, total).tobytes())
            total += 1
        print('finished', m['id'], flush=True)
    ff.stdin.close()
    if ff.wait():
        raise SystemExit('ffmpeg failed')
    print(total, 'frames ->', out)


main()
