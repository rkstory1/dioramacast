"""Ready sets: a vault with a hole, a street front with a sign, a room with a shaft, a tunnel, a cut-away of the
ground, a road at dawn, a car lot, a desk. Each returns a dict of the points a camera or a person needs."""
import bpy, bmesh, math, random
from mathutils import Vector
import dc, props, vehicles


def floor_with_hole(w, d, hole, m, z=0.0, th=0.3):
    """a floor slab with a square hole: hole = (cx, cy, size)"""
    cx, cy, s = hole
    x0, x1, y0, y1 = -w / 2, w / 2, -d / 2, d / 2
    for a, b, c, e in ((x0, cx - s / 2, y0, y1), (cx + s / 2, x1, y0, y1), (cx - s / 2, cx + s / 2, y0, cy - s / 2), (cx - s / 2, cx + s / 2, cy + s / 2, y1)):
        if b - a > 0.001 and e - c > 0.001:
            dc.box((b - a, e - c, th), ((a + b) / 2, (c + e) / 2, z - th / 2), m)


def jagged_hole(cx, cy, s, z, m_edge, seed=4):
    """broken concrete and bent bars around a hole"""
    r = random.Random(seed)
    bar = dc.mat('rebar', (0.12, 0.06, 0.035), 0.5, metal=0.8)
    for i in range(36):
        side = i % 4; u = r.uniform(-0.5, 0.5) * s
        x, y = [(u, -s / 2), (s / 2, u), (u, s / 2), (-s / 2, u)][side]
        o = dc.box((r.uniform(0.07, 0.17), r.uniform(0.07, 0.17), r.uniform(0.05, 0.12)), (cx + x * 1.03, cy + y * 1.03, z - 0.02), m_edge,
                   rot=(r.uniform(-25, 25), r.uniform(-25, 25), r.uniform(0, 90)))
        dc.lumpy(o, 0.025, scale=9, sub=2, seed=i)
    for i in range(9):
        side = i % 4; u = r.uniform(-0.4, 0.4) * s
        x, y = [(u, -s / 2), (s / 2, u), (u, s / 2), (-s / 2, u)][side]
        p = Vector((cx + x, cy + y, z - 0.09))
        inw = Vector((-x, -y, 0)).normalized()
        dc.tube([p, p + inw * r.uniform(0.08, 0.2) + Vector((0, 0, r.uniform(-0.02, 0.05))),
                 p + inw * r.uniform(0.2, 0.34) + Vector((0, 0, r.uniform(-0.1, 0.14)))], 0.007, bar)


def shaft(cx, cy, s, depth, m, lit=True, col=None, energy=60, ladder=True):
    """the pit under a hole: walls, a floor, a warm light down there, a ladder"""
    for x, y, sx, sy in ((cx - s / 2 - 0.1, cy, 0.2, s + 0.4), (cx + s / 2 + 0.1, cy, 0.2, s + 0.4), (cx, cy - s / 2 - 0.1, s, 0.2), (cx, cy + s / 2 + 0.1, s, 0.2)):
        dc.box((sx, sy, depth), (x, y, -0.3 - depth / 2), m)
    dc.box((s + 0.4, s + 0.4, 0.2), (cx, cy, -0.4 - depth), m)
    if lit:
        col = col or dc.lin('#ff9b45')
        dc.light('point', (cx + s * 0.2, cy + s * 0.25, -depth * 0.55), energy, col, size=0.06, vol=2.5)
    if ladder:
        wood = dc.mat('ladder', (0.3, 0.17, 0.07), 0.6)
        for x in (cx - 0.19, cx + 0.19):
            dc.rod((x, cy + s / 2 - 0.16, -depth - 0.2), (x, cy + s / 2 - 0.06, 0.34), 0.026, wood)
        z = -depth
        while z < 0.3:
            dc.rod((cx - 0.19, cy + s / 2 - 0.11, z), (cx + 0.19, cy + s / 2 - 0.11, z), 0.018, wood)
            z += 0.28


