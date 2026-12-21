# The engine

`shots.py` in the film folder holds one function per shot and `SHOTS = [(id, cue, function), ...]`. A shot builds its whole
scene from nothing, so any shot can be rendered alone. It lasts until the next shot's cue.

## Shot (`S`)
- `S.dur` seconds, `S.at(cue)` seconds from the shot's start. A cue is a spoken word or words: `'hole'`, `'hole#2'`,
  `'vault floor'`, `'grass+0.4'`, a number of seconds, or `None` for the end.
- `S.label(kind, text, sub='', at=0.0, until=None, pos=[x, y])`, drawn in 2D after rendering:
  `date` (torn strip bottom left), `tag`, `pin`, `stamp` (red), `big` (huge type), `counter` (`start`, `suffix`, `count`),
  `money` (`value`, `count`), `card` (evidence card: heading, `sub` lines split by `|`), `title` (end card).
- `S.fx = dict(fade_in=0.25)`, `fade_out=0.6`, `cctv='CAM 02'` (with `cctv_time`, `cctv_note`).
- `S.every(fn(t, frame))` runs for every frame: set values and `keyframe_insert` them.

## dc (scene, things, light, camera)
Materials: `mat`, `glow`, `noisy`, `pbr(slug, scale, tint)` (Poly Haven, no UVs needed), `wet()` (rainy road).
Things: `box`, `cyl`, `sphere`, `rod`, `tube`, `obj`, `group`, `copy`, `lumpy`, `text`, `asset(slug, at, turn, height|width)`.
Light: `light('sun'|'area'|'point'|'spot', at, energy, color, size, target, spot, vol)`, `lamp` (a visible bulb),
`haze(center, size, density)` (shafts of light), `world(color, strength, horizon)`.
Camera: `camera(S, [(t, pos, look, lens), ...], fstop, focus, shake, roll)`. Motion: `move(S, obj, [(t, pos)])`, `appear`.
`lin('#rrggbb')` for colours.

## people
`Person(skin='br1'|'br2'|'ca'|'old'|'fem'|'as', hair, outfit, shoes, colour, mix, name)`, then `.act(S, motion)`:
`walk(points, speed, carry, look, phase)` (feet stay planted), `stand(pos, yaw, head, hands, lean, drop, sway)`,
`crawl(points, speed, head_up)`, `state, tool = dig(pos, yaw, rate, kneel)` then `.follow(S, obj, tool)`.
`yaw` is radians, 0 faces -Y. `person.follow(S, obj, fn(t) -> (location, rotation))` for anything carried.

## props and vehicles
`bundle`, `stack`, `scatter_notes`, `sack`, `soil_bag`, `turf_roll`, `rubble`, `dust`, `rain`, `glass_break`, `spade`,
`headlamp`, `cap`, `sign(body, sub, at, w, h)`. `vehicles.car(kind 'sedan'|'hatch'|'pickup', colour, at, turn, police,
beams)` faces +X; `flash` for police lights; `transporter(at)` a truck carrying cars.

## neutral or story-specific?
Neutral, text as a parameter: `sets.cutaway(bank_name=, house_sign=)`, `sets.street_front(sign=(title, sub))`,
`vehicles.car(police_text=)`, everything in `extras`. Bank story shaped (use as a pattern, not as is): the vault with a
round door, the tunnel, the work room with turf rolls and soil sacks.

## extras (from the Antwerp test film, `import extras`)
`bin_bag`, `bag_pile`, `slips` (paper), `notes` (invented banknotes), `bare_tree`, `wood(S, night, traffic)` (winter wood beside a
motorway), `deposit_vault(open_frac, lit, swing=(t0, t1), S)` (safe deposit doors that swing open), `gem`, `gem_mat`, `gold_bar`,
`sparkle`, `bars`, `cell(S, n)` (men behind bars), `facade(S, name, night, rain)` (office building from the street),
`office(S, x, z)`. Every argument of every function is in `references/api.md` (made by `scripts/api.py`).

## ready sets (`sets`)
`vault(hole, empty, lit='work'|'alarm'|'night', broken)`, `street_front(night, sign)`, `work_room(hole)`,
`tunnel(length, width, height, lamp_every, face)`, `cutaway(house_x, bank_x, night)` (ground cut open: street above,
strata, tunnel below), `highway(S, scroll, bush_near)`, `floor_with_hole`, `shaft`, `jagged_hole`.

## city and map
`city.City('data/osm.json', radius).build(night, special={'Name in OSM': (colour, height)}, S=S)` returns the named
buildings' centres; `.xy(lat, lon)` places anything on it. `maps.Map(centre=(lon, lat), flat=True)` (flat squeezes longitudes by cos(latitude): use it away from the equator),
`.build(country, highlight=(state,), continents=('Europe',), near=(lon, lat, degrees), only=['Belgium', ...])` (default continents are the
Americas and Africa; `near` draws everything within that many degrees; `only` names the neighbours),
`.marker(S, lon, lat, t)`, `.route(S, [(lon, lat), (lon, lat)], t0, t1)`.

The sets and names in the example come from a bank story; for another story, build new sets in `shots.py` from the same
pieces, and move one into `engine/sets.py` only when a second film needs it.

## grade
`engine/grade.json` is the one look for every film; a `grade.json` in the film folder overrides keys.
