import tempfile, unittest
from unittest.mock import patch
from pathlib import Path
from src.runner import REPORT, live, load_run, replay, read


class Replay(unittest.TestCase):
    @patch.dict("os.environ", {}, clear=True)
    @patch(
        "src.runner.call", side_effect=AssertionError("Replay attempted network access")
    )
    def test_replay(self, client):
        with tempfile.TemporaryDirectory() as d:
            totals = replay(Path(d))
            self.assertEqual(sum(t["valid"] for t in totals), 1600)
            self.assertEqual(len(list((Path(d) / "figures").glob("*.png"))), 2)
        client.assert_not_called()

    @patch(
        "src.runner.call",
        return_value=dict(raw_response="{", latency_seconds=0.01, usage={}),
    )
    def test_live_guards_and_invalid(self, client):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d) / "new"
            with self.assertRaises(ValueError):
                live(REPORT, key="test")
            with self.assertRaises(ValueError):
                live(REPORT / "nested", key="test")
            live(folder, n=1, key="test")
            self.assertEqual(len(read(folder / "raw_responses.jsonl")), 4)
            rows, meta = load_run(folder)
            self.assertEqual(meta["parse_errors"], 4)
            self.assertTrue(all(r["is_correct"] is None for r in rows))
            with self.assertRaises(FileExistsError):
                live(folder, n=1, key="test")
            self.assertEqual(client.call_count, 4)

    @patch("src.model_client.request.urlopen")
    def test_live_request_body(self, send):
        import io, json
        from src.provenance import inputs

        cfg, tasks = inputs()
        saved = read(REPORT / "raw_responses.jsonl")[0]
        response = dict(
            model=cfg["model"],
            choices=[dict(message=dict(content=saved["raw_response"]))],
            usage=saved["usage"],
        )
        send.return_value = io.BytesIO(json.dumps(response).encode())
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "live"
            live(out, conditions=["minimal_baseline"], n=1, key="fixture-token")
            req = send.call_args.args[0]
            body = json.loads(req.data)
            self.assertEqual(
                body["messages"], [dict(role="user", content=saved["request_prompt"])]
            )
            self.assertEqual(body["response_format"], cfg["response_format"])
            self.assertEqual(body["temperature"], cfg["temperature"])
            self.assertEqual(body["max_completion_tokens"], cfg["max_tokens"])
            self.assertTrue(load_run(out)[0][0]["is_correct"])
            for path in out.iterdir():
                self.assertNotIn("fixture-token", path.read_text())