def vault(hole=(0.0, -0.3, 0.9), money=True, empty=False, lit='work', door=True, debris=True, seed=2, broken=True):
    """a strongroom 9 x 8 m. lit: 'work' (cool ceiling tubes), 'alarm' (dim red), 'night' (only the hole and a little)"""
    conc = dc.pbr('concrete_floor_worn_001', 2.2, tint=(0.55, 0.57, 0.58))
    wall = dc.pbr('concrete_wall_004', 2.6, tint=(0.42, 0.52, 0.55))
    edge = dc.noisy('broken', (0.12, 0.11, 0.1), (0.36, 0.33, 0.3), scale=12, bump=0.8)
    soil = dc.pbr('brown_mud_rocks_01', 1.2, tint=(0.9, 0.7, 0.5))
    if hole:
        floor_with_hole(9, 8, hole, conc)
    else:
        dc.box((9, 8, 0.3), (0, 0, -0.15), conc)
    dc.box((9.4, 0.3, 4), (0, 4.15, 2), wall); dc.box((0.3, 8, 4), (-4.65, 0, 2), wall); dc.box((0.3, 8, 4), (4.65, 0, 2), wall)
    if hole and broken:
        jagged_hole(hole[0], hole[1], hole[2], 0.0, edge, seed)
        shaft(hole[0], hole[1], hole[2], 1.7, soil, energy=90)
        if debris:
            props.rubble((hole[0] + 0.75, hole[1] + 0.25, 0), 0.5, 0.6, 60, (0.02, 0.1), edge, seed)
    steel = dc.mat('vault-steel', (0.3, 0.33, 0.36), 0.32, metal=0.95)
    dark = dc.mat('vault-dark', (0.05, 0.055, 0.06), 0.4, metal=0.9)
    # wire cages with shelves of money along the walls
    r = random.Random(seed)
    for side, xs, ys, turn in ((0, [-3.1, -1.6, 1.6, 3.1], [3.6] * 4, 0), (1, [-4.1] * 3, [1.9, 0.4, -1.1], 90), (2, [4.1] * 3, [1.9, 0.4, -1.1], -90)):
        for k, (x, y) in enumerate(zip(xs, ys)):
            g = dc.group('rack', (x, y, 0), rot=(0, 0, turn))
            for px in (-0.65, 0.65):
                for py in (-0.28, 0.28):
                    dc.box((0.05, 0.05, 2.2), (px, py, 1.1), dark, parent=g)
            for z in (0.2, 0.85, 1.5, 2.15):
                dc.box((1.36, 0.62, 0.035), (0, 0, z), steel, bevel=0.006, parent=g)
                if money and z < 2.1:
                    if empty:
                        if r.random() < 0.25:
                            props.bundle((r.uniform(-0.5, 0.5), r.uniform(-0.2, 0.1), z + 0.02), turn=r.uniform(0, 180), parent=g)
                    else:
                        for i, bx in enumerate((-0.4, 0.14)):
                            props.stack((bx + 0.12, -0.14, z + 0.02), 3, 2, r.randrange(4, 9), seed=seed * 100 + side * 40 + k * 8 + int(z * 10) + i, parent=g)
    if door:
        g = dc.group('vdoor', (0, 3.98, 1.45))
        dc.cyl(1.35, 0.22, (0, 0, 0), steel, rot=(90, 0, 0), parent=g, seg=64)
        for rr, dd, mm in ((1.5, 0.12, dark), (1.12, 0.26, dark), (1.0, 0.29, steel), (0.45, 0.34, dark), (0.36, 0.37, steel)):
            dc.cyl(rr, dd, (0, 0.06 if rr == 1.5 else 0, 0), mm, rot=(90, 0, 0), parent=g, seg=64)
        for k in range(16):
            a = k / 16 * math.tau
            dc.cyl(0.055, 0.07, (math.cos(a) * 1.23, -0.13, math.sin(a) * 1.23), dark, rot=(90, 0, 0), parent=g, seg=14)
        wheel = dc.group('wheel', (0, -0.27, 0), parent=g)
        pts = [(math.cos(a / 48 * math.tau) * 0.46, 0, math.sin(a / 48 * math.tau) * 0.46) for a in range(49)]
        t = dc.tube(pts, 0.032, steel); t.parent = wheel
        for k in range(5):
            a = k / 5 * math.tau + 0.3
            o = dc.rod((0, 0, 0), (math.cos(a) * 0.46, 0, math.sin(a) * 0.46), 0.022, steel); o.parent = wheel
    # ceiling lights
    if lit == 'work':
        for x in (-2.2, 2.2):
            dc.box((0.18, 1.8, 0.05), (x, 0.9, 3.6), dc.glow('tube-cool', dc.lin('#cfeaff'), 9))
            dc.light('area', (x, 0.9, 3.5), 85, dc.lin('#bfe2ff'), size=1.4, target=(x, 0.9, 0))
        dc.light('area', (0, -3.5, 3.2), 60, dc.lin('#ffd2a0'), size=3, target=(0, 0.5, 0.5))
    elif lit == 'alarm':
        dc.light('area', (-3, -2, 3.4), 120, dc.lin('#ff2a14'), size=1.2, target=(0, 1, 0), vol=2)
        dc.light('area', (3, 2.5, 3.4), 50, dc.lin('#4fb6d8'), size=2, target=(0, 1, 0))
        dc.sphere(0.09, (-4.4, 2.8, 3.0), dc.glow('alarm', (1, 0.02, 0.01), 25))
    else:
        dc.light('spot', (-2.8, 1.8, 3.7), 550, dc.lin('#79c8e8'), size=0.25, spot=55, target=(0.3, -0.2, 0), vol=1.5)
        dc.light('area', (3.6, -2.5, 2.8), 45, dc.lin('#ff5a30'), size=1.5, target=(0, 0, 0.3))
        dc.light('area', (0, 2.6, 3.4), 40, dc.lin('#ffc285'), size=2, target=(0, 4, 1.2))
    return dict(hole=Vector((hole[0], hole[1], 0)) if hole else Vector((0, 0, 0)), door=Vector((0, 3.85, 1.45)))


