import pytest

from cdrai.config import Config, LLMSettings


@pytest.fixture(autouse=True)
def home(tmp_path, monkeypatch):
    monkeypatch.setenv("CDRAI_HOME", str(tmp_path))
    return tmp_path


def test_defaults_without_file():
    cfg = Config.load()
    assert cfg.llm.backend == "ollama"
    assert cfg.llm.base_url.startswith("http://127.0.0.1")


def test_save_and_reload(home):
    cfg = Config.load()
    cfg.llm.model = "qwen3:8b"
    path = cfg.save()
    assert path == home / "config.json"
    assert Config.load().llm.model == "qwen3:8b"


def test_unknown_keys_are_ignored(home):
    (home / "config.json").write_text('{"llm": {"model": "m", "inconnu": 1}}', encoding="utf-8")
    assert Config.load().llm.model == "m"


@pytest.mark.parametrize("field,value", [("backend", "openai"), ("temperature", 3.0), ("context_tokens", 100), ("timeout_s", 0)])
def test_invalid_values_rejected(field, value):
    s = LLMSettings(**{field: value})
    with pytest.raises(ValueError):
        s.validate()


def test_remote_url_cannot_be_saved():
    cfg = Config.load()
    cfg.llm.base_url = "https://api.example.com/v1"
    with pytest.raises(ValueError, match="Adresse refusée"):
        cfg.save()
