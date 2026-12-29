"""OpenDev Studio — loopback-only Ollama workspace."""
import json
import argparse
import workspace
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


def connect(route, payload=None):
    data = None if payload is None else json.dumps(payload).encode()
    req = Request(OLLAMA + '/api/' + route, data, {'Content-Type': 'application/json'})
    return build_opener(ProxyHandler({})).open(req, timeout=600 if data else 4)


def ollama(route, payload=None):
    with connect(route, payload) as response:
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
            return self.send(Path(__file__).with_name('index.html').read_bytes().replace(b'__STUDIO_SESSION__', workspace.SESSION.encode()))
        if self.path != '/models':
            return self.send({}, 404)
        try:
            self.send([m['name'] for m in ollama('tags')['models']])
        except (OSError, ValueError, KeyError):
            self.send({'error': 'Start Ollama, then refresh models.'}, 503)

    def stream(self, payload):
        """Relay answer text only. Never expose model reasoning or raw errors."""
        self.send_response(200)
        self.send_header('Content-Type', 'application/x-ndjson')
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()

        def emit(event):
            self.wfile.write((json.dumps(event) + '\n').encode())

        try:
            answered = False
            with connect('chat', payload) as response:
                for line in response:
                    frame = json.loads(line)
                    if 'error' in frame:
                        break
                    chunk = frame.get('message', {}).get('content', '')
                    if chunk:
                        emit({'text': chunk})
                        answered = answered or bool(chunk.strip())
                    if frame.get('done'):
                        if answered and frame.get('done_reason') != 'length':
                            return emit({'done': True})
                        break
        except (BrokenPipeError, ConnectionResetError):
            return
        except (OSError, ValueError, AttributeError, TypeError):
            pass
        try:
            emit({'error': 'Incomplete response. Check Ollama and model context, then retry.'})
        except OSError:
            pass

    def project_request(self):
        if (not self.allowed() or self.headers.get('X-Studio') != workspace.SESSION or
                self.headers.get('Content-Type') != 'application/json' or
                self.headers.get('Origin') != 'http://' + self.headers.get('Host','')):
            return self.send({}, 403)
        try:
            size = int(self.headers['Content-Length'])
            if not 0 < size <= 900000:
                raise ValueError('Request too large.')
            data = json.loads(self.rfile.read(size))
            self.send(workspace.dispatch(data))
        except (ValueError, OSError, TypeError, KeyError, AttributeError) as exc:
            self.send({'error':str(exc)}, 400)

    def do_POST(self):
        if self.path == '/project':
            return self.project_request()
        if not self.allowed() or self.path not in ('/run', '/stream') or self.headers.get('Content-Type') != 'application/json':
            return self.send({}, 403)
        try:
            length = int(self.headers['Content-Length'])
            if not 0 < length <= 500000:
                raise ValueError
            job = json.loads(self.rfile.read(length))
            instruction = ROLES[job['role']]
            custom = job.get('instructions', '')
            if not isinstance(custom, str) or len(custom) > 2000:
                raise ValueError
            instruction = custom.strip() or instruction
            model, prompt = job['model'], job['prompt']
            if not all(isinstance(x, str) and x.strip() for x in (model, prompt)):
                raise ValueError
        except (KeyError, TypeError, ValueError):
            return self.send({'error': 'Check role, model and prompt size.'}, 400)
        try:
            payload = dict(model=model, stream=self.path == '/stream', messages=[
                dict(role='system', content=instruction + ' You cannot run tools or edit files.'),
                dict(role='user', content=prompt)])
            if job.get('proposal') and job['role'] == 'Engineer':
                payload['format'] = 'json'
                payload['messages'][0]['content'] += (
                    ' Propose a complete replacement for the designated target only.'
                    ' Respond with a JSON object containing one string field "content"'
                    ' holding the entire file, without markdown fences or omissions.')
            if payload['stream']:
                return self.stream(payload)
            result = ollama('chat', payload)
            answer = result['message']['content'].strip()
            if not answer:
                raise ValueError
            self.send({'answer': answer})
        except (OSError, ValueError, KeyError, AttributeError, TypeError):
            self.send({'error': 'Model request failed. Check Ollama logs, model and available memory.'}, 502)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--project')
    parser.add_argument('--no-browser', action='store_true')
    args = parser.parse_args()
    if args.project:
        workspace.current = workspace.Project(args.project)
    with ThreadingHTTPServer(('127.0.0.1', 8765), Studio) as server:
        url = 'http://127.0.0.1:8765/'
        print(url, '  Ctrl+C to stop')
        if not args.no_browser:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