def street_front(night=True, sign=('SHOP', ''), with_sign=True, wet=True, rolls=True, seed=3):
    """a one storey shop house with a door and a sign, its neighbours, a pavement and a road. Front faces -Y at y=0."""
    r = random.Random(seed)
    road = dc.wet() if (wet and night) else dc.pbr('asphalt_02', 3.0, tint=(0.7, 0.68, 0.66))
    pave = dc.pbr('concrete_pavement', 2.0, tint=(0.5, 0.46, 0.42) if night else (0.9, 0.82, 0.7), rough_mul=0.55 if night else 1.0, name=f'pave{night}')
    dc.box((60, 14, 0.2), (0, -10.0, -0.1), road)
    dc.box((60, 3.0, 0.3), (0, -1.5, -0.05), pave, bevel=0.03)
    for x in range(-28, 30, 6):
        dc.box((2.6, 0.14, 0.01), (x, -7.4, 0.006), dc.mat('lane', (0.5, 0.38, 0.1), 0.5))
    plaster = lambda c, n: dc.pbr('painted_plaster_wall', 2.0, tint=dc.lin(c), name=f'wall-{c}')
    frame = dc.mat('frame', (0.012, 0.02, 0.022), 0.4, metal=0.4)
    warm = dc.glow('room-warm', dc.lin('#ffb366'), 2.6)
    # the house: walls around a real doorway, so the room behind can be seen
    main = plaster('#e8a04c', 0)
    dc.box((2.3, 0.3, 3.6), (-2.25, 0.15, 1.8), main); dc.box((1.5, 0.3, 3.6), (2.65, 0.15, 1.8), main)
    dc.box((1.4, 0.3, 1.1), (-0.4, 0.15, 3.05), main); dc.box((1.6, 0.3, 0.9), (1.1, 0.15, 0.45), main); dc.box((1.6, 0.3, 1.25), (1.1, 0.15, 2.97), main)
    dc.box((7.1, 0.5, 0.18), (0, 0.1, 3.68), plaster('#8c3b23', 1), bevel=0.02)
    tiles = dc.pbr('clay_roof_tiles', 1.6)
    dc.box((7.2, 2.6, 0.12), (0, 1.3, 4.25), tiles, rot=(24, 0, 0))
    dc.box((6.8, 0.15, 3.4), (0, 4.0, 1.7), plaster('#7d5b3a', 2)); dc.box((6.8, 4.0, 0.1), (0, 2.0, 0.02), dc.pbr('wood_planks_dirt', 1.5))
    for x in (-3.4, 3.4):
        dc.box((0.2, 4.0, 3.6), (x, 2.0, 1.8), main)
    dc.box((6.8, 4.0, 0.1), (0, 2.0, 3.55), plaster('#7d5b3a', 2))
    dc.lamp((0.2, 1.6, 2.9), energy=90, r=0.06, vol=2.0)
    for x, w in ((-0.4, 1.4), (1.1, 1.6)):
        z0, z1 = (0.0, 2.5) if x < 0 else (0.9, 2.35)
        for xx in (x - w / 2, x + w / 2):
            dc.box((0.09, 0.14, z1 - z0), (xx, 0.02, (z0 + z1) / 2), frame)
        dc.box((w + 0.09, 0.14, 0.09), (x, 0.02, z1), frame)
    for k in range(5):
        dc.rod((0.42 + k * 0.34, 0.0, 0.92), (0.42 + k * 0.34, 0.0, 2.32), 0.014, frame)
    dc.box((0.07, 0.9, 2.42), (-1.12, -0.4, 1.23), dc.pbr('plywood', 1.2, tint=(0.25, 0.42, 0.4)), rot=(0, 0, -12))
    awn = dc.mat('awning', dc.lin('#2f6d52'), 0.7)
    if with_sign:
        props.sign(sign[0], sign[1], (-0.15, -0.14, 3.12), w=4.2, h=0.8, lit=True)
        if night:
            for x in (-1.6, 1.3):
                dc.light('spot', (x, -1.0, 3.95), 45, dc.lin('#ffd9a8'), size=0.05, spot=85, target=(x * 0.8, -0.1, 3.0), vol=1.5)
    if rolls:
        for i, (x, z) in enumerate(((-2.7, 0.1), (-2.7, 0.46), (-2.66, 0.82), (-1.75, 0.1), (-1.75, 0.46))):
            props.turf_roll((x, -0.55, z), r=0.18, w=0.88, turn=r.uniform(-4, 4))
        for x in (2.25, 2.65, 3.05):
            props.turf_roll((x, -0.35, 0.1), r=0.19, w=1.45 + r.uniform(-.1, .15), lying=False)
    # neighbours
    cols = ['#3c7f86', '#c4553a', '#d9c083', '#577a58', '#b0788a', '#6c87a3']
    x = 3.6
    for side in (1, -1):
        x = 3.55 * side
        for i in range(4):
            w, h = r.uniform(3.6, 5.6), r.uniform(3.0, 5.2)
            c = cols[r.randrange(len(cols))]
            cx = x + side * w / 2
            dc.box((w - 0.06, 3.0, h), (cx, 1.7 + r.uniform(0, 0.3), h / 2), plaster(c, 3))
            dc.box((w, 0.3, 0.14), (cx, 0.2, h), plaster('#e6dcc6', 4), bevel=0.02)
            dc.box((1.0, 0.1, 2.2), (cx - w * 0.22, 0.2, 1.1), frame)
            lit = r.random() < (0.55 if night else 0.0)
            dc.box((1.3, 0.06, 1.1), (cx + w * 0.2, 0.2, 1.75), warm if lit else dc.mat('win-dark', (0.008, 0.016, 0.022), 0.08, metal=0.5))
            for k in range(4):
                dc.rod((cx + w * 0.2 - 0.6 + k * 0.4, 0.14, 1.2), (cx + w * 0.2 - 0.6 + k * 0.4, 0.14, 2.3), 0.012, frame)
            x += side * w
    # poles and wires
    wood = dc.mat('epole', (0.09, 0.08, 0.07), 0.8)
    for px in (-9.0, 8.0):
        dc.cyl(0.12, 7.5, (px, -2.8, 3.75), wood, seg=10)
        dc.box((1.2, 0.1, 0.1), (px, -2.8, 7.1), wood)
    for dz, dy in ((7.15, -0.4), (7.05, 0.0), (6.6, 0.3)):
        dc.tube([(-9, -2.8 + dy, dz), (-0.5, -2.8 + dy, dz - 0.4), (8, -2.8 + dy, dz)], 0.008, dc.mat('wire', (0.004, 0.004, 0.004), 0.6))
    if night:
        dc.world((0.004, 0.022, 0.034), 1.0, horizon=(0.02, 0.085, 0.1))
        dc.light('area', (-6, -7, 6), 260, dc.lin('#4aa6c8'), size=4, target=(0, 0, 1))
        dc.light('point', (7.9, -3.2, 6.0), 450, dc.lin('#ffa040'), size=0.2, vol=2.0)
        dc.sphere(0.16, (7.9, -3.2, 6.1), dc.glow('sodium-l', dc.lin('#ffa53c'), 30))
    else:
        dc.world((0.16, 0.36, 0.68), 0.55, horizon=(1.0, 0.62, 0.34))
        dc.light('sun', (0, 0, 10), 4.2, dc.lin('#ffcf94'), size=1.2, target=(3.2, 4.5, 5.0))
    return dict(door=Vector((-0.4, 0, 0)), sign=Vector((-0.15, -0.2, 3.12)))


