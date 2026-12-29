"""执行辅助 Agent：失败聚类 + AI 根因分析。

设计原则「数据与叙事分离」：聚类与失败明细由管线用真实测试结果计算，
LLM 只负责在聚类上给出根因假设与修复建议。Mock 模式下该部分由夹具提供。
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field

from ..llm.base import LLMProvider, Prompt
from ..paths import PROMPTS_DIR


@dataclass
class TriageOutcome:
    markdown: str
    features: list = field(default_factory=list)   # AI 覆盖到的失败聚类 feature


def triage_failures(provider: LLMProvider, results, mock_key_prefix: str = "triage") -> TriageOutcome:
    """results: list[CaseResult]。按 feature 聚类失败用例，逐聚类请 AI 给根因。"""
    fails = [r for r in results if r.status != "pass"]
    if not fails:
        return TriageOutcome(markdown="无失败用例，跳过 AI 根因分析。\n", features=[])
    system = (PROMPTS_DIR / "triage.md").read_text(encoding="utf-8")
    clusters = {}
    for r in fails:
        clusters.setdefault(r.feature, []).append(r)
    blocks = ["# 失败聚类与 AI 根因分析", ""]
    features = []
    for feature, items in clusters.items():
        payload = {
            "feature": feature,
            "failures": [{"id": r.case_id, "title": r.title, "detail": r.detail} for r in items],
        }
        user = (
            "失败聚类数据（管线实测）：\n"
            + json.dumps(payload, ensure_ascii=False, indent=2)
            + "\n\nMOCK_KEY: " + mock_key_prefix + ":" + feature
        )
        ai = provider.complete(Prompt(system, user))
        blocks.append("## 聚类：%s" % feature)
        blocks.append("")
        blocks.append(ai.strip())
        blocks.append("")
        blocks.append("**该聚类失败用例（管线实测数据）**：")
        blocks.append("")
        for r in items:
            blocks.append("- %s %s —— %s" % (r.case_id, r.title, r.detail))
        blocks.append("")
        features.append(feature)
    return TriageOutcome(markdown="\n".join(blocks), features=features)
