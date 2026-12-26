import json, os, sys, time, urllib.request, urllib.error
TOKEN = os.environ['SPRITES_TOKEN']
BASE = 'https://api.sprites.dev/v1'
NAME = 'hackmas-personal-agent'

def call(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method, headers={'Authorization': 'Bearer ' + TOKEN, 'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            txt = r.read().decode()
            print(method, path, r.status, txt[:2000], flush=True)
            return r.status, json.loads(txt) if txt.strip().startswith(('{', '[')) else txt
    except urllib.error.HTTPError as e:
        txt = e.read().decode()
        print(method, path, e.code, txt[:2000], flush=True)
        try:
            return e.code, json.loads(txt)
        except Exception:
            return e.code, txt

status, sprite = call('POST', '/sprites', {'name': NAME, 'name_prefix': 'hackmas-', 'url_settings': {'auth': 'public'}})
if status >= 400:
    status, sprite = call('GET', f'/sprites/{NAME}')
print('SPRITE', json.dumps(sprite)[:2000])
url = sprite.get('url') if isinstance(sprite, dict) else None
for i in range(30):
    s, cur = call('GET', f'/sprites/{NAME}')
    if isinstance(cur, dict):
        url = cur.get('url') or url
        print('status', cur.get('status'), 'url', url)
        if cur.get('status') in ('running', 'warm', 'ready', 'active'):
            break
    time.sleep(5)

def exec_cmd(cmd):
    return call('POST', f'/sprites/{NAME}/exec', {'command': ['sh', '-lc', cmd]})

exec_cmd('pwd; whoami; python3 --version; sprite-env connectors list || true; sprite-env connectors find github || true')
exec_cmd('mkdir -p ~/agent && curl -fsSL https://raw.githubusercontent.com/Konzin/hackmas-personal-agent/main/agent.py -o ~/agent/agent.py && ls -l ~/agent && python3 -m py_compile ~/agent/agent.py && echo COMPILE_OK')
# define http service (process + endpoint) via API, fallback to sprite-env inside
s, svc = call('PUT', f'/sprites/{NAME}/services/http', {'process': {'name': 'http', 'command': ['python3', '/home/sprite/agent/agent.py']}, 'endpoint': {'port': 8080, 'protocol': 'http'}})
print('SERVICE_PUT', s, svc)
if s >= 400:
    exec_cmd('sprite-env services create http --command "python3 /home/sprite/agent/agent.py" --port 8080 || sprite-env services list || true')
time.sleep(8)
exec_cmd('sprite-env services list || true; curl -s http://127.0.0.1:8080/health; echo; curl -s http://127.0.0.1:8080/api/briefing; echo')
print('FINAL_URL', url)
if url:
    for p in ['/health', '/api/briefing', '/']:
        try:
            with urllib.request.urlopen(url.rstrip('/') + p, timeout=30) as r:
                print('PUBLIC', p, r.status, r.read().decode()[:2000])
        except Exception as e:
            print('PUBLIC_ERR', p, e)
