"""验收检查：判定 demo 输出是否满足验收标准（scripts/verify_demo.py 与 pytest 共用）。"""
from __future__ import annotations

import json
from pathlib import Path


def _load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _read(path):
    return Path(path).read_text(encoding="utf-8")


ARTIFACTS = ("generated_cases.json", "final_cases.json", "results.json", "junit.xml", "triage.md", "report.md", "run_meta.json")


def collect_checks(out_root):
    """out_root 下应有 healthy/ 与 buggy/ 两个场景目录。返回 check 列表。"""
    out_root = Path(out_root)
    checks = []

    def add(name, ok, detail=""):
        checks.append({"name": name, "passed": bool(ok), "detail": detail})

    for name in ("healthy", "buggy"):
        d = out_root / name
        if not d.exists():
            add(name + "/目录存在", False, "缺少 %s" % d)
            continue
        for f in ARTIFACTS:
            add(name + "/" + f, (d / f).exists())
        results = _load_json(d / "results.json")
        report = _read(d / "report.md")
        triage = _read(d / "triage.md")
        add(name + "/AI生成16条用例", results["generated"] == 16, "generated=%d" % results["generated"])
        add(name + "/人工评审生效(驳回TC-016)",
            results["final"] == 15 and "TC-016" not in [c["case_id"] for c in results["cases"]])
        if name == "healthy":
            add("healthy/全部通过", results["failed"] == 0, "failed=%d" % results["failed"])
            add("healthy/报告通过率100%", "100.00%" in report)
            add("healthy/无失败时跳过AI分析", "无失败用例" in triage)
        else:
            add("buggy/恰好1条失败", results["failed"] == 1, "failed=%d" % results["failed"])
            add("buggy/失败用例为TC-009",
                any(c["case_id"] == "TC-009" and c["status"] == "fail" for c in results["cases"]))
            add("buggy/AI根因命中(确认截止校验)",
                ("确认截止" in triage or "_check_deadline" in triage) and "TC-009" in triage)
            add("buggy/报告通过率93.33%", "93.33%" in report)
            add("buggy/根因命中率100%", "根因命中率" in report and "100.00%" in report)
    return checks


def run_checks(out_root):
    checks = collect_checks(out_root)
    passed = sum(1 for c in checks if c["passed"])
    for c in checks:
        print(("[PASS] " if c["passed"] else "[FAIL] ") + c["name"] + ((" —— " + c["detail"]) if c["detail"] else ""))
    print("")
    print("%d/%d 项验收通过" % (passed, len(checks)))
    return 0 if passed == len(checks) else 1
