"""Build one shot and render it.
  blender -b -P engine/run.py -- PROJECT SHOT [--stills 0.5,1.5 | --frames] [--scale 100] [--samples 16]
PROJECT holds timeline.json and shots.py. Frames go to out/frames/SHOT/, stills to out/stills/. Frames already on
disk are skipped, so a stopped render continues where it was."""
import bpy, hashlib, importlib.util, inspect, json, os, shutil, sys, time
ENG = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ENG)
import dc


def load(project):
    spec = importlib.util.spec_from_file_location('film', os.path.join(project, 'shots.py'))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


def plan(project, film=None):
    """[(id, t0, t1, fn)] from the SHOTS list: each shot ends where the next one starts"""
    film = film or load(project)
    tl = json.load(open(os.path.join(project, 'timeline.json')))
    starts = []
    for sid, cue, fn in film.SHOTS:
        t = cue if isinstance(cue, (int, float)) else dc.word_time(tl['words'], cue)
        starts.append((sid, round(t * 30) / 30, fn))
    out = []
    for (sid, t0, fn), nxt in zip(starts, starts[1:] + [(None, tl['end'], None)]):
        if nxt[1] - t0 < 0.3:
            raise SystemExit(f'shot {sid} is shorter than 0.3 s ({t0} to {nxt[1]}): check its cue')
        out.append((sid, t0, nxt[1], fn))
    return out, tl


def main():
    a = sys.argv[sys.argv.index('--') + 1:]
    project, sid = os.path.abspath(a[0]), a[1]
    opt = dict(zip(a[2::2], a[3::2]))
    dc.reset()
    shots, tl = plan(project)
    sid, t0, t1, fn = next(s for s in shots if s[0] == sid)
    S = dc.Shot(sid, tl['words'], t0, t1, project)
    T = time.time()
    scene = dc.setup_scene(S, samples=int(opt.get('--samples', 16)))
    fn(S)
    S.bake()
    scale = int(opt.get('--scale', 100))
    scene.render.resolution_percentage = scale
    os.makedirs(os.path.join(project, 'out', 'meta'), exist_ok=True)
    json.dump(dict(id=sid, t0=t0, t1=t1, n=S.n, labels=S.labels, fx=S.fx),
              open(os.path.join(project, 'out', 'meta', sid + '.json'), 'w'))
    print('BUILT', sid, S.n, 'frames', round(time.time() - T, 1), 's', flush=True)
    if '--stills' in opt:
        d = os.path.join(project, 'out', 'stills'); os.makedirs(d, exist_ok=True)
        for s in opt['--stills'].split(','):
            u = float(s)     # fraction of the shot
            fr = max(1, min(S.n, int(u * S.n) + 1))
            scene.frame_set(fr)
            scene.render.filepath = os.path.join(d, f'{sid}_{int(u * 100):02d}.png')
            T = time.time(); bpy.ops.render.render(write_still=True)
            print('STILL', scene.render.filepath, round(time.time() - T, 1), 's', flush=True)
    else:
        d = os.path.join(project, 'out', 'frames', sid)
        # a shot whose code or length changed is rendered again from the start (changes to shared helpers: delete its folder)
        key = hashlib.sha1(f'{inspect.getsource(fn)}{S.n}{scale}'.encode()).hexdigest()
        kf = os.path.join(d, '.key')
        if os.path.exists(kf) and open(kf).read() != key:
            shutil.rmtree(d)
        os.makedirs(d, exist_ok=True)
        open(kf, 'w').write(key)
        done = 0
        T = time.time()
        for fr in range(1, S.n + 1):
            p = os.path.join(d, f'f{fr:04d}.png')
            if os.path.exists(p) and os.path.getsize(p) > 0:
                continue
            scene.frame_set(fr)
            scene.render.filepath = p + '.tmp.png'
            bpy.ops.render.render(write_still=True)
            os.replace(p + '.tmp.png', p)
            done += 1
        print('DONE', sid, done, 'frames rendered,', round((time.time() - T) / max(1, done), 2), 's a frame', flush=True)


main()
