"""Generate voice.mp3 + words.json for a spec with the ElevenLabs API (with-timestamps).

Env: ELEVEN_API_KEY, ELEVEN_VOICE_ID
Usage: python engine/tts.py <dir-with-spec.json>
"""
import sys, os, json, base64, urllib.request

def tts(text, voice_id, key, model='eleven_multilingual_v2'):
    body = json.dumps({'text': text, 'model_id': model,
                       'voice_settings': {'stability': .3, 'similarity_boost': .75, 'style': 0, 'use_speaker_boost': True}}).encode()
    req = urllib.request.Request(f'https://api.elevenlabs.io/v1/text-to-speech/{voice_id}/with-timestamps?output_format=mp3_44100_128',
                                 data=body, headers={'xi-api-key': key, 'Content-Type': 'application/json'}, method='POST')
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.loads(r.read())

def words_from_alignment(al):
    ch, st, en = al['characters'], al['character_start_times_seconds'], al['character_end_times_seconds']
    out, cur, a, b = [], '', None, None
    for c, s, e in zip(ch, st, en):
        if c.isspace():
            if cur: out.append([cur, a, b]); cur = ''
            continue
        if not cur: a = s
        cur += c; b = e
    if cur: out.append([cur, a, b])
    return out

def credits_left(key):
    req = urllib.request.Request('https://api.elevenlabs.io/v1/user/subscription', headers={'xi-api-key': key})
    with urllib.request.urlopen(req, timeout=60) as r:
        d = json.loads(r.read())
    return d.get('character_limit', 0) - d.get('character_count', 0)

def main(d):
    spec = json.load(open(os.path.join(d, 'spec.json')))
    key = os.environ['ELEVEN_API_KEY']; vid = os.environ['ELEVEN_VOICE_ID']
    text = spec['voice_text']
    left = credits_left(key)
    if left < len(text):
        raise SystemExit(f'SIN_CREDITOS: quedan {left} y el guion necesita {len(text)}')
    r = tts(text, vid, key)
    open(os.path.join(d, 'voice.mp3'), 'wb').write(base64.b64decode(r['audio_base64']))
    w = words_from_alignment(r.get('alignment') or r['normalized_alignment'])
    json.dump(w, open(os.path.join(d, 'words.json'), 'w'), ensure_ascii=False)
    print(d, len(w), 'palabras', round(w[-1][2], 1), 's')

if __name__ == '__main__':
    for d in sys.argv[1:]: main(d)
