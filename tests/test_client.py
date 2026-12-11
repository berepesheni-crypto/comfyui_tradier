"""ComfyClient'i gerçek ComfyUI olmadan, sahte bir HTTP sunucusuna karşı test eder."""

import json
import os
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

from client.comfy_client import ComfyClient, apply_overrides

PNG = b"\x89PNG fake"


class FakeComfy(BaseHTTPRequestHandler):
    received = []

    def log_message(self, *args):
        pass

    def _send(self, body, ctype="application/json"):
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        length = int(self.headers["Content-Length"])
        FakeComfy.received.append(json.loads(self.rfile.read(length)))
        self._send(json.dumps({"prompt_id": "p1", "number": 0}).encode())

    def do_GET(self):
        url = urlparse(self.path)
        if url.path == "/history/p1":
            hist = {"p1": {"status": {"status_str": "success"},
                           "outputs": {"9": {"images": [{"filename": "a.png", "subfolder": "", "type": "output"}]}}}}
            self._send(json.dumps(hist).encode())
        elif url.path == "/view":
            assert parse_qs(url.query)["filename"] == ["a.png"]
            self._send(PNG, "image/png")
        else:
            self.send_error(404)


class ClientTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = HTTPServer(("127.0.0.1", 0), FakeComfy)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.url = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()

    def test_run_queues_waits_and_downloads(self):
        workflow = {"9": {"class_type": "SaveImage", "inputs": {}}}
        with tempfile.TemporaryDirectory() as out:
            prompt_id, _, files = ComfyClient(self.url).run(workflow, out_dir=out, poll=0.01)
            self.assertEqual(prompt_id, "p1")
            with open(os.path.join(out, "a.png"), "rb") as f:
                self.assertEqual(f.read(), PNG)
        self.assertEqual(FakeComfy.received[-1]["prompt"], workflow)

    def test_apply_overrides(self):
        wf = {"3": {"inputs": {"seed": 1}}, "6": {"inputs": {"text": ""}}}
        apply_overrides(wf, ["3.seed=99", "6.text=kırmızı tilki"])
        self.assertEqual(wf["3"]["inputs"]["seed"], 99)
        self.assertEqual(wf["6"]["inputs"]["text"], "kırmızı tilki")
        with self.assertRaises(KeyError):
            apply_overrides(wf, ["42.x=1"])


if __name__ == "__main__":
    unittest.main()
