"""Model Center — Unified LLM provider abstraction for multi-model switching.

Supported providers:
  - local (template-based, no API key required)
  - openai   (OPENAI_API_KEY)
  - claude   (ANTHROPIC_API_KEY)
  - gemini   (GEMINI_API_KEY)
  - qwen     (QWEN_API_KEY)
  - deepseek (DEEPSEEK_API_KEY)
  - custom   (CUSTOM_API_KEY + CUSTOM_API_BASE)
"""
from __future__ import annotations
import os
import json
import requests
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional


# ── Data Models ──

@dataclass
class ModelInfo:
    id: str
    name: str
    provider: str
    requires_key: bool = True
    is_available: bool = False


# ── Abstract Provider ──

class ModelProvider(ABC):
    @property
    @abstractmethod
    def model_info(self) -> ModelInfo:
        ...

    @abstractmethod
    def generate(self, prompt: str, system: str = "", **kwargs) -> str:
        """Generate text from prompt. Returns the response content string."""
        ...

    def chat(self, messages: list[dict], **kwargs) -> str:
        """Chat completion (default implementation calls generate)."""
        # Extract system message if present
        system = ""
        prompt_parts = []
        for m in messages:
            if m.get("role") == "system":
                system += m.get("content", "") + "\n"
            else:
                prompt_parts.append(f"{m['role']}: {m['content']}")
        prompt = "\n\n".join(prompt_parts)
        return self.generate(prompt, system=system.strip(), **kwargs)

    def is_available(self) -> bool:
        """Override in subclasses to check API key presence."""
        return True


# ── Local Provider (template-based fallback) ──

class LocalProvider(ModelProvider):
    _info = ModelInfo(
        id="local",
        name="本地模板引擎",
        provider="local",
        requires_key=False,
        is_available=True,
    )

    @property
    def model_info(self) -> ModelInfo:
        return self._info

    def generate(self, prompt: str, system: str = "", **kwargs) -> str:
        # Local fallback — returns prompt as-is (the caller should use templates)
        raise NotImplementedError(
            "LocalProvider does not support LLM generation. "
            "Use the template-based Writer/Auditor methods directly."
        )

    def is_available(self) -> bool:
        return True


# ── OpenAI Provider ──

class OpenAIProvider(ModelProvider):
    _info = ModelInfo(
        id="openai",
        name="OpenAI GPT-4o",
        provider="openai",
        requires_key=True,
    )

    def __init__(self, api_key: str | None = None, model: str = "gpt-4o"):
        self.api_key = api_key or os.environ.get("OPENAI_API_KEY", "")
        self.model = model
        self._info.is_available = bool(self.api_key)

    @property
    def model_info(self) -> ModelInfo:
        self._info.is_available = bool(self.api_key)
        return self._info

    def generate(self, prompt: str, system: str = "", **kwargs) -> str:
        if not self.api_key:
            raise RuntimeError("OpenAI API key not configured")
        resp = requests.post(
            "https://api.openai.com/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": kwargs.get("model", self.model),
                "messages": [
                    {"role": "system", "content": system or "你是一位专业小说作家。"},
                    {"role": "user", "content": prompt},
                ],
                "max_tokens": kwargs.get("max_tokens", 2048),
                "temperature": kwargs.get("temperature", 0.8),
            },
            timeout=120,
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"]

    def is_available(self) -> bool:
        return bool(self.api_key)


# ── Claude (Anthropic) Provider ──

