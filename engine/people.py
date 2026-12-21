"""Dressed people who move: MPFB / MakeHuman (CC0) on the simple 'game_engine' rig, with IK hands and feet, so feet
stay planted while the body travels. Walk, stand, carry, dig, crawl, kneel, climb, reach."""
import bpy, math
from mathutils import Vector, Matrix, Euler, Quaternion, noise
import dc

SKINS = {'br1': 'toigo_light_skin_male_bronze', 'br2': 'middleage_african_male', 'ca': 'middleage_caucasian_male',
         'old': 'old_caucasian_male', 'fem': 'toigo_light_skin_female_bronze', 'as': 'middleage_asian_male'}


class Person:
    def __init__(self, skin='br1', hair='short02', outfit='male_casualsuit01', shoes='shoes02', colour=None, gender=1.0,
                 age=0.5, muscle=0.55, weight=0.5, height=0.55, mix=0.82, name='p'):
        from bl_ext.blender_org.mpfb.services.humanservice import HumanService
        info = HumanService._create_default_human_info_dict()
        info['phenotype'].update(dict(gender=gender, age=age, muscle=muscle, weight=weight, height=height))
        sk = SKINS.get(skin, skin)
        info.update({'rig': 'game_engine', 'eyes': 'low-poly/low-poly.mhclo', 'eyebrows': 'eyebrow010/eyebrow010.mhclo',
                     'hair': f'{hair}/{hair}.mhclo' if hair else '', 'skin_mhmat': f'skins/{sk}/{sk}.mhmat',
                     'skin_material_type': 'GAMEENGINE', 'clothes': [f'{x}/{x}.mhclo' for x in (outfit, shoes) if x]})
        before = set(bpy.data.objects)
        HumanService.deserialize_from_dict(info, HumanService.get_default_deserialization_settings())
        objs = [o for o in bpy.data.objects if o not in before]
        self.rig = next(o for o in objs if o.type == 'ARMATURE')
        self.meshes = [o for o in objs if o.type == 'MESH']
        self.rig.name = name
        for o in self.meshes:
            for md in o.modifiers:
                if md.type == 'SUBSURF':
                    md.levels = 1; md.render_levels = 1
            for p in o.data.polygons:
                p.use_smooth = True
            low = o.name.lower()
            if colour and ('suit' in low):
                self.tint(o, colour, mix)
            if 'hair' in low or 'short' in low or 'afro' in low or 'eyebrow' in low:
                self.tint(o, (0.012, 0.008, 0.006), 0.8)
        self._ik()

    @staticmethod
    def tint(o, col, mix=0.82):
        for i, m0 in enumerate(o.data.materials):
            m = m0.copy(); o.data.materials[i] = m
            nt = m.node_tree
            for n in list(nt.nodes):
                if n.type == 'BSDF_PRINCIPLED':
                    inp = n.inputs['Base Color']
                    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MIX'
                    mx.inputs['Factor'].default_value = mix; mx.inputs['B'].default_value = (*col, 1)
                    if inp.links:
                        nt.links.new(inp.links[0].from_socket, mx.inputs['A'])
                    else:
                        mx.inputs['A'].default_value = inp.default_value
                    nt.links.new(mx.outputs['Result'], inp)
                    n.inputs['Roughness'].default_value = 0.8
                    if not n.inputs['Specular IOR Level'].links:
                        n.inputs['Specular IOR Level'].default_value = 0.25

    # ---------------------------------------------------------- rig
    def _ik(self):
        rig = self.rig
        self.t, self.rest = {}, {}
        for b in rig.data.bones:
            self.rest[b.name] = b.matrix_local.copy()
        for side, x in (('l', 1), ('r', -1)):
            for limb, end, mid, base, pole in (('hand', 'hand', 'lowerarm', 'upperarm', (x * 0.75, 0.7, 0.9)),
                                               ('foot', 'foot', 'calf', 'thigh', (x * 0.18, -1.2, 0.55))):
                tgt = dc.group(f'{rig.name}-{limb}-{side}')
                pl = dc.group(f'{rig.name}-pole-{limb}-{side}', pole, parent=rig)
                c = rig.pose.bones[f'{mid}_{side}'].constraints.new('IK')
                c.target = tgt; c.chain_count = 2; c.pole_target = pl
                bb, ib = rig.data.bones[f'{base}_{side}'], rig.data.bones[f'{mid}_{side}']
                c.pole_angle = self._pole_angle(bb, ib, Vector(pole))
                self.t[f'{limb}_{side}'] = tgt; self.t[f'pole_{limb}_{side}'] = pl
            er = rig.pose.bones[f'foot_{side}'].constraints.new('COPY_ROTATION')
            rt = dc.group(f'{rig.name}-footrot-{side}'); rt.rotation_mode = 'QUATERNION'
            er.target = rt
            self.t[f'footrot_{side}'] = rt
        for pb in rig.pose.bones:
            pb.rotation_mode = 'QUATERNION'

    @staticmethod
    def _pole_angle(base, ik, pole):
        normal = (ik.tail_local - base.head_local).cross(pole - base.head_local)
        axis = normal.cross(base.tail_local - base.head_local)
        x = base.matrix_local.to_3x3().col[0]
        ang = x.angle(axis)
        if x.cross(axis).angle(base.tail_local - base.head_local) < 1:
            ang = -ang
        return ang

    def bend(self, bone, x=0.0, y=0.0, z=0.0, frame=None):
        """rotate a bone about the body's own axes (x: + = lean forward, z: + = turn to its left)"""
        pb = self.rig.pose.bones[bone]
        r = self.rest[bone].to_quaternion()
        w = Euler((math.radians(x), math.radians(y), math.radians(z))).to_quaternion()
        pb.rotation_quaternion = r.inverted() @ w @ r
        if frame is not None:
            pb.keyframe_insert('rotation_quaternion', frame=frame)

    # ---------------------------------------------------------- apply one state
    def apply(self, st, frame):
        """st: pos (x,y,z of the floor under the hips), yaw (radians, 0 = facing -Y), drop (hips down, m),
        feet: two world points, hands: two body-local points, lean, head (pitch, turn), pitch (pelvis tip, deg)"""
        rig = self.rig
        pos = Vector(st['pos']); yaw = st.get('yaw', 0.0); Rz = Matrix.Rotation(yaw, 3, 'Z')
        drop = st.get('drop', 0.02)
        rig.location = pos - Vector((0, 0, drop)); rig.rotation_euler = (0, 0, yaw)
        rig.keyframe_insert('location', frame=frame); rig.keyframe_insert('rotation_euler', frame=frame)
        M = Matrix.Translation(rig.location) @ Rz.to_4x4()
        feet = st.get('feet') or [pos + Rz @ Vector((s * 0.14, 0, 0.075)) for s in (1, -1)]
        hands = st.get('hands') or [Vector((s * 0.30, -0.02, 0.84)) for s in (1, -1)]
        poles = st.get('knee')
        for i, side in enumerate('lr'):
            s = 1 if i == 0 else -1
            ft = self.t[f'foot_{side}']; ft.location = feet[i]; ft.keyframe_insert('location', frame=frame)
            tip = (st.get('toe') or [0, 0])[i]
            fyaw = (st.get('footyaw') or [yaw, yaw])[i]
            q = Matrix.Rotation(fyaw, 3, 'Z').to_quaternion() @ Euler((math.radians(tip), 0, 0)).to_quaternion() \
                @ self.rest[f'foot_{side}'].to_quaternion()
            rt = self.t[f'footrot_{side}']; rt.rotation_quaternion = q; rt.keyframe_insert('rotation_quaternion', frame=frame)
            h = self.t[f'hand_{side}']
            hp = hands[i]
            h.location = hp[1] if isinstance(hp, tuple) and hp and hp[0] == 'world' else M @ Vector(hp)
            h.keyframe_insert('location', frame=frame)
            if poles:
                p = self.t[f'pole_foot_{side}']; p.location = poles[i]; p.keyframe_insert('location', frame=frame)
        pitch = st.get('pitch', 0.0); lean = st.get('lean', 3.0)
        self.bend('pelvis', pitch, st.get('roll', 0.0), st.get('hip_turn', 0.0), frame)
        for b in ('spine_01', 'spine_02', 'spine_03'):
            self.bend(b, lean / 3, 0, st.get('twist', 0.0) / 3, frame)
        hp, ht = st.get('head', (0, 0))
        self.bend('neck_01', hp * 0.45, 0, ht * 0.4, frame)
        self.bend('head', hp * 0.55, 0, ht * 0.6, frame)

    def act(self, S, fn):
        """fn(t) -> state"""
        S.every(lambda t, fr: self.apply(fn(t), fr))
        return self

    def hold(self, frame, st):
        self.apply(st, frame)

    def follow(self, S, o, fn):
        def f(t, fr):
            loc, rot = fn(t)
            o.location = loc; o.rotation_euler = rot
            o.keyframe_insert('location', frame=fr); o.keyframe_insert('rotation_euler', frame=fr)
        S.every(f)

    def on_bone(self, o, bone, offset=(0, 0, 0)):
        """stick a prop (cap, lamp) to a bone at its rest place"""
        bpy.context.view_layer.update()
        o.parent = self.rig; o.parent_type = 'BONE'; o.parent_bone = bone
        b = self.rig.data.bones[bone]
        o.matrix_parent_inverse = (self.rig.matrix_world @ Matrix.Translation(b.tail_local)
                                   @ self.rest[bone].to_3x3().to_4x4()).inverted()
        o.matrix_basis = self.rig.matrix_world @ Matrix.Translation(Vector(b.head_local) + Vector(offset))
        return o


