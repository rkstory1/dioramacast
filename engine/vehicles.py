"""Cars built in code (no brands): sedan, hatch, pickup, police, truck cab, car transporter. A car faces +X."""
import bpy, math, random
from mathutils import Vector
import dc

PROFILES = {
    # (x, z) side outline of the lower body, then of the glass house. length about 4.2 m
    'sedan': ([(-2.1, 0.42), (-2.12, 0.78), (-1.95, 0.95), (-1.25, 1.0), (0.75, 1.0), (1.85, 0.86), (2.1, 0.68), (2.1, 0.36), (1.9, 0.26), (-1.95, 0.26)],
              [(-1.3, 0.98), (-0.75, 1.42), (-0.05, 1.47), (0.3, 1.42), (1.0, 0.98)]),
    'hatch': ([(-1.85, 0.42), (-1.9, 0.9), (-1.75, 1.0), (0.75, 1.0), (1.7, 0.86), (1.9, 0.68), (1.9, 0.36), (1.7, 0.26), (-1.7, 0.26)],
              [(-1.82, 0.98), (-1.55, 1.46), (-0.2, 1.52), (0.3, 1.44), (0.95, 0.98)]),
    'pickup': ([(-2.3, 0.5), (-2.32, 1.08), (-0.35, 1.08), (0.9, 1.08), (2.0, 0.96), (2.25, 0.76), (2.25, 0.42), (2.0, 0.34), (-2.1, 0.34)],
               [(-0.45, 1.06), (-0.35, 1.72), (0.6, 1.72), (1.15, 1.06)]),
}


def _prism(outline, width, m, taper=1.0, z_taper=(0, 1), name='body', bevel=0.09, parent=None):
    n = len(outline)
    zmin, zmax = min(p[1] for p in outline), max(p[1] for p in outline)
    verts = []
    for side in (-1, 1):
        for x, z in outline:
            u = (z - zmin) / max(1e-6, zmax - zmin)
            verts.append((x, side * width / 2 * (1 - (1 - taper) * u), z))
    faces = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, i + n, j + n, j))
    o = dc.obj(name, verts, faces, m)
    bpy.context.view_layer.objects.active = o
    import bmesh
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
    md = o.modifiers.new('bv', 'BEVEL'); md.width = bevel; md.segments = 4; md.limit_method = 'ANGLE'; md.harden_normals = True
    for p in o.data.polygons:
        p.use_smooth = True
    if parent:
        o.parent = parent
    return o


def paint(col, rough=0.28):
    return dc.mat(f'paint{col}', col, rough, metal=0.35, coat=1.0)


def wheel(at, r=0.34, w=0.24, parent=None):
    tyre = dc.mat('tyre', (0.006, 0.006, 0.007), 0.75)
    rim = dc.mat('rim', (0.45, 0.47, 0.5), 0.22, metal=1.0)
    g = dc.group('wheel', at, parent=parent)
    o = dc.cyl(r, w, (0, 0, 0), tyre, rot=(90, 0, 0), parent=g, seg=32)
    md = o.modifiers.new('bv', 'BEVEL'); md.width = 0.06; md.segments = 3
    sy = -1 if at[1] < 0 else 1
    dc.cyl(r * 0.62, 0.02, (0, sy * (w / 2 + 0.002), 0), dc.mat('rim-dark', (0.05, 0.05, 0.055), 0.4, metal=0.8), rot=(90, 0, 0), parent=g)
    for k in range(5):
        a = k / 5 * math.tau
        dc.box((r * 0.55, 0.025, 0.045), (math.cos(a) * r * 0.3, sy * (w / 2 + 0.012), math.sin(a) * r * 0.3), rim,
               rot=(0, -math.degrees(a), 0), bevel=0.008, parent=g)
    dc.cyl(r * 0.14, 0.05, (0, sy * (w / 2 + 0.015), 0), rim, rot=(90, 0, 0), parent=g)
    return g