class ClaudeProvider(ModelProvider):
    _info = ModelInfo(
        id="claude",
        name="Claude 4 Sonnet",
        provider="claude",
        requires_key=True,
    )

    def __init__(self, api_key: str | None = None, model: str = "claude-sonnet-4-20250514"):
        self.api_key = api_key or os.environ.get("ANTHROPIC_API_KEY", "")
        self.model = model
        self._info.is_available = bool(self.api_key)

    @property
    def model_info(self) -> ModelInfo:
        self._info.is_available = bool(self.api_key)
        return self._info

    def generate(self, prompt: str, system: str = "", **kwargs) -> str:
        if not self.api_key:
            raise RuntimeError("Anthropic API key not configured")
        body = {
            "model": kwargs.get("model", self.model),
            "max_tokens": kwargs.get("max_tokens", 2048),
            "messages": [{"role": "user", "content": prompt}],
        }
        if system:
            body["system"] = system
        resp = requests.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": self.api_key,
                "anthropic-version": "2023-06-01",
                "Content-Type": "application/json",
            },
            json=body,
            timeout=120,
        )
        resp.raise_for_status()
        data = resp.json()
        return data["content"][0]["text"]

    def is_available(self) -> bool:
        return bool(self.api_key)


# ── Gemini Provider ──

class GeminiProvider(ModelProvider):
    _info = ModelInfo(
        id="gemini",
        name="Google Gemini 2.5 Pro",
        provider="gemini",
        requires_key=True,
    )

    def __init__(self, api_key: str | None = None, model: str = "gemini-2.5-pro"):
        self.api_key = api_key or os.environ.get("GEMINI_API_KEY", "")
        self.model = model
        self._info.is_available = bool(self.api_key)

    @property
    def model_info(self) -> ModelInfo:
        self._info.is_available = bool(self.api_key)
        return self._info

    def generate(self, prompt: str, system: str = "", **kwargs) -> str:
        if not self.api_key:
            raise RuntimeError("Gemini API key not configured")
        contents = []
        if system:
            contents.append({"role": "user", "parts": [{"text": system}]})
            contents.append({"role": "model", "parts": [{"text": "已理解指令。"}]})
        contents.append({"role": "user", "parts": [{"text": prompt}]})
        resp = requests.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{kwargs.get('model', self.model)}:generateContent?key={self.api_key}",
            headers={"Content-Type": "application/json"},
            json={"contents": contents},
            timeout=120,
        )
        resp.raise_for_status()
        data = resp.json()
        return data["candidates"][0]["content"]["parts"][0]["text"]

    def is_available(self) -> bool:
        return bool(self.api_key)


# ── Qwen (Alibaba Cloud) Provider ──

class QwenProvider(ModelProvider):
    _info = ModelInfo(
        id="qwen",
        name="通义千问 Qwen-Max",
        provider="qwen",
        requires_key=True,
    )

    def __init__(self, api_key: str | None = None, model: str = "qwen-max"):
        self.api_key = api_key or os.environ.get("QWEN_API_KEY", "")
        self.model = model
        self._info.is_available = bool(self.api_key)

    @property
    def model_info(self) -> ModelInfo:
        self._info.is_available = bool(self.api_key)
        return self._info

    def generate(self, prompt: str, system: str = "", **kwargs) -> str:
        if not self.api_key:
            raise RuntimeError("Qwen API key not configured")
        resp = requests.post(
            "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": kwargs.get("model", self.model),
                "messages": [
                    {"role": "system", "content": system or "你是一位专业小说作家。"},
                    {"role": "user", "content": prompt},
                ],
                "max_tokens": kwargs.get("max_tokens", 2048),
                "temperature": kwargs.get("temperature", 0.8),
            },
            timeout=120,
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"]

    def is_available(self) -> bool:
        return bool(self.api_key)


# ── DeepSeek Provider ──

class DeepSeekProvider(ModelProvider):
    _info = ModelInfo(
        id="deepseek",
        name="DeepSeek V3",
        provider="deepseek",
        requires_key=True,
    )

    def __init__(self, api_key: str | None = None, model: str = "deepseek-chat"):
        self.api_key = api_key or os.environ.get("DEEPSEEK_API_KEY", "")
        self.model = model
        self._info.is_available = bool(self.api_key)

    @property
    def model_info(self) -> ModelInfo:
        self._info.is_available = bool(self.api_key)
        return self._info

    def generate(self, prompt: str, system: str = "", **kwargs) -> str:
        if not self.api_key:
            raise RuntimeError("DeepSeek API key not configured")
        resp = requests.post(
            "https://api.deepseek.com/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": kwargs.get("model", self.model),
                "messages": [
                    {"role": "system", "content": system or "你是一位专业小说作家。"},
                    {"role": "user", "content": prompt},
                ],
                "max_tokens": kwargs.get("max_tokens", 4096),
                "temperature": kwargs.get("temperature", 0.8),
            },
            timeout=120,
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"]

    def is_available(self) -> bool:
        return bool(self.api_key)


