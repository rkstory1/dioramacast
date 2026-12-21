"""Generic extras that more than one story needs, taken from the independent Antwerp test film: rubbish bags, paper
slips, invented notes, a winter wood by a motorway, a safe deposit vault with doors that swing open, gems and gold,
prison bars and a cell, an office building seen from the street and a small rented office.
Everything here is neutral: texts are parameters."""
import math, random
from mathutils import Vector
import dc, people, props, vehicles
from dc import lin
P = people


def bin_bag(at, s=0.32, seed=0, col=(0.004, 0.005, 0.007), tie=True):
    """a full black plastic rubbish bag standing on the ground"""
    m = dc.mat(f'binbag{col}', col, 0.34, spec=0.7)
    o = dc.sphere(s, (at[0], at[1], at[2] + s * 0.72), m, seg=24, name='binbag', scale=(1.05, 0.95, 0.82))
    dc.lumpy(o, s * 0.16, scale=1.3 / s, sub=4, seed=seed)
    if tie:
        dc.cyl(s * 0.07, s * 0.28, (at[0], at[1], at[2] + s * 1.56), m, seg=8, r2=s * 0.2)
    return o


def slips(center, rx, ry, n, seed=1, col=(0.72, 0.68, 0.56), w=0.13, h=0.085, z=0.006, lines=True):
    """loose paper slips with a few lines of writing"""
    r = random.Random(seed)
    m = dc.mat(f'slip{col}', col, 0.85)
    ink = dc.mat('slipink', (0.03, 0.035, 0.06), 0.8)
    for i in range(n):
        g = dc.group('slip', (center[0] + r.uniform(-rx, rx), center[1] + r.uniform(-ry, ry), center[2] + z + i * 0.0004),
                     rot=(r.uniform(-4, 4), r.uniform(-4, 4), r.uniform(0, 360)))
        dc.box((w, h, 0.001), (0, 0, 0), m, parent=g)
        if lines:
            for k in range(4):
                dc.box((w * r.uniform(0.35, 0.75), 0.0035, 0.0006), (-w * 0.08, h * 0.28 - k * h * 0.18, 0.001), ink, parent=g)


def notes(center, rx, ry, n, seed=1, z=0.008):
    """invented foreign banknotes (not a copy of any real one)"""
    r = random.Random(seed)
    cols = [(0.15, 0.09, 0.13), (0.07, 0.13, 0.09), (0.22, 0.13, 0.07)]
    for i in range(n):
        c = cols[r.randrange(3)]
        g = dc.group('rnote', (center[0] + r.uniform(-rx, rx), center[1] + r.uniform(-ry, ry), center[2] + z + i * 0.0005),
                     rot=(r.uniform(-6, 6), r.uniform(-6, 6), r.uniform(0, 360)))
        dc.box((0.16, 0.074, 0.001), (0, 0, 0), dc.mat(f'rn{c}', tuple(min(1, v * 1.6) for v in c), 0.7), parent=g)
        dc.box((0.14, 0.058, 0.0012), (0, 0, 0.0002), dc.mat(f'rn2{c}', c, 0.7), parent=g)
        dc.cyl(0.018, 0.0016, (0.038, 0, 0.0004), dc.mat('rnhead', (0.55, 0.45, 0.3), 0.7), parent=g, seg=20)


def bare_tree(at, h=6.0, seed=0):
    """a February tree: trunk and branches, no leaves"""
    r = random.Random(seed)
    bark = dc.noisy('bark', (0.012, 0.009, 0.007), (0.07, 0.055, 0.04), scale=9, rough=(0.8, 0.95), bump=0.8)
    base = Vector(at); top = base + Vector((r.uniform(-.3, .3), r.uniform(-.3, .3), h))
    dc.rod(base, top, 0.13, bark, r2=0.05)
    for i in range(9):
        u = r.uniform(0.35, 0.98)
        a = base.lerp(top, u)
        d = Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(0.3, 1.1))).normalized() * r.uniform(0.6, 1.9) * (1.2 - u * 0.6)
        dc.rod(a, a + d, 0.04, bark, seg=5, r2=0.014)
        for k in range(2):
            b = a + d * r.uniform(0.4, 0.9)
            e = Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(0.0, 1))).normalized() * r.uniform(0.25, 0.7)
            dc.rod(b, b + e, 0.016, bark, seg=4, r2=0.005)