def car(kind='sedan', col=None, at=(0, 0, 0), turn=0.0, lights=True, police=False, beams=False, parent=None, name='car', police_text='POLICE'):
    col = col if col is not None else dc.lin('#8a1d17')
    g = dc.group(name, at, rot=(0, 0, turn), parent=parent)
    body, glasshouse = PROFILES[kind]
    W = 1.86 if kind == 'pickup' else 1.76
    P = paint(col)
    glass = dc.mat('car-glass', (0.01, 0.018, 0.024), 0.04, metal=0.6, spec=1.0)
    trim = dc.mat('car-trim', (0.008, 0.008, 0.009), 0.45)
    hull = _prism(body, W, P, taper=0.94, parent=g, bevel=0.14)
    # wheel arches
    wx = (1.38 if kind != 'hatch' else 1.25)
    for sx in (-wx, wx + 0.05):
        cutter = dc.cyl(0.42, W + 0.4, (sx, 0, 0.34), None, rot=(90, 0, 0), seg=32)
        cutter.parent = g; cutter.hide_render = True; cutter.hide_viewport = True
        md = hull.modifiers.new('arch', 'BOOLEAN'); md.object = cutter; md.operation = 'DIFFERENCE'; md.solver = 'EXACT'
        dc.box((0.9, W - 0.5, 0.5), (sx, 0, 0.45), trim, parent=g)
    _prism(glasshouse, W - 0.22, glass, taper=0.78, name='glass', bevel=0.07, parent=g)
    top = max(z for _, z in glasshouse)
    xs = [x for x, z in glasshouse if z > top - 0.1]
    roof = [(min(xs) - 0.02, top - 0.06), (min(xs) + 0.04, top + 0.015), (max(xs) - 0.04, top + 0.015), (max(xs) + 0.02, top - 0.06)]
    _prism(roof, (W - 0.22) * 0.8, P, name='roof', bevel=0.03, parent=g)
    mid = (min(xs) + max(xs)) / 2
    for s in (-1, 1):
        dc.rod((mid, s * (W / 2 - 0.135), 0.99), (mid, s * (W * 0.39 - 0.06), top - 0.02), 0.035, P).parent = g
        dc.box((0.16, 0.14, 0.1), (glasshouse[-1][0] - 0.05, s * (W / 2 + 0.03), 1.08), P, bevel=0.035, parent=g)
        for x in (-wx, wx + 0.05):
            wheel((x, s * (W / 2 - 0.14), 0.34), parent=g)
        dc.box((0.22, 0.02, 0.03), (mid - 0.3, s * (W / 2 - 0.015), 0.88), trim, parent=g)
    front = max(x for x, _ in body); back = min(x for x, _ in body)
    hl = dc.glow('headlight', (1.0, 0.92, 0.75), 18) if lights else dc.mat('hl-off', (0.6, 0.62, 0.65), 0.1, metal=0.8)
    tl = dc.glow('taillight', (1.0, 0.02, 0.01), 7) if lights else dc.mat('tl-off', (0.25, 0.005, 0.003), 0.2)
    for s in (-1, 1):
        dc.box((0.08, 0.38, 0.12), (front - 0.02, s * W * 0.3, 0.68), hl, bevel=0.03, parent=g)
        dc.box((0.07, 0.34, 0.13), (back + 0.01, s * W * 0.31, 0.8), tl, bevel=0.025, parent=g)
    dc.box((0.07, W * 0.42, 0.16), (front - 0.01, 0, 0.55), trim, bevel=0.025, parent=g)
    dc.box((0.14, W * 0.98, 0.2), (front - 0.07, 0, 0.38), trim, bevel=0.07, parent=g)
    dc.box((0.14, W * 0.98, 0.2), (back + 0.07, 0, 0.42), trim, bevel=0.07, parent=g)
    dc.box((0.02, 0.45, 0.12), (front + 0.012, 0, 0.42), dc.mat('plate', (0.7, 0.7, 0.68), 0.4), parent=g)
    if beams and lights:
        for s in (-1, 1):
            dc.light('spot', (front + 0.1, s * W * 0.3, 0.68), 120, (1.0, 0.9, 0.72), size=0.05, spot=55, blend=0.8,
                     target=(front + 8, s * W * 0.3, 0.0), parent=g, vol=1.6, shadow=False)
    if police:
        bar = dc.box((0.28, 1.1, 0.07), (-0.05, 0, top + 0.07), trim, bevel=0.02, parent=g)
        red = dc.glow('pol-red', (1, 0.01, 0.01), 40); blue = dc.glow('pol-blue', (0.02, 0.12, 1), 40)
        a = dc.box((0.22, 0.4, 0.1), (-0.05, -0.3, top + 0.15), red, bevel=0.03, parent=g)
        b = dc.box((0.22, 0.4, 0.1), (-0.05, 0.3, top + 0.15), blue, bevel=0.03, parent=g)
        la = dc.light('point', (-0.05, -0.45, top + 0.35), 250, (1, 0.02, 0.02), size=0.1, parent=g, shadow=False)
        lb = dc.light('point', (-0.05, 0.45, top + 0.35), 250, (0.03, 0.15, 1), size=0.1, parent=g, shadow=False)
        dc.box((3.3, 0.012, 0.2), (0, -W / 2 * 0.985, 0.72), dc.mat('pol-stripe', (0.75, 0.75, 0.72), 0.4), parent=g)
        dc.text(police_text, (0, -W / 2 - 0.004, 0.72), 0.17, dc.mat('pol-ink', (0.005, 0.01, 0.05), 0.5), parent=g)
        g['police'] = [a.name, b.name, la.name, lb.name]
    return g


