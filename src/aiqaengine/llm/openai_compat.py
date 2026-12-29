"""OpenAI 兼容供应商：可接 DeepSeek / Qwen / Ollama / vLLM 等任意 /chat/completions 服务。

仅用标准库 urllib，不引入 openai SDK，保持零依赖。
配置：AITEST_BASE_URL / AITEST_API_KEY / AITEST_MODEL / AITEST_TIMEOUT。
"""
from __future__ import annotations

import json
import os
import urllib.request

from .base import LLMProvider


class OpenAICompatProvider(LLMProvider):
    name = "openai-compat"

    def __init__(self, base_url=None, api_key=None, model=None, timeout=None):
        self.base_url = (base_url or os.environ.get("AITEST_BASE_URL") or "").rstrip("/")
        self.api_key = api_key or os.environ.get("AITEST_API_KEY") or ""
        self.model = model or os.environ.get("AITEST_MODEL") or "gpt-4o-mini"
        self.timeout = float(timeout or os.environ.get("AITEST_TIMEOUT") or "120")

    def complete(self, prompt):
        if not self.base_url:
            raise RuntimeError("未配置 AITEST_BASE_URL（OpenAI 兼容服务地址）")
        payload = {
            "model": self.model,
            "temperature": 0.2,
            "messages": [
                {"role": "system", "content": prompt.system},
                {"role": "user", "content": prompt.user},
            ],
        }
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = "Bearer " + self.api_key
        req = urllib.request.Request(
            self.base_url + "/chat/completions",
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers=headers,
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        try:
            return data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as e:
            raise RuntimeError("LLM 返回格式异常：%s" % str(data)[:200]) from e