def work_room(hole=(0.9, 0.3, 1.0), seed=5, bags=14, energy=1.0):
    """the room behind the door: a warm single bulb, turf rolls, sacks of soil, a shaft with a ladder"""
    r = random.Random(seed)
    floor = dc.pbr('wood_planks_dirt', 1.6, tint=(0.8, 0.62, 0.45))
    wall = dc.pbr('painted_plaster_wall', 2.2, tint=(0.55, 0.36, 0.2), name='room-wall')
    soil = dc.pbr('brown_mud_rocks_01', 1.0, tint=(1.0, 0.72, 0.5))
    floor_with_hole(8, 7, hole, floor)
    dc.box((8.2, 0.2, 3.4), (0, 3.6, 1.7), wall); dc.box((0.2, 7, 3.4), (-4.1, 0, 1.7), wall); dc.box((0.2, 7, 3.4), (4.1, 0, 1.7), wall)
    shaft(hole[0], hole[1], hole[2], 2.0, soil, energy=110 * energy)
    for x in (-0.55, 0.55):
        dc.box((0.12, hole[2] + 0.35, 0.05), (hole[0] + x * (hole[2] + 0.1), hole[1], 0.03), dc.pbr('plywood', 1.0, tint=(0.6, 0.45, 0.3)))
    props.rubble((hole[0] - 0.9, hole[1] + 0.3, 0), 0.5, 0.5, 90, (0.02, 0.09), soil, seed)
    for i in range(bags):
        col, lv = i % 5, i // 5
        props.soil_bag((-3.3 + col * 0.42 + lv * 0.2, 2.9 - (i % 2) * 0.06, lv * 0.34), seed=i)
    for i, (x, z) in enumerate(((2.1, 0.0), (2.1, 0.36), (3.1, 0.0), (3.1, 0.36), (2.6, 0.72))):
        props.turf_roll((x, 3.0, z), r=0.18, w=0.92)
    dc.asset('wooden_crate_01', (3.3, 0.8, 0), turn=20, width=0.9)
    dc.asset('rusted_spade_01', (-3.7, 1.2, 0), turn=30, height=1.1, tilt=(-12, 0))
    dc.asset('hand_truck', (-3.3, 0.3, 0), turn=70, height=1.2)
    dc.asset('portable_generator', (3.2, -0.6, 0), turn=-40, width=0.8)
    cable = dc.mat('cable', (0.004, 0.004, 0.004), 0.5)
    dc.tube([(3.1, -0.4, 0.3), (2.3, 0.2, 0.03), (hole[0] + 0.55, hole[1] + 0.3, 0.05), (hole[0] + 0.3, hole[1] + 0.4, -1.2)], 0.016, cable)
    bulb = Vector((-0.3, 0.9, 2.45))
    dc.rod(bulb + Vector((0, 0, 0.06)), bulb + Vector((0, 0, 1.0)), 0.006, cable)
    dc.lamp(bulb, energy=120 * energy, r=0.055, vol=1.6)
    dc.light('area', (-3.8, -2.5, 2.4), 55 * energy, dc.lin('#3f9fc0'), size=1.4, target=(0, 0.5, 0.8))
    dc.haze((0, 0.3, 1.0), (7.8, 6.4, 3.4), 0.022)
    dc.world((0.004, 0.01, 0.014))
    return dict(hole=Vector((hole[0], hole[1], 0)), bulb=bulb)