def wood(S, night=False, traffic=True):
    """a strip of winter woodland beside a motorway. The bags lie at the origin, the road runs along X behind."""
    r = random.Random(4)
    ground = dc.noisy('forest-floor', (0.018, 0.016, 0.006), (0.14, 0.085, 0.03), scale=2.6, rough=(0.8, 0.98), bump=1.0, bump_scale=14)
    dc.box((80, 16, 0.2), (0, -2, -0.1), ground)
    dc.box((80, 40, 0.2), (0, 30, -0.1), ground)
    leaf = dc.noisy('dead-leaf', (0.11, 0.04, 0.008), (0.34, 0.17, 0.035), scale=18, rough=(0.7, 0.9))
    for i in range(900):
        x, y = r.gauss(0, 2.6), r.gauss(0, 2.0)
        dc.obj('leaf', [(x, y, 0.004 + r.random() * 0.02), (x + r.uniform(.03, .09), y + r.uniform(-.04, .04), 0.02 * r.random() + 0.004),
                        (x + r.uniform(-.03, .05), y + r.uniform(.03, .08), 0.02 * r.random() + 0.004)], [(0, 1, 2)], leaf)
    grass = dc.mat('winter-grass', (0.09, 0.11, 0.025), 0.9)
    for i in range(500):
        x, y = r.uniform(-9, 9), r.uniform(-3, 6)
        if abs(x) < 1.4 and abs(y) < 1.2:
            continue
        dc.obj('blade', [(x, y, 0), (x + 0.015, y, 0), (x + r.uniform(-.08, .08), y + r.uniform(-.08, .08), r.uniform(0.07, 0.24))], [(0, 1, 2)], grass)
    for i in range(46):
        x, y = r.uniform(-18, 18), r.uniform(2.6, 7.5)
        if abs(x) < 3 and y < 5:
            continue
        bare_tree((x, y, 0), h=r.uniform(3.5, 7.5), seed=i)
    for x, y in ((-3.4, 1.4), (3.9, 2.0), (-6.5, -0.5), (6.8, 0.2)):
        bare_tree((x, y, 0), h=6.0, seed=int(x * 7) + 90)
    road = dc.wet('motorway')
    dc.box((90, 8, 0.06), (0, 13, 0.02), road)
    for x in range(-42, 44, 6):
        dc.box((2.6, 0.14, 0.01), (x, 13, 0.056), dc.mat('lane', (0.6, 0.6, 0.55), 0.5))
    rail = dc.mat('guard', (0.35, 0.38, 0.4), 0.35, metal=0.9)
    dc.box((90, 0.08, 0.26), (0, 8.6, 0.62), rail)
    for x in range(-42, 44, 3):
        dc.box((0.09, 0.09, 0.7), (x, 8.64, 0.35), rail)
    if traffic:
        movers = []
        cols = ['#c9ccd1', '#b3261b', '#14355c', '#e0a41c', '#2d6a4f', '#22252a']
        for i in range(9):
            v = 15.0 if i % 2 else -15.0
            y = 11.2 if v > 0 else 14.8
            c = vehicles.car(['sedan', 'hatch'][i % 2], lin(cols[i % 6]), at=(0, y, 0.05), turn=0 if v > 0 else 180, lights=True)
            movers.append((c, i * 9.3 - 40, y, v))

        def fn(t, fr):
            for c, x0, y, v in movers:
                c.location = ((x0 + v * t + 42) % 84 - 42, y, 0.05); c.keyframe_insert('location', frame=fr)
        S.every(fn)
    if night:
        dc.world((0.006, 0.03, 0.055), 1.0, horizon=(0.08, 0.22, 0.26))
        dc.light('sun', (0, 0, 20), 2.6, lin('#63b4d8'), size=2, target=(3, 5, 12))
        dc.light('area', (-3.5, -2.5, 3.0), 320, lin('#ff9a50'), size=1.2, target=(0, 0, 0.3))
    else:
        dc.world((0.03, 0.11, 0.2), 0.9, horizon=(0.9, 0.42, 0.16))
        dc.light('sun', (0, 0, 20), 4.2, lin('#ffb46a'), size=2, target=(7, -1, 14))
        dc.light('area', (-4, -4, 4), 130, lin('#5fb4d6'), size=3, target=(0, 0, 0.3))
        dc.light('area', (3.0, -2.6, 2.4), 70, lin('#ffd2a0'), size=1.0, target=(0, 0, 0.2))



