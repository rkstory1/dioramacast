"""Things built in code: money, sacks, rubble, dust, rain, glass breaking, signs, tools, caps."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix, Euler, noise
import dc

# ---------------------------------------------------------------- money
_note = None


def _digit_mask(img, x, y, w, h, ch):
    seg = {'5': 'afgcd', '0': 'abcdef', '1': 'bc', '2': 'abged', '3': 'abgcd'}[ch]
    t = max(2, w // 5)
    r = {'a': (x, y + h - t, w, t), 'b': (x + w - t, y + h // 2, t, h // 2), 'c': (x + w - t, y, t, h // 2),
         'd': (x, y, w, t), 'e': (x, y, t, h // 2), 'f': (x, y + h // 2, t, h // 2), 'g': (x, y + h // 2 - t // 2, w, t)}
    for s in seg:
        a, b, c, d = r[s]
        img[b:b + d, a:a + c] = (0.16, 0.06, 0.02, 1)


def note_image():
    """a generic orange-brown '50' note. Deliberately not a copy of any real banknote."""
    global _note
    if _note and _note.name in bpy.data.images:
        return _note
    import numpy as np
    W, H = 256, 118
    img = np.zeros((H, W, 4), np.float32)
    x = np.linspace(0, 1, W)[None, :]; y = np.linspace(0, 1, H)[:, None]
    base = np.array([0.72, 0.43, 0.20]); light = np.array([0.93, 0.76, 0.52])
    mix = (0.5 + 0.5 * np.sin(x * 9 + np.sin(y * 7) * 2))[..., None] * 0.35 + (x * 0.4)[..., None]
    img[..., :3] = base + (light - base) * np.clip(mix, 0, 1)
    img[..., 3] = 1
    rings = (np.sin(np.hypot((x - 0.66) * W, (y - 0.5) * H) * 0.7) > 0.6) & (np.hypot((x - 0.66) * W, (y - 0.5) * H) < 44)
    img[..., :3][rings] *= 0.72
    for a, b, c, d in ((5, 5, W - 10, 3), (5, H - 8, W - 10, 3), (5, 5, 3, H - 10), (W - 8, 5, 3, H - 10)):
        img[b:b + d, a:a + c] = (0.3, 0.14, 0.05, 1)
    _digit_mask(img, 18, 36, 26, 48, '5'); _digit_mask(img, 52, 36, 26, 48, '0')
    _digit_mask(img, W - 56, 14, 14, 22, '5'); _digit_mask(img, W - 36, 14, 14, 22, '0')
    im = bpy.data.images.new('note', W, H, alpha=True)
    im.pixels.foreach_set(img.ravel()); im.pack()
    _note = im
    return im


def _note_mat():
    if 'note' in dc._mats:
        return dc._mats['note']
    m = bpy.data.materials.new('note'); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N.get('Principled BSDF'); b.inputs['Roughness'].default_value = 0.75
    t = N.new('ShaderNodeTexImage'); t.image = note_image()
    L.new(t.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Emission Strength'].default_value = 0.04
    L.new(t.outputs['Color'], b.inputs['Emission Color'])
    dc._mats['note'] = m
    return m


_bundle = None


def bundle(at=(0, 0, 0), turn=0.0, tilt=0.0, parent=None):
    """a strap of 50s, real size (15 x 7 x 2 cm), bottom at 'at'"""
    global _bundle
    if _bundle is None or _bundle[0] not in bpy.data.meshes:
        o = dc.box((0.156, 0.07, 0.022), (0, 0, 0), None, name='bundle')
        me = o.data; bpy.data.objects.remove(o)
        side = dc.noisy('note-side', (0.35, 0.2, 0.1), (0.75, 0.55, 0.32), scale=900, bump=0.0)
        band = dc.mat('note-band', (0.78, 0.72, 0.6), 0.6)
        me.materials.append(_note_mat()); me.materials.append(side); me.materials.append(band)
        uv = me.uv_layers.new()
        for p in me.polygons:
            top = abs(p.normal.z) > 0.9
            p.material_index = 0 if top else 1
            for li in p.loop_indices:
                v = me.vertices[me.loops[li].vertex_index].co
                uv.data[li].uv = (v.x / 0.156 + 0.5, v.y / 0.07 + 0.5)
        bm = bmesh.new(); bm.from_mesh(me)
        g = bmesh.ops.create_cube(bm, size=1)
        for v in g['verts']:
            v.co = Vector((v.co.x * 0.026, v.co.y * 0.0715, v.co.z * 0.0235))
        for f in {f for v in g['verts'] for f in v.link_faces}:
            f.material_index = 2
        bm.to_mesh(me); bm.free()
        me.name = 'bundle-mesh'
        _bundle = (me.name,)
    o = bpy.data.objects.new('bundle', bpy.data.meshes[_bundle[0]]); dc.link(o)
    o.location = Vector(at) + Vector((0, 0, 0.012))
    o.rotation_euler = (math.radians(tilt), 0, math.radians(turn))
    if parent:
        o.parent = parent
    return o


def stack(at, nx=3, ny=2, nz=4, seed=0, jitter=1.0, turn=0.0, parent=None, fill=1.0):
    r = random.Random(seed)
    g = dc.group('stack', at, rot=(0, 0, turn), parent=parent)
    for k in range(nz):
        for i in range(nx):
            for j in range(ny):
                if k > 0 and r.random() > fill - k * 0.03:
                    continue
                bundle(((i - (nx - 1) / 2) * 0.165 + r.uniform(-0.006, 0.006) * jitter,
                        (j - (ny - 1) / 2) * 0.078 + r.uniform(-0.004, 0.004) * jitter, k * 0.0235),
                       turn=r.uniform(-4, 4) * jitter, parent=g)
    return g


def scatter_notes(center, rx, ry, n=20, seed=1, z=0.002):
    r = random.Random(seed)
    m = _note_mat()
    out = []
    for i in range(n):
        o = dc.obj('note', [(-0.075, -0.035, 0), (0.075, -0.035, 0), (0.075, 0.035, 0), (-0.075, 0.035, 0)], [(0, 1, 2, 3)], m)
        uv = o.data.uv_layers.new()
        for k, c in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
            uv.data[k].uv = c
        o.location = (center[0] + r.uniform(-rx, rx), center[1] + r.uniform(-ry, ry), center[2] + z + r.random() * 0.006)
        o.rotation_euler = (r.uniform(-0.08, 0.08), r.uniform(-0.08, 0.08), r.uniform(0, 6.3))
        out.append(o)
    return out


# ---------------------------------------------------------------- sacks, rubble, dust
def sack(at, h=0.55, col=None, seed=0, parent=None, turn=0):
    m = dc.noisy(f'sack{col}', tuple(c * 0.7 for c in (col or (0.35, 0.3, 0.2))), col or (0.35, 0.3, 0.2), scale=14, rough=(0.7, 0.9), bump=0.5, bump_scale=120)
    o = dc.box((h * 0.75, h * 0.55, h), (0, 0, 0), m, name='sack')
    dc.lumpy(o, h * 0.07, scale=4 / h, sub=6, seed=seed)
    for v in o.data.vertices:
        u = v.co.z / h + 0.5
        k = 1.0 - 0.45 * max(0, u - 0.6) / 0.4
        k2 = 1.0 + 0.12 * math.sin(math.pi * min(1, u * 1.4))
        v.co.x *= k * k2; v.co.y *= k * k2
    md = o.modifiers.new('bv', 'SUBSURF'); md.levels = 1; md.render_levels = 1
    o.location = Vector(at) + Vector((0, 0, h / 2))
    o.rotation_euler[2] = math.radians(turn)
    if parent:
        o.parent = parent
    dc.cyl(h * 0.09, h * 0.09, (0, 0, h * 0.52), m, parent=o, seg=10, r2=h * 0.14)
    return o


def rubble(center, rx, ry, n, size=(0.02, 0.12), m=None, seed=2):
    r = random.Random(seed)
    m = m or dc.noisy('rubble', (0.09, 0.08, 0.07), (0.28, 0.25, 0.22), scale=9, bump=0.6)
    protos = []
    for i in range(5):
        o = dc.box((1, 0.8, 0.6), (0, 0, -100), m, name='rock')
        dc.lumpy(o, 0.35, scale=1.7, sub=2, seed=i + seed)
        for p in o.data.polygons:
            p.use_smooth = False
        protos.append(o)
    out = []
    for i in range(n):
        s = r.uniform(*size)
        o = dc.copy(protos[i % 5], at=(center[0] + r.gauss(0, rx / 2), center[1] + r.gauss(0, ry / 2), center[2] + s * 0.2), scale=s)
        o.rotation_euler = (r.uniform(-0.6, 0.6), r.uniform(-0.6, 0.6), r.uniform(0, 6.3))
        out.append(o)
    for p in protos:
        bpy.data.objects.remove(p)
    return out


def dust(S, center, size, n=250, r=0.004, speed=0.03, col=(1.0, 0.8, 0.55), strength=0.55, seed=5):
    """slow motes hanging in the air"""
    rnd = random.Random(seed)
    m = dc.glow(f'mote{col}{strength}', col, strength)
    proto = dc.sphere(1, (0, 0, -100), m, seg=6)
    items = []
    for i in range(n):
        p = Vector([center[k] + rnd.uniform(-size[k] / 2, size[k] / 2) for k in range(3)])
        o = dc.copy(proto, at=p, scale=r * rnd.uniform(0.25, 0.85))
        o.visible_shadow = False
        items.append((o, p, Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-0.3, 1))) * speed, rnd.random() * 9))
    bpy.data.objects.remove(proto)

    def fn(t, fr):
        for o, p, v, ph in items:
            o.location = p + v * t + Vector((math.sin(t * 0.8 + ph), math.cos(t * 0.6 + ph), 0)) * speed * 0.6
            o.keyframe_insert('location', frame=fr)
    S.every(fn)


def rain(S, center, size, n=1500, length=0.35, speed=9.0, radius=0.0035, wind=0.08, strength=0.3, seed=3):
    """falling streaks in a box (center, size). Three layers of one mesh, each wrapping around."""
    rnd = random.Random(seed)
    m = dc.mat(f'rain{strength}', (0.0, 0.0, 0.0), 1, emit=(0.55, 0.72, 0.9), es=strength, alpha=0.5, spec=0)
    H = size[2]
    verts, faces = [], []
    for i in range(n // 3):
        x = rnd.uniform(-size[0] / 2, size[0] / 2); y = rnd.uniform(-size[1] / 2, size[1] / 2); z = rnd.uniform(0, H)
        L = length * rnd.uniform(0.6, 1.4); k = len(verts); a = rnd.uniform(0, math.pi)
        dx, dy = math.cos(a) * radius, math.sin(a) * radius
        for zz in (z, z - H):   # twice, so the loop has no gap
            k = len(verts)
            verts += [(x - dx, y - dy, zz), (x + dx, y + dy, zz), (x + dx + wind * L, y + dy, zz + L), (x - dx + wind * L, y - dy, zz + L)]
            faces.append((k, k + 1, k + 2, k + 3))
    base = dc.obj('rain', verts, faces, m)
    layers = [base, dc.copy(base), dc.copy(base)]
    for o in layers:
        o.visible_shadow = False

    def fn(t, fr):
        for j, o in enumerate(layers):
            d = (t * speed * (1 + j * 0.12) + j * H / 3) % H
            o.location = (center[0] + j * 0.7 - wind * d, center[1] + j * 0.5, center[2] - H / 2 + H - d)
            o.keyframe_insert('location', frame=fr)
    S.every(fn)


def glass_break(S, center, w, h, t, facing=0.0, n=9, speed=3.0, seed=4):
    """a pane in the XZ plane that bursts toward -Y at second t"""
    rnd = random.Random(seed); t0 = S.at(t)
    m = dc.mat('glass-shard', (0.6, 0.8, 0.85), 0.03, metal=0.1, alpha=0.28, spec=1.0, emit=(0.5, 0.75, 0.85), es=0.05)
    grid = []
    for j in range(n + 1):
        row = []
        for i in range(n + 1):
            jx = 0 if i in (0, n) else rnd.uniform(-0.4, 0.4); jz = 0 if j in (0, n) else rnd.uniform(-0.4, 0.4)
            row.append(Vector((-w / 2 + (i + jx) * w / n, 0, -h / 2 + (j + jz) * h / n)))
        grid.append(row)
    pivot = dc.group('glass', center, rot=(0, 0, facing))
    shards = []
    for j in range(n):
        for i in range(n):
            a, b, c, d = grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]
            for tri in ((a, b, c), (a, c, d)):
                mid = (tri[0] + tri[1] + tri[2]) / 3
                o = dc.obj('shard', [v - mid for v in tri], [(0, 1, 2)], m); o.parent = pivot; o.location = mid
                hit = max(0.15, 1 - mid.length / (max(w, h) * 0.7))
                v = Vector((mid.x * 1.3 + rnd.uniform(-.4, .4), -speed * hit * rnd.uniform(0.6, 1.4), mid.z + rnd.uniform(-.3, .9)))
                spin = Vector((rnd.uniform(-9, 9), rnd.uniform(-9, 9), rnd.uniform(-9, 9))) * hit
                shards.append((o, mid, v, spin))

    def fn(tt, fr):
        d = max(0.0, tt - t0)
        d = d if d < 0.25 else 0.25 + (d - 0.25) * 0.35      # slow motion after the hit
        for o, mid, v, spin in shards:
            o.location = mid + v * d + Vector((0, 0, -4.9 * d * d)); o.rotation_euler = spin * d
            o.keyframe_insert('location', frame=fr); o.keyframe_insert('rotation_euler', frame=fr)
    S.every(fn)


# ---------------------------------------------------------------- tools, caps, signs
def spade(pick=False):
    wood = dc.mat('tool-wood', (0.16, 0.09, 0.04), 0.6)
    steel = dc.mat('tool-steel', (0.22, 0.23, 0.25), 0.35, metal=0.9)
    g = dc.group('spade')
    dc.cyl(0.018, 0.62, (0, 0, 0.31), wood, parent=g, seg=10)
    if pick:
        dc.box((0.36, 0.028, 0.03), (0, 0, 0.62), steel, bevel=0.01, parent=g)
    else:
        dc.box((0.17, 0.02, 0.24), (0, 0, 0.72), steel, bevel=0.012, parent=g)
    return g


def headlamp(person, on=True, energy=18, beam=True):
    cap = dc.sphere(0.102, (0, 0, 0), dc.mat('helmet', (0.16, 0.09, 0.012), 0.55), seg=20, scale=(1, 1.14, 0.66))
    head = person.rig.data.bones['head']
    person.on_bone(cap, 'head', (0, -0.012, 0.135))
    cap.scale = (1, 1.14, 0.66)
    l = dc.sphere(0.015, (0, 0, 0), dc.glow('headbulb', (1.0, 0.85, 0.6), 14 if on else 0.1), seg=8)
    person.on_bone(l, 'head', (0, -0.132, 0.13))
    if on and beam:
        s = dc.light('spot', (0, 0, 0), energy, (1.0, 0.82, 0.58), size=0.03, spot=60, blend=0.7, vol=2.0)
        person.on_bone(s, 'head', (0, -0.18, 0.14))
        loc = s.matrix_basis.to_translation()
        s.matrix_basis = Matrix.Translation(loc) @ Euler((math.radians(80), 0, 0)).to_matrix().to_4x4()
    return cap


def cap(person, col=(0.01, 0.012, 0.02), badge=True):
    g = dc.sphere(0.11, (0, 0, 0), dc.mat(f'cap{col}', col, 0.6), seg=18, scale=(1.02, 1.1, 0.55))
    person.on_bone(g, 'head', (0, -0.01, 0.165)); g.scale = (1.02, 1.1, 0.55)
    brim = dc.box((0.13, 0.08, 0.012), (0, 0, 0), dc.mat('brim', (0.005, 0.005, 0.008), 0.3), bevel=0.004)
    person.on_bone(brim, 'head', (0, -0.135, 0.152))


def sign(body, sub, at, w=2.6, h=0.7, rot_z=0.0, bg=None, fg=None, lit=True, parent=None):
    bg = bg or dc.lin('#1f5b36'); fg = fg or dc.lin('#f4ecd2')
    g = dc.group('sign', at, rot=(0, 0, rot_z), parent=parent)
    dc.box((w, 0.06, h), (0, 0, 0), dc.mat(f'signbg{bg}', bg, 0.45), bevel=0.012, parent=g)
    m = dc.mat(f'signfg{fg}', fg, 0.5, emit=fg, es=0.35 if lit else 0.0)
    t = dc.text(body, (0, -0.036, h * 0.12 if sub else 0), h * 0.5, m, parent=g)
    bpy.context.view_layer.update()
    if t.dimensions.x > w * 0.9:
        t.scale.x = w * 0.9 / t.dimensions.x
    if sub:
        s = dc.text(sub, (0, -0.036, -h * 0.28), h * 0.2, m, parent=g)
        bpy.context.view_layer.update()
        if s.dimensions.x > w * 0.9:
            s.scale.x = w * 0.9 / s.dimensions.x
    return g


def turf_roll(at, r=0.17, w=0.9, turn=0.0, parent=None, lying=True):
    green = dc.noisy('turf', (0.012, 0.075, 0.012), (0.07, 0.28, 0.035), scale=55, rough=(0.8, 0.95), bump=1.0, bump_scale=190)
    back = dc.mat('turf-back', (0.025, 0.02, 0.015), 0.9)
    g = dc.group('roll', at, rot=(0, 0, turn), parent=parent)
    if lying:
        dc.cyl(r, w, (0, 0, r), green, rot=(0, 90, 0), parent=g, seg=28)
        for sx in (-1, 1):
            dc.cyl(r * 0.93, 0.004, (sx * (w / 2 + 0.002), 0, r), back, rot=(0, 90, 0), parent=g)
            pts = []
            for i in range(60):
                a = i / 60 * math.tau * 3; rr = r * 0.12 + r * 0.8 * i / 60
                pts.append((sx * (w / 2 + 0.006), math.cos(a) * rr, r + math.sin(a) * rr))
            t = dc.tube(pts, 0.006, green); t.parent = g
    else:
        dc.cyl(r, w, (0, 0, w / 2), green, parent=g, seg=28)
        dc.cyl(r * 0.93, 0.004, (0, 0, w + 0.002), back, parent=g)
        pts = []
        for i in range(60):
            a = i / 60 * math.tau * 3; rr = r * 0.12 + r * 0.8 * i / 60
            pts.append((math.cos(a) * rr, math.sin(a) * rr, w + 0.006))
        t = dc.tube(pts, 0.006, green); t.parent = g
    return g


def soil_bag(at, seed=0, parent=None):
    return sack(at, 0.45, col=(0.24, 0.13, 0.06), seed=seed, parent=parent)