def tunnel(length=30.0, width=0.95, height=1.0, lamp_every=3.0, lit_from=0.0, duct=True, face=None, seed=6, lamp_on=None):
    """a shored tunnel along +Y from y=0. Wider than the real one so a camera fits. lamp_on(i, y) -> second or None.
    face = y of the digging face (soil wall)."""
    r = random.Random(seed)
    soil = dc.pbr('brown_mud_rocks_01', 1.3, tint=(1.0, 0.68, 0.44), name='tunnel-soil', bump=1.0)
    canvas = dc.noisy('canvas', (0.09, 0.065, 0.035), (0.24, 0.18, 0.09), scale=2.5, rough=(0.8, 0.95), bump=1.0, bump_scale=9)
    wood = dc.pbr('wood_planks_dirt', 0.9, tint=(0.95, 0.66, 0.38), name='tunnel-wood')
    end = face if face is not None else length
    L = end + 2.0
    def wavy(name, size, at, m, amt, seed_):
        o = dc.box(size, at, m, name=name)
        import bmesh as bmm
        bm = bmm.new(); bm.from_mesh(o.data)
        for axis in range(3):
            es = [e for e in bm.edges if abs((e.verts[0].co - e.verts[1].co)[axis]) > 0.5]
            if es:
                bmm.ops.subdivide_edges(bm, edges=es, cuts=max(1, int(size[axis] / 0.16)), use_grid_fill=True)
        bm.normal_update()
        from mathutils import noise as nz
        for v in bm.verts:
            v.co += v.normal * nz.fractal((v.co + Vector(at)) * 2.4 + Vector((seed_, 0, 0)), 1.0, 2.0, 3) * amt
        bm.to_mesh(o.data); bm.free()
        return o
    wavy('floor', (width + 0.6, L, 0.3), (0, L / 2 - 1.5, -0.16), soil, 0.035, 1)
    for s in (-1, 1):
        wavy('side', (0.3, L, height + 0.3), (s * (width / 2 + 0.17), L / 2 - 1.5, height / 2), canvas, 0.035, 2 + s)
    wavy('top', (width + 0.6, L, 0.3), (0, L / 2 - 1.5, height + 0.17), soil, 0.05, 5)
    if face is not None:
        wavy('face', (width + 0.6, 0.5, height + 0.3), (0, face + 0.3, height / 2), soil, 0.09, 7)
        props.rubble((0, face - 0.25, 0), width * 0.6, 0.35, 40, (0.02, 0.1), soil, seed)
    y = 0.6
    while y < end - 0.3:
        for s in (-1, 1):
            dc.box((0.075, 0.09, height), (s * (width / 2 - 0.035), y, height / 2), wood, bevel=0.008, rot=(0, r.uniform(-1.5, 1.5), r.uniform(-4, 4)))
        dc.box((width, 0.11, 0.075), (0, y, height - 0.035), wood, bevel=0.008, rot=(0, r.uniform(-1.5, 1.5), 0))
        for k in (-1, 0, 1):
            dc.box((0.2, 0.95, 0.02), (k * 0.29, y + 0.5, height - 0.012), wood, rot=(0, r.uniform(-2, 2), r.uniform(-2, 2)))
        y += 1.0
    cable = dc.mat('cable', (0.004, 0.004, 0.004), 0.5)
    lamps = []
    y, i = lit_from + 1.1, 0
    pts = [(width / 2 - 0.09, -1, height - 0.13)]
    while y < end - 0.2:
        p = Vector((width / 2 - 0.13, y, height - 0.17))
        col = dc.lin('#ffa54d')
        bm = dc.glow(f'tlamp{i}', col, 22)
        b = dc.sphere(0.033, p, bm, seg=10)
        l = dc.light('point', p + Vector((-0.04, 0, -0.03)), 13, col, size=0.035, vol=1.4, shadow=i < 8)
        dc.cyl(0.028, 0.05, p + Vector((0, 0, 0.05)), cable)
        lamps.append((b, l, bm, y))
        pts += [(width / 2 - 0.09, y - lamp_every / 2, height - 0.19), (width / 2 - 0.1, y, height - 0.08)]
        y += lamp_every; i += 1
    if len(pts) > 1:
        dc.tube(pts, 0.008, cable)
    if duct:
        yellow = dc.mat('duct', (0.75, 0.48, 0.03), 0.45)
        dp = [(-width / 2 + 0.12, k * 0.6 - 1, height - 0.2 - (0.025 if k % 2 else 0)) for k in range(int((end + 1) / 0.6) + 1)]
        dc.tube(dp, 0.075, yellow)
        k = -1.0
        while k < end:
            pts_ = [(-width / 2 + 0.12 + math.cos(a / 20 * math.tau) * 0.079, k, height - 0.2 + math.sin(a / 20 * math.tau) * 0.079) for a in range(21)]
            dc.tube(pts_, 0.006, dc.mat('duct-ring', (0.3, 0.2, 0.02), 0.5))
            k += 0.3
    dc.world((0.0, 0.0, 0.0))
    return dict(lamps=lamps, end=end, height=height)


