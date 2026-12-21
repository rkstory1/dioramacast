"""sound.py PROJECT -> out/mix.wav   music bed, ambiences, effects and the voice, all made on this Mac (no audio files
are shipped), mastered to -14 LUFS.
project.json:
  "beds": [{"name": "rain", "from": "under one", "to": "they break", "db": -30}]   ambiences (rain, room, tunnel, road, city)
  "sfx":  [{"at": "they break", "name": "crash", "db": -8, "off": 0}]             one effect on a spoken cue
  "music": [{"from": 0, "mood": "dark"}, {"from": "then comes", "mood": "drive"}]  moods: dark, pulse, drive, end
  "music_lufs": -28
A soft whoosh is added on every shot cut and a low thud under every label, from out/meta (turn off: "auto": false)."""
import json, os, re, subprocess, sys, wave
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'engine'))
SR = 48000


def norm(s):
    return re.sub(r'[^a-z0-9]', '', s.lower())


def word_time(words, cue):     # the same cue rules as engine/dc.py
    if isinstance(cue, (int, float)):
        return float(cue)
    off = 0.0
    m = re.match(r'^(.*?)([+-]\d+(\.\d+)?)$', cue)
    if m:
        cue, off = m.group(1), float(m.group(2))
    nth = 1
    if '#' in cue:
        cue, n = cue.split('#'); nth = int(n)
    q = [norm(x) for x in cue.split()]
    seen = 0
    for i in range(len(words) - len(q) + 1):
        if all(norm(words[i + k]['w']) == x for k, x in enumerate(q)):
            seen += 1
            if seen == nth:
                return words[i]['s'] + off
    raise SystemExit(f'cue not found in the voice: {cue!r}')


# ------------------------------------------------------------ building blocks
def t_(d):
    return np.arange(int(d * SR)) / SR


def noise(n, seed):
    return np.random.default_rng(seed).standard_normal(n)


def band(x, lo, hi):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    g = 1 / (1 + (lo / np.maximum(f, 1)) ** 4) / (1 + (f / hi) ** 4)
    return np.fft.irfft(X * g, len(x))


def env(t, a, d):
    return np.minimum(1, t / a) * np.exp(-np.maximum(0, t - a) / d)


def unit(x):
    return x / (np.abs(x).max() + 1e-9)


def verb(x, secs=1.6, mix=0.3, seed=9, tone=4000):
    n = int(secs * SR)
    ir = band(noise(n, seed) * np.exp(-np.arange(n) / (secs * SR / 5)), 150, tone)
    L = len(x) + n
    y = np.fft.irfft(np.fft.rfft(x, L) * np.fft.rfft(ir, L), L)
    y = unit(y) * np.abs(x).max()
    out = np.zeros(L); out[:len(x)] = x * (1 - mix); out += y * mix
    return out


# ------------------------------------------------------------ effects (each returns a mono array, peak 1)
def whoosh(seed=1):
    t = t_(0.6); u = t / t[-1]
    x = band(noise(len(t), seed), 300, 2500) * (1 - u) + band(noise(len(t), seed + 1), 1500, 9000) * u
    return unit(x * np.sin(np.pi * u) ** 3)


def thud(seed=2):
    t = t_(1.2)
    x = np.sin(2 * np.pi * np.cumsum(42 + 60 * np.exp(-t / 0.05)) / SR) * env(t, 0.003, 0.3)
    x += band(noise(len(t), seed), 60, 500) * env(t, 0.002, 0.06) * 0.5
    return unit(verb(x, 1.4, 0.25))


def boom(seed=3):
    t = t_(3.2)
    x = np.sin(2 * np.pi * np.cumsum(30 + 70 * np.exp(-t / 0.12)) / SR) * env(t, 0.004, 0.9)
    x += unit(band(noise(len(t), seed), 30, 260)) * env(t, 0.01, 0.6) * 0.6
    return unit(verb(x, 2.4, 0.35))


