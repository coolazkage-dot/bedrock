from bedrock.ai import providers


def test_native_openai_uses_responses_api_and_never_puts_key_in_url(monkeypatch):
    calls = []

    def fake_post(url, payload, headers, timeout):
        calls.append((url, payload, headers, timeout))
        return {"output": [{"content": [{"type": "output_text", "text": "A grounded answer."}]}]}

    monkeypatch.setattr(providers, "_post_json", fake_post)
    result = providers.call_provider("openai", {
        "api_key": "secret", "model": "gpt-6-luna", "base_url": "https://api.openai.com/v1",
        "timeout": 10, "max_tokens": 400,
    }, "system instructions", [{"role": "user", "content": "hello"}])
    assert result["text"] == "A grounded answer."
    url, payload, headers, timeout = calls[0]
    assert url == "https://api.openai.com/v1/responses"
    assert payload["instructions"] == "system instructions"
    assert payload["max_output_tokens"] == 400
    assert headers["Authorization"] == "Bearer secret"
    assert "secret" not in url


def test_openai_compatible_gateway_keeps_chat_completions(monkeypatch):
    calls = []

    def fake_post(url, payload, headers, timeout):
        calls.append((url, payload))
        return {"choices": [{"message": {"content": "Gateway answer."}}]}

    monkeypatch.setattr(providers, "_post_json", fake_post)
    result = providers.call_provider("openai_compatible", {
        "api_key": "secret", "model": "gateway-model", "base_url": "https://gateway.example/v1",
        "timeout": 10, "max_tokens": 400,
    }, "system", [{"role": "user", "content": "hello"}])
    assert result["text"] == "Gateway answer."
    assert calls[0][0].endswith("/chat/completions")


def test_gemini_key_is_sent_in_header_not_query_string(monkeypatch):
    calls = []

    def fake_post(url, payload, headers, timeout):
        calls.append((url, headers))
        return {"candidates": [{"content": {"parts": [{"text": "Gemini answer."}]}}]}

    monkeypatch.setattr(providers, "_post_json", fake_post)
    result = providers.call_provider("gemini", {
        "api_key": "secret", "model": "gemini-3.8-flash", "base_url": "https://generativelanguage.googleapis.com",
        "timeout": 10, "max_tokens": 400,
    }, "system", [{"role": "user", "content": "hello"}])
    assert result["text"] == "Gemini answer."
    assert "secret" not in calls[0][0]
    assert calls[0][1]["x-goog-api-key"] == "secret"
