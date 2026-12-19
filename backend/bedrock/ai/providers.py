"""Provider-independent AI adapters. No API keys are stored in code.

Environment variables (set in the backend environment, never in a committed file):
  BEDROCK_AI_PROVIDER   rule_based (default) | openai | openai_compatible | anthropic | gemini
  BEDROCK_AI_MODEL      model name for the chosen provider
  BEDROCK_AI_API_KEY    provider API key (never returned by the API)
  BEDROCK_AI_BASE_URL   API base URL (required for openai_compatible; optional override for others)
  BEDROCK_AI_FALLBACK   comma-separated providers to try if the first fails (default rule_based)
  BEDROCK_AI_TIMEOUT    request timeout in seconds (default 25)
  BEDROCK_AI_MAX_TOKENS maximum answer tokens (default 700)

If no provider is configured, or every call fails, BEDROCK AI uses the built-in
rule-based engine and says so. A rule-based answer is never labelled as AI-generated.
"""
import json
import os
import urllib.error
import urllib.request

EXTERNAL_PROVIDERS = ("openai", "openai_compatible", "anthropic", "gemini")
ALL_PROVIDERS = ("rule_based",) + EXTERNAL_PROVIDERS

DEFAULT_MODELS = {
    "openai": "gpt-6-luna",
    "anthropic": "claude-haiku-5-5",
    "gemini": "gemini-3.8-flash",
    "openai_compatible": "",
}


class ProviderError(Exception):
    pass


def _bool(value, default=False):
    if value is None or value == "":
        return default
    return str(value).strip().lower() in ("1", "true", "yes", "on")


def get_ai_config() -> dict:
    provider = (os.environ.get("BEDROCK_AI_PROVIDER") or "rule_based").strip().lower()
    if provider not in ALL_PROVIDERS:
        provider = "rule_based"
    fallback = [p.strip().lower() for p in (os.environ.get("BEDROCK_AI_FALLBACK") or "rule_based").split(",") if p.strip()]
    fallback = [p for p in fallback if p in ALL_PROVIDERS] or ["rule_based"]
    try:
        timeout = float(os.environ.get("BEDROCK_AI_TIMEOUT") or 25)
    except ValueError:
        timeout = 25.0
    try:
        max_tokens = int(os.environ.get("BEDROCK_AI_MAX_TOKENS") or 700)
    except ValueError:
        max_tokens = 700
    return {
        "provider": provider,
        "model": (os.environ.get("BEDROCK_AI_MODEL") or "").strip(),
        "api_key": (os.environ.get("BEDROCK_AI_API_KEY") or "").strip(),
        "base_url": (os.environ.get("BEDROCK_AI_BASE_URL") or "").strip().rstrip("/"),
        "fallback": fallback,
        "timeout": max(1.0, min(timeout, 120.0)),
        "max_tokens": max(64, min(max_tokens, 4000)),
    }


def provider_config(name: str, base: dict) -> dict:
    """Allow provider-specific overrides like BEDROCK_AI_OPENAI_API_KEY."""
    prefix = "BEDROCK_AI_" + name.upper()
    return {
        "provider": name,
        "model": (os.environ.get(prefix + "_MODEL") or base.get("model") or DEFAULT_MODELS.get(name, "")).strip(),
        "api_key": (os.environ.get(prefix + "_API_KEY") or base.get("api_key") or "").strip(),
        "base_url": (os.environ.get(prefix + "_BASE_URL") or base.get("base_url") or "").strip().rstrip("/"),
        "timeout": base.get("timeout", 25.0),
        "max_tokens": base.get("max_tokens", 700),
    }


def is_configured(name: str, cfg: dict) -> bool:
    if name == "rule_based":
        return True
    if not cfg.get("api_key"):
        return False
    if name == "openai_compatible":
        return bool(cfg.get("base_url") and cfg.get("model"))
    if name == "gemini":
        return bool(cfg.get("model"))
    return True


def _post_json(url: str, payload: dict, headers: dict, timeout: float) -> dict:
    data = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(url, data=data, method="POST",
                                     headers={"Content-Type": "application/json", **headers})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        # Provider error bodies may contain echoed prompt fragments or sensitive metadata.
        raise ProviderError(f"AI provider returned HTTP {exc.code}.")
    except urllib.error.URLError as exc:
        raise ProviderError(f"network error: {exc.reason}")
    except TimeoutError:
        raise ProviderError("request timed out")
    except json.JSONDecodeError:
        raise ProviderError("provider returned invalid JSON")