def bag_pile(open_=True):
    bin_bag((-0.5, 0.35, 0), 0.36, seed=1)
    bin_bag((0.45, 0.55, 0), 0.31, seed=2)
    bin_bag((0.95, -0.05, 0), 0.24, seed=3)
    bin_bag((-1.05, -0.2, 0), 0.2, seed=4, tie=False)
    if open_:
        bin_bag((-0.05, 0.1, -0.12), 0.22, seed=7, tie=False)
        slips((0.05, -0.35, 0.02), 0.5, 0.3, 26, seed=3, z=0.012)
        notes((-0.1, -0.42, 0.02), 0.42, 0.24, 20, seed=5, z=0.03)


def deposit_vault(open_frac=0.55, seed=5, lit='work', swing=None, S=None):
    """a strongroom lined with small steel safe deposit doors, many of them forced, drawers and papers on the floor.
    swing=(t0, t1): that many of the open doors swing open during the shot instead of starting open."""
    r = random.Random(seed)
    floor = dc.pbr('concrete_floor_worn_001', 2.2, tint=(0.45, 0.47, 0.5))
    wall = dc.pbr('concrete_wall_004', 2.6, tint=(0.36, 0.44, 0.48))
    steel = dc.mat('box-steel', (0.36, 0.38, 0.4), 0.3, metal=0.95)
    steel2 = dc.mat('box-steel2', (0.24, 0.27, 0.3), 0.36, metal=0.95)
    brass = dc.mat('box-brass', (0.75, 0.52, 0.2), 0.28, metal=1.0)
    hole = dc.mat('box-hole', (0.004, 0.004, 0.005), 0.9)
    dc.box((9, 8, 0.3), (0, 0, -0.15), floor)
    dc.box((9.4, 0.3, 3.6), (0, 3.15, 1.8), wall); dc.box((0.3, 8, 3.6), (-4.1, 0, 1.8), wall); dc.box((0.3, 8, 3.6), (4.1, 0, 1.8), wall)
    BW, BH = 0.36, 0.27
    doors = []

    def panel(origin, rot, cols, rows):
        g = dc.group('panel', origin, rot=(0, 0, rot))
        dc.box((cols * BW + 0.1, 0.34, rows * BH + 0.1), (0, 0.18, 0.2 + rows * BH / 2), steel2, parent=g)
        for i in range(cols):
            for j in range(rows):
                x = (i - (cols - 1) / 2) * BW; z = 0.2 + (j + 0.5) * BH
                opened = r.random() < open_frac
                if opened:
                    dc.box((BW - 0.05, 0.02, BH - 0.05), (x, 0.002, z), hole, parent=g)
                hinge = dc.group('hinge', (x - (BW - 0.04) / 2, -0.025, z), parent=g)
                dc.box((BW - 0.04, 0.03, BH - 0.04), ((BW - 0.04) / 2, 0, 0), steel, bevel=0.006, parent=hinge)
                dc.cyl(0.022, 0.02, (BW * 0.62, -0.02, 0), brass, rot=(90, 0, 0), parent=hinge, seg=12)
                dc.box((0.07, 0.008, 0.03), (BW * 0.3, -0.018, 0.05), brass, parent=hinge)
                if opened:
                    doors.append((hinge, r.uniform(-135, -70)))
    panel((-1.45, 2.75, 0), 0, 7, 8)
    panel((1.45, 2.75, 0), 0, 7, 8)
    panel((-3.7, 0.4, 0), 90, 11, 8)
    panel((3.7, 0.4, 0), -90, 11, 8)
    for n, (h, a) in enumerate(doors):
        h.rotation_euler = (0, 0, math.radians(a))
    if swing and S is not None:
        ta, tb = S.at(swing[0]), S.at(swing[1])
        order = list(doors); r.shuffle(order)

        def fn(t, fr):
            for n, (h, a) in enumerate(order):
                t0 = ta + (tb - ta) * n / len(order)
                h.rotation_euler = (0, 0, math.radians(a) * dc.smooth((t - t0) / 0.25)); h.keyframe_insert('rotation_euler', frame=fr)
        S.every(fn)
    # drawers, papers and a few stones left behind
    for i in range(16):
        x, y = r.uniform(-2.8, 2.8), r.uniform(0.2, 2.1)
        g = dc.group('drawer', (x, y, 0.06), rot=(r.uniform(-6, 6), r.uniform(-6, 6), r.uniform(0, 360)))
        dc.box((0.3, 0.42, 0.015), (0, 0, -0.045), steel, parent=g)
        for sx in (-0.15, 0.15):
            dc.box((0.012, 0.42, 0.09), (sx, 0, 0), steel, parent=g)
        for sy in (-0.21, 0.21):
            dc.box((0.3, 0.012, 0.09), (0, sy, 0), steel, parent=g)
    slips((0, 1.0, 0), 3.0, 1.6, 120, seed=seed, lines=False, w=0.15, h=0.1)
    if lit == 'work':
        for x in (-1.8, 1.8):
            dc.box((0.18, 1.8, 0.05), (x, 0.6, 3.35), dc.glow('tube-cool', lin('#cfeaff'), 9))
            dc.light('area', (x, 0.6, 3.25), 75, lin('#bfe2ff'), size=1.4, target=(x, 1.4, 0))
        dc.light('area', (0, -3.2, 2.6), 70, lin('#ffb870'), size=2.5, target=(0, 1.5, 0.8))
    else:
        dc.light('spot', (-2.4, -0.4, 3.2), 420, lin('#6cc4e6'), size=0.2, spot=75, target=(0.3, 2.2, 0.6), vol=1.5)
        dc.light('area', (3.0, -2.0, 1.6), 55, lin('#ff6a30'), size=1.0, target=(0, 2, 0.8))
        dc.light('area', (0, 0.6, 3.3), 30, lin('#ffc890'), size=1.5, target=(0, 3, 1.0))
    dc.world((0.002, 0.006, 0.01))
    return doors


