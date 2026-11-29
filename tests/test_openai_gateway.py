"""docpipe's LLM against an OpenAI-compatible gateway (LiteLLM): endpoint ending in /v1."""

from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from docpipe.config import LLMConfig
from docpipe.llm import LLM, LLMError


class _Gateway(BaseHTTPRequestHandler):
    calls: list = []

    def log_message(self, *args):
        pass

    def _json(self, code: int, body: dict):
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _authorised(self) -> bool:
        if self.headers.get("Authorization") == "Bearer sk-test":
            return True
        self._json(401, {"error": {"message": "bad key"}})
        return False

    def do_GET(self):
        if self._authorised():
            self._json(200, {"data": [{"id": "qwen3:30b-a3b"}]})

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        _Gateway.calls.append(body)
        if self._authorised():
            self._json(200, {"choices": [{"message": {"content": '{"title": "Docs"}'},
                                          "finish_reason": "stop"}],
                             "usage": {"prompt_tokens": 40, "completion_tokens": 5}})


@pytest.fixture
def gateway():
    _Gateway.calls = []
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _Gateway)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_port}/v1"
    srv.shutdown()


def _llm(url: str, key: str = "sk-test") -> LLM:
    return LLM(LLMConfig(endpoints=[url], model="qwen3:30b-a3b", api_key=key, max_attempts=1))


def test_chat_json_through_the_gateway(gateway):
    out = _llm(gateway).chat_json("system", "user", {"type": "object"}, max_output=256)
    assert out == {"title": "Docs"}
    sent = _Gateway.calls[-1]
    assert sent["response_format"]["json_schema"]["schema"] == {"type": "object"}
    assert sent["max_tokens"] == 256 and sent["num_ctx"] == 8192 and sent["stream"] is False


def test_check_lists_gateway_models(gateway):
    assert _llm(gateway).check(benchmark=True) == []


def test_missing_model_and_bad_key(gateway):
    llm = LLM(LLMConfig(endpoints=[gateway], model="nope:1b", api_key="sk-test", max_attempts=1))
    assert any("missing model" in p for p in llm.check(benchmark=False))
    with pytest.raises(LLMError, match="API key"):
        _llm(gateway, key="wrong").chat("s", "u")


def test_api_key_from_env(monkeypatch, tmp_path):
    from docpipe.config import load_config
    monkeypatch.setenv("DOCPIPE_API_KEY", "sk-env")
    monkeypatch.setenv("DOCPIPE_OLLAMA_URL", "http://gw:4000/v1")
    cfg = load_config(None)
    assert cfg.llm.api_key == "sk-env" and cfg.llm.endpoints == ["http://gw:4000/v1"]
