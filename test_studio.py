import json
import threading
import unittest
from http.client import HTTPConnection
from unittest.mock import patch
import studio


class Tests(unittest.TestCase):
    def setUp(self):
        server = studio.ThreadingHTTPServer(('127.0.0.1', 0), studio.Studio)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.client = HTTPConnection(*server.server_address)
        self.addCleanup(self.client.close)

    def post(self, role='Engineer', path='/run', **headers):
        data = dict(role=role, prompt='test', model='local')
        self.client.request('POST', path, json.dumps(data), {'Content-Type':'application/json', **headers})
        return self.client.getresponse()

    def test_origin(self):
        self.assertEqual(self.post(Origin='https://example.org').status, 403)

    def test_role(self):
        self.assertEqual(self.post('unknown').status, 400)

    @patch('studio.ollama', return_value={'message':{'content':'hello'}})
    def test_chat(self, mock):
        self.assertEqual(json.load(self.post()), {'answer':'hello'})
        self.assertEqual(mock.call_args.args[1]['messages'][1]['content'], 'test')

    @patch('studio.ollama', side_effect=ConnectionError)
    def test_offline(self, mock):
        self.client.request('GET','/models')
        self.assertEqual(self.client.getresponse().status, 503)

    @patch('studio.connect')
    def test_stream(self, connect):
        from io import BytesIO
        connect.return_value = BytesIO(
            b'{"message":{"thinking":"private","content":"Hi"}}\n'
            b'{"message":{"content":"!"},"done":true}\n')
        frames = [json.loads(line) for line in self.post(path='/stream')]
        self.assertEqual(frames, [{'text':'Hi'}, {'text':'!'}, {'done':True}])

    @patch('studio.connect')
    def test_interrupted_stream(self, connect):
        from io import BytesIO
        connect.return_value = BytesIO(b'{"message":{"content":"partial"}}\n')
        frames = [json.loads(line) for line in self.post(path='/stream')]
        self.assertIn('error', frames[-1])
        self.assertNotIn('done', frames[-1])

    def test_project_requires_session(self):
        self.assertEqual(self.post(path='/project').status, 403)