# -------------------------------------------------------------- motions (return fn(t) -> state)
def path_at(pts, s):
    pts = [Vector(p) for p in pts]
    acc = 0.0
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        L = (b - a).length
        if s <= acc + L or i == len(pts) - 2:
            d = (b - a).normalized()
            return a + d * (s - acc), d
        acc += L


def yaw_of(d):
    return math.atan2(d[0], -d[1])


def walk(pts, speed=1.25, t0=0.0, stride=0.66, carry=False, phase=0.0, lean=4.0, look=(0, 0), stop=None):
    """walk along a polyline. Feet are planted in the world during stance, so they never slide."""
    pts = [Vector(p) for p in pts]
    total = sum((b - a).length for a, b in zip(pts, pts[1:]))
    cyc = stride * 2

    def foot(s, off, x):
        u = s / cyc - off
        k = math.floor(u); p = u - k
        plant = lambda kk: (kk + off) * cyc + 0.3 * cyc
        if p < 0.6:
            d, lift, toe = plant(k), 0.0, 0.0
        else:
            w = dc.smooth((p - 0.6) / 0.4)
            d = dc.lerp(plant(k), plant(k + 1), w)
            lift = math.sin(math.pi * w) * 0.11
            toe = math.sin(math.pi * w) * 22
        pos, dr = path_at(pts, d)
        side = Vector((-dr.y, dr.x, 0))
        return pos + side * (0.11 * x) + Vector((0, 0, 0.075 + lift)), toe, yaw_of(dr)

    def fn(t):
        s = max(0.0, t - t0) * speed + phase
        if stop is not None:
            s = min(s, stop)
        s = min(s, total + stride)
        pos, dr = path_at(pts, s)
        yaw = yaw_of(dr)
        fl, tl, yl = foot(s, 0.0, 1)
        fr, tr, yr = foot(s, 0.5, -1)
        sw = math.sin(2 * math.pi * (s / cyc + 0.05))
        bob = abs(math.cos(2 * math.pi * s / cyc)) * 0.028
        if carry:
            hands = [Vector((sx * 0.19, -0.33, 1.02 + bob * 0.5)) for sx in (1, -1)]
        else:
            hands = [Vector((0.29, -0.02 + sw * 0.24, 0.86 + max(0, -sw) * 0.06)),
                     Vector((-0.29, -0.02 - sw * 0.24, 0.86 + max(0, sw) * 0.06))]
        return dict(pos=pos, yaw=yaw, drop=0.055 - bob, feet=[fl, fr], toe=[tl, tr], footyaw=[yl, yr], hands=hands,
                    lean=lean + (6 if carry else 0), twist=sw * 7, hip_turn=-sw * 4, head=look)
    return fn


