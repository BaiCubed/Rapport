import json
import runpy
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

EXAMPLES = Path(__file__).parents[1] / "examples"


def test_quickstart(capsys, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    runpy.run_path(str(EXAMPLES / "quickstart.py"))
    first, second = capsys.readouterr().out.splitlines()
    assert "ask the user" in first and "open Bilibili" in second and (tmp_path / "memory.json").is_file()


def test_a_model_behind_a_server(capsys, tmp_path, monkeypatch):
    prompts = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            prompts.append(body["messages"][0]["content"])
            choice = {"message": {"content": "Weibo"}, "logprobs": {"content": [{"logprob": -0.7}, {"logprob": -0.3}]}}
            self.send_response(200)
            self.end_headers()
            self.wfile.write(json.dumps({"choices": [choice]}).encode())

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    (tmp_path / "home.png").write_bytes(b"picture")
    options = ["--url", f"http://127.0.0.1:{server.server_port}/v1", "--memory", str(tmp_path / "me.json")]
    monkeypatch.setattr("builtins.input", lambda question: "Bilibili")
    monkeypatch.setattr("sys.argv", ["ask_a_vlm.py", "Like the number two", "--screen", str(tmp_path / "home.png"), *options])
    runpy.run_path(str(EXAMPLES / "ask_a_vlm.py"), run_name="__main__")
    assert "61% sure" in capsys.readouterr().out and prompts[0][0]["image_url"]["url"] == "data:image/png;base64,cGljdHVyZQ=="
    memory = json.loads((tmp_path / "me.json").read_text())
    assert memory["episodes"][0]["app"] == memory["rules"][0]["app"] == "Bilibili"
    monkeypatch.setattr("sys.argv", ["ask_a_vlm.py", "Like the number two", *options])
    runpy.run_path(str(EXAMPLES / "ask_a_vlm.py"), run_name="__main__")
    assert "the user chose Bilibili" in prompts[1][0]["text"]
    server.shutdown()
