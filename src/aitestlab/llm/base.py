"""LLM 抽象层：统一 Prompt / 回复接口，隔离具体模型供应商。"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Prompt:
    system: str
    user: str


class LLMProvider:
    """所有供应商实现的最小接口：输入 Prompt，输出文本。"""

    name = "base"

    def complete(self, prompt: Prompt) -> str:  # pragma: no cover
        raise NotImplementedError