def stand(pos, yaw=0.0, head=(0, 0), hands=None, lean=3.0, sway=1.0, seed=0, drop=0.02, spread=0.15):
    pos = Vector(pos)
    Rz = Matrix.Rotation(yaw, 3, 'Z')
    feet = [pos + Rz @ Vector((s * spread, 0.02 * s, 0.075)) for s in (1, -1)]

    def fn(t):
        n = noise.noise(Vector((t * 0.6 + seed, seed * 2.0, 0)))
        n2 = noise.noise(Vector((seed, t * 0.5 + seed, 4)))
        h = hands(t) if callable(hands) else hands
        if h is None:
            h = [Vector((s * 0.29, -0.03 + n * 0.02, 0.85 + n2 * 0.015)) for s in (1, -1)]
        ln = lean(t) if callable(lean) else lean
        hd = head(t) if callable(head) else (head[0] + n * 5 * sway, head[1] + n2 * 12 * sway)
        return dict(pos=pos + Rz @ Vector((n * 0.015 * sway, 0, 0)), yaw=yaw, feet=feet, hands=h, lean=ln + n2 * 2 * sway,
                    head=hd, twist=n * 5 * sway, drop=drop)
    return fn


def dig(pos, yaw=0.0, rate=1.1, seed=0.0, kneel=False, tool=None):
    """a pick or short spade swung into the face in front. Returns (state fn, tool fn)."""
    pos = Vector(pos); Rz = Matrix.Rotation(yaw, 3, 'Z')

    def cycle(t):
        u = (t * rate + seed) % 1.0
        # slow lift, fast strike
        return dc.smooth(u / 0.65) if u < 0.65 else 1 - dc.smooth((u - 0.65) / 0.18) if u < 0.83 else 0.0

    def hands(k):
        if kneel:
            a, b = Vector((0.06, -0.62, 0.62)), Vector((0.06, -0.3, 0.92))
        else:
            a, b = Vector((0.06, -0.62, 0.78)), Vector((0.05, -0.28, 1.22))
        c = a.lerp(b, k)
        return [c + Vector((0.07, -0.08, 0.02)), c + Vector((-0.09, 0.08, -0.02))]

    def fn(t):
        k = cycle(t)
        st = dict(pos=pos, yaw=yaw, hands=hands(k), lean=30 - 18 * k, head=(-6, 4), twist=8 * k)
        if kneel:
            st.update(drop=0.48, pitch=10,
                      feet=[pos + Rz @ Vector((0.15, 0.42, 0.11)), pos + Rz @ Vector((-0.15, -0.3, 0.075))],
                      toe=[65, 0])
        else:
            st.update(drop=0.12 + 0.05 * (1 - k),
                      feet=[pos + Rz @ Vector((0.18, -0.2, 0.075)), pos + Rz @ Vector((-0.18, 0.22, 0.075))])
        return st

    def toolfn(t):
        h = hands(cycle(t))
        M = Matrix.Translation(pos - Vector((0, 0, 0.48 if kneel else 0.12))) @ Rz.to_4x4()
        a, b = M @ h[1], M @ h[0]
        d = (b - a).normalized()
        return a - d * 0.05, d.to_track_quat('Z', 'Y').to_euler()
    return fn, toolfn


