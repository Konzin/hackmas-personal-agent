import json, os, time, urllib.request, urllib.error
TOKEN = os.environ['SPRITES_TOKEN']
BASE = 'https://api.sprites.dev/v1'
NAME = 'hackmas-personal-agent'
CONN = 'HeF3pBnRk6AJW3IfwCQyKg'

def parse(txt):
    try:
        return json.loads(txt)
    except Exception:
        return txt

def call(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method, headers={'Authorization': 'Bearer ' + TOKEN, 'Content-Type': 'application/json', 'Sprites-Api-Version': '2026-12-01'})
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            txt = r.read().decode(); print(method, path, r.status, txt[:6000], flush=True); return r.status, parse(txt)
    except urllib.error.HTTPError as e:
        txt = e.read().decode(); print(method, path, e.code, txt[:6000], flush=True); return e.code, parse(txt)

status, sprite = call('GET', f'/sprites/{NAME}')
url = sprite.get('url') if isinstance(sprite, dict) else None
call('PUT', f'/sprites/{NAME}', {'name': NAME, 'name_prefix': 'hackmas-', 'url_settings': {'auth': 'public'}})
call('GET', '/connectors')
call('GET', f'/sprites/{NAME}/connectors')

def exec_cmd(cmd):
    return call('POST', f'/sprites/{NAME}/exec', {'command': cmd, 'stream': False, 'timeout_ms': 120000})

exec_cmd('echo HOME=$HOME; pwd; curl -s http://sprite.internal/v1/gateway/github/' + CONN + '/user; echo')
exec_cmd('mkdir -p ~/agent && curl -fsSL https://raw.githubusercontent.com/Konzin/hackmas-personal-agent/main/agent.py -o ~/agent/agent.py && python3 -m py_compile ~/agent/agent.py && echo COMPILE_OK')
s, svc = call('PUT', f'/sprites/{NAME}/services/http', {'process': {'shell': 'GITHUB_CONNECTOR=' + CONN + ' exec python3 ~/agent/agent.py', 'restart': 'always'}, 'endpoint': {'port': 8080, 'protocol': 'http'}})
print('SERVICE_PUT', s)
call('POST', f'/sprites/{NAME}/services/http/restart')
time.sleep(10)
call('GET', f'/sprites/{NAME}/services/http')
exec_cmd('ps aux | head -20; curl -sv http://127.0.0.1:8080/health; echo; curl -s http://127.0.0.1:8080/api/briefing; echo')
status, sprite = call('GET', f'/sprites/{NAME}')
url = sprite.get('url') if isinstance(sprite, dict) else url
print('FINAL_URL', url)
if url:
    for p in ['/health', '/api/briefing', '/']:
        try:
            with urllib.request.urlopen(url.rstrip('/') + p, timeout=30) as r:
                print('PUBLIC', p, r.status, r.read().decode()[:3000])
        except Exception as e:
            print('PUBLIC_ERR', p, e)