def crash(seed=4):
    t = t_(1.8); r = np.random.default_rng(seed)
    x = unit(band(noise(len(t), seed), 80, 6000)) * env(t, 0.003, 0.22)
    for i in range(70):       # stones coming down
        at = int(r.uniform(0.03, 1.1) * SR); d = t_(r.uniform(0.02, 0.09))
        g = unit(band(noise(len(d), seed + i + 1), r.uniform(200, 1500), r.uniform(2500, 7000))) * env(d, 0.001, 0.015)
        x[at:at + len(g)] += g[:len(x) - at] * r.uniform(0.15, 0.6) * np.exp(-at / SR / 0.6)
    b = boom(seed + 9)
    n = max(len(x), len(b)); y = np.zeros(n); y[:len(x)] += x; y[:len(b)] += b * 0.8
    return unit(verb(y, 2.0, 0.25))


def dig(seed=5):
    out = np.zeros(int(2.6 * SR)); r = np.random.default_rng(seed)
    for k in range(3):
        d = t_(0.45); at = int((0.05 + k * 0.8 + r.uniform(0, 0.04)) * SR)
        hit = unit(band(noise(len(d), seed + k), 150, 2200)) * env(d, 0.002, 0.05) + np.sin(2 * np.pi * 95 * d) * env(d, 0.002, 0.05)
        grit = unit(band(noise(len(d), seed + k + 9), 1500, 7000)) * env(d, 0.08, 0.12) * 0.25
        out[at:at + len(d)] += (hit + grit)[:len(out) - at]
    return unit(verb(out, 0.5, 0.25, tone=2500))


def rustle(seed=6):
    out = np.zeros(int(1.4 * SR)); r = np.random.default_rng(seed)
    for i in range(45):
        d = t_(r.uniform(0.01, 0.05)); at = int(r.uniform(0, 1.25) * SR)
        out[at:at + len(d)] += (unit(band(noise(len(d), seed + i), 2000, 9000)) * np.sin(np.pi * d / d[-1]) * r.uniform(0.2, 1))[:len(out) - at]
    return unit(out)


def click(seed=7):
    out = np.zeros(int(0.9 * SR))
    for k, (at, f) in enumerate(((0.0, 2400), (0.13, 1500), (0.2, 900))):
        d = t_(0.2); i = int(at * SR)
        out[i:i + len(d)] += (np.sin(2 * np.pi * f * d) * env(d, 0.001, 0.012) + unit(band(noise(len(d), seed + k), 1000, 7000)) * env(d, 0.0005, 0.006))[:len(out) - i]
    return unit(verb(out, 1.2, 0.35))


def clang(seed=8):
    t = t_(2.2); x = np.zeros(len(t))
    for f, a, d in ((211, 1, 0.8), (547, 0.6, 0.6), (892, 0.4, 0.45), (1433, 0.3, 0.3), (2310, 0.2, 0.2)):
        x += np.sin(2 * np.pi * f * t) * a * env(t, 0.002, d)
    return unit(verb(x + unit(band(noise(len(t), seed), 500, 5000)) * env(t, 0.001, 0.02), 1.8, 0.35))


def tick(seed=9):
    out = np.zeros(int(2.0 * SR))
    for k in range(4):
        d = t_(0.05); i = int(k * 0.5 * SR)
        out[i:i + len(d)] += unit(band(noise(len(d), seed + k), 3000, 9000)) * env(d, 0.0005, 0.007) * (1 if k % 2 == 0 else 0.6)
    return unit(out)


def count(seed=10):
    """the rattle of a number climbing, then a low stop"""
    out = np.zeros(int(2.4 * SR)); at = 0.0; k = 0
    while at < 1.5:
        d = t_(0.03); i = int(at * SR)
        out[i:i + len(d)] += np.sin(2 * np.pi * (1500 + at * 500) * d) * env(d, 0.0008, 0.006) * 0.5
        at += 0.04 + at * 0.02; k += 1
    b = thud(); i = int(1.55 * SR); out[i:i + len(b)] += b[:len(out) - i]
    return unit(out)


