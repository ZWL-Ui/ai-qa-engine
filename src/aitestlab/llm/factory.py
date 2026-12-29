"""供应商工厂：默认 Mock（离线可跑），AITEST_PROVIDER=openai-compat 时接真实模型。"""
from __future__ import annotations

import os

from .mock_provider import MockProvider
from .openai_compat import OpenAICompatProvider


def get_provider(choice="auto"):
    if choice == "auto":
        choice = os.environ.get("AITEST_PROVIDER", "mock")
    if choice in ("", "mock"):
        return MockProvider()
    if choice == "openai-compat":
        return OpenAICompatProvider()
    raise ValueError("未知 provider：%s" % choice)