def gem(at, s, m):
    """a cut stone: a flat crown on a pointed base, flat shaded"""
    a = dc.cyl(s, s * 0.45, (at[0], at[1], at[2] + s * 1.05), m, seg=8, r2=s * 0.55)
    b = dc.cyl(0.001, s * 0.85, (at[0], at[1], at[2] + s * 0.42), m, seg=8, r2=s)
    for o in (a, b):
        for p in o.data.polygons:
            p.use_smooth = False
    return a, b


def gem_mat():
    return dc.mat('gemstone', (0.55, 0.72, 0.9), 0.04, metal=1.0, emit=(0.4, 0.65, 1.0), es=0.06)


def gold_bar(at, turn=0):
    g = dc.group('gold', at, rot=(0, 0, turn))
    gold = dc.mat('goldm', (1.0, 0.64, 0.18), 0.22, metal=1.0)
    o = dc.box((0.2, 0.085, 0.045), (0, 0, 0.0225), gold, bevel=0.012, parent=g)
    dc.box((0.13, 0.045, 0.003), (0, 0, 0.0465), dc.mat('goldm2', (0.8, 0.45, 0.1), 0.35, metal=1.0), parent=g)
    return g


def sparkle(S, pts, seed=3):
    """tiny lights that blink on the stones"""
    r = random.Random(seed)
    m = dc.glow('spark', (0.85, 0.93, 1.0), 40)
    for p in pts:
        o = dc.sphere(0.0028, p, m, seg=6)
        ph, v = r.random() * 6, r.uniform(3, 7)

        def fn(t, fr, o=o, ph=ph, v=v):
            k = max(0.0, math.sin(t * v + ph)) ** 8
            o.scale = (k + 0.02,) * 3; o.keyframe_insert('scale', frame=fr)
        S.every(fn)


