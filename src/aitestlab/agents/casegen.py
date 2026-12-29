"""用例生成 Agent：需求文档 → 结构化测试用例（JSON）。"""
from __future__ import annotations

import json

from ..llm.base import LLMProvider, Prompt
from ..paths import PROMPTS_DIR


class CaseSchemaError(Exception):
    """LLM 输出不符合用例 Schema。"""


REQUIRED_FIELDS = ("id", "title", "feature", "setup", "steps", "expect")


def _extract_json_array(text: str) -> str:
    """从 LLM 回复中提取 JSON 数组（容忍前后缀说明文字）。"""
    start = text.find("[")
    end = text.rfind("]")
    if start == -1 or end <= start:
        raise CaseSchemaError("回复中未找到 JSON 数组")
    return text[start : end + 1]


def _validate(cases):
    if not isinstance(cases, list) or not cases:
        raise CaseSchemaError("用例必须是 JSON 数组")
    ids = []
    for c in cases:
        for field in REQUIRED_FIELDS:
            if field not in c:
                raise CaseSchemaError("用例缺少字段 %s：%s" % (field, str(c)[:120]))
        if not isinstance(c["steps"], list) or not isinstance(c["expect"], dict):
            raise CaseSchemaError("用例 %s 的 steps/expect 类型错误" % c.get("id"))
        ids.append(c["id"])
    if len(set(ids)) != len(ids):
        raise CaseSchemaError("用例 id 重复")
    return cases


def generate_cases(provider: LLMProvider, requirement_md: str, mock_key: str = "casegen:waitlist"):
    """输入需求文档，输出用例列表。Schema 见 docs/06-目录结构与测试资产.md。"""
    system = (PROMPTS_DIR / "casegen.md").read_text(encoding="utf-8")
    user = "需求文档如下：\n\n" + requirement_md + "\n\nMOCK_KEY: " + mock_key
    raw = provider.complete(Prompt(system, user))
    try:
        cases = json.loads(raw)
    except json.JSONDecodeError:
        cases = json.loads(_extract_json_array(raw))
    return _validate(cases)
