"""The Banco Central job (Fortaleza, August 2005). One function a shot; SHOTS at the bottom says on which spoken
word each one starts. Facts and sources: facts.md."""
import os, math, random
from mathutils import Vector
import bpy
import dc, people, props, sets, vehicles, city, maps
from dc import lin

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data')
OSM = os.path.join(DATA, 'osm.json')
P = people

# the crew: ordinary clothes, no faces of real people
WORK = [dict(skin='br1', outfit='male_casualsuit04', colour=lin('#b9552e'), hair='short02'),
        dict(skin='br2', outfit='male_worksuit01', colour=lin('#2f5d7c'), hair='short04'),
        dict(skin='ca', outfit='male_casualsuit06', colour=lin('#c8a045'), hair='short01'),
        dict(skin='br1', outfit='male_casualsuit05', colour=lin('#4f7a55'), hair='short03')]


def man(i, **kw):
    d = dict(WORK[i % 4]); d.update(kw)
    return P.Person(name=f'man{i}', **d)


def money_in_hands(person, S, fn):
    g = dc.group('load')
    props.stack((0, 0, 0), 2, 2, 4, seed=3, parent=g)
    person.follow(S, g, lambda t: (_front(fn(t), 0.36, 0.98), (0, 0, fn(t)['yaw'])))
    return g


def _front(st, d, z):
    y = st['yaw']
    return Vector(st['pos']) + Vector((math.sin(y) * d, -math.cos(y) * d, z - st.get('drop', 0)))


# ================================================================ 1. the hole
def s_hole(S):
    """cold open: down to the hole in the vault floor, warm light coming up, notes around it"""
    v = sets.vault(hole=(0, -0.3, 0.95), empty=True, lit='night')
    props.scatter_notes((0.1, -0.9, 0), 1.3, 0.7, 60, seed=4)
    props.scatter_notes((-1.0, 0.3, 0), 0.8, 0.9, 25, seed=8)
    props.stack((0.95, -0.95, 0), 2, 2, 3, seed=9, turn=25)
    dc.haze((0, 0, 1.2), (8.8, 7.6, 3.0), 0.032)
    props.dust(S, (0, -0.3, 0.8), (1.6, 1.6, 1.9), 220, r=0.0035, speed=0.045)
    dc.world((0.001, 0.003, 0.005))
    dc.camera(S, [(0, (1.9, -3.5, 2.55), (-0.1, -0.05, 0.1), 32), (None, (0.55, -1.9, 1.2), (0.0, -0.2, -0.15), 36)], fstop=1.6,
              focus=(0, -0.6, 0.0))
    S.label('date', 'MONDAY 8 AUGUST 2005', 'FORTALEZA, BRAZIL', at=0.5)
    S.fx = dict()  # no fade in: the first frame is the thumbnail of the film


# ================================================================ 2. map
def s_map(S):
    m = maps.Map(centre=(-46, -10))
    m.build(highlight=('Ceará',))
    lon, lat = -38.52, -3.73
    m.marker(S, lon, lat, t=0.55, scale=1.15)
    p = m.xy(lon, lat, 1.0)
    dc.light('sun', (0, 0, 30), 2.6, lin('#ffe2b8'), size=3, target=(-12, 8, 4))
    dc.light('sun', (0, 0, 30), 0.9, lin('#3fb6d0'), size=3, target=(10, -6, 10))
    dc.world((0.001, 0.008, 0.012))
    dc.camera(S, [(0, (-6, -44, 40), (-5, -5, 0), 38), (None, (p.x - 1.5, p.y - 11, 9.5), (p.x - 1.2, p.y - 0.4, 1.0), 38)], fstop=0.25, focus=p)
    S.label('pin', 'FORTALEZA', 'CEARÁ', at=0.6, pos=[0.585, 0.33])


# ================================================================ 3. the city, the bank
def _city(S, special=True, night=True, cars=45, **kw):
    c = city.City(OSM, radius=240)
    sp = {'Banco Central do Brasil': (lin('#b8261a'), 27)} if special else {}
    names = c.build(night=night, special=sp, cars=cars, S=S, **kw)
    bank = names.get('Banco Central do Brasil', (Vector((55, -30, 0)), 27))
    if night:
        dc.world((0.002, 0.012, 0.02), 1.0, horizon=(0.012, 0.055, 0.07))
        dc.light('sun', (0, 0, 100), 2.4, lin('#4f9fc4'), size=4, target=(30, 45, 40))
        dc.light('sun', (0, 0, 100), 0.35, lin('#ff9c5a'), size=4, target=(-60, -20, 40))
    else:
        dc.world((0.015, 0.05, 0.12), 0.7, horizon=(0.45, 0.22, 0.12))
        dc.light('sun', (0, 0, 100), 3.6, lin('#ffc27e'), size=1.5, target=(70, 35, 62))
    return c, bank[0], bank[1]


def s_city_bank(S):
    c, b, h = _city(S)
    top = b + Vector((0, 0, h))
    dc.haze((0, 0, 30), (520, 520, 70), 0.0012, (0.6, 0.8, 0.9), 0.3)
    props.rain(S, (b.x - 45, b.y - 75, 45), (90, 90, 70), 1100, length=2.0, speed=30, radius=0.024, strength=0.2)
    dc.camera(S, [(0, (b.x - 150, b.y - 175, 135), (b.x - 14, b.y + 8, 4), 42), (None, (b.x - 45, b.y - 105, 66), (b.x - 6, b.y, 14), 42)],
              fstop=0.12, focus=top, shake=0.001)
    S.label('tag', 'BANCO CENTRAL', 'the vault is inside', at='central', pos=[0.56, 0.2])


# ================================================================ 4. two people look down
def s_look_down(S):
    v = sets.vault(hole=(0, -0.3, 0.95), empty=True, lit='work')
    props.scatter_notes((0, -0.3, 0), 1.3, 1.1, 30, seed=4)
    a = P.Person(skin='ca', hair='short04', outfit='male_elegantsuit01', shoes='shoes01', colour=lin('#1d2b3d'), mix=0.5, name='staff1')
    a.act(S, P.stand((-0.95, 0.15, 0), yaw=math.radians(68), head=(42, 4), lean=14, seed=1))
    w = P.walk([(2.2, -0.05, 0), (0.98, -0.25, 0)], speed=1.25, stride=0.62, look=(38, 0))
    b = P.Person(skin='br1', hair='short02', outfit='male_casualsuit02', colour=lin('#c9c4b4'), name='staff2')
    total = (Vector((0.98, -0.25, 0)) - Vector((2.2, -0.05, 0))).length
    stand = P.stand((0.98, -0.25, 0), yaw=P.yaw_of((-0.98, -0.17)), head=(44, -6), lean=12, seed=5)
    b.act(S, lambda t: w(t) if t < total / 1.25 else stand(t))
    dc.haze((0, 0, 1.6), (8.8, 7.6, 3.4), 0.012)
    dc.camera(S, [(0, (0.15, -1.15, 3.55), (0.05, 0.0, 0.0), 24), (None, (0.0, -0.75, 2.9), (0.0, -0.12, 0.0), 26)], fstop=2.0, focus=(0, -0.3, 0.3), roll=-4)


# ================================================================ 5. the camera that did not record
def s_cctv(S):
    sets.vault(hole=(0, -0.3, 0.95), empty=False, lit='work')
    dc.asset('security_camera_01', (-4.3, -1.8, 2.9), turn=60, width=0.45)
    dc.camera(S, [(0, (3.9, -3.7, 3.45), (-0.5, 0.6, 0.45), 20), (None, (3.9, -3.7, 3.45), (0.4, 0.7, 0.4), 21)], shake=0.0006)
    S.fx = dict(cctv='VAULT CAM 02', cctv_time='06/08/2005  03:14', cctv_note='NOT RECORDING')
    S.label('stamp', 'NO ALARM', '', at='alarm')


# ================================================================ 6. the door
def s_door(S):
    sets.vault(hole=(0, -0.3, 0.95), empty=True, lit='night')
    dc.light('spot', (1.9, 1.3, 3.5), 420, lin('#ffc58a'), size=0.1, spot=48, target=(0.0, 3.8, 1.3), vol=2.0)
    dc.light('spot', (-2.6, 2.4, 1.2), 130, lin('#53c1d9'), size=0.1, spot=60, target=(0.0, 3.9, 1.5), vol=2.0)
    dc.haze((0, 2.0, 1.6), (8.8, 4.0, 3.4), 0.03)
    props.dust(S, (0.2, 2.8, 1.5), (2.6, 1.4, 2.2), 140, r=0.003, speed=0.03)
    dc.camera(S, [(0, (-2.1, 1.6, 0.75), (-0.05, 3.9, 1.5), 45), (None, (-0.75, 1.55, 1.3), (0.1, 3.9, 1.45), 52)], fstop=1.4, focus=(0.0, 3.6, 1.45))
    S.label('stamp', 'NO FORCED DOOR', '', at=0.35)


