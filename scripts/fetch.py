"""fetch.py: every outside asset dioramacast uses, with its licence. Nothing needs an account.
  fetch.py models SLUG...      Poly Haven models (CC0), 1k glTF
  fetch.py textures SLUG...    Poly Haven textures (CC0), 1k
  fetch.py hdris SLUG...       Poly Haven HDRIs (CC0), 2k
  fetch.py search WORD         find Poly Haven names
  fetch.py maps                Natural Earth countries and states (public domain)
  fetch.py osm OUT.json LAT LON RADIUS   streets and buildings from OpenStreetMap (ODbL: credit '(c) OpenStreetMap contributors')
  fetch.py geocode "address"   latitude and longitude from OpenStreetMap
  fetch.py list FILE           everything named in an assets.json: {"models": [], "textures": [], "hdris": []}
Assets go to ~/.dioramacast/assets and are shared by all films."""
import json, os, subprocess, sys, urllib.parse
ROOT = os.path.join(os.path.expanduser(os.environ.get('DIORAMACAST_HOME', '~/.dioramacast')), 'assets')
UA = 'dioramacast-skill'
API = 'https://api.polyhaven.com'


def curl(url, out=None, data=None):   # curl, so a Python without certificates still works
    cmd = ['curl', '-sfL', '--retry', '4', '--retry-all-errors', '--connect-timeout', '20', '--speed-limit', '2000', '--speed-time', '30', '--max-time', '600', '-A', UA]
    if data:
        cmd += ['--data-urlencode', data]
    if out:
        os.makedirs(os.path.dirname(out) or '.', exist_ok=True)
        cmd += ['-o', out]
    r = subprocess.run(cmd + [url], capture_output=True, check=True)
    return r.stdout


def get(url):
    return json.loads(curl(url))


def polyhaven(kind, slug):
    out = os.path.join(ROOT, kind, slug)
    done = os.path.join(out, '.done')
    if os.path.exists(done):
        return out
    files = get(f'{API}/files/{slug}')
    if kind == 'models':
        g = files['gltf']['1k']['gltf']
        curl(g['url'], os.path.join(out, os.path.basename(g['url'])))
        for rel, inc in g.get('include', {}).items():
            curl(inc['url'], os.path.join(out, rel))
    elif kind == 'textures':
        for m, tag in (('Diffuse', 'diff'), ('Rough', 'rough'), ('Displacement', 'disp')):
            if m in files and '1k' in files[m]:
                f = files[m]['1k'].get('jpg') or files[m]['1k'].get('png')
                curl(f['url'], os.path.join(out, f'{slug}_{tag}.' + f['url'].rsplit('.', 1)[1]))
    else:
        curl(files['hdri']['2k']['hdr']['url'], os.path.join(out, f'{slug}_2k.hdr'))
    open(done, 'w').write('CC0 polyhaven.com/a/' + slug)
    return out


def main():
    if len(sys.argv) < 2:
        print(__doc__); return
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd in ('models', 'textures', 'hdris'):
        for s in args:
            polyhaven(cmd, s); print('ok', cmd, s)
    elif cmd == 'list':
        for kind, slugs in json.load(open(args[0])).items():
            if kind in ('models', 'textures', 'hdris'):
                for s in slugs:
                    polyhaven(kind, s); print('ok', kind, s)
    elif cmd == 'search':
        for kind in ('models', 'textures', 'hdris'):
            d = get(f'{API}/assets?type={kind}')
            hits = [k for k, v in d.items() if args[0] in k or args[0] in v.get('tags', []) + v.get('categories', [])]
            print(f'{kind}: ' + (', '.join(sorted(hits)[:60]) or '-'))
    elif cmd == 'maps':
        base = 'https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/'
        for f in ('ne_50m_admin_0_countries.geojson', 'ne_50m_admin_1_states_provinces.geojson'):
            out = os.path.join(ROOT, 'maps', f)
            if not os.path.exists(out):
                curl(base + f, out)
            print('ok', out)
    elif cmd == 'geocode':
        for r in get('https://nominatim.openstreetmap.org/search?format=json&limit=5&q=' + urllib.parse.quote(args[0])):
            print(r['lat'], r['lon'], r['display_name'])
    elif cmd == 'osm':
        out, lat, lon, rad = args[0], float(args[1]), float(args[2]), int(args[3])
        a = f'(around:{rad},{lat},{lon})'
        q = f'[out:json][timeout:90];(way{a}["building"];way{a}["highway"];node{a}["natural"="tree"];);out body geom;'
        # the main Overpass server is often busy: try each mirror, twice, with a pause
        import time
        d = None
        for rnd in range(2):
            for url in ('https://overpass-api.de/api/interpreter', 'https://overpass.kumi.systems/api/interpreter',
                        'https://overpass.private.coffee/api/interpreter'):
                try:
                    curl(url, out, data='data=' + q)
                    d = json.load(open(out))
                    if d.get('elements'):
                        break
                    d = None
                except Exception as e:   # busy, timed out, not JSON
                    print('no answer from', url.split('/')[2], '-', type(e).__name__, flush=True)
            if d:
                break
            time.sleep(20)
        if not d:
            raise SystemExit('OpenStreetMap servers did not answer. Try again in a few minutes, or use a smaller radius.')
        d['centre'] = [lat, lon]; d['licence'] = '(c) OpenStreetMap contributors, ODbL 1.0'
        json.dump(d, open(out, 'w'))
        print('ok', len(d['elements']), 'elements ->', out)
    else:
        print(__doc__)


if __name__ == '__main__':
    main()
