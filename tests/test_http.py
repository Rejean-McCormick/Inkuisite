import http.client
import json
from pathlib import Path
import tempfile
import threading
import unittest
from inkui.common import read_json
from inkui.server import create_server

ROOT = Path(__file__).resolve().parents[1]


class HttpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.server = create_server(read_json(ROOT / "examples/demo-bank.json"),
                                   read_json(ROOT / "examples/demo-blueprint.json"),
                                   Path(cls.temp.name) / "db.sqlite3", 0)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown(); cls.server.server_close(); cls.thread.join(); cls.temp.cleanup()

    def call(self, method, path, body=None, headers=None):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        payload = json.dumps(body) if body is not None else None
        hdrs = {"Content-Type": "application/json", **(headers or {})}
        connection.request(method, path, payload, hdrs)
        response = connection.getresponse()
        status, raw, out_headers = response.status, response.read(), dict(response.getheaders())
        connection.close()
        return status, raw, out_headers

    def test_health_and_assets(self):
        for path in ("/", "/app.js", "/style.css", "/api/health"):
            status, raw, headers = self.call("GET", path)
            self.assertEqual(status, 200)
            self.assertEqual(headers["Cache-Control"], "no-store")
            self.assertTrue(raw)

    def test_private_paths_unavailable(self):
        for path in ("/examples/demo-bank.json", "/data/inkui.sqlite3", "/../inkui/resources/demo-bank.json"):
            self.assertEqual(self.call("GET", path)[0], 404)

    def test_cross_origin_blocked(self):
        self.assertEqual(self.call("POST", "/api/start", {}, {"Origin": "https://example.invalid"})[0], 400)

    def test_host_rebinding_blocked(self):
        self.assertEqual(self.call("GET", "/", headers={"Host": "attacker.invalid"})[0], 400)

    def test_full_http_attempt_and_restart_record(self):
        status, raw, _ = self.call("POST", "/api/start", {})
        self.assertEqual(status, 201)
        session = json.loads(raw)
        self.assertNotIn('"scoring"', raw.decode())
        exam = session["exam"]
        attempt = {"format": "inkui.attempt/1.0", "exam_id": exam["exam_id"], "exam_digest": exam["exam_digest"],
                   "answers": {"demo-q1": "b", "demo-q2": ["a", "b"], "demo-q3": "4", "demo-q4": "triangle", "demo-q5": "4+4+4=12"}}
        token = session["attempt_id"]
        status, raw, _ = self.call("POST", "/api/submit/" + token, attempt)
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(raw)["graded_subtotal"], 4)
        self.assertIsNone(json.loads(raw)["score"])
        self.assertEqual(self.call("GET", "/api/results/" + token)[0], 200)
        attempt["answers"]["demo-q1"] = "a"
        self.assertEqual(self.call("POST", "/api/submit/" + token, attempt)[0], 400)


if __name__ == "__main__":
    unittest.main()