# ================================================================ 7. from underneath
def _cut(S, **kw):
    kw.setdefault('night', True)
    g = sets.cutaway(bank_name='BANCO CENTRAL', house_sign='GRAMA SINTÉTICA', **kw)
    sets.drive(S, g['cars'])
    return g


def s_underneath(S):
    g = _cut(S)
    dc.haze((18, 3, 3), (60, 14, 9), 0.006)
    a = man(0); a.act(S, P.crawl([(33.0, 0.42, g['zb']), (-1, 0.42, g['zb'])], speed=0.5))
    props.rain(S, (20, -1, 5), (50, 8, 10), 1500, length=0.5, speed=11, radius=0.005, strength=0.35)
    dc.camera(S, [(0, (31, -14, 5.0), (31, 0, 0.8), 34), (None, (31, -7.0, -2.7), (31.4, 0, -3.1), 40)], fstop=0.6, focus=(32, 0.4, -3.5))


# ================================================================ 8. the house, three months earlier
def s_house(S):
    g = sets.street_front(night=False, sign=('PS GRAMA SINTÉTICA', 'natural e sintética'))
    a = man(1); fn = P.walk([(-5.4, -1.5, 0.1), (-1.0, -1.5, 0.1), (-0.45, -1.05, 0.1), (-0.4, 1.0, 0.07)], speed=1.35)
    a.act(S, fn)
    b = man(3); b.act(S, P.walk([(5.6, -2.3, 0.1), (-7, -2.3, 0.1)], speed=1.2, phase=0.4))
    car = vehicles.car('pickup', lin('#2a6f8f'), at=(11, -4.6, 0), turn=180, lights=False)
    dc.move(S, car, [(0, (10.5, -4.6, 0)), (None, (3.6, -4.6, 0))])
    dc.camera(S, [(0, (-5.6, -9.6, 1.35), (-0.3, -0.3, 1.9), 34), (None, (-2.6, -8.3, 1.9), (0.1, -0.3, 2.0), 36)], fstop=1.0, focus=(-0.5, -0.6, 1.5))
    S.label('date', 'APRIL 2005', 'RUA 25 DE MARÇO', at=0.15)


# ================================================================ 9. a short walk
def s_route(S):
    c, b, h = _city(S, cars=30)
    house = c.xy(-3.7334148, -38.5234964)
    red = dc.glow('route-red', lin('#ff2b14'), 14)
    gold = dc.glow('house-gold', lin('#ffc247'), 10)
    bp = Vector((b.x - 22, b.y + 4, 0))
    dc.box((9, 9, 7), house + Vector((0, 0, 3.5)), gold)
    pts = [house + (bp - house) * (i / 24) + Vector((0, 0, 14)) for i in range(25)]
    t = dc.tube(pts, 1.0, red, res=2)

    def fn(tt, fr):
        t.data.bevel_factor_end = dc.ease((tt - 0.15) / max(0.5, S.dur * 0.65)); t.data.keyframe_insert('bevel_factor_end', frame=fr)
    S.every(fn)
    dc.light('point', house + Vector((0, 0, 16)), 3000, lin('#ffb030'), size=2)
    mid = (house + bp) / 2
    dc.camera(S, [(0, (mid.x, mid.y - 85, 230), (mid.x - 6, mid.y + 2, 0), 40), (None, (mid.x - 14, mid.y - 140, 160), (mid.x - 5, mid.y, 6), 40)],
              fstop=0.1, focus=mid + Vector((0, 0, 14)), shake=0.001)
    S.label('tag', 'THE RENTED HOUSE', 'Rua 25 de Março', at=0.1, pos=[0.24, 0.16])
    S.label('tag', 'THE VAULT', 'about 80 m away', at=S.dur * 0.4, pos=[0.74, 0.82])


# ================================================================ 10. the sign goes up
def s_sign(S):
    g = sets.street_front(night=False, with_sign=False, rolls=True)
    sg = props.sign('PS GRAMA SINTÉTICA', 'natural e sintética', (-0.15, -0.3, 3.12), w=3.8, h=0.8)
    hit = max(0.35, S.dur * 0.5)
    dc.move(S, sg, [(0, (-0.15, -0.55, 3.9)), (hit, (-0.15, -0.22, 3.12))])
    ladder = dc.mat('ladder', (0.3, 0.17, 0.07), 0.6)
    for x in (1.95, 2.4):
        dc.rod((x + 0.15, -1.15, 0.1), (x - 0.05, -0.28, 3.2), 0.03, ladder)
    for k in range(9):
        u = k / 9
        dc.rod((2.1 - 0.2 * u, -1.15 + 0.87 * u, 0.1 + 3.1 * u), (2.55 - 0.2 * u, -1.15 + 0.87 * u, 0.1 + 3.1 * u), 0.022, ladder)
    a = man(2)
    a.act(S, P.stand((2.05, -0.72, 1.45), yaw=math.radians(-55), lean=8, head=(-18, -5), sway=0.3, spread=0.12,
                     hands=lambda t: [Vector((0.16, -0.46, 1.62 + 0.05 * math.sin(t * 7))), Vector((-0.2, -0.42, 1.5))]))
    b = man(1); b.act(S, P.stand((-2.0, -2.1, 0.1), yaw=math.radians(180 - 12), head=(-26, -8), seed=3,
                                 hands=lambda t: [Vector((0.3, -0.1, 0.9)), Vector((-0.24, -0.3, 1.5 + 0.12 * math.sin(t * 5)))]))
    dc.camera(S, [(0, (-2.6, -5.9, 1.25), (0.25, -0.3, 2.75), 40), (None, (-0.5, -6.0, 2.0), (0.65, -0.3, 2.7), 45)], fstop=1.2, focus=(0.9, -0.3, 2.9))


# ================================================================ 11. they sell grass
def s_grass(S):
    g = sets.street_front(night=False, sign=('PS GRAMA SINTÉTICA', 'natural e sintética'))
    fn = P.walk([(-2.9, -1.35, 0.1), (-0.6, -1.3, 0.1), (-0.4, 1.4, 0.07)], speed=1.1, carry=True)
    a = man(0); a.act(S, fn)
    roll = props.turf_roll((0, 0, 0), r=0.16, w=1.05)
    a.follow(S, roll, lambda t: (_front(fn(t), 0.34, 0.9), (0, 0, fn(t)['yaw'])))
    dc.camera(S, [(0, (-3.9, -4.3, 1.5), (-1.9, -1.0, 1.1), 40), (None, (-2.4, -4.6, 1.7), (-0.8, -0.7, 1.25), 42)], fstop=1.0,
              focus=[(0, (-2.6, -1.3, 1.1)), (None, (-0.7, -1.2, 1.1))] if False else (-1.8, -1.3, 1.1))


# ================================================================ 12. behind the door
def s_room(S):
    g = sets.work_room(energy=1.5)
    h = g['hole']
    a = man(2); a.act(S, P.walk([(-2.6, 1.7, 0), (-0.45, 0.85, 0)], speed=0.85, carry=True, look=(10, 0)) if False else
                      P.walk([(-0.35, 0.5, 0), (-2.7, 1.85, 0)], speed=0.95, carry=True))
    fa = P.walk([(-0.35, 0.5, 0), (-2.7, 1.85, 0)], speed=0.95, carry=True)
    bag = props.soil_bag((0, 0, 0), seed=11)
    a.follow(S, bag, lambda t: (_front(fa(t), 0.36, 1.02), (0, 0, fa(t)['yaw'])))
    b = man(0)
    down = lambda t: P.stand((h.x + 0.02, h.y, -0.55 - 0.55 * dc.smooth(t / max(1, S.dur))), yaw=math.radians(8), head=(22, 10), lean=16, seed=2,
                             hands=lambda tt: [Vector((0.34, -0.28, 1.06)), Vector((-0.34, -0.28, 1.06))])(t)
    b.act(S, down)
    c = man(3); c.act(S, P.stand((2.3, 0.6, 0), yaw=math.radians(-70), head=(28, 6), lean=10, seed=8))
    dc.camera(S, [(0, (-1.9, -3.5, 2.15), (0.3, 0.6, 0.65), 28), (None, (-0.2, -2.75, 1.75), (0.45, 0.55, 0.55), 31)], fstop=1.4, focus=(0.6, 0.4, 0.6))


