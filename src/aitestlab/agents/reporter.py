"""报告 Agent：统计（真实计算） + AI 解读（LLM 叙事） → Markdown 报告。"""
from __future__ import annotations

import json
from datetime import datetime

from ..llm.base import LLMProvider, Prompt
from ..paths import PROMPTS_DIR


def build_report(provider: LLMProvider, *, scenario, provider_name, bug_name, stats, triage_md, hit_rate) -> str:
    system = (PROMPTS_DIR / "reporter.md").read_text(encoding="utf-8")
    payload = {
        "scenario": scenario,
        "provider": provider_name,
        "injected_bug": bug_name,
        "stats": {
            "generated": stats["generated"],
            "final": stats["final"],
            "total": stats["total"],
            "passed": stats["passed"],
            "failed": stats["failed"],
            "pass_rate_pct": round(stats["pass_rate"] * 100, 2),
            "fail_features": stats["fail_features"],
            "root_cause_hit_rate_pct": round(hit_rate * 100, 2),
            "duration_ms": stats["duration_ms"],
        },
    }
    user = (
        "测试统计与根因分析如下：\n"
        + json.dumps(payload, ensure_ascii=False, indent=2)
        + "\n\nMOCK_KEY: report:intro:" + scenario
    )
    ai_intro = provider.complete(Prompt(system, user)).strip()

    lines = [
        "# AI 驱动测试报告 · 计时任务候补演示",
        "",
        "> 场景：%s · LLM：%s · 注入缺陷：%s · 生成时间：%s"
        % (scenario, provider_name, bug_name, datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
        "",
        "## 一、结论摘要",
        "",
        ai_intro,
        "",
        "## 二、统计总览",
        "",
        "| 指标 | 值 |",
        "|---|---|",
        "| 生成用例（AI） | %d |" % stats["generated"],
        "| 人工评审后执行 | %d |" % stats["final"],
        "| 通过 | %d |" % stats["passed"],
        "| 失败 | %d |" % stats["failed"],
        "| 通过率 | %.2f%% |" % (stats["pass_rate"] * 100),
        "| 失败聚类 | %d |" % len(stats["fail_features"]),
        "| AI 根因命中率 | %.2f%% |" % (hit_rate * 100),
        "| 执行耗时 | %d ms |" % stats["duration_ms"],
        "",
        "## 三、失败聚类与 AI 根因分析",
        "",
        triage_md.strip(),
        "",
        "## 四、AI 参与环节",
        "",
        "- [x] 用例生成（casegen：需求文档 → 结构化用例）",
        "- [x] 执行辅助（triage：失败聚类与根因建议）",
        "- [x] 结果分析与报告（reporter：结论摘要与放行建议）",
        "",
    ]
    return "\n".join(lines)