def cutaway(x0=-4.0, x1=44.0, depth=4.2, house_x=0.0, bank_x=36.0, night=True, tunnel_to=None, lamps=True, seed=8,
            vault_room=True, avenue=(13.0, 27.0), tunnel_h=1.15, bank_name='BANK', house_sign=''):
    """the ground cut open, seen from -Y: street, houses and the bank above, soil strata and the tunnel below.
    1 unit = 1 m, the drawing is compressed along x. Returns positions; tunnel floor is at z = -depth."""
    r = random.Random(seed)
    tunnel_to = bank_x if tunnel_to is None else tunnel_to
    zt, zb = -depth + tunnel_h, -depth
    W = x1 - x0
    bands = [(0.0, -0.45, '#4b4542'), (-0.45, -1.5, '#8d5a33'), (-1.5, -2.7, '#b37740'), (-2.7, -3.6, '#7c4a2c'), (-3.6, -6.0, '#5a3524'), (-6.0, -10.0, '#38241c')]

    def soil(c):
        col = dc.lin(c)
        return dc.noisy(f'cut{c}', tuple(v * 0.45 for v in col), tuple(min(1, v * 1.15) for v in col), scale=2.2, rough=(0.8, 0.95), bump=1.0, bump_scale=8)

    def face(a, b, top, bot, m, y=0.0, wob=0.12, k=0):
        nx = max(2, int((b - a) / 0.5))
        verts, faces = [], []
        from mathutils import noise as nz
        for i in range(nx + 1):
            x = a + (b - a) * i / nx
            tz = top + (nz.noise(Vector((x * 0.5, top * 3, 0))) * wob if top not in (0.0, zt, zb) else 0)
            bz = bot + (nz.noise(Vector((x * 0.5, bot * 3, 0))) * wob if bot not in (0.0, zt, zb, -10.0) else 0)
            verts += [(x, y, bz), (x, y, tz)]
        for i in range(nx):
            faces.append((i * 2, i * 2 + 2, i * 2 + 3, i * 2 + 1))
        dc.obj('cut', verts, faces, m)
    # soil face, leaving the tunnel open
    tx0, tx1 = house_x - 0.6, tunnel_to
    for top, bot, c in bands:
        m = soil(c)
        if top > zb and bot < zt:
            for a, b in ((x0, tx0), (tx1, x1)):
                face(a, b, top, bot, m)
            if top > zt:
                face(tx0, tx1, top, zt, m)
            if bot < zb:
                face(tx0, tx1, zb, bot, m)
        else:
            face(x0, x1, top, bot, m)
    pebble = dc.noisy('pebble', (0.12, 0.09, 0.07), (0.4, 0.33, 0.26), scale=8)
    proto = dc.sphere(1, (0, 0, -100), pebble, seg=8)
    dc.lumpy(proto, 0.35, scale=1.4, sub=1)
    for i in range(420):
        x, z = r.uniform(x0, x1), r.uniform(-7.5, -0.5)
        if tx0 - 0.1 < x < tx1 and zb - 0.12 < z < zt + 0.12:
            continue
        dc.copy(proto, at=(x, 0.0, z), scale=r.uniform(0.015, 0.09) if r.random() < 0.95 else r.uniform(0.1, 0.22))
    bpy.data.objects.remove(proto)
    # the tunnel channel
    canvas = dc.noisy('cut-canvas', (0.1, 0.065, 0.03), (0.3, 0.2, 0.09), scale=2.5, rough=(0.85, 0.95), bump=1.0, bump_scale=9)
    wood = dc.mat('cut-wood', (0.36, 0.19, 0.07), 0.65)
    ln = tx1 - tx0; mx = (tx0 + tx1) / 2
    dc.box((ln, 0.1, tunnel_h), (mx, 1.0, (zt + zb) / 2), canvas)
    dc.box((ln, 1.0, 0.1), (mx, 0.5, zb - 0.05), soil('#5a3524')); dc.box((ln, 1.0, 0.1), (mx, 0.5, zt + 0.05), soil('#7c4a2c'))
    x = tx0 + 0.3
    while x < tx1:
        for y in (0.08, 0.92):
            dc.box((0.09, 0.09, tunnel_h), (x, y, (zt + zb) / 2), wood)
        dc.box((0.11, 1.0, 0.09), (x, 0.5, zt - 0.045), wood)
        x += 1.25
    lights = []
    if lamps:
        x = tx0 + 0.9
        while x < tx1:
            col = dc.lin('#ffaa4d')
            m = dc.glow(f'clamp{len(lights)}', col, 20)
            dc.sphere(0.055, (x, 0.8, zt - 0.16), m, seg=10)
            l = dc.light('point', (x, 0.45, zt - 0.22), 16, col, size=0.05, shadow=False)
            lights.append((m, l, x))
            x += 2.5
    # ground surface going back
    road = dc.wet('cut-road') if night else dc.pbr('asphalt_02', 3.0)
    pave = dc.pbr('concrete_pavement', 2.0, tint=(0.4, 0.38, 0.36))
    dc.box((W, 18, 0.1), ((x0 + x1) / 2, 9, -0.05), pave)
    a0, a1 = avenue
    dc.box((a1 - a0, 18.1, 0.1), ((a0 + a1) / 2, 9, -0.035), road)
    lane = dc.mat('lane', (0.5, 0.38, 0.1), 0.5, emit=(0.5, 0.38, 0.1), es=0.3)
    y = 0.6
    while y < 17:
        dc.box((0.14, 1.4, 0.02), ((a0 + a1) / 2, y, 0.02), lane); y += 3
    for sx in (a0, a1):
        dc.box((0.25, 18, 0.18), (sx, 9, 0.09), dc.mat('kerb', (0.35, 0.34, 0.32), 0.7))
    cars = []
    for i, (cx, cy, kind, col, v) in enumerate(((a0 + 3.2, 2.0, 'sedan', '#c9ccd1', 7.0), (a0 + 7.3, 12.0, 'hatch', '#b3261b', -8.0),
                                              (a0 + 10.8, 6.0, 'sedan', '#14355c', -6.5), (a0 + 3.2, 14.0, 'hatch', '#e0a41c', 6.0))):
        c = vehicles.car(kind, dc.lin(col), at=(cx, cy, 0.02), turn=90 if v > 0 else -90, lights=night, beams=False)
        cars.append((c, cy, v))
    # houses on both pavements
    cols = ['#c9763d', '#3c7f86', '#d9c083', '#b04d36', '#607d5a', '#9a7f9c']
    warm = dc.glow('cut-win', dc.lin('#ffb060'), 3.0 if night else 0.2)
    dark = dc.mat('cut-glass', (0.01, 0.02, 0.028), 0.08, metal=0.5)

    def house(cx, cy, w, h, c, lit_bias=0.6):
        m = dc.pbr('painted_plaster_wall', 2.0, tint=dc.lin(c), name=f'wall-{c}')
        dc.box((w, 3.0, h), (cx, cy, h / 2), m, bevel=0.03)
        dc.box((w + 0.25, 3.3, 0.22), (cx, cy, h + 0.11), dc.pbr('clay_roof_tiles', 1.4), bevel=0.03)
        n = max(1, int(w / 1.6))
        for i in range(n):
            x = cx - w / 2 + (i + 0.5) * w / n
            for z in ([1.4] if h < 4 else [1.3, 3.2]):
                dc.box((0.7, 0.06, 0.9), (x, cy - 1.52, z), warm if r.random() < lit_bias else dark)
    for a, b, y0 in ((x0 + 0.4, house_x - 2.6, 4.0), (house_x + 2.6, a0 - 0.8, 4.0), (x0 + 0.5, a0 - 0.8, 12.0)):
        x = a
        while x < b - 1.5:
            w = min(r.uniform(2.6, 4.6), b - x)
            house(x + w / 2, y0, w - 0.15, r.uniform(2.8, 4.6), cols[r.randrange(len(cols))], 0.4)
            x += w
    # the rented house
    house(house_x, 3.2, 4.6, 3.3, '#e8a04c', 1.0)
    if house_sign:
        props.sign(house_sign, '', (house_x, 1.62, 2.55), w=3.6, h=0.55)
    for k in range(3):
        props.turf_roll((house_x - 1.6 + k * 0.36, 1.2, 0), r=0.16, w=1.1, lying=False)
    dc.light('point', (house_x, 0.9, 1.6), 60, dc.lin('#ffa648'), size=0.3)
    # the bank
    bank = dc.pbr('concrete_wall_004', 3.0, tint=(0.62, 0.66, 0.68), name='bank-wall')
    bx0 = bank_x - 6
    bw = x1 - 0.5 - bx0
    dc.box((bw, 9, 9.0), (bx0 + bw / 2, 7.5, 4.5), bank, bevel=0.08)
    for i in range(int(bw / 1.3)):
        x = bx0 + 0.8 + i * 1.3
        dc.box((0.28, 0.5, 8.2), (x - 0.55, 2.85, 4.4), bank)
        for z in (1.5, 3.6, 5.7, 7.8):
            dc.box((0.72, 0.06, 1.35), (x, 2.98, z), dc.glow('bank-win', dc.lin('#9fdcff'), 1.3) if (i * 7 + int(z)) % 5 == 0 else dark)
    dc.text(bank_name, (bx0 + bw / 2, 2.5, 9.65), 1.05, dc.glow('bank-name', dc.lin('#f2e6c8'), 3.0))
    # the vault under the bank floor
    if vault_room:
        steel = dc.mat('cut-vault', (0.2, 0.24, 0.27), 0.4, metal=0.8)
        vx0, vx1 = tunnel_to - 2.6, tunnel_to + 3.6
        vz0, vz1 = -2.4, -0.45
        dc.box((vx1 - vx0, 0.1, vz1 - vz0), ((vx0 + vx1) / 2, 0.95, (vz0 + vz1) / 2), steel)
        for z in (vz0, vz1):
            dc.box((vx1 - vx0 + 0.4, 1.0, 0.22), ((vx0 + vx1) / 2, 0.42, z), dc.noisy('slab', (0.16, 0.15, 0.14), (0.4, 0.38, 0.35), scale=10, bump=0.8))
        for x in (vx0 - 0.1, vx1 + 0.1):
            dc.box((0.22, 1.0, vz1 - vz0 + 0.2), (x, 0.42, (vz0 + vz1) / 2), dc.mats if False else steel)
        k = 0
        x = vx0 + 0.9
        while x < vx1 - 0.4:
            if abs(x - tunnel_to) > 1.0:
                props.stack((x, 0.35, vz0 + 0.12), 4, 3, 9, seed=k + seed)
                props.stack((x, 0.35, vz0 + 0.36), 4, 2, 6, seed=k + seed + 9)
            x += 1.05; k += 1
        dc.light('area', ((vx0 + vx1) / 2, -0.3, vz1 - 0.2), 40, dc.lin('#bfe6ff'), size=1.0, target=((vx0 + vx1) / 2, 0.6, vz0))
        # the way up into the vault
        dc.box((0.9, 0.06, vz0 - zt + 0.12), (tunnel_to, -0.012, (vz0 + zt) / 2), dc.mat('rise', (0.015, 0.008, 0.004), 0.9))
        dc.light('point', (tunnel_to, -0.35, (vz0 + zt) / 2), 30, dc.lin('#ff9a40'), size=0.1, shadow=False)
    if night:
        dc.world((0.003, 0.014, 0.024), 1.0, horizon=(0.015, 0.06, 0.075))
        dc.light('sun', (0, 0, 20), 0.55, dc.lin('#5fb4d6'), size=2, target=(3, 6, 10))
        dc.light('area', ((x0 + x1) / 2, -9, 3), 1100, dc.lin('#d8e4ee'), size=14, target=((x0 + x1) / 2, 0, -3))
        dc.light('area', ((x0 + x1) / 2, -5, -3.5), 160, dc.lin('#ffd2a0'), size=10, target=((x0 + x1) / 2, 1, -3.6), shadow=False)
        for sx in (a0 - 0.4, a1 + 0.4, x0 + 6):
            dc.cyl(0.09, 6.0, (sx, 3.0, 3.0), dc.mat('pole', (0.02, 0.02, 0.022), 0.5, metal=0.7))
            dc.sphere(0.2, (sx, 3.0, 6.1), dc.glow('sodium', dc.lin('#ffa53c'), 30))
            dc.light('point', (sx, 2.6, 5.8), 260, dc.lin('#ffa53c'), size=0.2, vol=1.5, shadow=False)
    else:
        dc.world((0.16, 0.36, 0.68), 0.6, horizon=(1.0, 0.62, 0.34))
        dc.light('sun', (0, 0, 20), 3.5, dc.lin('#ffd29a'), size=1.2, target=(5, 8, 10))
    return dict(zb=zb, zt=zt, lights=lights, cars=cars, house=Vector((house_x, 0, 0)), bank=Vector((bank_x, 0, 0)))


