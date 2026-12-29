"""验收检查：判定 outputs 产物是否满足验收标准（scripts/verify.py 与 pytest 共用）。"""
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
        add(name + "/AI生成82条用例", results["generated"] == 82, "generated=%d" % results["generated"])
        add(name + "/人工评审生效(驳回TC-049/TC-050)",
            results["final"] == 80 and "TC-049" not in [c["case_id"] for c in results["cases"]]
            and "TC-050" not in [c["case_id"] for c in results["cases"]])
        if name == "healthy":
            add("healthy/全部通过", results["failed"] == 0, "failed=%d" % results["failed"])
            add("healthy/报告通过率100%", "100.00%" in report)
            add("healthy/无失败时跳过AI分析", "无失败用例" in triage)
        else:
            add("buggy/恰好4条失败", results["failed"] == 4, "failed=%d" % results["failed"])
            add("buggy/失败均为确认截止时间聚类",
                sorted({c["case_id"] for c in results["cases"] if c["status"] == "fail"}) == ["TC-034", "TC-035", "TC-036", "TC-037"]
                and all(c["feature"] == "确认截止时间" for c in results["cases"] if c["status"] == "fail"))
            add("buggy/AI根因命中(确认截止校验)",
                ("确认截止" in triage or "_check_deadline" in triage) and "TC-034" in triage)
            add("buggy/报告通过率95.00%", "95.00%" in report)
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
