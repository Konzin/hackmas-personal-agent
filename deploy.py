import json, os, time, urllib.request, urllib.error
TOKEN = os.environ['SPRITES_TOKEN']
BASE = 'https://api.sprites.dev/v1'
NAME = 'hackmas-personal-agent'

def parse(txt):
    lines = [l for l in txt.strip().splitlines() if l.strip()]
    if len(lines) > 1:
        out = []
        for l in lines:
            try:
                out.append(json.loads(l))
            except Exception:
                out.append(l)
        return out
    try:
        return json.loads(txt)
    except Exception:
        return txt

def call(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method, headers={'Authorization': 'Bearer ' + TOKEN, 'Content-Type': 'application/json', 'Sprites-Api-Version': '2026-12-01'})
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            txt = r.read().decode()
            print(method, path, r.status, txt[:8000], flush=True)
            return r.status, parse(txt)
    except urllib.error.HTTPError as e:
        txt = e.read().decode()
        print(method, path, e.code, txt[:8000], flush=True)
        return e.code, parse(txt)

status, sprite = call('GET', f'/sprites/{NAME}')
if status >= 400:
    status, sprite = call('POST', '/sprites', {'name': NAME, 'name_prefix': 'hackmas-', 'url_settings': {'auth': 'public'}})
url = sprite.get('url') if isinstance(sprite, dict) else None
print('SPRITE_URL', url)

def exec_cmd(cmd):
    return call('POST', f'/sprites/{NAME}/exec', {'command': cmd, 'stream': False, 'timeout_ms': 120000})

exec_cmd('pwd; whoami; echo HOME=$HOME; python3 --version; sprite-env connectors list; echo ---; sprite-env connectors find github')
exec_cmd('mkdir -p ~/agent && curl -fsSL https://raw.githubusercontent.com/Konzin/hackmas-personal-agent/main/agent.py -o ~/agent/agent.py && ls -l ~/agent && python3 -m py_compile ~/agent/agent.py && echo COMPILE_OK')
s, svc = call('PUT', f'/sprites/{NAME}/services/http', {'process': {'name': 'http', 'command': ['sh', '-lc', 'exec python3 ~/agent/agent.py']}, 'endpoint': {'port': 8080, 'protocol': 'http', 'exposure': 'public'}})
print('SERVICE_PUT', s)
time.sleep(10)
exec_cmd('sprite-env services list; echo ---; curl -s http://127.0.0.1:8080/health; echo; curl -s http://127.0.0.1:8080/api/briefing; echo')
print('FINAL_URL', url)
if url:
    for p in ['/health', '/api/briefing', '/']:
        try:
            with urllib.request.urlopen(url.rstrip('/') + p, timeout=30) as r:
                print('PUBLIC', p, r.status, r.read().decode()[:3000])
        except Exception as e:
            print('PUBLIC_ERR', p, e)
