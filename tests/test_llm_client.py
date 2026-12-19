import json

import httpx
import pytest

from cdrai.config import LLMSettings
from cdrai.llm import LLMClient, LLMError
from cdrai.config import is_local_url
from cdrai.llm.selftest import run_selftest


def make_client(handler, **kw):
    return LLMClient(LLMSettings(**kw), transport=httpx.MockTransport(handler))


def models_handler(ids):
    def handler(request):
        assert request.url.path.endswith("/models")
        return httpx.Response(200, json={"data": [{"id": i} for i in ids]})
    return handler


@pytest.mark.parametrize("url,local", [
    ("http://127.0.0.1:11434/v1", True),
    ("http://localhost:8080/v1", True),
    ("http://[::1]:8080/v1", True),
    ("http://192.168.1.10:11434/v1", False),
    ("https://api.example.com/v1", False),
])
def test_is_local_url(url, local):
    assert is_local_url(url) is local


def test_remote_url_refused():
    with pytest.raises(LLMError, match="Adresse refusée"):
        LLMClient(LLMSettings(base_url="https://api.example.com/v1"))


def test_remote_url_allowed_when_explicit():
    LLMClient(LLMSettings(base_url="http://192.168.1.10:11434/v1", allow_remote=True)).close()


def test_health_ok():
    with make_client(models_handler(["qwen3:30b-a3b", "nomic-embed-text:latest"])) as c:
        rep = c.health()
    assert rep.ok and rep.latency_ms is not None


def test_health_model_missing():
    with make_client(models_handler(["qwen3:8b"])) as c:
        rep = c.health()
    assert rep.server_ok and not rep.model_available
    assert "qwen3:8b" in rep.error


def test_health_latest_suffix_matches():
    with make_client(models_handler(["gemma4:latest"]), model="gemma4") as c:
        assert c.health().ok


def test_health_server_down():
    def handler(request):
        raise httpx.ConnectError("refused", request=request)
    with make_client(handler) as c:
        rep = c.health()
    assert not rep.server_ok
    assert "Lancez Ollama" in rep.error


def test_chat_sends_settings_and_parses_tool_calls():
    seen = {}

    def handler(request):
        seen.update(json.loads(request.content))
        return httpx.Response(200, json={"choices": [{"message": {
            "role": "assistant", "content": None,
            "tool_calls": [{"id": "1", "type": "function", "function": {
                "name": "compter_appels", "arguments": '{"numero": "+2290100000000"}'}}],
        }}]})

    with make_client(handler, temperature=0.2, context_tokens=8192) as c:
        msg = c.chat([{"role": "user", "content": "x"}], tools=[{"type": "function", "function": {"name": "compter_appels"}}])
    assert seen["temperature"] == 0.2 and seen["options"]["num_ctx"] == 8192 and seen["tools"]
    assert msg["tool_calls"][0]["function"]["arguments"] == {"numero": "+2290100000000"}


def test_llamacpp_has_no_ollama_options():
    seen = {}

    def handler(request):
        seen.update(json.loads(request.content))
        return httpx.Response(200, json={"choices": [{"message": {"content": "ok"}}]})

    with make_client(handler, backend="llamacpp", base_url="http://127.0.0.1:8080/v1") as c:
        c.chat([{"role": "user", "content": "x"}])
    assert "options" not in seen


def test_chat_timeout_message():
    def handler(request):
        raise httpx.ReadTimeout("slow", request=request)
    with make_client(handler) as c, pytest.raises(LLMError, match="Pas de réponse"):
        c.chat([{"role": "user", "content": "x"}])


def test_selftest_passes_with_good_model():
    def handler(request):
        body = json.loads(request.content)
        if body.get("tools"):
            msg = {"tool_calls": [{"function": {"name": "compter_appels", "arguments": '{"numero": "+2290100000000"}'}}]}
        else:
            msg = {"content": "Prêt"}
        return httpx.Response(200, json={"choices": [{"message": msg}]})
    with make_client(handler) as c:
        results = run_selftest(c)
    assert [r.passed for r in results] == [True, True]


def test_selftest_detects_missing_tool_call():
    def handler(request):
        return httpx.Response(200, json={"choices": [{"message": {"content": "Je ne sais pas"}}]})
    with make_client(handler) as c:
        results = run_selftest(c)
    assert results[1].passed is False