# ── Custom (OpenAI-compatible) Provider ──

class CustomProvider(ModelProvider):
    _info = ModelInfo(
        id="custom",
        name="自定义API (兼容OpenAI)",
        provider="custom",
        requires_key=True,
    )

    def __init__(self, api_key: str | None = None,
                 api_base: str | None = None,
                 model: str = "gpt-4o-mini"):
        self.api_key = api_key or os.environ.get("CUSTOM_API_KEY", "")
        self.api_base = (api_base or os.environ.get("CUSTOM_API_BASE", "")).rstrip("/")
        self.model = model
        self._info.is_available = bool(self.api_key and self.api_base)

    @property
    def model_info(self) -> ModelInfo:
        self._info.is_available = bool(self.api_key and self.api_base)
        return self._info

    def generate(self, prompt: str, system: str = "", **kwargs) -> str:
        if not self.api_key:
            raise RuntimeError("Custom API key not configured")
        if not self.api_base:
            raise RuntimeError("Custom API base URL not configured")
        url = f"{self.api_base}/chat/completions"
        resp = requests.post(
            url,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": kwargs.get("model", self.model),
                "messages": [
                    {"role": "system", "content": system or "你是一位专业小说作家。"},
                    {"role": "user", "content": prompt},
                ],
                "max_tokens": kwargs.get("max_tokens", 2048),
                "temperature": kwargs.get("temperature", 0.8),
            },
            timeout=120,
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"]

    def is_available(self) -> bool:
        return bool(self.api_key) and bool(self.api_base)


# ── ModelCenter Singleton ──

class ModelCenter:
    """Central registry for model providers."""

    def __init__(self):
        self._providers: dict[str, ModelProvider] = {}
        self._active_id: str = "local"
        self._register_defaults()

    def _register_defaults(self):
        """Register all built-in providers."""
        self.register(LocalProvider())
        self.register(OpenAIProvider())
        self.register(ClaudeProvider())
        self.register(GeminiProvider())
        self.register(QwenProvider())
        self.register(DeepSeekProvider())
        self.register(CustomProvider())

    def register(self, provider: ModelProvider) -> None:
        self._providers[provider.model_info.id] = provider

    def activate(self, provider_id: str) -> str:
        """Switch active provider. Returns status message."""
        if provider_id not in self._providers:
            raise ValueError(f"未知模型: {provider_id}，可用: {', '.join(self.list_available())}")
        provider = self._providers[provider_id]
        if not provider.is_available():
            info = provider.model_info
            raise RuntimeError(f"模型 [{provider_id}] 不可用: 缺少API密钥")
        self._active_id = provider_id
        return f"已切换到 {provider.model_info.name}"

    @property
    def active(self) -> ModelProvider:
        return self._providers.get(self._active_id, self._providers["local"])

    @property
    def active_id(self) -> str:
        return self._active_id

    def list_models(self) -> list[dict]:
        """Return all registered models with availability."""
        return [
            {
                "id": pid,
                "name": p.model_info.name,
                "provider": p.model_info.provider,
                "requires_key": p.model_info.requires_key,
                "is_available": p.is_available(),
            }
            for pid, p in self._providers.items()
        ]

    def list_available(self) -> list[str]:
        return [pid for pid, p in self._providers.items() if p.is_available()]

    def get_provider(self, provider_id: str) -> ModelProvider | None:
        return self._providers.get(provider_id)


# ── Global Singleton ──
_model_center = ModelCenter()


def get_model_center() -> ModelCenter:
    return _model_center