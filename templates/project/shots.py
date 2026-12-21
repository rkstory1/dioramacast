"""One function a shot. SHOTS at the bottom says on which spoken word each starts. Times inside a shot are seconds
from its start. Read references/engine.md, and copy shots from examples/banco-central/shots.py."""
import math
from mathutils import Vector
import dc, people, props, sets, vehicles, city, maps, extras
from dc import lin


def s_open(S):
    road = dc.wet()
    dc.box((60, 60, 0.2), (0, 0, -0.1), road)
    who = people.Person(skin='br1', colour=lin('#b9552e'), name='walker')
    who.act(S, people.walk([(-4, 1, 0), (4, 1, 0)], speed=1.2))
    dc.lamp((1.5, 2.0, 3.2), energy=260, r=0.12, vol=2.0)
    dc.light('area', (-5, -4, 3), 120, lin('#4aa6c8'), size=3, target=(0, 1, 1))
    dc.haze((0, 0, 2), (20, 16, 5), 0.02)
    props.rain(S, (0, 0, 3), (14, 12, 7), 1400, length=0.35, speed=10, radius=0.0035, strength=0.28)
    dc.world((0.004, 0.02, 0.03), 1.0, horizon=(0.02, 0.08, 0.1))
    dc.camera(S, [(0, (-3.0, -5.5, 0.7), (0, 1, 1.1), 35), (None, (-1.0, -5.0, 1.5), (0.5, 1, 1.1), 38)], fstop=1.2, focus=(0, 1, 1.0))
    S.label('date', 'PLACE AND DATE', 'what is happening', at=0.3)


SHOTS = [
    ('01_open', 0.0, s_open),
]
