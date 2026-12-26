"""Hack-mas Personal Agent: runs on a Fly.io Sprite.
Uses a Sprites GitHub connector via the gateway; the GitHub token
is injected outside this machine and never stored here.
"""
import json, os, subprocess, urllib.request, urllib.error
from http.server import BaseHTTPRequestHandler, HTTPServer
from html import escape

def connector_names():
    names = []
    try:
        out = subprocess.run(["sprite-env", "connectors", "list"], capture_output=True, text=True, timeout=10).stdout
        for tok in out.replace(',', ' ').split():
            if tok.startswith('hackmas-'):
                names.append(tok.strip('"[]'))
    except Exception:
        pass
    for n in [os.environ.get('GITHUB_CONNECTOR', ''), 'hackmas-github', 'github']:
        if n and n not in names:
            names.append(n)
    return names

def gh(path):
    last = None
    for name in connector_names():
        url = f"http://sprite.internal/v1/gateway/github/{name}{path}"
        try:
            req = urllib.request.Request(url, headers={'Accept': 'application/vnd.github+json', 'User-Agent': 'hackmas-personal-agent'})
            with urllib.request.urlopen(req, timeout=15) as r:
                return json.load(r), name, None
        except Exception as e:
            last = f"{name}: {e}"
    return None, None, last

def briefing():
    user, conn, err = gh('/user')
    if not user:
        return {'ok': False, 'connector_error': err, 'hint': 'Attach the GitHub connector to this Sprite.'}
    repos, _, _ = gh('/user/repos?per_page=5&sort=updated')
    issues, _, _ = gh('/issues?per_page=5&filter=assigned')
    repo_list = [{'name': r.get('full_name'), 'updated_at': r.get('updated_at'), 'open_issues': r.get('open_issues_count')} for r in (repos or [])]
    issue_list = [{'title': i.get('title'), 'repo': (i.get('repository') or {}).get('full_name'), 'url': i.get('html_url')} for i in (issues or [])]
    plan = []
    if issue_list:
        plan.append(f"Start with your assigned issue: {issue_list[0]['title']}")
    if repo_list:
        plan.append(f"Then check recent activity in {repo_list[0]['name']}.")
    plan.append('Ship one small thing today, then post the demo.')
    return {'ok': True, 'agent': 'Hack-mas Personal Agent', 'runs_on': 'Fly.io Sprite', 'connector': conn, 'connector_type': 'github', 'key_location': 'outside the Sprite (gateway-injected)', 'user': user.get('login'), 'name': user.get('name'), 'public_repos': user.get('public_repos'), 'recent_repos': repo_list, 'assigned_issues': issue_list, 'today_plan': plan}

PAGE = """<!doctype html><html><head><meta charset=utf-8><title>Hack-mas Personal Agent</title>
<style>body{font-family:system-ui;max-width:760px;margin:40px auto;padding:0 20px;background:#0b1020;color:#eef}code{background:#1c2440;padding:2px 6px;border-radius:6px}pre{background:#111830;padding:16px;border-radius:12px;overflow:auto}button{background:#ff7a1a;border:0;padding:12px 18px;border-radius:10px;font-weight:700;cursor:pointer}</style></head>
<body><h1>🎄 Hack-mas Personal Agent</h1>
<p>A personal agent running on a <b>Fly.io Sprite</b>. It reads my GitHub through a <b>Sprites connector</b> — the API key is injected by the gateway <b>outside this machine</b>, so no secret lives on the Sprite.</p>
<button onclick="go()">Ask my agent: what should I do today?</button>
<pre id=out>Press the button…</pre>
<p>JSON: <code>/api/briefing</code> · Health: <code>/health</code></p>
<script>async function go(){out.textContent='Thinking…';const r=await fetch('/api/briefing');out.textContent=JSON.stringify(await r.json(),null,2)}</script>
</body></html>"""

class H(BaseHTTPRequestHandler):
    def send_body(self, body, ctype):
        b = body.encode() if isinstance(body, str) else body
        self.send_response(200); self.send_header('Content-Type', ctype); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        if self.path.startswith('/api/briefing'):
            self.send_body(json.dumps(briefing(), indent=2), 'application/json')
        elif self.path.startswith('/health'):
            self.send_body(json.dumps({'ok': True, 'agent': 'hackmas-personal-agent'}), 'application/json')
        else:
            self.send_body(PAGE, 'text/html; charset=utf-8')
    def log_message(self, *a):
        pass

if __name__ == '__main__':
    port = int(os.environ.get('PORT', '8080'))
    print(f'listening on {port}', flush=True)
    HTTPServer(('0.0.0.0', port), H).serve_forever()