def drive(S, cars, span=18.0):
    def fn(t, fr):
        for c, y0, v in cars:
            c.location.y = (y0 + v * t) % span
            c.keyframe_insert('location', frame=fr)
    S.every(fn)


def highway(S, scroll=16.0, length=260.0, seed=9, dawn=True, bush_near=True):
    """an empty road at sunrise along +X; the ground and posts scroll toward -X so a parked truck looks fast"""
    r = random.Random(seed)
    dc.box((600, 9, 0.2), (0, 0, -0.1), dc.pbr('asphalt_02', 3.5, tint=(0.6, 0.6, 0.62), rough_mul=0.8, name='hw-road'))
    dry = dc.noisy('hw-ground', dc.lin('#5b4726'), dc.lin('#9a7a3e'), scale=0.25, rough=(0.85, 0.95), bump=0.8, bump_scale=3)
    dc.box((900, 500, 0.2), (0, 0, -0.25), dry)
    movers = []
    paint = dc.mat('hw-paint', (0.7, 0.6, 0.3), 0.55)
    for i in range(34):
        movers.append((dc.box((3.0, 0.16, 0.012), (0, 0, 0.012), paint), i * 6.0, 0, 34 * 6.0))
    for y in (-4.2, 4.2):
        dc.box((600, 0.12, 0.012), (0, y, 0.012), dc.mat('edge-paint', (0.7, 0.7, 0.68), 0.55))
    wood = dc.mat('epole', (0.05, 0.04, 0.035), 0.8)
    for i in range(14):
        g = dc.group('post', (0, 7.5, 0))
        dc.cyl(0.11, 8, (0, 0, 4), wood, parent=g, seg=8); dc.box((0.1, 1.4, 0.1), (0, 0, 7.6), wood, parent=g)
        movers.append((g, i * 18.0, 7.5, 14 * 18.0))
    leaf = dc.noisy('bush', (0.012, 0.035, 0.008), (0.1, 0.12, 0.03), scale=2, rough=(0.8, 0.95))
    proto = dc.sphere(1, (0, 0, -100), leaf, seg=12); dc.lumpy(proto, 0.5, scale=1.7, sub=1)
    for i in range(130):
        y = r.choice([-1, 1]) * r.uniform(8, 60); s = r.uniform(0.5, 2.2) * (1.8 if r.random() < 0.08 else 1)
        if not bush_near and -22 < y < 0:
            y = -y
        o = dc.copy(proto, at=(0, y, s * 0.4), scale=(s, s, s * r.uniform(0.6, 1.1)))
        movers.append((o, r.uniform(0, length), y, length))
    bpy.data.objects.remove(proto)
    hill = dc.mat('hills', dc.lin('#4b3a56'), 0.95, emit=dc.lin('#6b4a63'), es=0.25)
    for i in range(16):
        x = -420 + i * 58 + r.uniform(-20, 20)
        o = dc.sphere(1, (x, 260 + r.uniform(-30, 30), 0), hill, seg=20, scale=(r.uniform(35, 70), 20, r.uniform(9, 26)))
    dc.world(dc.lin('#1d3a63'), 1.0, horizon=dc.lin('#f08a3c'))
    dc.light('sun', (0, 0, 10), 5.0, dc.lin('#ffb060'), size=1.5, target=(-8, 4.5, 8.4))
    dc.light('sun', (0, 0, 10), 0.8, dc.lin('#5fa6d0'), size=3, target=(4, 6, 6))

    def fn(t, fr):
        for o, x0, y, span in movers:
            o.location.x = (x0 - scroll * t) % span - span / 2
            o.keyframe_insert('location', frame=fr)
    S.every(fn)
