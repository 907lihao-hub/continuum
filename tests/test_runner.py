import json
import tempfile
import threading
import unittest
from pathlib import Path
from http.server import BaseHTTPRequestHandler, HTTPServer
from unittest.mock import patch
from src.runner import run
from src.task_generators import generate
from src.prompts import FRAMES


class Fixture(BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        assert "gold_answer" not in str(body)
        content = json.dumps(
            dict(
                answer="7",
                short_explanation="Fixture",
                confidence=0.5,
                uncertainty="",
                needs_verification=False,
            )
        )
        self.send_response(200)
        self.end_headers()
        self.wfile.write(
            json.dumps({"choices": [{"message": {"content": content}}]}).encode()
        )


class Pipeline(unittest.TestCase):
    @patch.dict("os.environ", {"OPENAI_API_KEY": "", "no_proxy": "127.0.0.1"})
    def test_http(self):
        with HTTPServer(
            ("127.0.0.1", 0), Fixture
        ) as server, tempfile.TemporaryDirectory() as tmp:
            threading.Thread(target=server.serve_forever, daemon=True).start()
            config = dict(
                model="fixture",
                temperature=0,
                max_tokens=300,
                seed=42,
                rates=None,
                endpoint=f"http://127.0.0.1:{server.server_port}",
            )
            try:
                run(generate(1), list(FRAMES), config, Path(tmp))
                rows = [
                    json.loads(s)
                    for s in Path(tmp, "results.jsonl").read_text().splitlines()
                ]
                self.assertEqual(len(rows), len(FRAMES))
                for row in rows:
                    self.assertIs(row["is_correct"], False)
                    self.assertTrue(
                        row["request_prompt"].startswith(FRAMES[row["condition"]])
                    )
            finally:
                server.shutdown()