def siren(seed=11):
    t = t_(3.0)
    f = 650 + 300 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.7 * t))
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.3 * np.sin(4 * np.pi * np.cumsum(f) / SR)
    x = band(x, 400, 2500) * np.minimum(1, t / 0.4) * np.minimum(1, (t[-1] - t) / 1.0)
    return unit(verb(x, 2.5, 0.5))


def engine(seed=12):
    t = t_(3.2)
    f = 48 + 3 * np.sin(2 * np.pi * 0.4 * t)
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = sum(np.sin(ph * h + h) / h for h in range(1, 14)) * (1 + 0.3 * np.sin(ph * 0.5))
    x = band(x + noise(len(t), seed) * 0.5, 40, 900)
    return unit(x * np.minimum(1, t / 0.5) * np.minimum(1, (t[-1] - t) / 0.8))


def riser(seed=13):
    t = t_(2.0); u = t / t[-1]
    x = unit(band(noise(len(t), seed), 400, 7000)) * u ** 3 + np.sin(2 * np.pi * np.cumsum(120 + 400 * u ** 2) / SR) * u ** 3 * 0.5
    x[-int(0.01 * SR):] *= np.linspace(1, 0, int(0.01 * SR))
    return unit(x)


FX = dict(whoosh=whoosh, thud=thud, boom=boom, crash=crash, dig=dig, rustle=rustle, click=click, clang=clang, tick=tick,
          count=count, siren=siren, engine=engine, riser=riser)