def bars(y, x0=-2.2, x1=2.2, h=3.0, step=0.17):
    iron = dc.mat('iron', (0.035, 0.04, 0.045), 0.35, metal=0.9)
    x = x0
    while x <= x1:
        dc.cyl(0.018, h, (x, y, h / 2), iron, seg=12)
        x += step
    for z in (0.35, 1.95):
        dc.box((x1 - x0, 0.05, 0.07), ((x0 + x1) / 2, y, z), iron)


def cell(S, n):
    wall = dc.pbr('concrete_wall_004', 2.2, tint=(0.32, 0.42, 0.46))
    dc.box((10, 8, 0.2), (0, 0, -0.1), dc.pbr('concrete_floor_worn_001', 2.0, tint=(0.4, 0.4, 0.42)))
    dc.box((10, 0.2, 3.6), (0, 1.9, 1.8), wall)
    dc.box((0.9, 0.08, 0.5), (1.9 if n == 1 else 2.4, 1.77, 2.65), dc.glow('window', lin('#ffd9a0'), 3.0))
    bars(0.0, -3.4, 3.4)
    xs = [0.0] if n == 1 else [-0.85, 0.0, 0.85]
    for i, x in enumerate(xs):
        a = P.Person(skin=['br1', 'ca', 'br2'][i], hair=['short02', 'short04', 'short01'][i], outfit='male_casualsuit0' + str([1, 5, 2][i]),
                     colour=lin(['#8a2a1c', '#3b4a58', '#5a5040'][i]), name=f'held{i}')
        a.act(S, P.stand((x, 0.85 + 0.15 * (i % 2), 0), yaw=0.0, head=(14, 0), seed=i + 1, sway=0.5))
    dc.light('spot', (1.8, 1.4, 3.3), 420, lin('#ffc27a'), size=0.1, spot=80, target=(-0.2, 0.6, 0.8), vol=2.5)
    dc.light('area', (-2.6, -2.0, 2.4), 70, lin('#4fb6d8'), size=1.5, target=(0, 0.5, 1.2))
    dc.light('area', (1.6, -1.8, 2.0), 80, lin('#ffb070'), size=0.8, target=(0, 0.8, 1.4))
    dc.haze((0, 0.5, 1.6), (9, 4, 3.4), 0.03)
    dc.world((0.002, 0.006, 0.01))