# ================================================================ 13. digging
def s_dig(S):
    t = sets.tunnel(length=9.0, face=6.0, width=1.15, height=1.2, lamp_every=2.0, lit_from=1.0)
    fn, tool = P.dig((0.08, 5.0, 0), yaw=math.pi, kneel=True, rate=1.25)
    a = man(0); a.act(S, fn); props.headlamp(a, energy=25)
    pick = props.spade(pick=True)
    a.follow(S, pick, tool)
    for i in range(9):
        clod = dc.box((0.05, 0.05, 0.04), (0, 5.7, 0.5), dc.noisy('clod', (0.05, 0.03, 0.015), (0.2, 0.11, 0.05), scale=30))
        r = random.Random(i)
        v = Vector((r.uniform(-.5, .5), r.uniform(-1.2, -0.3), r.uniform(-.2, .9))); ph = r.uniform(0, 0.12)

        def fly(tt, fr, o=clod, v=v, ph=ph):
            d = ((tt * 1.25) % 1.0 - 0.82 - ph * 0.5) / 1.25
            d = d if d > 0 else d + 0.8
            o.location = Vector((0.05, 5.72, 0.6)) + v * d + Vector((0, 0, -4.9 * d * d)); o.keyframe_insert('location', frame=fr)
        S.every(fly)
    dc.haze((0, 3.5, 0.6), (1.2, 6.0, 1.2), 0.09, (0.9, 0.75, 0.6))
    props.dust(S, (0, 5.0, 0.6), (0.9, 1.6, 0.9), 90, r=0.0012, speed=0.05)
    # the near wall taken away: seen from the side, like a cut model, the pick swinging at the soil face
    for o in [o for o in bpy.data.objects if o.name.startswith('side') and sum((o.matrix_world @ Vector(c)).x for c in o.bound_box) > 0]:
        bpy.data.objects.remove(o)
    dc.camera(S, [(0, (3.0, 4.2, 0.85), (0.0, 5.25, 0.58), 40), (None, (2.35, 4.85, 0.7), (0.0, 5.38, 0.6), 46)], fstop=1.2, focus=(0.0, 5.2, 0.6), shake=0.008)
    dc.light('point', (-0.1, 5.75, 1.0), 16, lin('#ff9a40'), size=0.05, vol=2)
    dc.light('area', (1.8, 4.2, 1.5), 14, lin('#ffc890'), size=0.8, target=(0, 5.2, 0.5))
    dc.light('area', (1.2, 6.4, 0.3), 9, lin('#4fb0d0'), size=0.5, target=(0, 5.2, 0.6))


# ================================================================ 14. four metres down
def s_depth(S):
    g = _cut(S, house_x=2.0)
    a = man(1); a.act(S, P.crawl([(6.0, 0.42, g['zb']), (40, 0.42, g['zb'])], speed=0.45))
    m = dc.glow('measure', lin('#f4f1e6'), 3.0)
    x = 4.6
    line = dc.rod((x, -0.1, 0), (x, -0.1, g['zb'] + 0.02), 0.035, m)
    for z in (0.0, -1, -2, -3, -4, g['zb']):
        dc.box((0.34 if z in (0.0, g['zb']) else 0.18, 0.06, 0.05), (x, -0.1, z), m)

    def fn(t, fr):
        u = dc.ease(t / max(0.4, S.dur * 0.55))
        line.scale = (1, 1, max(0.001, u)); line.location = (x, -0.1, g['zb'] * u / 2)
        line.keyframe_insert('scale', frame=fr); line.keyframe_insert('location', frame=fr)
    S.every(fn)
    dc.camera(S, [(0, (7.4, -12.5, -0.6), (6.2, 0, -1.7), 40), (None, (5.6, -10.5, -1.8), (5.4, 0, -2.3), 42)], fstop=0.8, focus=(x, 0, -2))
    S.label('big', '4 m', 'below the street', at=0.12, pos=[0.74, 0.3])


# ================================================================ 15. barely wider than shoulders
def s_crawl(S):
    t = sets.tunnel(length=26.0, width=0.92, height=0.98, lamp_every=2.6)
    a = man(1); a.act(S, P.crawl([(0.02, 9.0, 0), (0.02, -2, 0)], speed=0.55, head_up=-58)); props.headlamp(a, energy=20)
    dc.light('area', (0.34, 5.2, 0.75), 6, lin('#ffb878'), size=0.25, target=(0, 7.4, 0.5))
    dc.haze((0, 6, 0.5), (1.0, 14, 1.0), 0.07, (0.95, 0.8, 0.62))
    props.dust(S, (0, 6.5, 0.55), (0.8, 3.5, 0.7), 120, r=0.002, speed=0.04)
    dc.camera(S, [(0, (0.24, 6.0, 0.36), (0.0, 8.3, 0.46), 28), (None, (0.2, 4.95, 0.45), (0.0, 7.5, 0.47), 30)], fstop=1.2,
              focus=[(0, (0, 8.1, 0.6)), (None, (0, 6.9, 0.6))] if False else (0.0, 7.6, 0.6))


# ================================================================ 16. they light it
def s_lights(S):
    t = sets.tunnel(length=34.0, width=0.95, height=1.02, lamp_every=2.4)
    on = S.dur * 0.08
    for i, (bulb, light, m, y) in enumerate(t['lamps']):
        ts = 0.0 if i == 0 else on + i * 0.09
        bsdf = m.node_tree.nodes.get('Principled BSDF').inputs['Emission Strength']

        def fn(tt, fr, ts=ts, light=light, bsdf=bsdf):
            k = 0.0 if tt < ts else (0.35 if int((tt - ts) * 30) == 2 else 1.0)
            light.data.energy = 13 * k; light.data.keyframe_insert('energy', frame=fr)
            bsdf.default_value = 22 * k + 0.05; bsdf.keyframe_insert('default_value', frame=fr)
        S.every(fn)
    dc.haze((0, 14, 0.55), (1.0, 30, 1.0), 0.06, (0.95, 0.8, 0.62))
    dc.light('spot', (0.0, -0.4, 0.75), 6, lin('#8fc8e0'), size=0.02, spot=70, target=(0, 4, 0.3))
    dc.camera(S, [(0, (0.12, 0.15, 0.6), (0.02, 8, 0.46), 22), (None, (0.02, 4.2, 0.56), (0.0, 14, 0.46), 24)], fstop=1.6, focus=(0, 6, 0.5))


# ================================================================ 17. air
def s_air(S):
    g = sets.work_room(hole=(0.6, -0.2, 1.0), bags=8)
    yellow = dc.mat('duct', (0.75, 0.48, 0.03), 0.45)
    blower = dc.group('blower', (-0.75, -0.35, 0))
    steel = dc.mat('blower', (0.24, 0.27, 0.3), 0.35, metal=0.9)
    dc.cyl(0.34, 0.3, (0, 0, 0.45), steel, rot=(0, 90, 0), parent=blower, seg=40)
    dc.box((0.5, 0.6, 0.1), (0, 0, 0.06), steel, bevel=0.02, parent=blower)
    fan = dc.group('fan', (-0.17, 0, 0.45), parent=blower)
    for k in range(6):
        dc.box((0.015, 0.09, 0.27), (0, math.sin(k / 6 * math.tau) * -0.13, math.cos(k / 6 * math.tau) * 0.13), dc.mat('blade', (0.03, 0.03, 0.035), 0.4, metal=0.8),
               rot=(k * 60, 0, 25), parent=fan)
    for rr in (0.1, 0.2, 0.31):
        pts = [(-0.2, math.cos(a / 40 * math.tau) * rr, 0.45 + math.sin(a / 40 * math.tau) * rr) for a in range(41)]
        o = dc.tube(pts, 0.006, steel); o.parent = blower

    def spin(t, fr):
        fan.rotation_euler = (t * 23, 0, 0); fan.keyframe_insert('rotation_euler', frame=fr)
    S.every(spin)
    duct = [(-0.6, -0.35, 0.45), (-0.1, -0.33, 0.5), (0.35, -0.3, 0.25), (0.5, -0.25, -0.5), (0.55, -0.25, -1.9)]
    dc.tube(duct, 0.13, yellow)
    a = man(3); a.act(S, P.stand((-1.55, 0.4, 0), yaw=math.radians(58), drop=0.46, lean=26, head=(20, 0), seed=4, spread=0.2,
                                 hands=lambda t: [Vector((0.14, -0.5, 0.95 + 0.03 * math.sin(t * 6))), Vector((-0.18, -0.46, 0.85))]))
    dc.light('spot', (-1.6, -2.2, 1.9), 140, lin('#ffc890'), size=0.08, spot=50, target=(-0.8, -0.3, 0.4), vol=1.5)
    dc.camera(S, [(0, (-2.45, -2.25, 1.05), (-0.45, -0.2, 0.5), 38), (None, (-1.5, -2.2, 1.35), (-0.3, -0.2, 0.35), 40)], fstop=1.0, focus=(-0.8, -0.3, 0.45))