# ------------------------------------------------------------ ambiences
def bed(name, d, seed=21):
    n = int(d * SR); t = np.arange(n) / SR; r = np.random.default_rng(seed)
    if name == 'rain':
        x = unit(band(noise(n, seed), 900, 9000)) * 0.6 + unit(band(noise(n, seed + 1), 150, 900)) * 0.25
        for i in range(int(d * 90)):
            L = t_(0.012); at = int(r.uniform(0, max(0.1, d - 0.02)) * SR)
            x[at:at + len(L)] += (np.sin(2 * np.pi * r.uniform(1800, 5500) * L) * env(L, 0.0005, 0.003) * r.uniform(0.1, 0.5))[:n - at]
    elif name == 'tunnel':
        x = unit(band(noise(n, seed), 30, 220)) * 0.7
        for i in range(int(d * 0.8) + 1):
            L = t_(0.25); at = int(r.uniform(0, max(0.1, d - 0.3)) * SR); f = r.uniform(700, 1500)
            drop = verb(np.sin(2 * np.pi * np.cumsum(f * (1 + L * 1.5)) / SR) * env(L, 0.001, 0.03), 1.4, 0.55)
            x[at:at + len(drop)] += drop[:n - at] * r.uniform(0.3, 0.7)
    elif name == 'road':
        x = unit(band(noise(n, seed), 50, 500)) * (0.8 + 0.2 * np.sin(2 * np.pi * 0.3 * t)) + unit(band(noise(n, seed + 1), 800, 3000)) * 0.12
    elif name == 'city':
        x = unit(band(noise(n, seed), 80, 700)) * 0.5 * (0.8 + 0.2 * np.sin(2 * np.pi * 0.17 * t))
        for i in range(int(d * 14)):
            L = t_(0.05); at = int(r.uniform(0, max(0.1, d - 0.1)) * SR)
            x[at:at + len(L)] += (np.sin(2 * np.pi * r.uniform(3800, 5200) * L) * np.sin(np.pi * L / L[-1]) ** 2 * 0.06)[:n - at]
    else:   # room
        x = unit(band(noise(n, seed), 40, 400)) * 0.6 + np.sin(2 * np.pi * 100 * t) * 0.05
    k = min(n // 2, int(0.25 * SR)); x[:k] *= np.linspace(0, 1, k); x[-k:] *= np.linspace(1, 0, k)
    return unit(x)


# ------------------------------------------------------------ music
def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def pad(m, d, seed):
    t = t_(d); r = np.random.default_rng(seed); x = np.zeros(len(t))
    for det in (-0.004, 0, 0.005):
        f = hz(m) * (1 + det); ph = r.uniform(0, 6.28)
        for h in range(1, 7):
            x += np.sin(2 * np.pi * f * h * t + ph * h) / h ** 1.4
    return x * np.minimum(1, t / 1.2) * np.minimum(1, (d - t) / 1.6) / 4


def music(mood, d, seed=31):
    n = int(d * SR); x = np.zeros(n + SR * 8)

    def put(a, at, g=1.0):
        i = int(at * SR)
        if i < 0:
            a = a[-i:]; i = 0
        k = min(len(a), len(x) - i)
        if k > 0:
            x[i:i + k] += a[:k] * g
    bpm = dict(dark=70, pulse=92, drive=104, end=64)[mood]
    beat = 60 / bpm
    roots = dict(dark=[38, 38, 34, 36], pulse=[38, 41, 34, 36], drive=[40, 36, 43, 38], end=[38, 34, 41, 36])[mood]
    bar = beat * 4
    for i in range(int(d / (bar * 2)) + 2):
        t0, root = i * bar * 2, roots[i % 4]
        put(pad(root, bar * 2 + 1.5, seed + i), t0 - 0.5, 0.8)
        for k, iv in enumerate((12, 19, 24, 27 if mood != 'end' else 28)):
            put(pad(root + iv, bar * 2 + 1.5, seed + i * 7 + k), t0 - 0.5, 0.3 if mood != 'dark' else 0.2)
        if mood in ('pulse', 'drive'):
            s = t_(beat / 2)
            for q in range(16):
                f = hz(root + [24, 31, 27, 31, 24, 34, 27, 31][q % 8])
                note = sum(np.sin(2 * np.pi * f * h * s) / h for h in range(1, 6)) * env(s, 0.006, 0.07)
                put(note, t0 + q * beat / 2, 0.16 if q % 4 == 0 else 0.09)
            k = t_(0.4)
            kick = np.sin(2 * np.pi * np.cumsum(40 + 50 * np.exp(-k / 0.04)) / SR) * env(k, 0.002, 0.12)
            for q in range(8 if mood == 'drive' else 4):
                put(kick, t0 + q * beat * (1 if mood == 'drive' else 2), 0.8)
            if mood == 'drive':
                for q in range(16):
                    h = t_(0.05)
                    put(unit(band(noise(len(h), q), 6000, 12000)) * env(h, 0.0005, 0.01), t0 + q * beat / 2 + beat / 4, 0.09)
        if mood == 'dark':
            k = t_(0.5)
            heart = np.sin(2 * np.pi * np.cumsum(38 + 25 * np.exp(-k / 0.05)) / SR) * env(k, 0.004, 0.14)
            for q in range(4):
                put(heart, t0 + q * beat * 2, 0.7); put(heart, t0 + q * beat * 2 + 0.28, 0.4)
        if mood == 'end':
            for q, iv in enumerate((36, 39, 43, 46)):
                p = t_(3.0)
                put(sum(np.sin(2 * np.pi * hz(root + iv) * h * p) / h ** 2 for h in (1, 2, 3)) * env(p, 0.004, 0.9), t0 + q * beat * 2, 0.18)
    y = verb(x[:n], 2.8, 0.35, seed + 1, 3500)[:n]
    k = min(n // 3, int(0.8 * SR)); y[:k] *= np.linspace(0, 1, k); y[-k:] *= np.linspace(1, 0, k)
    return unit(y)


# ------------------------------------------------------------ mix
def write(path, x):
    if x.ndim == 1:
        x = np.stack([x, x], 1)
    w = wave.open(path, 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()


def lufs(p):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-i', p, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
    return float(re.findall(r'I:\s+(-?[\d.]+) LUFS', r)[-1])


def main():
    P = os.path.abspath(sys.argv[1]); os.chdir(P)
    cfg = json.load(open('project.json')); tl = json.load(open('timeline.json')); END = tl['end']; W = tl['words']
    os.makedirs('out', exist_ok=True)
    N = int(END * SR)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', 'voice/voice.mp3', '-ac', '1', '-ar', str(SR), '-af', 'highpass=f=70,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120', 'out/voice.wav'], check=True)
    w = wave.open('out/voice.wav'); v = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float64) / 32768; w.close()
    voice = np.zeros(N); a = int(tl.get('lead', 0.4) * SR); voice[a:a + len(v)] += v[:N - a]
    voice *= 10 ** ((-16 - lufs('out/voice.wav')) / 20)

    bus = np.zeros((N, 2))          # effects and ambiences

    def put(x, at, db, pan=0.0):
        i = int(at * SR)
        if i < 0:
            x = x[-i:]; i = 0
        k = min(len(x), N - i)
        if k > 0:
            g = 10 ** (db / 20); ang = (pan + 1) * np.pi / 4
            bus[i:i + k, 0] += x[:k] * g * np.cos(ang) * 1.41; bus[i:i + k, 1] += x[:k] * g * np.sin(ang) * 1.41
    for i, b in enumerate(cfg.get('beds', [])):
        t0 = word_time(W, b.get('from', 0)); t1 = word_time(W, b['to']) if b.get('to') is not None else END
        put(bed(b['name'], t1 - t0 + 0.3, 21 + i), t0 - 0.15, b.get('db', -30))
    cache = {}
    for e in cfg.get('sfx', []):
        n = e['name']
        if n not in cache:
            cache[n] = FX[n]()
        put(cache[n], word_time(W, e['at']) + e.get('off', 0), e.get('db', -14), e.get('pan', 0))
    if cfg.get('auto', True):
        metas = sorted((json.load(open(os.path.join('out/meta', f))) for f in os.listdir('out/meta')), key=lambda m: m['t0'])
        for i, m in enumerate(metas):
            if m['t0'] > 0:
                put(whoosh(40 + i % 5), m['t0'] - 0.3, -25, (-1) ** i * 0.4)
            for L in m['labels']:
                put(thud(), m['t0'] + L['at'], -19)

    mu = np.zeros(N)
    parts = cfg.get('music', [{'from': 0, 'mood': 'dark'}])
    starts = [word_time(W, p['from']) for p in parts] + [END]
    for i, p in enumerate(parts):
        t0, t1 = starts[i], starts[i + 1]
        seg = music(p['mood'], t1 - t0 + 1.2, 31 + i * 10)
        a = max(0, int((t0 - 0.6) * SR)); k = min(len(seg), N - a)
        mu[a:a + k] += seg[:k]
    write('out/music.wav', mu * 0.7)
    mu *= 0.7 * 10 ** ((cfg.get('music_lufs', -28) - lufs('out/music.wav')) / 20)
    # duck the music under the voice
    hop = SR // 100
    lv = np.sqrt(np.convolve(voice[::hop] ** 2, np.ones(20) / 20, mode='same'))
    duck = 1 - 0.55 * np.clip(lv / 0.04, 0, 1)
    duck = np.convolve(duck, np.ones(30) / 30, mode='same'); duck = np.interp(np.arange(N), np.arange(len(duck)) * hop, duck)
    mix = bus + (mu * duck + voice)[:, None]
    mix[-int(1.2 * SR):] *= np.linspace(1, 0, int(1.2 * SR))[:, None]
    write('out/mix-pre.wav', mix * min(1.0, 0.98 / np.abs(mix).max()))
    g = -14 - lufs('out/mix-pre.wav')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', 'out/mix-pre.wav', '-af', f'volume={g:.2f}dB,aresample=192000,alimiter=limit=0.8:level=false,aresample=48000', 'out/mix.wav'], check=True)
    print('mix', lufs('out/mix.wav'), 'LUFS,', END, 's')


if __name__ == '__main__':
    main()
