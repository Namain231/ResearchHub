from services.llm.ollama import OllamaClient, model_is_installed, ollama_host_is_local
import httpx


def test_generate_stays_on_the_configured_host(monkeypatch):
    def fake_post(url, **kwargs):
        assert url == "http://127.0.0.1:11434/api/chat"
        assert kwargs["json"]["model"] == "llama3.2"
        return httpx.Response(200, json={"message": {"content": "local answer"}})

    monkeypatch.setattr(httpx, "post", fake_post)
    client = OllamaClient("http://127.0.0.1:11434", "llama3.2")
    assert client.generate([{"role": "user", "content": "hi"}], temperature=0.2, max_tokens=64) == "local answer"


def test_missing_model_mentions_ollama_pull(monkeypatch):
    def fake_post(url, **kwargs):
        return httpx.Response(404, json={"error": "model not found"})

    monkeypatch.setattr(httpx, "post", fake_post)
    client = OllamaClient("http://127.0.0.1:11434", "llama3.2")
    try:
        client.generate([], temperature=0, max_tokens=8)
    except Exception as exc:
        assert "ollama pull llama3.2" in str(exc)
        assert "openai" not in str(exc).lower()
    else:
        raise AssertionError("missing model should fail")


def test_model_name_matching_and_local_hosts():
    assert model_is_installed("llama3.2", ["llama3.2:latest"])
    assert not model_is_installed("mistral", ["llama3.2:latest"])
    assert ollama_host_is_local("http://127.0.0.1:11434")
    assert ollama_host_is_local("http://host.docker.internal:11434")
    assert not ollama_host_is_local("https://example.com")