# ================================================================ 18. eighty metres
def s_eighty(S):
    g = _cut(S, house_x=0.0)
    a = man(0); a.act(S, P.crawl([(8.0, 0.42, g['zb']), (40, 0.42, g['zb'])], speed=0.55))
    b = man(2); b.act(S, P.crawl([(22.0, 0.42, g['zb']), (-2, 0.42, g['zb'])], speed=0.45, phase=0.2))
    bag = props.soil_bag((0, 0, -50), seed=4)
    b.follow(S, bag, lambda t: (Vector((22.0 - 0.45 * t - 0.2 + 0.85, 0.42, g['zb'] + 0.0)), (0, 0, 0.3)))
    dc.haze((18, 3, 3), (60, 14, 9), 0.004)
    dc.camera(S, [(0, (4.0, -16, 0.2), (7.0, 0, -1.2), 30), (None, (27.0, -16, 0.2), (30.0, 0, -1.2), 30)], fstop=0.8, focus=(17, 0.5, -3.6), shake=0.0015)
    S.label('counter', '80', 'METRES OF TUNNEL', at=0.1, until=S.dur, start=0, suffix=' m', count=max(0.6, S.dur * 0.75), pos=[0.5, 0.2])


# ================================================================ 19. the avenue above
def s_avenue(S):
    road = dc.wet()
    dc.box((200, 200, 0.2), (0, 0, -0.1), road)
    rnd = random.Random(19)
    lane = dc.mat('lane', (0.5, 0.38, 0.1), 0.5, emit=(0.5, 0.38, 0.1), es=0.2)
    for i in range(30):
        for x in (-3.5, 0.0, 3.5):
            dc.box((0.14, 2.2, 0.012), (x, -10 + i * 4.5, 0.008), lane)
    cols = ['#c9ccd1', '#8a1d17', '#14355c', '#e0a41c', '#22252a', '#2d6a4f']
    for i, (x, y0, v) in enumerate(((-1.75, 16, -9.0), (-1.75, 40, -11.0), (1.75, 8, 10.0), (5.2, -4, 8.5), (-5.2, 30, -9.0), (1.75, 32, 10.0), (-1.75, 48, -11.0), (5.2, 20, 8.5))):
        c = vehicles.car(['sedan', 'hatch'][i % 2], lin(cols[i % 6]), at=(x, y0, 0), turn=90 if v > 0 else -90, beams=(v < 0 and i < 4))
        dc.move(S, c, [(0, (x, y0, 0)), (None, (x, y0 + v * S.dur, 0))])
    walls = ['#c4553a', '#3c7f86', '#d9c083', '#577a58', '#b0788a']
    warm = dc.glow('av-win', lin('#ffb060'), 2.4)
    teal = dc.glow('av-shop', lin('#48d0c8'), 2.0)
    for side in (-1, 1):
        y = -4.0
        while y < 90:
            w, h = rnd.uniform(4, 8), rnd.uniform(4, 11)
            dc.box((4, w - 0.15, h), (side * 11.5, y + w / 2, h / 2), dc.pbr('painted_plaster_wall', 2.0, tint=lin(walls[rnd.randrange(5)]), name=f'av{int(y)}{side}'))
            for z in range(1, int(h // 1.8)):
                for k in range(int(w // 1.4)):
                    if rnd.random() < 0.3:
                        dc.box((0.06, 0.8, 0.9), (side * 9.45, y + 0.9 + k * 1.4, z * 1.8 + 0.5), warm)
            if rnd.random() < 0.6:
                dc.box((0.08, w * 0.6, 0.45), (side * 9.45, y + w / 2, 2.7), teal if rnd.random() < 0.5 else warm)
            y += w
        for k in range(6):
            yy = 3 + k * 14
            dc.cyl(0.1, 6.4, (side * 8.0, yy, 3.2), dc.mat('pole', (0.02, 0.02, 0.022), 0.5, metal=0.7))
            dc.sphere(0.2, (side * 7.4, yy, 6.4), dc.glow('sodium', lin('#ffa53c'), 30))
            dc.light('point', (side * 7.2, yy, 6.0), 320, lin('#ffa53c'), size=0.2, vol=2.0, shadow=k < 3)
    dc.world((0.003, 0.02, 0.032), 1.0, horizon=(0.03, 0.11, 0.13))
    dc.light('sun', (0, 0, 20), 0.5, lin('#5fb4d6'), size=2, target=(3, 8, 8))
    dc.haze((0, 30, 5), (30, 80, 11), 0.014, (0.7, 0.82, 0.9))
    props.rain(S, (0, 6, 5), (20, 26, 10), 3000, length=0.45, speed=10, radius=0.004, strength=0.6)
    dc.camera(S, [(0, (-7.3, -6.0, 0.55), (0.0, 12, 1.2), 32), (None, (-6.6, -3.0, 2.3), (0.5, 16, 1.0), 32)], fstop=0.9, focus=(-1.5, 8, 0.8))
    S.label('tag', 'AVENIDA DOM MANUEL', 'the tunnel runs underneath', at=0.2, pos=[0.56, 0.3])


# ================================================================ 20. Friday night
def s_friday(S):
    road = dc.wet()
    dc.box((160, 160, 0.2), (0, 0, -0.1), road)
    wall = dc.pbr('concrete_wall_004', 3.0, tint=(0.6, 0.64, 0.66), name='bank-wall')
    pave = dc.pbr('concrete_pavement', 2.0, tint=(0.4, 0.38, 0.36), rough_mul=0.5, name='pavef')
    dc.box((60, 8, 0.3), (0, 8, -0.05), pave)
    dark = dc.mat('cut-glass', (0.01, 0.02, 0.028), 0.08, metal=0.5)
    dc.box((34, 10, 20), (0, 17, 10), wall, bevel=0.1)
    for i in range(20):
        x = -16 + i * 1.7
        dc.box((0.45, 0.8, 18), (x, 11.6, 10.6), wall, bevel=0.03)
        for z in range(5):
            lit = (i, z) in ((6, 1), (7, 1), (13, 3))
            dc.box((1.2, 0.06, 2.3), (x + 0.85, 11.98, 3.4 + z * 3.4), dc.glow('bank-lit', lin('#ffd08a'), 2.2) if lit else dark)
    dc.box((34.4, 1.4, 0.5), (0, 11.4, 4.3), wall, bevel=0.06)
    dc.text('BANCO CENTRAL DO BRASIL', (0, 10.66, 4.32), 0.95, dc.glow('bank-name', lin('#f2e6c8'), 2.5))
    for x in (-7, 7):
        dc.light('spot', (x, 7.5, 0.3), 700, lin('#ff5a2a'), size=0.1, spot=75, target=(x * 0.75, 11.8, 9), vol=1.5)
    for x in (-9.5, 9.5):
        dc.cyl(0.1, 5, (x, 5.0, 2.5), dc.mat('pole', (0.02, 0.02, 0.022), 0.5, metal=0.7))
        dc.sphere(0.22, (x, 5.0, 5.1), dc.glow('sodium', lin('#ffa53c'), 30))
        dc.light('point', (x, 4.6, 4.9), 600, lin('#ffa53c'), size=0.2, vol=2.0)
    g = P.Person(skin='br2', outfit='male_casualsuit03', colour=lin('#14202c'), hair='short04', name='guard')
    g.act(S, P.walk([(-4.5, 6.6, 0.1), (8, 6.6, 0.1)], speed=0.9))
    dc.world((0.003, 0.018, 0.03), 1.0, horizon=(0.025, 0.09, 0.11))
    dc.light('sun', (0, 0, 30), 0.7, lin('#5fb4d6'), size=2, target=(8, 16, 14))
    dc.haze((0, 2, 8), (44, 26, 18), 0.011, (0.7, 0.82, 0.9))
    props.rain(S, (0, -1, 6), (26, 22, 13), 3200, length=0.5, speed=11, radius=0.005, strength=0.55)
    dc.camera(S, [(0, (-10.5, -10.5, 0.45), (-0.5, 11, 6.0), 26), (None, (-7.0, -8.5, 0.75), (0.3, 11, 6.6), 28)], fstop=1.4, focus=(0, 10, 4))
    S.label('date', 'FRIDAY 5 AUGUST', 'THE WEEKEND BEGINS', at=0.15)


# ================================================================ 21. through the floor
def s_break(S):
    hit = S.at('through')
    hx, hy, s = 0.0, -0.3, 0.95
    sets.vault(hole=(hx, hy, s), lit='night', broken=False)     # the slab over the hole is built here, in pieces
    conc = dc.pbr('concrete_floor_worn_001', 2.2, tint=(0.55, 0.57, 0.58))
    edge = dc.noisy('broken', (0.12, 0.11, 0.1), (0.36, 0.33, 0.3), scale=12, bump=0.8)
    soil = dc.pbr('brown_mud_rocks_01', 1.2, tint=(0.9, 0.7, 0.5))
    sets.shaft(hx, hy, s, 1.7, soil, energy=0, ladder=False)      # no ladder: it must not poke through before the break
    warm = dc.light('point', (hx, hy, -0.7), 0.0, lin('#ffa04a'), size=0.08, vol=4)
    beam = dc.light('spot', (hx + 0.1, hy, -0.9), 0.0, lin('#fff0d0'), size=0.03, spot=34, target=(hx - 0.1, hy + 0.5, 3.0), vol=6)
    pieces = []
    r = random.Random(21)
    n = 5
    for i in range(n):
        for j in range(n):
            c = dc.box((s / n * 1.02, s / n * 1.02, 0.1), (hx - s / 2 + (i + 0.5) * s / n, hy - s / 2 + (j + 0.5) * s / n, -0.05), conc, name='slabpiece')
            dc.lumpy(c, 0.016, scale=9, sub=3, seed=i * 4 + j)
            for f in c.data.polygons:
                f.use_smooth = False                               # broken concrete, not cushions
            d = Vector((c.location.x - hx, c.location.y - hy, 0))
            vel = d * r.uniform(2.5, 4.5) + Vector((r.uniform(-.3, .3), r.uniform(-.3, .3), r.uniform(1.6, 3.6)))
            pieces.append((c, Vector(c.location), vel, Vector((r.uniform(-7, 7), r.uniform(-7, 7), r.uniform(-7, 7)))))
    bits = props.rubble((hx, hy, -0.05), 0.5, 0.5, 80, (0.015, 0.06), edge, 6)
    bitv = [(o, Vector(o.location), Vector(((o.location.x - hx) * r.uniform(2, 5), (o.location.y - hy) * r.uniform(2, 5), r.uniform(1.0, 4.0)))) for o in bits]

    plate = dc.box((s * 1.03, s * 1.03, 0.02), (hx, hy, -0.008), conc, name='intact')   # the whole floor until the hit
    hit_fr = S.f(hit)
    dc.visible(plate, 1, True); dc.visible(plate, hit_fr, False)
    for c, *_ in pieces:
        dc.visible(c, 1, False); dc.visible(c, hit_fr, True)

    def fn(t, fr):
        d = t - hit
        plate.location.z = -0.008 + 0.006 * max(0, 1 + d * 2.5) * abs(math.sin(t * 55)); plate.keyframe_insert('location', frame=fr)
        for c, p0, vel, spin in pieces:
            if d <= 0:
                jig = 0.008 * max(0, 1 + d * 2.5) * math.sin(t * 60 + p0.x * 30)
                c.location = p0 + Vector((0, 0, jig)); c.rotation_euler = (0, 0, 0)
            else:
                q = d if d < 0.2 else 0.2 + (d - 0.2) * 0.45
                p = p0 + vel * q + Vector((0, 0, -4.9 * q * q))
                if p.z < 0.06 and q > 0.25:
                    p.z = 0.06
                c.location = p; c.rotation_euler = spin * min(q, 0.55)
            c.keyframe_insert('location', frame=fr); c.keyframe_insert('rotation_euler', frame=fr)
        for o, p0, vel in bitv:
            q = max(0.0, d if d < 0.2 else 0.2 + (d - 0.2) * 0.45)
            p = p0 + vel * q + Vector((0, 0, -4.9 * q * q)); p.z = max(0.01, p.z) if d > 0 else -0.3
            o.location = p; o.keyframe_insert('location', frame=fr)
        k = dc.smooth(d / 0.25) if d > 0 else 0.0
        warm.data.energy = 25 + 320 * k; beam.data.energy = 120 + 3200 * dc.smooth((d - 0.1) / 0.3)
        warm.data.keyframe_insert('energy', frame=fr); beam.data.keyframe_insert('energy', frame=fr)
    S.every(fn)
    a = man(1)
    a.act(S, lambda t: P.stand((hx, hy + 0.05, -2.15 + 1.02 * dc.ease((t - hit - 0.3) / 1.0)), yaw=math.radians(-12), head=(-8, 18 * math.sin(t * 2)), lean=4,
                               hands=lambda tt: [Vector((0.42, -0.3, 1.45)), Vector((-0.42, -0.3, 1.45))])(t))
    props.headlamp(a, energy=30, beam=False)
    dc.light('area', (2.4, -2.2, 1.6), 85, lin('#ffd2b0'), size=1.0, target=(0, -0.3, 0.2))
    dc.haze((0, 0, 1.2), (8.8, 7.6, 3.0), 0.03)
    props.dust(S, (0, -0.3, 0.6), (1.8, 1.8, 1.6), 260, r=0.004, speed=0.1)
    dc.camera(S, [(0, (1.9, -2.6, 0.55), (0.0, -0.25, 0.25), 32), (None, (1.45, -2.25, 1.0), (0.0, -0.25, 0.35), 34)], fstop=1.4, focus=(0, -0.4, 0.3), shake=0.012)


# ================================================================ 22. fifty real notes
def s_notes(S):
    top = dc.mat('cut-vault', (0.22, 0.26, 0.29), 0.34, metal=0.9)
    dc.box((5, 3, 0.1), (0, 0, -0.05), top, bevel=0.01)
    r = random.Random(22)
    for i in range(-5, 6):
        for j in range(0, 5):
            if abs(i) < 2 and j == 0:
                continue
            props.stack((i * 0.36 + r.uniform(-.02, .02), j * 0.19 + 0.05, 0), 2, 2, r.randrange(3, 9), seed=i * 10 + j, turn=r.uniform(-7, 7))
    h = man(0)
    grab = lambda t: dc.smooth((t - 0.15) / 0.55)
    lift = lambda t: dc.smooth((t - 0.85) / 0.6)

    def hands(t):
        g, l = grab(t), lift(t)
        a = Vector((0.2, -0.5, 1.22)).lerp(Vector((0.07, -0.63, 1.03)), g).lerp(Vector((0.14, -0.42, 1.34)), l)
        b = Vector((-0.2, -0.5, 1.22)).lerp(Vector((-0.09, -0.63, 1.03)), g).lerp(Vector((-0.12, -0.42, 1.34)), l)
        return [a, b]
    h.act(S, P.stand((0.0, -0.74, -0.98), yaw=math.pi, lean=22, head=(30, 0), sway=0.2, hands=hands, seed=2))
    held = props.stack((0, -0.11, 0.0), 1, 1, 5, seed=5)
    def follow(t, fr):
        l = lift(t)
        held.location = Vector((0.0, -0.085, 0.0)).lerp(Vector((0.0, -0.3, 0.33)), l); held.keyframe_insert('location', frame=fr)
    S.every(follow)
    dc.light('spot', (1.0, -0.7, 1.5), 60, lin('#ffd9a0'), size=0.05, spot=55, target=(0, 0.1, 0), vol=1.0)
    dc.light('area', (-1.4, 0.9, 0.7), 14, lin('#4fc4e0'), size=0.6, target=(0, 0, 0.1))
    dc.light('area', (0.2, -1.2, 1.0), 5, lin('#ffb070'), size=0.8, target=(0, 0, 0.1))
    dc.world((0.002, 0.008, 0.012))
    props.dust(S, (0, 0, 0.3), (1.4, 0.8, 0.6), 90, r=0.0015, speed=0.02)
    dc.camera(S, [(0, (0.95, -0.2, 0.42), (-0.02, -0.02, 0.1), 45), (None, (1.02, -0.62, 0.72), (-0.02, -0.17, 0.2), 42)], fstop=1.0,
              focus=[(0, (0.0, -0.08, 0.08)), (None, (0.0, -0.2, 0.3))] if False else (0.0, -0.1, 0.12))


# ================================================================ 23. waiting to be destroyed
def s_bags(S):
    v = sets.vault(hole=(0, -0.3, 0.95), lit='alarm', debris=True)
    dc.light('area', (1.2, -1.8, 3.0), 90, lin('#ffcc8a'), size=1.2, target=(-0.4, 1.0, 0.6))
    a = man(2)
    a.act(S, P.stand((-1.75, 1.2, 0), yaw=math.radians(-125), lean=30, drop=0.35, head=(12, 0), seed=3,
                     hands=lambda t: [Vector((0.1, -0.5, 0.85 + 0.2 * math.sin(t * 4.2))), Vector((-0.14, -0.52, 0.85 + 0.2 * math.sin(t * 4.2 + 1.8)))]))
    props.sack((-1.05, 1.55, 0), 0.62, col=(0.42, 0.36, 0.22), seed=3)
    fn = P.walk([(2.3, 1.6, 0), (0.95, 0.1, 0)], speed=0.9, carry=True, lean=12)
    b = man(3); b.act(S, fn)
    bag = props.sack((0, 0, 0), 0.5, col=(0.42, 0.36, 0.22), seed=5)
    b.follow(S, bag, lambda t: (_front(fn(t), 0.34, 1.05), (0, 0, fn(t)['yaw'])))
    c = man(0)
    c.act(S, lambda t: P.stand((0.05, -0.3, -0.95), yaw=math.radians(-35), head=(-10, 0),
                               hands=lambda tt: [Vector((0.2, -0.45, 1.38)), Vector((-0.2, -0.45, 1.38))])(t))
    dc.haze((0, 0, 1.6), (8.8, 7.6, 3.4), 0.02)
    dc.camera(S, [(0, (2.5, -2.9, 1.95), (-0.45, 0.7, 0.7), 30), (None, (1.5, -2.8, 1.6), (-0.4, 0.8, 0.75), 33)], fstop=1.6, focus=(-0.6, 0.9, 0.8))


# ================================================================ 24. three tonnes
def s_tonnes(S):
    t = sets.tunnel(length=16.0, width=1.25, height=1.15, lamp_every=2.4)
    a = man(3); a.act(S, P.crawl([(0.05, 7.5, 0), (0.05, -2, 0)], speed=0.5, head_up=-50))
    for i, (x, y) in enumerate(((0.2, 8.6), (-0.18, 9.3), (0.12, 10.1), (-0.1, 4.35))):
        o = props.sack((x, y, 0), 0.42, col=(0.42, 0.36, 0.22), seed=i + 7)
        if y > 5:
            dc.move(S, o, [(0, (x, y, 0.21)), (None, (x, y - 0.5 * S.dur, 0.21))])
    props.stack((-0.28, 3.9, 0), 2, 2, 3, seed=4, turn=18)
    props.scatter_notes((0.1, 4.2, 0), 0.3, 0.5, 14, seed=2)
    dc.haze((0, 7, 0.55), (1.2, 16, 1.1), 0.07, (0.95, 0.8, 0.62))
    dc.camera(S, [(0, (0.44, 2.9, 0.94), (-0.05, 6.3, 0.36), 28), (None, (0.3, 2.45, 0.86), (-0.05, 6.0, 0.36), 30)], fstop=1.0, focus=(0, 5.6, 0.45))
    S.label('big', '3+ TONNES', 'of paper money', at=0.1, pos=[0.74, 0.24])


# ================================================================ 25. the sum
def s_sum(S):
    dc.box((30, 20, 0.2), (0, 0, -0.1), dc.mat('void-floor', (0.004, 0.006, 0.008), 0.16, spec=0.7))
    r = random.Random(25)
    for i in range(-9, 10):
        for j in range(-2, 12):
            hgt = int(3 + j * 1.3 + 4 * r.random() - abs(i) * 0.2)
            props.stack((i * 0.355, j * 0.17, 0), 2, 2, max(2, min(20, hgt)), seed=(i + 20) * 31 + j, jitter=0.6)
    dc.light('spot', (-2.4, -1.4, 3.2), 380, lin('#ffc27a'), size=0.15, spot=60, target=(0, 0.7, 0.1), vol=2.0)
    dc.light('spot', (2.8, 2.6, 2.0), 260, lin('#3fc0e0'), size=0.1, spot=60, target=(0, 0.6, 0.2), vol=2.5)
    dc.light('area', (0, -2.0, 1.2), 16, lin('#ff6a40'), size=1.5, target=(0, 0, 0.1))
    dc.haze((0, 1, 1.0), (10, 6, 2.2), 0.05)
    props.dust(S, (0, 0.5, 0.7), (4, 2, 1.2), 200, r=0.003, speed=0.04)
    dc.world((0.001, 0.004, 0.006))
    dc.camera(S, [(0, (-1.5, -1.7, 0.28), (-0.2, 0.4, 0.22), 30), (None, (0.5, -2.75, 1.6), (0.0, 0.6, 0.25), 32)], fstop=0.8, focus=(0, 0.1, 0.2))
    S.label('money', 'R$ 164,755,150', 'gone in one weekend', at=0.05, count=min(1.6, S.dur * 0.6), pos=[0.5, 0.24], value=164755150)


# ================================================================ 26. gone
def s_gone(S):
    sets.vault(hole=(0, -0.3, 0.95), empty=True, lit='work')
    props.scatter_notes((0.3, 1.0, 0), 2.2, 1.4, 22, seed=12)
    dc.light('spot', (-2.6, 0.6, 3.3), 260, lin('#ffc58a'), size=0.1, spot=70, target=(-1.2, 3.7, 0.8), vol=1.5)
    dc.haze((0, 0, 1.6), (8.8, 7.6, 3.4), 0.018)
    props.dust(S, (-2.6, 2.8, 1.2), (2.4, 1.0, 1.8), 90, r=0.003, speed=0.02, col=(0.7, 0.85, 1.0))
    # along the bare racks, lit low and warm from the side of the hole
    dc.light('spot', (-1.6, -1.2, 2.2), 420, lin('#ffb870'), size=0.05, spot=70, target=(-4.3, 1.4, 1.0), vol=2.0)
    dc.light('point', (-4.35, 1.2, 0.45), 14, lin('#ff9030'), size=0.05, vol=2)
    for i, (x, y, z) in enumerate(((-3.7, 0.3, 0.0), (-3.55, 1.5, 0.0), (-4.05, 0.55, 0.87), (-4.0, 1.9, 1.52))):
        props.bundle((x, y, z), turn=25 + i * 50)
    props.scatter_notes((-3.3, 0.9, 0), 0.8, 1.5, 30, seed=26)
    dc.light('area', (-2.2, 3.0, 3.4), 30, lin('#58b4d4'), size=1.0, target=(-4.1, 1.0, 1.0))
    dc.camera(S, [(0, (-1.7, -1.5, 0.75), (-4.0, 0.3, 1.15), 32), (None, (-2.0, 0.3, 1.45), (-4.1, 2.0, 1.05), 34)], fstop=1.0, focus=(-3.9, 1.0, 1.0))


# ================================================================ 27. a row of cars
def _lot(S):
    ground = dc.pbr('concrete_pavement', 3.0, tint=(0.62, 0.55, 0.46), name='lot-ground')
    dc.box((120, 90, 0.2), (0, 0, -0.1), ground)
    wall = dc.pbr('painted_plaster_wall', 2.2, tint=lin('#2f7f8c'), name='lot-wall')
    dc.box((34, 4, 4.6), (0, 11, 2.3), wall, bevel=0.05)
    dc.box((34.6, 4.6, 0.4), (0, 11, 4.75), dc.mat('lot-roof', lin('#efe6d2'), 0.6), bevel=0.04)
    glass = dc.mat('car-glass', (0.01, 0.018, 0.024), 0.04, metal=0.6, spec=1.0)
    for i in range(-7, 8):
        dc.box((1.8, 0.08, 2.8), (i * 2.1, 8.96, 1.6), glass)
    props.sign('CARROS', 'à vista', (0, 8.85, 3.85), w=6, h=1.0, bg=lin('#b3261b'), lit=False)
    cols = ['#b3261b', '#e8e6df', '#14355c', '#d9a21b', '#22252a', '#9aa0a8', '#2d6a4f']
    cars = []
    for i in range(10):
        c = vehicles.car(['sedan', 'hatch', 'sedan', 'pickup'][i % 4], lin(cols[i % 7]), at=((i - 4.5) * 2.45, 3.2, 0), turn=-90, lights=False)
        cars.append(c)
    flags = ['#e5483a', '#f2c230', '#2f9e7a', '#f4f1e8']
    for i in range(46):
        x = -14 + i * 0.62
        dc.obj('flag', [(x, -0.2, 3.95), (x + 0.3, -0.2, 3.95), (x + 0.15, -0.2, 3.6)], [(0, 1, 2)], dc.mat(f'flag{i % 4}', lin(flags[i % 4]), 0.7))
    dc.tube([(-14.2, -0.2, 3.96), (14.8, -0.2, 3.96)], 0.012, dc.mat('wire', (0.004, 0.004, 0.004), 0.6))
    dc.world((0.12, 0.32, 0.66), 0.6, horizon=(0.95, 0.66, 0.42))
    dc.light('sun', (0, 0, 20), 4.4, lin('#ffd096'), size=1.0, target=(5, 8, 13))
    return cars


def s_cars(S):
    _lot(S)
    a = P.Person(skin='br1', outfit='male_casualsuit01', colour=lin('#e4ddd0'), hair='short04', name='buyer')
    a.act(S, P.walk([(-9.5, -0.3, 0), (6, -0.3, 0)], speed=1.35, look=(0, 25)))
    b = P.Person(skin='ca', outfit='male_elegantsuit01', shoes='shoes01', colour=lin('#2a3550'), mix=0.4, name='dealer')
    b.act(S, P.walk([(-10.7, 0.5, 0), (5, 0.5, 0)], speed=1.35, phase=0.5, look=(4, -20)))
    dc.camera(S, [(0, (-13.0, -4.6, 1.0), (-5.5, 1.6, 1.0), 36), (None, (-7.0, -5.6, 2.3), (-1.0, 2.0, 0.9), 34)], fstop=0.9, focus=(-6, 0.5, 1.0))
    S.label('tag', 'DAYS LATER', 'cars bought all at once', at=0.2, pos=[0.6, 0.18])


# ================================================================ 28. cash on the desk
def s_cash(S):
    wood = dc.pbr('plywood', 1.2, tint=(0.5, 0.27, 0.13), rough_mul=0.6, name='desk')
    dc.box((2.6, 1.4, 0.08), (0, 0, -0.04), wood, bevel=0.015)
    for i in range(3):
        props.stack((-0.45 + i * 0.19, 0.2, 0), 1, 2, 5 - i, seed=i, turn=random.Random(i).uniform(-8, 8))
    key_m = dc.mat('keymetal', (0.6, 0.55, 0.4), 0.25, metal=1.0)
    for i in range(6):
        kx, ky = 0.3 + (i % 3) * 0.14, -0.05 + (i // 3) * 0.14
        dc.box((0.07, 0.04, 0.016), (kx, ky, 0.008), dc.mat('fob', (0.02, 0.02, 0.025), 0.35), rot=(0, 0, i * 23), bevel=0.008)
        dc.box((0.06, 0.011, 0.006), (kx + 0.06, ky + 0.008 * i, 0.006), key_m, rot=(0, 0, i * 23))
    dc.box((0.3, 0.21, 0.004), (0.55, 0.3, 0.002), dc.mat('paper', (0.75, 0.72, 0.62), 0.8), rot=(0, 0, -12))
    for k in range(7):
        dc.box((0.2 - (k % 3) * 0.03, 0.006, 0.001), (0.55, 0.37 - k * 0.022, 0.0048), dc.mat('ink', (0.03, 0.03, 0.04), 0.7), rot=(0, 0, -12))
    put = max(0.3, S.dur * 0.45)

    def hands(t):
        u = dc.smooth(t / put); v = dc.smooth((t - put - 0.2) / 0.5)
        a = Vector((0.08, -0.36, 1.3)).lerp(Vector((0.07, -0.63, 1.06)), u).lerp(Vector((0.2, -0.44, 1.2)), v)
        b = Vector((-0.08, -0.36, 1.3)).lerp(Vector((-0.09, -0.63, 1.06)), u).lerp(Vector((-0.2, -0.44, 1.2)), v)
        return [a, b]
    h = P.Person(skin='br1', outfit='male_casualsuit01', colour=lin('#e4ddd0'), hair='short04', name='payer')
    h.act(S, P.stand((0.0, -0.76, -0.98), yaw=math.pi, lean=20, head=(30, 0), sway=0.2, hands=hands, seed=3))
    held = props.stack((0, 0, 0), 2, 1, 7, seed=8)

    def follow(t, fr):
        u = dc.smooth(t / put)
        held.location = Vector((0.0, -0.33, 0.3)).lerp(Vector((0.0, -0.06, 0.0)), u); held.keyframe_insert('location', frame=fr)
    S.every(follow)
    d = P.Person(skin='ca', outfit='male_elegantsuit01', shoes='shoes01', colour=lin('#2a3550'), mix=0.4, name='dealer')
    d.act(S, P.stand((0.15, 0.98, -0.98), yaw=0.0, lean=14, head=(24, 6), seed=9,
                     hands=lambda t: [Vector((0.24, -0.34, 1.05)), Vector((-0.24, -0.34, 1.05))]))
    dc.light('area', (-1.4, -0.3, 1.0), 26, lin('#ffd9a0'), size=0.5, target=(0, 0, 0.1))
    dc.light('area', (1.6, 0.7, 0.8), 18, lin('#58c6dc'), size=0.6, target=(0, 0, 0.1))
    dc.light('spot', (0.1, 0.3, 1.7), 45, lin('#fff0d8'), size=0.05, spot=55, target=(0, 0, 0))
    dc.world((0.05, 0.03, 0.02))
    dc.camera(S, [(0, (0.86, -0.56, 0.52), (-0.04, 0.02, 0.1), 40), (None, (0.56, -0.62, 0.7), (-0.02, 0.05, 0.08), 44)], fstop=0.8, focus=(0.0, -0.05, 0.08))


# ================================================================ 29. south on a transporter
def s_truck(S):
    sets.highway(S, scroll=18.0, bush_near=False)
    g, cars = vehicles.transporter(at=(0, -1.9, 0))

    def bounce(t, fr):
        g.location = (0.25 * math.sin(t * 0.7), -1.9, 0.018 * math.sin(t * 13)); g.keyframe_insert('location', frame=fr)
    S.every(bounce)
    dc.camera(S, [(0, (13.5, -8.5, 0.8), (1.0, -1.9, 2.2), 34), (None, (5.0, -11.5, 2.2), (-2.0, -1.9, 2.3), 34)], fstop=1.4, focus=(2, -2, 2.0))
    S.label('date', 'HEADING SOUTH', 'ON A CAR TRANSPORTER', at=0.2)


# ================================================================ 30. the route on the map
def s_map_route(S):
    m = maps.Map(centre=(-45, -11))
    m.build(highlight=('Minas Gerais',))
    a, b = (-38.52, -3.73), (-44.4, -18.6)
    m.marker(S, *a, t=0.0, scale=0.9)
    m.route(S, [a, b], 0.05, max(0.6, S.dur * 0.75), lift=3.5)
    m.marker(S, *b, t=S.dur * 0.6, scale=1.0, z=1.25)
    dc.light('sun', (0, 0, 30), 2.4, lin('#ffe2b8'), size=3, target=(-12, 8, 4))
    dc.light('sun', (0, 0, 30), 0.9, lin('#3fb6d0'), size=3, target=(10, -6, 10))
    dc.world((0.001, 0.008, 0.012))
    dc.camera(S, [(0, (2, -30, 26), (3, 1.5, 0), 40), (None, (-2, -32, 22), (1, -5.5, 0), 40)])
    S.label('pin', 'MINAS GERAIS', '', at='minas', pos=[0.62, 0.74])


# ================================================================ 31. police
def s_police(S):
    sets.highway(S, scroll=0.0, bush_near=False)
    for o in [o for o in bpy.data.objects if o.type == 'LIGHT' and o.data.type == 'SUN']:
        o.data.energy *= 0.3
    bpy.context.scene.world.node_tree.nodes.get('Background').inputs[1].default_value = 0.45
    g, cars = vehicles.transporter(at=(-1.0, -1.2, 0))
    car = vehicles.car('sedan', lin('#1a1f2b'), at=(8.2, -2.6, 0), turn=188, police=True, police_text='POLÍCIA FEDERAL', beams=True)
    vehicles.flash(S, car)
    car2 = vehicles.car('pickup', lin('#1a1f2b'), at=(-15.0, -2.2, 0), turn=-6, police=True, police_text='POLÍCIA FEDERAL')
    vehicles.flash(S, car2, rate=2.2)
    for i, (x, y, yaw, walk) in enumerate(((7.0, -5.0, -100, True), (-12.0, -4.4, 80, False))):
        p = P.Person(skin=['br1', 'br2'][i], outfit='male_casualsuit03', colour=lin('#0d1017'), hair='short04', name=f'police{i}')
        if walk:
            w = P.walk([(8.0, -4.9, 0), (2.0, -4.4, 0)], speed=1.15)
            p.act(S, w)
        else:
            p.act(S, P.stand((x, y, 0), yaw=math.radians(yaw), seed=i, head=(-10, 0)))
        props.cap(p)
    dc.haze((0, -2, 3), (50, 16, 7), 0.016, (0.7, 0.8, 0.95))
    dc.camera(S, [(0, (12.5, -10.0, 0.6), (1.5, -2.2, 1.7), 30), (None, (10.0, -10.6, 1.3), (1.0, -2.2, 1.8), 32)], fstop=1.4, focus=(6, -3, 1.2))
    S.label('stamp', 'STOPPED BY POLICE', 'MINAS GERAIS', at='police')


# ================================================================ 32. millions inside
def s_inside(S):
    dc.box((40, 40, 0.2), (0, 0, -0.1), dc.wet())
    car = vehicles.car('sedan', lin('#7d1f19'), at=(0, 0, 0), turn=0, lights=False)
    black = dc.mat('boot-dark', (0.008, 0.008, 0.01), 0.8)
    # the open boot: a shelf of money above the boot line, the lid raised
    dc.box((0.95, 1.5, 0.1), (-1.6, 0, 0.99), black, bevel=0.02)
    for y in (-0.73, 0.73):
        dc.box((0.95, 0.07, 0.2), (-1.6, y, 1.08), vehicles.paint(lin('#7d1f19')), bevel=0.02)
    dc.box((0.07, 1.5, 0.16), (-2.06, 0, 1.06), vehicles.paint(lin('#7d1f19')), bevel=0.02)
    r = random.Random(32)
    for i in range(4):
        for j in range(8):
            props.stack((-1.9 + i * 0.19, -0.6 + j * 0.172, 1.045), 1, 2, r.randrange(2, 6), seed=i * 9 + j, turn=r.uniform(-14, 14))
    lid = dc.group('lid', (-1.12, 0, 1.08))
    dc.box((0.95, 1.55, 0.06), (-0.48, 0, 0.03), vehicles.paint(lin('#7d1f19')), bevel=0.025, parent=lid)

    def open_(t, fr):
        lid.rotation_euler = (0, math.radians(8 + 95 * dc.ease(t / max(0.4, S.dur * 0.4))), 0); lid.keyframe_insert('rotation_euler', frame=fr)
    S.every(open_)
    p = P.Person(skin='br2', outfit='male_casualsuit03', colour=lin('#0d1017'), hair='short04', name='officer')
    p.act(S, P.stand((-2.55, 0.62, 0), yaw=math.radians(58), lean=24, head=(30, 0), seed=2, sway=0.4,
                     hands=lambda t: [Vector((0.2, -0.3, 1.0)), Vector((-0.2, -0.55 - 0.06 * math.sin(t * 3), 1.2))]))
    props.cap(p)
    torch = dc.light('spot', (-2.7, -0.5, 2.0), 90, lin('#fff1d6'), size=0.02, spot=36, blend=0.5, target=(-1.6, 0, 1.05), vol=4)

    def sweep(t, fr):
        tgt = Vector((-1.62, -0.3 + 0.6 * dc.smooth(t / S.dur), 1.05))
        torch.rotation_euler = (tgt - torch.location).to_track_quat('-Z', 'Y').to_euler(); torch.keyframe_insert('rotation_euler', frame=fr)
    S.every(sweep)
    dc.light('point', (2.5, -3.0, 2.2), 130, lin('#1f4cff'), size=0.2, vol=2)
    dc.light('point', (-5.2, 3.3, 2.0), 170, lin('#ff1c10'), size=0.2, vol=2)
    dc.light('area', (-2.5, -2.5, 2.8), 30, lin('#7fc0e0'), size=1.5, target=(-1.5, 0, 0.8))
    dc.haze((-1.5, -0.5, 1.2), (6, 5, 2.6), 0.035)
    dc.world((0.002, 0.012, 0.022), 1.0, horizon=(0.02, 0.07, 0.1))
    dc.camera(S, [(0, (-3.5, -2.2, 2.25), (-1.55, 0.0, 1.05), 36), (None, (-2.75, -1.25, 2.1), (-1.55, 0.02, 1.02), 42)], fstop=1.0, focus=(-1.65, -0.1, 1.1))


# ================================================================ 33. three months
def s_three_months(S):
    g = _cut(S, house_x=8.0, bank_x=30.0)
    for o in dc.bpy.data.objects:          # the bank's name would be cut in half by this framing
        if o.type == 'FONT' and o.data.body == 'BANCO CENTRAL':
            o.hide_render = True
    a = man(0); a.act(S, P.crawl([(14.0, 0.42, g['zb']), (40, 0.42, g['zb'])], speed=0.45))
    dc.haze((18, 3, 3), (60, 14, 9), 0.006)
    props.rain(S, (18, -1, 6), (50, 8, 12), 1800, length=0.55, speed=11, radius=0.006, strength=0.35)
    dc.camera(S, [(0, (10, -16, -0.5), (13, 0, -1.6), 34), (None, (18, -34, 6.0), (19, 0, 0.6), 34)], fstop=0.5, focus=(18, 0.5, -2), shake=0.0015)
    S.label('big', '3 MONTHS', 'to dig', at=0.25, pos=[0.5, 0.18])


# ================================================================ 34. less than a week
def s_end(S):
    sets.vault(hole=(0, -0.3, 0.95), empty=True, lit='night', door=False)
    props.scatter_notes((0.1, -0.9, 0), 1.3, 0.7, 30, seed=4)
    one = props.bundle((0.78, -1.02, 0.0), turn=28)
    dc.light('spot', (1.2, -1.7, 2.2), 70, lin('#ffd6a0'), size=0.05, spot=30, target=(0.78, -1.02, 0))
    dc.haze((0, 0, 1.2), (8.8, 7.6, 3.0), 0.028)
    props.dust(S, (0, -0.3, 0.8), (1.6, 1.6, 1.9), 180, r=0.0035, speed=0.03)
    dc.world((0.001, 0.003, 0.005))
    dc.camera(S, [(0, (1.35, -2.2, 0.62), (0.45, -0.75, 0.03), 40), (None, (0.4, -3.3, 3.0), (0.0, -0.2, 0.0), 34)], fstop=1.2,
              focus=(0.6, -0.9, 0.05))
    S.label('title', 'THE BANCO CENTRAL JOB', 'Fortaleza, 2005', at='week+0.15')
    S.fx = dict(fade_out=0.6)


SHOTS = [
    ('01_hole', 0.0, s_hole),
    ('02_map', 'in fortaleza', s_map),
    ('03_city', 'staff open', s_city_bank),
    ('04_lookdown', 'there is a hole', s_look_down),
    ('05_cctv', 'no alarm', s_cctv),
    ('06_door', 'no door', s_door),
    ('07_under', 'the money has', s_underneath),
    ('08_house', 'three months earlier', s_house),
    ('09_route', 'a short walk', s_route),
    ('10_sign', 'they put up', s_sign),
    ('11_grass', 'they sell', s_grass),
    ('12_room', 'behind that', s_room),
    ('13_dig', 'they dig', s_dig),
    ('14_depth', 'four metres', s_depth),
    ('15_crawl', 'and barely', s_crawl),
    ('16_lights', 'they light', s_lights),
    ('17_air', 'and pump', s_air),
    ('18_eighty', 'eighty metres', s_eighty),
    ('19_avenue', 'under one', s_avenue),
    ('20_friday', 'on friday', s_friday),
    ('21_break', 'they break', s_break),
    ('22_notes', 'they take', s_notes),
    ('23_bags', 'waiting', s_bags),
    ('24_tonnes', 'more than', s_tonnes),
    ('25_sum', 'a hundred', s_sum),
    ('26_gone', 'by monday', s_gone),
    ('27_cars', 'then comes', s_cars),
    ('28_cash', 'and they pay', s_cash),
    ('29_truck', 'the cars head', s_truck),
    ('30_maproute', 'in minas', s_map_route),
    ('31_police', 'police stop', s_police),
    ('32_inside', 'and find', s_inside),
    ('33_months', 'the tunnel took', s_three_months),
    ('34_end', 'the mistake took', s_end),
]
