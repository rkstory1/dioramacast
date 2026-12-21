"""A map on a dark floor from Natural Earth (public domain). 1 unit = 1 degree."""
import bpy, json, math, os
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
import dc

DIR = os.path.join(dc.ASSETS, 'maps')


def _rings(geom):
    polys = geom['coordinates'] if geom['type'] == 'MultiPolygon' else [geom['coordinates']]
    for p in polys:
        yield p[0]


class Map:
    def __init__(self, centre=(-52, -14), flat=False):
        """centre (lon, lat) is the middle of the picture. flat=True squeezes longitudes by cos(latitude), so far
        from the equator (Europe, Asia) shapes are not stretched sideways."""
        self.c = centre
        self.kx = math.cos(math.radians(centre[1])) if flat else 1.0
        self.countries = json.load(open(os.path.join(DIR, 'ne_50m_admin_0_countries.geojson')))['features']
        self.states = json.load(open(os.path.join(DIR, 'ne_50m_admin_1_states_provinces.geojson')))['features']

    def xy(self, lon, lat, z=0.0):
        return Vector(((lon - self.c[0]) * self.kx, lat - self.c[1], z))

    def _plate(self, ring, z, h, top, side=None, line=None, lw=0.05):
        pts = [self.xy(x, y) for x, y in ring[:-1]]
        if len(pts) < 3:
            return
        n = len(pts)
        tris = tessellate_polygon([pts])
        o = dc.obj('land', [p + Vector((0, 0, z + h)) for p in pts], [tuple(t) for t in tris], top)
        import bmesh
        bm = bmesh.new(); bm.from_mesh(o.data)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        for f in bm.faces:
            if f.normal.z < 0:
                f.normal_flip()
        bm.to_mesh(o.data); bm.free()
        if h:
            verts = [p + Vector((0, 0, z)) for p in pts] + [p + Vector((0, 0, z + h)) for p in pts]
            dc.obj('cliff', verts, [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)], side or top)
        if line:
            cu = bpy.data.curves.new('coast', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = lw; cu.bevel_resolution = 1
            sp = cu.splines.new('POLY'); sp.points.add(n - 1)
            for i, p in enumerate(pts):
                sp.points[i].co = (p.x, p.y, z + h + lw * 0.5, 1)
            sp.use_cyclic_u = True; cu.materials.append(line)
            dc.link(bpy.data.objects.new('coast', cu))

    def build(self, country='Brazil', highlight=(), highlight_col=None, grid=True,
              continents=('South America', 'Africa', 'North America'), near=None, only=None):
        """country: the one drawn tall and green; highlight: its states or provinces to light up.
        Which neighbours are drawn: `continents` (names as in Natural Earth: Europe, Asia, Oceania ...), or
        near=(lon, lat, degrees) for every country within that reach of the point, or only=[country names]."""
        sea = dc.mat('map-sea', dc.lin('#06222b'), 0.35, spec=0.4)
        dc.box((600, 600, 1), (0, 0, -0.55), sea)
        if grid:
            g = dc.glow('map-grid', dc.lin('#12606b'), 0.55)
            for k in range(-90, 91, 5):
                dc.box((180, 0.035, 0.01), (0, k, -0.02), g); dc.box((0.035, 180, 0.01), (k, 0, -0.02), g)
        other = dc.noisy('land-other', dc.lin('#12262b'), dc.lin('#1b353a'), scale=0.4, rough=(0.7, 0.9), bump=0.5, bump_scale=2)
        main = dc.noisy('land-main', dc.lin('#2c5d4f'), dc.lin('#68855a'), scale=0.3, rough=(0.6, 0.85), bump=0.9, bump_scale=1.4)
        side = dc.mat('cliff', dc.lin('#14302b'), 0.6)
        coast = dc.glow('coastline', dc.lin('#e8f1da'), 1.6)
        border = dc.glow('border', dc.lin('#9fc4b4'), 0.45)
        for f in self.countries:
            name = f['properties'].get('ADMIN')
            if only is not None:
                if name not in only and name != country:
                    continue
            elif near is not None:
                xs = [p[0] for r in _rings(f['geometry']) for p in r]; ys = [p[1] for r in _rings(f['geometry']) for p in r]
                if name != country and (max(xs) < near[0] - near[2] or min(xs) > near[0] + near[2]
                                        or max(ys) < near[1] - near[2] or min(ys) > near[1] + near[2]):
                    continue
            elif f['properties'].get('CONTINENT') not in continents and name != country:
                continue
            for ring in _rings(f['geometry']):
                if name == country:
                    self._plate(ring, 0.0, 0.9, main, side, coast, 0.11)
                else:
                    self._plate(ring, 0.0, 0.25, other, side, border, 0.035)
        hi = {}
        for f in self.states:
            p = f['properties']
            if p.get('admin') != country:
                continue
            rings = list(_rings(f['geometry']))
            for ring in rings:
                if p.get('name') in highlight:
                    col = highlight_col or dc.lin('#d8452b')
                    m = dc.mat('state-hi', tuple(c * 0.6 for c in col), 0.5, emit=col, es=0.35)
                    self._plate(ring, 0.9, 0.16, m, m, dc.glow('hi-edge', dc.lin('#ffd9a0'), 3.0), 0.07)
                    hi.setdefault(p['name'], []).extend(ring)
                else:
                    self._plate(ring, 0.9, 0.012, main, None, border, 0.028)
        return hi

    def marker(self, S, lon, lat, t=0.0, z=1.15, scale=1.0, col=None):
        col = col or dc.lin('#ff3a1f')
        p = self.xy(lon, lat, z)
        m = dc.glow('marker', col, 9)
        pin = dc.group('pin', p)
        dc.sphere(0.36 * scale, (0, 0, 0.9 * scale), m, parent=pin)
        dc.cyl(0.05 * scale, 0.9 * scale, (0, 0, 0.45 * scale), m, parent=pin)
        t0 = S.at(t)
        rings = []
        for i in range(3):
            pts = [(math.cos(a / 64 * math.tau), math.sin(a / 64 * math.tau), 0) for a in range(65)]
            o = dc.tube(pts, 0.028, m); o.location = p; rings.append(o)
        dc.light('point', p + Vector((0, 0, 1.2)), 150 * scale, col, size=0.4)

        def fn(tt, fr):
            d = tt - t0
            k = dc.smooth(d / 0.4) if d > 0 else 0.0
            pin.scale = (k, k, k); pin.location = p + Vector((0, 0, (1 - k) * 4)); pin.keyframe_insert('scale', frame=fr); pin.keyframe_insert('location', frame=fr)
            for i, o in enumerate(rings):
                u = ((d * 0.8 + i / 3) % 1.0) if d > 0 else 0.0
                s = (0.2 + u * 2.6) * scale * k
                o.scale = (s, s, max(0.02, (1 - u))); o.keyframe_insert('scale', frame=fr)
        S.every(fn)

    def route(self, S, points, t0, t1, col=None, z=1.3, lift=1.6):
        """an arc drawn over the map between seconds t0 and t1"""
        col = col or dc.lin('#ff3a1f')
        a, b = self.xy(*points[0], z), self.xy(*points[-1], z)
        pts = []
        for i in range(41):
            u = i / 40
            p = a.lerp(b, u); p.z += math.sin(math.pi * u) * lift; pts.append(p)
        o = dc.tube(pts, 0.11, dc.glow('route', col, 8), res=4)
        o.data.bevel_factor_mapping_end = 'SPLINE'
        ta, tb = S.at(t0), S.at(t1)

        def fn(t, fr):
            o.data.bevel_factor_end = dc.ease((t - ta) / max(0.01, tb - ta))
            o.data.keyframe_insert('bevel_factor_end', frame=fr)
        S.every(fn)
        return o
