# Lessons that cost time (do not repeat)

- Judge colour first, on full-size stills. A contact sheet hides grey, murk and cut-off words.
- Render stills at 0.05, 0.6 and 0.96 of every shot: people walk out of frame, labels cover signs, first frames are black.
- A visible bulb around a light blocks its own light. `lamp()` switches its shadow off; do the same for any glowing shell.
- Dust motes near the lens read as snow. Small (0.001 to 0.003), dim, few.
- Rain: low strength. It adds up across layers.
- A camera inside a small room or tunnel sees only a back or a wall. Take one wall away and shoot from the side, like a model.
- Top-down on two people: check both are in frame at the middle of the shot.
- Big type must be measured, not guessed: `finish.py` keeps it inside the frame; keep `pos` away from the edges anyway.
- Dark is not moody. Every shot needs a warm key and a cool fill, and the subject must separate from the background.
- Feet: use the `walk` and `stand` motions; never move a whole person with `move()`.
- Geocode addresses and take building outlines from OpenStreetMap; credit it.
- Long renders: `nohup`, one Blender at a time, resumable. Never re-make a paid voice take.
- Time on an M2 Pro Mac mini (1080p, 12 samples): a 73 s film is 2,195 frames, about 1 to 4 s a frame (city shots up to 8 s
  when other renders share the machine), about 95 minutes of rendering, then 10 minutes of grade and sound.
- Things that hide inside a shot: a ladder poking through a floor that has not broken yet, a sign cut in half at the frame
  edge, a light source that shows as a ball in the haze, a helmet lit so hard it looks like a balloon.
- Keep the floor whole until the moment it breaks, then swap in the pieces (flat shaded, or they look like cushions).