def facade(S, name='OFFICES', night=True, rain=True):
    """the office building seen from the street: stone piers, rows of windows, a lit doorway"""
    road = dc.wet() if night else dc.pbr('asphalt_02', 3.0, tint=(0.6, 0.6, 0.6))
    pave = dc.pbr('concrete_pavement', 2.0, tint=(0.45, 0.42, 0.4) if night else (0.8, 0.74, 0.66), name=f'pv{night}')
    dc.box((60, 16, 0.2), (0, -10.5, -0.1), road)
    dc.box((60, 4.0, 0.3), (0, -2.0, -0.05), pave, bevel=0.02)
    stone = dc.pbr('concrete_wall_004', 3.0, tint=(0.75, 0.68, 0.56), name='stone')
    glass = dc.mat('cut-glass', (0.01, 0.02, 0.028), 0.08, metal=0.5)
    warm = dc.glow('bwin', lin('#ffa648'), 1.3)
    frame = dc.mat('frame', (0.012, 0.015, 0.02), 0.4, metal=0.6)
    r = random.Random(8)
    dc.box((12, 3, 12), (0, 1.8, 9.4), stone)
    for x in (-4.0, 4.0):
        dc.box((4.0, 3, 3.4), (x, 1.8, 1.7), stone)
    dc.box((4.0, 0.2, 3.4), (0, 2.6, 1.7), dc.pbr('painted_plaster_wall', 2.0, tint=(0.8, 0.55, 0.3), name='lobby'))
    dc.box((4.0, 3, 0.05), (0, 1.3, 0.13), dc.mat('lobbyfloor', (0.16, 0.11, 0.08), 0.2))
    for x in (-6, -3.6, -2, 2, 3.6, 6):
        dc.box((0.35, 0.3, 15.4), (x, 0.2, 7.7), stone, bevel=0.03)
    for i in range(6):
        x = -4.8 + i * 1.92
        for j in range(5):
            z = 4.6 + j * 1.95
            dc.box((1.3, 0.06, 1.25), (x, 0.27, z), warm if night and r.random() < 0.12 else glass)
            dc.box((0.05, 0.08, 1.25), (x, 0.24, z), frame)
    dc.box((12.4, 0.6, 0.35), (0, 0.15, 3.55), stone, bevel=0.04)
    for x in (-1.6, 0, 1.6):
        dc.box((0.07, 0.1, 3.0), (x, 0.3, 1.6), frame)
    dc.box((3.3, 0.1, 0.09), (0, 0.3, 3.05), frame)
    dc.text(name, (0, -0.16, 3.57), 0.46, dc.glow('dcname', lin('#f2e2b8'), 2.0 if night else 0.6))
    for x in (-13, 13):
        for k, (w, h) in enumerate(((5, 9), (6, 11))):
            cx = x + (k * 6 if x > 0 else -k * 6) * 0.9
            dc.box((w, 3, h), (cx, 2.1, h / 2), dc.pbr('brick_wall_001', 2.0, name='brick'))
            for i in range(3):
                for j in range(int(h // 2.2)):
                    dc.box((0.9, 0.06, 1.2), (cx - 1.5 + i * 1.5, 0.55, 1.5 + j * 2.1), warm if night and r.random() < 0.2 else glass)
    dc.light('point', (0, 1.0, 2.6), 120, lin('#ffb060'), size=0.3, vol=2)
    if night:
        dc.world((0.003, 0.018, 0.035), 1.0, horizon=(0.025, 0.08, 0.11))
        dc.light('area', (-7, -7, 6), 500, lin('#4aa6c8'), size=4, target=(0, 0, 4))
        dc.light('point', (5.0, -3.0, 4.6), 380, lin('#ffa040'), size=0.2, vol=2.0)
        dc.sphere(0.14, (5.0, -3.0, 4.75), dc.glow('sodium-l', lin('#ffa53c'), 30))
        dc.cyl(0.07, 4.6, (5.0, -3.0, 2.3), frame)
        for x in (-3.6, 3.6):
            dc.light('spot', (x, -1.4, 0.4), 260, lin('#ff7a30'), size=0.1, spot=60, target=(x, 0.3, 6.0), vol=1.5)
        dc.haze((0, -3, 4), (26, 12, 8), 0.012, (0.7, 0.82, 0.9))
        if rain:
            props.rain(S, (0, -4, 4), (18, 12, 9), 2400, length=0.45, speed=10, radius=0.004, strength=0.4)
    else:
        dc.world((0.14, 0.34, 0.66), 0.65, horizon=(1.0, 0.66, 0.4))
        dc.light('sun', (0, 0, 10), 4.4, lin('#ffd09a'), size=1.2, target=(4, 6, 4))


def office(S, x=0.0, z=0.0, figure=True):
    """one small rented office, open on the camera side: floor at z"""
    wall = dc.pbr('painted_plaster_wall', 2.2, tint=(0.62, 0.45, 0.26), name='office-wall')
    dc.box((3.6, 2.4, 0.12), (x, 1.2, z - 0.06), dc.pbr('wood_planks_dirt', 1.4, tint=(0.7, 0.5, 0.35)))
    dc.box((3.6, 0.1, 2.3), (x, 2.4, z + 1.15), wall)
    for s in (-1.8, 1.8):
        dc.box((0.12, 2.4, 2.3), (x + s, 1.2, z + 1.15), wall)
    dc.box((0.9, 0.05, 0.8), (x + 1.0, 2.33, z + 1.45), dc.glow('dusk-win', lin('#4a8fc0'), 1.2))
    for k in range(6):
        dc.box((0.92, 0.02, 0.03), (x + 1.0, 2.29, z + 1.12 + k * 0.14), dc.mat('blind', (0.3, 0.27, 0.2), 0.6))
    dc.asset('metal_office_desk', (x - 0.3, 1.0, z), turn=0, width=1.4)
    dc.asset('desk_lamp_arm_01', (x - 0.75, 1.05, z + 0.78), turn=40, height=0.45)
    dc.asset('vintage_suitcase', (x + 1.2, 0.8, z), turn=-20, width=0.6)
    dc.light('point', (x - 0.6, 0.9, z + 1.45), 55, lin('#ffb060'), size=0.08, vol=1.5)