def _call_openai(name: str, cfg: dict, system: str, messages: list[dict]) -> dict:
    base = cfg.get("base_url") or "https://api.openai.com/v1"
    model = cfg.get("model") or DEFAULT_MODELS.get(name, "gpt-6-luna")
    headers = {"Authorization": "Bearer " + cfg["api_key"]}
    if name == "openai":
        # Native OpenAI integration uses the current Responses API.
        url = base + "/responses"
        payload = {
            "model": model,
            "instructions": system,
            "input": [{"role": m.get("role", "user"), "content": m.get("content", "")} for m in messages],
            "max_output_tokens": cfg.get("max_tokens", 700),
        }
        data = _post_json(url, payload, headers, cfg.get("timeout", 25))
        text = data.get("output_text")
        if not text:
            parts = []
            for item in data.get("output", []):
                for content in item.get("content", []):
                    if content.get("type") == "output_text":
                        parts.append(content.get("text", ""))
            text = "\n".join(parts)
        if not isinstance(text, str):
            raise ProviderError("unexpected response shape from OpenAI Responses API")
    else:
        # OpenAI-compatible gateways commonly expose Chat Completions.
        url = base + "/chat/completions"
        payload = {
            "model": model,
            "messages": [{"role": "system", "content": system}] + messages,
            "max_tokens": cfg.get("max_tokens", 700),
            "temperature": 0.2,
        }
        data = _post_json(url, payload, headers, cfg.get("timeout", 25))
        try:
            text = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError):
            raise ProviderError("unexpected response shape from OpenAI-compatible endpoint")
    return {"text": (text or "").strip(), "model": model, "provider": name}


def _call_anthropic(name: str, cfg: dict, system: str, messages: list[dict]) -> dict:
    base = cfg.get("base_url") or "https://api.anthropic.com"
    url = base + "/v1/messages"
    model = cfg.get("model") or DEFAULT_MODELS["anthropic"]
    payload = {
        "model": model,
        "system": system,
        "max_tokens": cfg.get("max_tokens", 700),
        "messages": messages,
    }
    data = _post_json(url, payload, {"x-api-key": cfg["api_key"], "anthropic-version": "2023-06-01"},
                      cfg.get("timeout", 25))
    try:
        parts = [p.get("text", "") for p in data["content"] if p.get("type") == "text"]
    except (KeyError, TypeError):
        raise ProviderError("unexpected response shape from Anthropic")
    return {"text": "\n".join(parts).strip(), "model": model, "provider": name}


def _call_gemini(name: str, cfg: dict, system: str, messages: list[dict]) -> dict:
    base = cfg.get("base_url") or "https://generativelanguage.googleapis.com"
    model = cfg.get("model") or DEFAULT_MODELS["gemini"]
    url = f"{base}/v1beta/models/{model}:generateContent"
    contents = [{"role": "user" if m.get("role") == "user" else "model",
                 "parts": [{"text": m.get("content", "")}]} for m in messages]
    payload = {
        "systemInstruction": {"parts": [{"text": system}]},
        "contents": contents,
        "generationConfig": {"maxOutputTokens": cfg.get("max_tokens", 700), "temperature": 0.2},
    }
    data = _post_json(url, payload, {"x-goog-api-key": cfg["api_key"]}, cfg.get("timeout", 25))
    try:
        text = data["candidates"][0]["content"]["parts"][0]["text"]
    except (KeyError, IndexError, TypeError):
        raise ProviderError("unexpected response shape from Gemini")
    return {"text": (text or "").strip(), "model": model, "provider": name}


def call_provider(name: str, cfg: dict, system: str, messages: list[dict]) -> dict:
    if name in ("openai", "openai_compatible"):
        return _call_openai(name, cfg, system, messages)
    if name == "anthropic":
        return _call_anthropic(name, cfg, system, messages)
    if name == "gemini":
        return _call_gemini(name, cfg, system, messages)
    raise ProviderError(f"Provider '{name}' does not support language generation.")


def describe() -> dict:
    """Safe status for the UI. Never includes API keys or full base URLs with credentials."""
    cfg = get_ai_config()
    providers = []
    for name in ALL_PROVIDERS:
        pcfg = provider_config(name, cfg) if name != "rule_based" else {}
        providers.append({
            "name": name,
            "configured": True if name == "rule_based" else is_configured(name, pcfg),
            "model": pcfg.get("model", "built-in rule reader") if name != "rule_based" else "built-in rule reader",
            "is_primary": name == cfg["provider"],
            "in_fallback_chain": name in cfg["fallback"],
        })
    external = [p for p in providers if p["name"] != "rule_based" and p["configured"]]
    return {
        "primary": cfg["provider"],
        "fallback": cfg["fallback"],
        "providers": providers,
        "external_provider_ready": bool(external),
        "rule_based_available": True,
        "mode_note": ("External AI provider configured. If it fails, BEDROCK falls back to the rule-based engine and says so."
                      if external else "No external AI provider is configured. Answers use the built-in rule-based engine (DEMO MODE). Rule-based answers are not language-model answers."),
    }
