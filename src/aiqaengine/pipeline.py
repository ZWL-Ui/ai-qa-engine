"""AI 驱动测试管线：生成 → 人工评审 → 执行 → 根因分析 → 报告。"""
from __future__ import annotations

import json
import time
from datetime import datetime
from pathlib import Path

from .agents.casegen import generate_cases
from .agents.reporter import build_report
from .agents.triage import triage_failures
from .fault_injection import patch_confirm_ignore_deadline
from .paths import REQUIREMENTS_DIR, REVIEW_DIR
from .runner import results_to_jsonable, run_cases, write_junit


SCENARIOS = ("healthy", "buggy")


def _read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def run_pipeline(*, scenario="healthy", out_dir="outputs", provider=None):
    """跑一次完整管线，产物写入 out_dir/scenario/。

    healthy：无缺陷，80/80 通过；
    buggy：注入「confirm 忽略确认截止校验」缺陷，确认截止聚类 4 条用例失败并触发 AI 根因分析。
    """
    if scenario not in SCENARIOS:
        raise ValueError("scenario 必须是 %s" % (SCENARIOS,))
    if provider is None:
        from .llm.factory import get_provider
        provider = get_provider()

    bug_name = "无"
    restore = None
    if scenario == "buggy":
        bug_name = "confirm 忽略 15 分钟确认截止校验（故障演练注入）"
        restore = patch_confirm_ignore_deadline()

    try:
        # 1. AI 用例生成
        req_md = (REQUIREMENTS_DIR / "waitlist_req.md").read_text(encoding="utf-8")
        cases_all = generate_cases(provider, req_md)

        # 2. 人工评审（人机协同：驳回不适用的用例）
        decisions = _read_json(REVIEW_DIR / "manual_decisions.json")
        rejected = set(decisions.get("rejected", []))
        cases_final = [c for c in cases_all if c["id"] not in rejected]

        # 3. 执行
        t0 = time.time()
        results = run_cases(cases_final)
        duration_ms = int((time.time() - t0) * 1000)

        # 4. AI 根因分析（仅在有失败时调用 LLM）
        triage = triage_failures(provider, results)

        # 5. 统计 + AI 报告
        total = len(results)
        passed = sum(1 for r in results if r.status == "pass")
        failed = total - passed
        pass_rate = passed / total if total else 0.0
        fail_features = sorted({r.feature for r in results if r.status != "pass"})
        hit = len(set(fail_features) & set(triage.features))
        hit_rate = (hit / len(fail_features)) if fail_features else 1.0
        stats = {
            "generated": len(cases_all),
            "final": len(cases_final),
            "total": total,
            "passed": passed,
            "failed": failed,
            "pass_rate": pass_rate,
            "fail_features": fail_features,
            "duration_ms": duration_ms,
        }
        report_md = build_report(
            provider,
            scenario=scenario,
            provider_name=provider.name,
            bug_name=bug_name,
            stats=stats,
            triage_md=triage.markdown,
            hit_rate=hit_rate,
        )

        # 6. 落盘
        out = Path(out_dir) / scenario
        out.mkdir(parents=True, exist_ok=True)
        (out / "generated_cases.json").write_text(
            json.dumps(cases_all, ensure_ascii=False, indent=2), encoding="utf-8")
        (out / "final_cases.json").write_text(
            json.dumps(cases_final, ensure_ascii=False, indent=2), encoding="utf-8")
        (out / "results.json").write_text(
            json.dumps({
                "scenario": scenario,
                "provider": provider.name,
                "bug": bug_name,
                "generated": len(cases_all),
                "final": len(cases_final),
                "total": total,
                "passed": passed,
                "failed": failed,
                "pass_rate": pass_rate,
                "fail_features": fail_features,
                "triage_features": triage.features,
                "root_cause_hit_rate": hit_rate,
                "duration_ms": duration_ms,
                "cases": results_to_jsonable(results),
            }, ensure_ascii=False, indent=2), encoding="utf-8")
        write_junit(out / "junit.xml", results)
        (out / "triage.md").write_text(triage.markdown, encoding="utf-8")
        (out / "report.md").write_text(report_md, encoding="utf-8")
        (out / "run_meta.json").write_text(json.dumps({
            "scenario": scenario,
            "provider": provider.name,
            "bug": bug_name,
            "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "requirement": "assets/requirements/waitlist_req.md",
            "review": "assets/review/manual_decisions.json",
        }, ensure_ascii=False, indent=2), encoding="utf-8")

        return {
            "scenario": scenario,
            "provider": provider.name,
            "bug": bug_name,
            "generated": len(cases_all),
            "final": len(cases_final),
            "passed": passed,
            "failed": failed,
            "pass_rate": pass_rate,
            "fail_features": fail_features,
            "root_cause_hit_rate": hit_rate,
            "out_dir": str(out),
        }
    finally:
        if restore:
            restore()
