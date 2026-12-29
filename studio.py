"""OpenDev Studio — loopback-only Ollama workspace."""
import json
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.request import build_opener, ProxyHandler, Request

OLLAMA = 'http://127.0.0.1:11434'
ROLES = {
    'Planner': 'Design a concise implementation plan with assumptions and acceptance tests.',
    'Engineer': 'Implement the request with usable code, file names and run instructions. Use any plan critically.',
    'Reviewer': 'Review the supplied work for concrete bugs and missing tests. Propose fixes and distinguish assumptions from findings.'
}


def ollama(route, payload=None):
    data = None if payload is None else json.dumps(payload).encode()
    req = Request(OLLAMA + '/api/' + route, data, {'Content-Type': 'application/json'})
    with build_opener(ProxyHandler({})).open(req, timeout=600 if data else 4) as response:
        return json.load(response)


class Studio(BaseHTTPRequestHandler):
    def send(self, value, status=200):
        page = isinstance(value, bytes)
        body = value if page else json.dumps(value).encode()
        self.send_response(status)
        self.send_header('Content-Type', ('text/html' if page else 'application/json') + '; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Frame-Options', 'DENY')
        self.end_headers()
        self.wfile.write(body)

    def allowed(self):
        host = f'127.0.0.1:{self.server.server_port}'
        return self.headers.get('Host') == host and self.headers.get('Origin', 'http://' + host) == 'http://' + host

    def do_GET(self):
        if not self.allowed():
            return self.send({}, 403)
        if self.path == '/':
            return self.send(Path(__file__).with_name('index.html').read_bytes())
        if self.path != '/models':
            return self.send({}, 404)
        try:
            self.send([m['name'] for m in ollama('tags')['models']])
        except (OSError, ValueError, KeyError):
            self.send({'error': 'Start Ollama, then refresh models.'}, 503)

    def do_POST(self):
        if not self.allowed() or self.path != '/run' or self.headers.get('Content-Type') != 'application/json':
            return self.send({}, 403)
        try:
            length = int(self.headers['Content-Length'])
            if not 0 < length <= 500000:
                raise ValueError
            job = json.loads(self.rfile.read(length))
            instruction = ROLES[job['role']]
            model, prompt = job['model'], job['prompt']
            if not all(isinstance(x, str) and x.strip() for x in (model, prompt)):
                raise ValueError
        except (KeyError, TypeError, ValueError):
            return self.send({'error': 'Check role, model and prompt size.'}, 400)
        try:
            result = ollama('chat', dict(model=model, stream=False, messages=[
                dict(role='system', content=instruction + ' You cannot run tools or edit files.'),
                dict(role='user', content=prompt)]))
            answer = result['message']['content'].strip()
            if not answer:
                raise ValueError
            self.send({'answer': answer})
        except (OSError, ValueError, KeyError, AttributeError, TypeError):
            self.send({'error': 'Model request failed. Check Ollama logs, model and available memory.'}, 502)


if __name__ == '__main__':
    with ThreadingHTTPServer(('127.0.0.1', 8765), Studio) as server:
        url = 'http://127.0.0.1:8765/'
        print(url, '  Ctrl+C to stop')
        webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
