"""A real piece of a city as a diorama: streets and building footprints from OpenStreetMap (ODbL), on a slab with
soil sides, floating over a dark mirror floor. Night (lit windows, street lamps, moving cars) or day."""
import bpy, json, math, random
from mathutils import Vector, noise
import dc, vehicles

WIDTH = {'primary': 15, 'secondary': 12, 'tertiary': 10, 'residential': 8, 'unclassified': 7, 'service': 4.5,
         'living_street': 7, 'trunk': 15, 'footway': 1.8, 'pedestrian': 6, 'path': 1.5}


class City:
    def __init__(self, path, centre=None, radius=230):
        d = json.load(open(path))
        lat0, lon0 = centre or d['centre']
        self.lat0, self.lon0 = lat0, lon0
        self.k = 111320 * math.cos(math.radians(lat0))
        self.els, self.radius = d['elements'], radius

    def xy(self, lat, lon):
        return Vector(((lon - self.lon0) * self.k, (lat - self.lat0) * 110540, 0))

    def street(self, name):
        return [[self.xy(p['lat'], p['lon']) for p in e['geometry']] for e in self.els
                if e.get('tags', {}).get('name') == name and 'highway' in e.get('tags', {})]

    def footprint(self, name=None, osm_id=None):
        for e in self.els:
            if 'building' in e.get('tags', {}) and (e['tags'].get('name') == name or e['id'] == osm_id):
                return [self.xy(p['lat'], p['lon']) for p in e['geometry']]

    def centre_of(self, pts):
        return sum(pts, Vector()) / len(pts)

    # ------------------------------------------------------------
    def build(self, night=True, special=None, tall=(), cars=60, lamps=True, seed=7, S=None, detail=True):
        """special: {osm name: (colour, height)} buildings drawn in their own glowing colour.
        Returns dict name -> (centre, height)"""
        r = random.Random(seed)
        R = self.radius
        special = special or {}
        ground = dc.noisy('city-ground', (0.02, 0.024, 0.028), (0.045, 0.05, 0.056), scale=0.07, rough=(0.5, 0.9), bump=0.1) if night else \
            dc.noisy('city-ground-d', (0.26, 0.2, 0.14), (0.42, 0.34, 0.25), scale=0.09, rough=(0.8, 0.95), bump=0.1)
        road = dc.wet('city-road', (0.008, 0.01, 0.012)) if night else dc.noisy('city-road-d', (0.05, 0.05, 0.052), (0.085, 0.082, 0.08), scale=0.3, rough=(0.6, 0.9))
        dash = dc.mat('dash', (0.5, 0.45, 0.25), 0.6, emit=(0.6, 0.5, 0.2), es=0.25 if night else 0.0)
        # slab with soil layers, and the dark floor under it
        layers = [(0.0, 3, '#4a3a2c'), (-3, 5, '#6e4628'), (-8, 6, '#8a5a30'), (-14, 8, '#4d3322')]
        for top, th, colr in layers:
            col = dc.lin(colr)
            m = dc.noisy(f'strata{colr}', tuple(c * 0.55 for c in col), col, scale=0.22, rough=(0.8, 0.95), bump=0.8, bump_scale=1.6)
            bpy_o = dc.cyl(R, th, (0, 0, top - th / 2 - 0.02), m, seg=96)
        dc.cyl(R, 0.5, (0, 0, -0.27), ground, seg=96)
        floor = dc.mat('void-floor', (0.004, 0.006, 0.008), 0.22, spec=0.6)
        dc.box((9000, 9000, 1), (0, 0, -23), floor)

        def inside(p):
            return Vector((p.x, p.y)).length < R - 2

        # roads
        roads = []
        for e in self.els:
            t = e.get('tags', {})
            if 'highway' not in t:
                continue
            w = WIDTH.get(t['highway'], 5)
            pts = [self.xy(p['lat'], p['lon']) for p in e['geometry']]
            segs = [(a, b) for a, b in zip(pts, pts[1:]) if inside(a) and inside(b) and (b - a).length > 0.5]
            if not segs:
                continue
            verts, faces = [], []
            z = 0.02 + w * 0.0012
            for a, b in segs:
                d = (b - a).normalized(); n = Vector((-d.y, d.x, 0)) * w / 2
                a2, b2 = a - d * w * 0.3, b + d * w * 0.3
                k = len(verts)
                verts += [a2 - n + Vector((0, 0, z)), b2 - n + Vector((0, 0, z)), b2 + n + Vector((0, 0, z)), a2 + n + Vector((0, 0, z))]
                faces.append((k, k + 1, k + 2, k + 3))
                if w >= 8:
                    L = (b - a).length; s = 2.0
                    while s < L - 3:
                        c = a + d * s
                        dc.obj('dash', [c - n * 0.02 + Vector((0, 0, z + 0.03)), c + d * 3 - n * 0.02 + Vector((0, 0, z + 0.03)),
                                        c + d * 3 + n * 0.02 + Vector((0, 0, z + 0.03)), c + n * 0.02 + Vector((0, 0, z + 0.03))], [(0, 1, 2, 3)], dash)
                        s += 7
                    roads.append((a, b, w))
            dc.obj('road', verts, faces, road)
        self.roads = roads

        # buildings
        wall_cols = ['#c9b79c', '#b7764f', '#8fa1a0', '#d8cbb0', '#9d5f4b', '#7f8b6e', '#c49a5a', '#a9a9a4']
        walls = [self._facade(dc.lin(c), night, i) for i, c in enumerate(wall_cols)]
        roofs = [dc.noisy(f'roof{i}', tuple(x * 0.55 for x in dc.lin(c)), dc.lin(c), scale=0.5, rough=(0.6, 0.95))
                 for i, c in enumerate(['#5a5754', '#8a4a32', '#6d6f70', '#994f33'])]
        out = {}
        for e in self.els:
            t = e.get('tags', {})
            if 'building' not in t or 'geometry' not in e:
                continue
            pts = [self.xy(p['lat'], p['lon']) for p in e['geometry']][:-1]
            if len(pts) < 3 or not all(inside(p) for p in pts):
                continue
            area = sum(pts[i].x * pts[(i + 1) % len(pts)].y - pts[(i + 1) % len(pts)].x * pts[i].y for i in range(len(pts))) / 2
            if area < 0:
                pts.reverse()
            name = t.get('name')
            levels = float(t.get('building:levels', 0) or 0)
            h = levels * 3.2 if levels else r.choice([4, 4.5, 6, 7, 7, 9, 10])
            if not levels and abs(area) > 1500:
                h = r.uniform(7, 14)
            if name in special:
                col, h = special[name]
                wall = self._facade(col, night, 99, tint=col, lit=0.85)
                roof = dc.mat(f'sroof{col}', tuple(c * 0.5 for c in col), 0.5, emit=col, es=0.35)
            else:
                wall = walls[r.randrange(len(walls))]; roof = roofs[r.randrange(len(roofs))]
            self._extrude(pts, h, wall, roof)
            c = self.centre_of(pts)
            if name:
                out[name] = (c, h)
            if name in special:
                edge = dc.glow(f'edge{special[name][0]}', special[name][0], 6)
                for a, b in zip(pts, pts[1:] + pts[:1]):
                    dc.rod(a + Vector((0, 0, h + 0.55)), b + Vector((0, 0, h + 0.55)), 0.28, edge, seg=6)
            if detail and abs(area) > 60:
                for _ in range(r.randrange(1, 4)):
                    p = c.lerp(pts[r.randrange(len(pts))], r.uniform(0, 0.6))
                    if r.random() < 0.5:
                        dc.cyl(0.8, 1.3, p + Vector((0, 0, h + 0.9)), roofs[2], seg=10)
                    else:
                        dc.box((r.uniform(1, 2.4), r.uniform(0.8, 1.8), 0.7), p + Vector((0, 0, h + 0.5)), roofs[0])
        # trees
        leaf = dc.noisy('leaf', (0.008, 0.035, 0.012), (0.05, 0.13, 0.035), scale=1.3, rough=(0.7, 0.9), bump=0.6)
        proto = dc.sphere(1, (0, 0, -100), leaf, seg=14)
        dc.lumpy(proto, 0.45, scale=1.6, sub=1, seed=3)
        for e in self.els:
            if e.get('tags', {}).get('natural') == 'tree':
                p = self.xy(e['lat'], e['lon'])
                if inside(p):
                    dc.copy(proto, at=p + Vector((0, 0, 4)), scale=r.uniform(2, 3.2))
        bpy.data.objects.remove(proto)
        # street lamps
        if lamps and night:
            bulb = dc.glow('sodium', dc.lin('#ffa53c'), 30)
            pole = dc.mat('pole', (0.02, 0.02, 0.022), 0.5, metal=0.7)
            pool = self._pool()
            for a, b, w in roads:
                d = (b - a).normalized(); n = Vector((-d.y, d.x, 0))
                s = 6.0
                while s < (b - a).length:
                    for side in (1,):
                        p = a + d * s + n * side * (w / 2 + 0.6)
                        dc.rod(p, p + Vector((0, 0, 7)), 0.12, pole, seg=5)
                        dc.sphere(0.32, p - n * side * 1.2 + Vector((0, 0, 7)), bulb, seg=6)
                        dc.rod(p + Vector((0, 0, 7)), p - n * side * 1.2 + Vector((0, 0, 7)), 0.08, pole, seg=5)
                        q = p - n * side * 2.0
                        dc.obj('pool', [q + Vector((x * 7, y * 7, 0.09)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(0, 1, 2, 3)], pool)
                    s += 26
        # moving cars
        if cars and S is not None and roads:
            protos = []
            for i, c in enumerate(['#c9ccd1', '#8a1d17', '#14355c', '#e0a41c', '#22252a']):
                protos.append(vehicles.car(['sedan', 'hatch'][i % 2], dc.lin(c), at=(0, 0, -200), lights=night))
            long_roads = sorted(roads, key=lambda x: -(x[1] - x[0]).length)[:max(6, cars)]
            moving = []
            for i in range(cars):
                a, b, w = long_roads[r.randrange(len(long_roads))]
                if r.random() < 0.5:
                    a, b = b, a
                d = (b - a).normalized(); n = Vector((-d.y, d.x, 0))
                o = dc.copy(protos[i % 5], at=(0, 0, 0), scale=1.15)
                o.rotation_euler = (0, 0, math.atan2(d.y, d.x))
                moving.append((o, a - n * w * 0.24, d, (b - a).length, r.uniform(0, 1), r.uniform(7, 12)))
            for p in protos:
                for ch in list(p.children_recursive):
                    ch.hide_render = True
                p.hide_render = True

            def fn(t, fr):
                for o, a, d, L, ph, v in moving:
                    o.location = a + d * ((ph * L + v * t) % L)
                    o.keyframe_insert('location', frame=fr)
            S.every(fn)
        return out

    def _pool(self):
        if 'lamp-pool' in dc._mats:
            return dc._mats['lamp-pool']
        m = bpy.data.materials.new('lamp-pool'); m.use_nodes = True
        N, L = m.node_tree.nodes, m.node_tree.links
        N.remove(N.get('Principled BSDF'))
        tc = N.new('ShaderNodeTexCoord')
        sub = N.new('ShaderNodeVectorMath'); sub.operation = 'SUBTRACT'; sub.inputs[1].default_value = (0.5, 0.5, 0.5)
        L.new(tc.outputs['Generated'], sub.inputs[0])
        flat = N.new('ShaderNodeVectorMath'); flat.operation = 'MULTIPLY'; flat.inputs[1].default_value = (2, 2, 0)
        L.new(sub.outputs[0], flat.inputs[0])
        ln = N.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; L.new(flat.outputs[0], ln.inputs[0])
        mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0; mr.inputs['From Max'].default_value = 1
        mr.inputs['To Min'].default_value = 0.55; mr.inputs['To Max'].default_value = 0.0; mr.interpolation_type = 'SMOOTHSTEP'
        L.new(ln.outputs['Value'], mr.inputs['Value'])
        em = N.new('ShaderNodeEmission'); em.inputs[0].default_value = (*dc.lin('#ff9a30'), 1); em.inputs[1].default_value = 0.6
        tr = N.new('ShaderNodeBsdfTransparent'); mx = N.new('ShaderNodeMixShader')
        L.new(mr.outputs[0], mx.inputs[0]); L.new(tr.outputs[0], mx.inputs[1]); L.new(em.outputs[0], mx.inputs[2])
        L.new(mx.outputs[0], N.get('Material Output').inputs[0])
        m.surface_render_method = 'BLENDED'
        dc._mats['lamp-pool'] = m
        return m

    def _extrude(self, pts, h, wall, roof):
        n = len(pts)
        verts = [p for p in pts] + [p + Vector((0, 0, h)) for p in pts]
        faces = [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
        o = dc.obj('bldg', verts, faces, wall)
        uv = o.data.uv_layers.new()
        u = 0.0
        for i, p in enumerate(o.data.polygons):
            a, b = pts[i], pts[(i + 1) % n]
            L = (b - a).length
            cells = max(1, round(L / 3.0))
            for li, (x, y) in zip(p.loop_indices, ((0, 0), (cells, 0), (cells, h / 3.2), (0, h / 3.2))):
                uv.data[li].uv = (u + x, y)
            u += cells + 7
        dc.obj('roof', [p + Vector((0, 0, h)) for p in pts], [tuple(range(n))], roof)
        lip = [p + Vector((0, 0, h)) for p in pts]
        for a, b in zip(lip, lip[1:] + lip[:1]):
            d = b - a
            dc.box((d.length, 0.35, 0.5), (a + b) / 2 + Vector((0, 0, 0.25)), wall, rot=(0, 0, math.degrees(math.atan2(d.y, d.x))))

    def _facade(self, col, night, idx, tint=None, lit=0.3):
        name = f'facade{idx}{col}{night}'
        if name in dc._mats:
            return dc._mats[name]
        m = bpy.data.materials.new(name); m.use_nodes = True
        N, L = m.node_tree.nodes, m.node_tree.links
        b = N.get('Principled BSDF'); b.inputs['Roughness'].default_value = 0.75
        uv = N.new('ShaderNodeUVMap')
        fr = N.new('ShaderNodeVectorMath'); fr.operation = 'FRACTION'; L.new(uv.outputs[0], fr.inputs[0])
        sx = N.new('ShaderNodeSeparateXYZ'); L.new(fr.outputs[0], sx.inputs[0])

        def band(src, lo, hi):
            a = N.new('ShaderNodeMath'); a.operation = 'GREATER_THAN'; a.inputs[1].default_value = lo; L.new(src, a.inputs[0])
            c = N.new('ShaderNodeMath'); c.operation = 'LESS_THAN'; c.inputs[1].default_value = hi; L.new(src, c.inputs[0])
            mu = N.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; L.new(a.outputs[0], mu.inputs[0]); L.new(c.outputs[0], mu.inputs[1])
            return mu.outputs[0]
        win = N.new('ShaderNodeMath'); win.operation = 'MULTIPLY'
        L.new(band(sx.outputs[0], 0.22, 0.78), win.inputs[0]); L.new(band(sx.outputs[1], 0.3, 0.76), win.inputs[1])
        fl = N.new('ShaderNodeVectorMath'); fl.operation = 'FLOOR'; L.new(uv.outputs[0], fl.inputs[0])
        wn = N.new('ShaderNodeTexWhiteNoise'); wn.noise_dimensions = '3D'; L.new(fl.outputs[0], wn.inputs['Vector'])
        on = N.new('ShaderNodeMath'); on.operation = 'LESS_THAN'; on.inputs[1].default_value = lit if night else 0.0
        L.new(wn.outputs['Value'], on.inputs[0])
        litw = N.new('ShaderNodeMath'); litw.operation = 'MULTIPLY'; L.new(win.outputs[0], litw.inputs[0]); L.new(on.outputs[0], litw.inputs[1])
        base = N.new('ShaderNodeMix'); base.data_type = 'RGBA'
        dim = tuple(c * (0.3 if night and not tint else 1.0) for c in col)
        base.inputs['A'].default_value = (*dim, 1); base.inputs['B'].default_value = (0.012, 0.022, 0.032, 1)
        L.new(win.outputs[0], base.inputs['Factor']); L.new(base.outputs['Result'], b.inputs['Base Color'])
        warm = N.new('ShaderNodeValToRGB')
        warm.color_ramp.elements[0].color = (*dc.lin('#ff9633'), 1); warm.color_ramp.elements[1].color = (*dc.lin('#ffe2a8'), 1)
        e2 = warm.color_ramp.elements.new(0.93); e2.color = (*dc.lin('#9fd8ff'), 1)
        L.new(wn.outputs['Color'], warm.inputs[0])
        em = N.new('ShaderNodeMix'); em.data_type = 'RGBA'
        em.inputs['A'].default_value = (*(tint or (0, 0, 0)), 1)
        L.new(litw.outputs[0], em.inputs['Factor']); L.new(warm.outputs[0], em.inputs['B'])
        L.new(em.outputs['Result'], b.inputs['Emission Color'])
        es = N.new('ShaderNodeMapRange'); es.inputs['To Min'].default_value = 0.25 if tint else 0.0; es.inputs['To Max'].default_value = 3.0
        L.new(litw.outputs[0], es.inputs['Value']); L.new(es.outputs[0], b.inputs['Emission Strength'])
        dc._mats[name] = m
        return m


def name_nearest(osm_json, name, lat=None, lon=None, out=None):
    """OpenStreetMap often has no name on the building you mean. This gives the building footprint nearest to a point
    (default: the file's centre, i.e. the geocoded address) the name you pass, writes a copy of the file and returns its
    path. Then City(path).build(special={name: (colour, height)}) lights it and returns where it is."""
    import json, math
    d = json.load(open(osm_json))
    lat0, lon0 = d['centre'] if lat is None else (lat, lon)

    def dist(e):
        g = e['geometry']
        return math.hypot(sum(p['lat'] for p in g) / len(g) - lat0, (sum(p['lon'] for p in g) / len(g) - lon0) * math.cos(math.radians(lat0)))
    best = min((e for e in d['elements'] if 'building' in e.get('tags', {}) and 'geometry' in e), key=dist)
    best['tags']['name'] = name
    out = out or osm_json.replace('.json', '_named.json')
    json.dump(d, open(out, 'w'))
    return out
