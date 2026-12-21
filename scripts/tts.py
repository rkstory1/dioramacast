"""tts.py PROJECT [--estimate]: voice/script.txt -> voice/voice.mp3 with the ElevenLabs API, one take. Use this only when
Claude has no ElevenLabs connector. Needs ELEVENLABS_API_KEY in the environment (never write a key into a file).
project.json "voice": {"voice_id": "...", "model": "eleven_v3"}. A take that exists is never made again."""
import json, os, sys, urllib.request
P = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith('--') else '.'
v = json.load(open(f'{P}/project.json')).get('voice', {})
text = open(f'{P}/voice/script.txt').read().strip()
print(len(text), 'characters, about that many credits')
if '--estimate' in sys.argv:
    raise SystemExit
if os.path.exists(f'{P}/voice/voice.mp3'):
    raise SystemExit('voice/voice.mp3 already exists (move it away if you really want a new, paid take)')
key = os.environ.get('ELEVENLABS_API_KEY') or sys.exit('set ELEVENLABS_API_KEY in your terminal first')
vid = v.get('voice_id') or sys.exit('set voice.voice_id in project.json')
body = json.dumps({'text': text, 'model_id': v.get('model', 'eleven_v3'), 'voice_settings': {'stability': .5, 'similarity_boost': .75}}).encode()
req = urllib.request.Request(f'https://api.elevenlabs.io/v1/text-to-speech/{vid}?output_format=mp3_44100_128', body,
                             {'xi-api-key': key, 'Content-Type': 'application/json', 'Accept': 'audio/mpeg'})
with urllib.request.urlopen(req, timeout=300) as r:
    open(f'{P}/voice/voice.mp3', 'wb').write(r.read())
print('made voice/voice.mp3')