def flash(S, police_car, rate=2.6):
    a, b, la, lb = (bpy.data.objects[n] for n in police_car['police'])

    def fn(t, fr):
        on = int(t * rate * 2) % 2 == 0
        for o, v in ((a, on), (b, not on)):
            o.hide_render = not v; o.keyframe_insert('hide_render', frame=fr)
        la.data.energy = 320 if on else 0; lb.data.energy = 0 if on else 320
        la.data.keyframe_insert('energy', frame=fr); lb.data.keyframe_insert('energy', frame=fr)
    S.every(fn)


def transporter(at=(0, 0, 0), turn=0.0, cars=8, seed=1):
    """a truck with cars on two decks. Returns (root, list of cars). Faces +X, rear end at about x=-12."""
    r = random.Random(seed)
    g = dc.group('transporter', at, rot=(0, 0, turn))
    red = paint(dc.lin('#b3261b')); steel = dc.mat('trailer', (0.16, 0.17, 0.19), 0.38, metal=0.85)
    glass = dc.mat('car-glass', (0.01, 0.018, 0.024), 0.04, metal=0.6, spec=1.0); trim = dc.mat('car-trim', (0.008, 0.008, 0.009), 0.45)
    cab = [(-0.9, 0.85), (-0.9, 3.05), (0.9, 3.05), (1.45, 2.2), (1.55, 1.15), (1.5, 0.75), (-0.8, 0.75)]
    c = dc.group('cab', (4.2, 0, 0), parent=g)
    _prism(cab, 2.45, red, parent=c, bevel=0.18)
    _prism([(0.62, 2.12), (0.62, 2.9), (0.96, 2.9), (1.43, 2.17)], 2.47, glass, parent=c, bevel=0.04)
    hl = dc.glow('headlight', (1.0, 0.92, 0.75), 18)
    for s in (-1, 1):
        dc.box((0.06, 0.4, 0.16), (1.55, s * 0.8, 1.05), hl, bevel=0.03, parent=c)
        dc.light('spot', (1.7, s * 0.8, 1.05), 300, (1, 0.9, 0.72), size=0.08, spot=50, blend=0.8, target=(14, s * 0.8, 0), parent=c, vol=1.5, shadow=False)
        dc.box((0.05, 0.02, 0.5), (1.2, s * 1.35, 2.2), trim, parent=c)
        for x in (0.9, -0.6):
            wheel((x, s * 1.02, 0.52), r=0.52, w=0.36, parent=c)
    dc.box((1.4, 2.3, 0.3), (1.9, 0, 0.75), steel, bevel=0.05, parent=g)
    for s in (-1, 1):
        for z in (1.15, 3.05):
            dc.box((14.6, 0.09, 0.14), (-4.6, s * 1.22, z), steel, bevel=0.02, parent=g)
        for x in (-11.8, -8.6, -5.4, -2.2, 1.0, 2.6):
            dc.box((0.1, 0.09, 2.1), (x, s * 1.22, 2.1), steel, bevel=0.015, parent=g)
        for x in (-10.6, -9.4, -8.2):
            wheel((x, s * 1.02, 0.52), r=0.52, w=0.36, parent=g)
        for x in (-11.95,):
            dc.box((0.06, 0.3, 0.16), (x, s * 1.0, 1.1), dc.glow('taillight', (1.0, 0.02, 0.01), 7), parent=g)
    out = []
    cols = ['#c9ccd1', '#7d1f19', '#14355c', '#d9a21b', '#e8e6df', '#1d1f23', '#2d6a4f', '#8a8f98', '#a33a1f', '#243b6b']
    k = 0
    for z in (1.2, 3.1):
        for x in (-9.9, -5.5, -1.1, 2.0 if z > 2 else None):
            if x is None or k >= cars:
                continue
            out.append(car(['hatch', 'sedan'][k % 2], dc.lin(cols[(k + seed) % len(cols)]), at=(x, 0, z - 0.02), lights=False, parent=g))
            k += 1
    return g, out
