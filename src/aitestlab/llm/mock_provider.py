"""Mock LLM：离线确定性回答，零依赖、零密钥，保证演示在任何机器可复现。

机制：用户 Prompt 中携带一行 `MOCK_KEY: <key>`，MockProvider 从 fixtures/mock/
读取同名夹具文件作为“模型输出”。key 到文件名的映射：小写、`:` 与 `/` 替换为 `_`。
接入真实模型后，LLM 会忽略该行（仅作为普通文本）。
"""
from __future__ import annotations

from .base import LLMProvider
from ..paths import FIXTURES_DIR


class MockProvider(LLMProvider):
    name = "mock"

    def _key_to_file(self, key):
        name = key.strip().lower().replace(":", "_").replace("/", "_")
        return FIXTURES_DIR / "mock" / (name + (".json" if name.startswith("casegen") else ".md"))

    def complete(self, prompt):
        key = None
        for line in prompt.user.splitlines():
            line = line.strip()
            if line.startswith("MOCK_KEY:"):
                key = line.split(":", 1)[1].strip()
                break
        if not key:
            raise RuntimeError("MockProvider 要求 Prompt 中包含 MOCK_KEY 行")
        path = self._key_to_file(key)
        if not path.exists():
            raise RuntimeError("缺少 mock 夹具：%s（key=%s）" % (path, key))
        return path.read_text(encoding="utf-8")
