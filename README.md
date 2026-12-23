# dioramacast

A Claude skill that turns a true story into a 3D documentary rendered in Blender on your own Mac: maps, a city from real
streets, cut-away ground, rooms, dressed people who move, rain and haze, big labels, voice, music and effects.

Install for Claude Code with one line:

```bash
git clone https://github.com/rkstory1/dioramacast ~/.claude/skills/dioramacast
```

Then ask Claude to "make a dioramacast video
about ...". First run: `zsh scripts/setup.sh install`.

No audio or downloaded assets are in this repository. Assets are fetched on your Mac: Poly Haven (CC0), MPFB and MakeHuman
(CC0 characters; MPFB itself is a GPL add-on you install from extensions.blender.org), Natural Earth (public domain),
OpenStreetMap (ODbL, credit required). The example's `data/osm.json` is (c) OpenStreetMap contributors, ODbL 1.0.