def crawl(pts, speed=0.45, t0=0.0, phase=0.0, head_up=-52, drag=False):
    """hands and knees. Hands and knees stay planted while the hips travel."""
    pts = [Vector(p) for p in pts]
    cyc = 0.56

    def limb(s, off, lead, x, z):
        u = s / cyc - off
        k = math.floor(u); p = u - k
        plant = lambda kk: (kk + off) * cyc + lead + cyc * 0.35
        if p < 0.7:
            d, lift = plant(k), 0.0
        else:
            w = dc.smooth((p - 0.7) / 0.3)
            d = dc.lerp(plant(k), plant(k + 1), w); lift = math.sin(math.pi * w) * 0.08
        pos, dr = path_at(pts, d)
        side = Vector((-dr.y, dr.x, 0))
        return pos + side * x + Vector((0, 0, z + lift))

    def fn(t):
        s = max(0.0, t - t0) * speed + phase + 1.0
        pos, dr = path_at(pts, s)
        yaw = yaw_of(dr); Rz = Matrix.Rotation(yaw, 3, 'Z')
        # ankles trail behind the knees
        fl = limb(s, 0.5, -0.45, 0.15, 0.1)
        fr = limb(s, 0.0, -0.45, -0.15, 0.1)
        hl = limb(s, 0.0, 0.56, 0.2, 0.06)
        hr = limb(s, 0.5, 0.56, -0.2, 0.06)
        sw = math.sin(2 * math.pi * s / cyc)
        return dict(pos=pos, yaw=yaw, drop=0.52 + abs(sw) * 0.015, pitch=62, lean=26, roll=sw * 3,
                    feet=[fl, fr], toe=[70, 70], hands=[('world', hl), ('world', hr)],
                    knee=[Vector((0.2, -0.9, -0.3)), Vector((-0.2, -0.9, -0.3))], head=(head_up, sw * 6))
    return fn
