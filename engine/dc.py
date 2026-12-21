"""dioramacast core. Runs inside Blender. A film is a list of shots; every shot builds its own small world from
scratch, so a shot can be rendered, checked and re-rendered alone. Times inside a shot are seconds from its start;
cues are spoken words ('hole', 'hole#2', 'vault floor', 'grass+0.4')."""
import bpy, bmesh, json, math, os, random, re
from mathutils import Vector, Matrix, Euler, noise

FPS = 30
CACHE = os.path.expanduser(os.environ.get('DIORAMACAST_HOME', '~/.dioramacast'))
ASSETS = os.path.join(CACHE, 'assets')


def V(*a):
    return Vector(a)


def lerp(a, b, u):
    return a + (b - a) * u


def smooth(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def ease(u):
    """camera ease: mostly steady, soft at both ends"""
    u = max(0.0, min(1.0, u))
    return 0.55 * u + 0.45 * smooth(u)


def lin(c):
    """sRGB 0-255 or '#rrggbb' to linear rgb"""
    if isinstance(c, str):
        c = [int(c[i:i + 2], 16) for i in (1, 3, 5)]
    return tuple(((v / 255) / 12.92) if v / 255 <= 0.04045 else (((v / 255 + 0.055) / 1.055) ** 2.4) for v in c[:3])


# ------------------------------------------------------------------ shot context
class Shot:
    def __init__(self, sid, words, t0, t1, project):
        self.id, self.words, self.t0, self.t1, self.project = sid, words, t0, t1, project
        self.dur = t1 - t0
        self.n = max(1, int(round(t1 * FPS)) - int(round(t0 * FPS)))
        self.labels, self.fx, self.anim = [], {}, []
        self.rnd = random.Random(sum(map(ord, sid)))

    def at(self, cue):
        """seconds from the start of this shot for a spoken cue (or a number, returned as it is)"""
        if cue is None:
            return self.dur
        if isinstance(cue, (int, float)):
            return float(cue)
        return word_time(self.words, cue) - self.t0

    def f(self, t):
        return 1 + int(round(t * FPS))

    def label(self, kind, text, sub='', at=0.0, until=None, **kw):
        self.labels.append(dict(kind=kind, text=text, sub=sub, at=round(self.at(at), 3),
                                until=round(self.dur if until is None else self.at(until), 3), **kw))

    def every(self, fn):
        """fn(t) called for every frame while baking (keyframes are inserted by the caller)"""
        self.anim.append(fn)

    def bake(self):
        for i in range(self.n):
            for fn in self.anim:
                fn(i / FPS, i + 1)


def norm(w):
    return re.sub(r'[^a-z0-9]', '', w.lower())


def word_time(words, cue):
    off = 0.0
    m = re.match(r'^(.*?)([+-]\d+(\.\d+)?)$', cue)
    if m:
        cue, off = m.group(1), float(m.group(2))
    nth = 1
    if '#' in cue:
        cue, nth = cue.split('#')
        nth = int(nth)
    want = [norm(x) for x in cue.split()]
    have = [norm(w['w']) for w in words]
    hits = [i for i in range(len(have) - len(want) + 1) if have[i:i + len(want)] == want]
    if len(hits) < nth:
        raise KeyError(f'cue not found: {cue}#{nth}')
    return words[hits[nth - 1]]['s'] + off


# ------------------------------------------------------------------ scene
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _mats.clear(); _assets.clear()


def link(o, col=None):
    (col or bpy.context.scene.collection).objects.link(o)
    return o


def setup_scene(S, samples=16, w=1920, h=1080):
    s = bpy.context.scene
    s.render.engine = 'BLENDER_EEVEE'
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = w, h, 100
    s.render.fps = FPS
    s.frame_start, s.frame_end = 1, S.n
    e = s.eevee
    for a, v in (('taa_render_samples', samples), ('use_shadows', True), ('use_raytracing', True),
                 ('shadow_ray_count', 1), ('shadow_step_count', 6), ('use_fast_gi', True),
                 ('volumetric_tile_size', '8'), ('volumetric_samples', 48), ('use_volumetric_shadows', True),
                 ('volumetric_end', 200.0), ('shadow_pool_size', '512')):
        if hasattr(e, a):
            try:
                setattr(e, a, v)
            except Exception:
                pass
    if hasattr(e, 'ray_tracing_options'):
        e.ray_tracing_options.resolution_scale = '2'
    s.view_settings.view_transform = 'AgX'
    for look in ('AgX - Medium High Contrast', 'Medium High Contrast'):
        try:
            s.view_settings.look = look
            break
        except Exception:
            pass
    s.render.image_settings.file_format = 'PNG'
    s.render.image_settings.color_mode = 'RGB'
    s.render.image_settings.compression = 30
    return s


def world(color=(0.004, 0.012, 0.018), strength=1.0, horizon=None, hdri=None, hdri_strength=0.4, sky=None):
    """flat colour, a two colour gradient (color at the top, horizon at the bottom), or a Poly Haven HDRI"""
    w = bpy.data.worlds.new('w'); bpy.context.scene.world = w
    w.use_nodes = True
    N, L = w.node_tree.nodes, w.node_tree.links
    bg = N.get('Background')
    bg.inputs[1].default_value = strength
    if hdri:
        p = asset_path('hdris', hdri)
        env = N.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(p)
        L.new(env.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = hdri_strength
    elif horizon:
        tc = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Generated'], sep.inputs[0])
        r = N.new('ShaderNodeValToRGB'); L.new(sep.outputs[2], r.inputs[0])
        r.color_ramp.elements[0].position = -0.0; r.color_ramp.elements[0].color = (*horizon, 1)
        r.color_ramp.elements[1].position = 0.35; r.color_ramp.elements[1].color = (*color, 1)
        L.new(r.outputs[0], bg.inputs[0])
    else:
        bg.inputs[0].default_value = (*color, 1)
    return w


# ------------------------------------------------------------------ materials
_mats = {}


def mat(name, col=(0.5, 0.5, 0.5), rough=0.6, metal=0.0, emit=None, es=0.0, alpha=1.0, spec=0.5, coat=0.0):
    if name in _mats:
        return _mats[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (*col, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    b.inputs['Specular IOR Level'].default_value = spec
    if coat:
        b.inputs['Coat Weight'].default_value = coat
        b.inputs['Coat Roughness'].default_value = 0.05
    if emit is not None:
        b.inputs['Emission Color'].default_value = (*emit, 1)
        b.inputs['Emission Strength'].default_value = es
    if alpha < 1:
        b.inputs['Alpha'].default_value = alpha
        m.surface_render_method = 'BLENDED'
    _mats[name] = m
    return m


def glow(name, col, strength=4.0):
    return mat(name, (0.0, 0.0, 0.0), 1.0, emit=col, es=strength, spec=0.0)


def noisy(name, col_a, col_b, scale=4.0, rough=(0.5, 0.9), bump=0.3, bump_scale=None, metal=0.0):
    """two colours mixed by fractal noise in world space, with rough variation and bump: concrete, soil, plaster..."""
    if name in _mats:
        return _mats[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N.get('Principled BSDF'); b.inputs['Metallic'].default_value = metal
    g = N.new('ShaderNodeNewGeometry')
    n1 = N.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = scale; n1.inputs['Detail'].default_value = 8
    n1.inputs['Roughness'].default_value = 0.65
    L.new(g.outputs['Position'], n1.inputs['Vector'])
    r = N.new('ShaderNodeValToRGB'); L.new(n1.outputs['Fac'], r.inputs[0])
    r.color_ramp.elements[0].position = 0.38; r.color_ramp.elements[0].color = (*col_a, 1)
    r.color_ramp.elements[1].position = 0.64; r.color_ramp.elements[1].color = (*col_b, 1)
    L.new(r.outputs[0], b.inputs['Base Color'])
    mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.35; mr.inputs['From Max'].default_value = 0.65
    mr.inputs['To Min'].default_value = rough[0]; mr.inputs['To Max'].default_value = rough[1]
    L.new(n1.outputs['Fac'], mr.inputs['Value']); L.new(mr.outputs[0], b.inputs['Roughness'])
    if bump:
        n2 = N.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = bump_scale or scale * 6
        n2.inputs['Detail'].default_value = 6
        L.new(g.outputs['Position'], n2.inputs['Vector'])
        bm = N.new('ShaderNodeBump'); bm.inputs['Strength'].default_value = bump; bm.inputs['Distance'].default_value = 0.03
        L.new(n2.outputs['Fac'], bm.inputs['Height']); L.new(bm.outputs[0], b.inputs['Normal'])
    _mats[name] = m
    return m


def asset_path(kind, slug, res='1k'):
    base = os.path.join(ASSETS, kind, slug)
    if os.path.isdir(base):
        for f in sorted(os.listdir(base)):
            if kind == 'hdris' and f.endswith(('.hdr', '.exr')):
                return os.path.join(base, f)
            if kind == 'models' and f.endswith(('.gltf', '.glb')):
                return os.path.join(base, f)
            if kind == 'textures':
                return base
    raise FileNotFoundError(f'missing asset {kind}/{slug}: run scripts/fetch.py {kind} {slug}')


def pbr(slug, scale=1.0, tint=None, rough_mul=1.0, name=None, bump=0.6):
    """a Poly Haven texture set, box projected in world space (no UVs needed). scale = metres per tile."""
    name = name or f'pbr-{slug}-{scale}-{tint}-{rough_mul}'
    if name in _mats:
        return _mats[name]
    d = asset_path('textures', slug)
    files = os.listdir(d)
    m = bpy.data.materials.new(name); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N.get('Principled BSDF')
    g = N.new('ShaderNodeNewGeometry')
    mp = N.new('ShaderNodeVectorMath'); mp.operation = 'SCALE'; mp.inputs['Scale'].default_value = 1.0 / scale
    L.new(g.outputs['Position'], mp.inputs[0])

    def tex(pat, data=False):
        f = next((x for x in files if pat in x.lower()), None)
        if not f:
            return None
        t = N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(d, f))
        t.projection = 'BOX'; t.projection_blend = 0.25
        if data:
            t.image.colorspace_settings.name = 'Non-Color'
        L.new(mp.outputs[0], t.inputs['Vector'])
        return t
    c = tex('diff')
    if c:
        out = c.outputs['Color']
        if tint:
            mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
            mx.inputs['Factor'].default_value = 1.0; mx.inputs['B'].default_value = (*tint, 1)
            L.new(out, mx.inputs['A']); out = mx.outputs['Result']
        L.new(out, b.inputs['Base Color'])
    r = tex('rough', True)
    if r:
        mu = N.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = rough_mul
        L.new(r.outputs['Color'], mu.inputs[0]); L.new(mu.outputs[0], b.inputs['Roughness'])
    h = tex('disp', True) or c
    if h and bump:
        bm = N.new('ShaderNodeBump'); bm.inputs['Strength'].default_value = bump; bm.inputs['Distance'].default_value = 0.03
        L.new(h.outputs['Color'], bm.inputs['Height']); L.new(bm.outputs[0], b.inputs['Normal'])
    _mats[name] = m
    return m


def wet(name='wet-asphalt', col=(0.012, 0.014, 0.016)):
    """asphalt with puddles that mirror the lights"""
    if name in _mats:
        return _mats[name]
    m = noisy(name, col, tuple(c * 2.2 for c in col), scale=0.45, rough=(0.04, 0.55), bump=0.12, bump_scale=18)
    return m


# ------------------------------------------------------------------ meshes
def obj(name, verts, faces, m=None, col=None, smooth_=False):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    o = bpy.data.objects.new(name, me); link(o, col)
    if m:
        me.materials.append(m)
    if smooth_:
        for p in me.polygons:
            p.use_smooth = True
    return o


def box(size, at, m=None, bevel=0.0, rot=None, name='box', parent=None, seg=2):
    sx, sy, sz = (s / 2 for s in size)
    v = [(-sx, -sy, -sz), (sx, -sy, -sz), (sx, sy, -sz), (-sx, sy, -sz), (-sx, -sy, sz), (sx, -sy, sz), (sx, sy, sz), (-sx, sy, sz)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    o = obj(name, v, f, m)
    o.location = at
    if rot:
        o.rotation_euler = [math.radians(a) for a in rot]
    if bevel:
        md = o.modifiers.new('bv', 'BEVEL'); md.width = bevel; md.segments = seg; md.limit_method = 'ANGLE'
        for p in o.data.polygons:
            p.use_smooth = True
        md.harden_normals = True
    if parent:
        o.parent = parent
    return o


def cyl(r, depth, at, m=None, rot=None, seg=24, r2=None, name='cyl', parent=None, cap=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=cap, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=depth)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); link(o)
    if m:
        me.materials.append(m)
    for p in me.polygons:
        p.use_smooth = len(p.vertices) == 4
    o.location = at
    if rot:
        o.rotation_euler = [math.radians(a) for a in rot]
    if parent:
        o.parent = parent
    return o


def sphere(r, at, m=None, seg=16, name='sph', parent=None, scale=None):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=max(6, seg // 2), radius=r)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); link(o)
    if m:
        me.materials.append(m)
    for p in me.polygons:
        p.use_smooth = True
    o.location = at
    if scale:
        o.scale = scale
    if parent:
        o.parent = parent
    return o


def rod(a, b, r, m, seg=8, r2=None):
    a, b = Vector(a), Vector(b)
    d = b - a
    o = cyl(r, d.length, (a + b) / 2, m, seg=seg, r2=r2)
    o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = d.to_track_quat('Z', 'Y')
    return o


def tube(points, r, m, name='tube', res=6):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 3
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(points) - 1)
    for i, p in enumerate(points):
        bp = sp.bezier_points[i]; bp.co = p; bp.handle_left_type = bp.handle_right_type = 'AUTO'
    cu.resolution_u = res; cu.use_fill_caps = True
    o = bpy.data.objects.new(name, cu); link(o)
    cu.materials.append(m)
    return o


def lumpy(o, amount, scale=3.0, sub=3, seed=0):
    """subdivide a mesh and push it around with noise (soil, sacks, rubble)"""
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges, cuts=sub, use_grid_fill=True)
    bm.normal_update()
    off = Vector((seed * 3.1, seed * 1.7, seed * 0.9))
    for v in bm.verts:
        v.co += v.normal * noise.fractal(v.co * scale + off, 1.0, 2.0, 3) * amount
    bm.to_mesh(o.data); bm.free()
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def copy(o, at=None, rot=None, scale=None, parent=None):
    """a linked copy (shares the mesh), children included"""
    c = o.copy(); link(c)
    if at is not None:
        c.location = at
    if rot is not None:
        c.rotation_euler = [math.radians(a) for a in rot]
    if scale is not None:
        c.scale = (scale,) * 3 if isinstance(scale, (int, float)) else scale
    if parent is not None:
        c.parent = parent
    for ch in o.children:
        cc = copy(ch); cc.parent = c; cc.matrix_parent_inverse = ch.matrix_parent_inverse.copy()
    return c


def group(name, at=(0, 0, 0), rot=None, parent=None):
    e = bpy.data.objects.new(name, None); link(e); e.location = at
    if rot:
        e.rotation_euler = [math.radians(a) for a in rot]
    if parent:
        e.parent = parent
    return e


_assets = {}


def asset(slug, at=(0, 0, 0), turn=0, scale=1.0, height=None, width=None, tilt=(0, 0)):
    """a Poly Haven model (CC0), standing on 'at'. height/width in metres rescales it."""
    if slug not in _assets:
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=asset_path('models', slug))
        new = [o for o in bpy.data.objects if o not in before]
        bpy.context.view_layer.update()
        pts = [o.matrix_world @ Vector(c) for o in new if o.type == 'MESH' for c in o.bound_box]
        lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
        hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
        parts = [(o, o.matrix_world.copy()) for o in new if o.type == 'MESH']
        meshes = [(o.data, Matrix.Translation((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z)) @ mw) for o, mw in parts]
        for o in new:
            bpy.data.objects.remove(o)
        _assets[slug] = (meshes, hi - lo)
    meshes, dim = _assets[slug]
    if height:
        scale = height / dim.z
    if width:
        scale = width / max(dim.x, dim.y)
    root = group(slug, at)
    root.rotation_euler = (math.radians(tilt[0]), math.radians(tilt[1]), math.radians(turn))
    root.scale = (scale,) * 3
    for me, mw in meshes:
        o = bpy.data.objects.new(slug, me); link(o); o.parent = root; o.matrix_basis = mw
    return root


# ------------------------------------------------------------------ text
def font(bold=True):
    for p in ('/System/Library/Fonts/Supplemental/DIN Condensed Bold.ttf', '/System/Library/Fonts/Supplemental/Arial Narrow Bold.ttf',
              '/System/Library/Fonts/Supplemental/Arial Bold.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'):
        if os.path.exists(p):
            return bpy.data.fonts.load(p, check_existing=True)
    return None


def text(body, at, size, m, rot=(90, 0, 0), extrude=0.0, align='CENTER', parent=None, spacing=1.0):
    cu = bpy.data.curves.new('t', 'FONT'); cu.body = body; cu.size = size
    f = font()
    if f:
        cu.font = f
    cu.align_x = align; cu.align_y = 'CENTER'; cu.extrude = extrude; cu.space_character = spacing
    o = bpy.data.objects.new('t', cu); link(o)
    cu.materials.append(m); o.location = at; o.rotation_euler = [math.radians(a) for a in rot]
    if parent:
        o.parent = parent
    return o


# ------------------------------------------------------------------ light
def light(kind, at, energy, color=(1, 1, 1), size=0.2, target=None, spot=45, blend=0.6, parent=None, shadow=True, vol=1.0):
    l = bpy.data.lights.new(kind, kind.upper()); l.energy = energy; l.color = color
    l.use_shadow = shadow; l.volume_factor = vol
    if kind == 'area':
        l.size = size
    elif kind == 'sun':
        l.angle = math.radians(size)
    else:
        l.shadow_soft_size = size
    if kind == 'spot':
        l.spot_size = math.radians(spot); l.spot_blend = blend
    o = bpy.data.objects.new(kind, l); link(o); o.location = at
    if target is not None:
        o.rotation_euler = (Vector(target) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()
    if parent:
        o.parent = parent
    return o


def lamp(at, col=None, energy=60, r=0.05, vol=1.0, shadow=True):
    """a bare bulb you can see, with its light"""
    col = col or lin('#ffb060')
    sphere(r, at, glow(f'bulb{col}', col, 25), seg=10).visible_shadow = False     # or the bulb swallows its own light
    l = light('point', at, energy, col, size=r * 1.2, vol=vol, shadow=shadow)
    return l


def haze(center, size, density=0.03, color=(0.8, 0.85, 0.9), aniso=0.45):
    """a box of thin air so lights make shafts"""
    o = box(size, center, None, name='haze')
    m = bpy.data.materials.new('haze'); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    N.remove(N.get('Principled BSDF'))
    v = N.new('ShaderNodeVolumePrincipled')
    v.inputs['Color'].default_value = (*color, 1); v.inputs['Density'].default_value = density
    v.inputs['Anisotropy'].default_value = aniso
    L.new(v.outputs[0], N.get('Material Output').inputs['Volume'])
    o.data.materials.append(m)
    o.visible_shadow = False
    return o


# ------------------------------------------------------------------ camera
def camera(S, keys, fstop=None, focus=None, shake=0.004, lens=35, roll=0.0):
    """keys: [(t, pos, look, lens)], t in seconds or a cue. The camera eases between keys and is never dead still.
    focus: None = the look point, or a point, or a list [(t, point)] for a focus pull."""
    cam = bpy.data.cameras.new('cam'); o = bpy.data.objects.new('cam', cam); link(o)
    bpy.context.scene.camera = o
    cam.sensor_width = 36; cam.clip_start = 0.03; cam.clip_end = 5000
    ks = []
    for k in keys:
        t = S.at(k[0]) if k[0] is not None else S.dur
        ks.append((t, Vector(k[1]), Vector(k[2]), k[3] if len(k) > 3 else lens))
    if fstop:
        cam.dof.use_dof = True; cam.dof.aperture_fstop = fstop
    seed = S.rnd.random() * 50

    def at(t):
        if t <= ks[0][0]:
            return ks[0][1:]
        for a, b in zip(ks, ks[1:]):
            if t <= b[0]:
                u = (t - a[0]) / max(1e-6, b[0] - a[0]); u = ease(u)
                return a[1].lerp(b[1], u), a[2].lerp(b[2], u), lerp(a[3], b[3], u)
        return ks[-1][1:]

    def frame(t, fr):
        p, look, ln = at(t)
        d = (look - p).length
        nz = Vector((noise.noise(Vector((t * 0.9 + seed, 0, 0))), noise.noise(Vector((0, t * 0.9 + seed, 3))),
                     noise.noise(Vector((7, 0, t * 0.9 + seed))))) * shake * d * 0.5
        look2 = look + nz
        o.location = p
        q = (look2 - p).to_track_quat('-Z', 'Y')
        if roll:
            q = q @ Matrix.Rotation(math.radians(roll), 3, 'Z').to_quaternion()
        o.rotation_euler = q.to_euler('XYZ', o.rotation_euler)
        cam.lens = ln
        o.keyframe_insert('location', frame=fr); o.keyframe_insert('rotation_euler', frame=fr)
        cam.keyframe_insert('lens', frame=fr)
        if fstop:
            if focus is None:
                fp = look
            elif isinstance(focus, list):
                fp = Vector(focus[0][1])
                for (ta, pa), (tb, pb) in zip(focus, focus[1:]):
                    ta, tb = S.at(ta), S.at(tb)
                    if t >= ta:
                        fp = Vector(pa).lerp(Vector(pb), smooth((t - ta) / max(1e-6, tb - ta)))
            else:
                fp = Vector(focus)
            fwd = (look2 - p).normalized()
            cam.dof.focus_distance = max(0.05, (fp - p).dot(fwd))
            cam.dof.keyframe_insert('focus_distance', frame=fr)
    S.every(frame)
    S.cam = o
    return o


def key(o, frame, **kw):
    for k, v in kw.items():
        setattr(o, k, v); o.keyframe_insert(k, frame=frame)


def visible(o, frame, on):
    for x in [o] + list(o.children_recursive):
        x.hide_render = not on; x.hide_viewport = not on
        x.keyframe_insert('hide_render', frame=frame); x.keyframe_insert('hide_viewport', frame=frame)


def appear(S, o, t):
    """hidden until second t of the shot"""
    fr = S.f(S.at(t))
    if fr > 1:
        visible(o, 1, False)
    visible(o, max(1, fr), True)


def move(S, o, keys, turn=None):
    """keys [(t, pos)] eased; the object is keyed on every frame"""
    ks = [(S.at(t), Vector(p)) for t, p in keys]

    def fn(t, fr):
        p = ks[0][1]
        for (ta, pa), (tb, pb) in zip(ks, ks[1:]):
            if t >= ta:
                p = pa.lerp(pb, ease((t - ta) / max(1e-6, tb - ta)))
        o.location = p; o.keyframe_insert('location', frame=fr)
    S.every(fn)
