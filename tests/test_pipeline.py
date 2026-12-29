"""端到端验收：跑完整管线（双场景），断言所有验收检查通过。"""
from aiqaengine.llm.factory import get_provider
from aiqaengine.pipeline import run_pipeline
from aiqaengine.verification import collect_checks


def test_full_pipeline_meets_acceptance(tmp_path):
    run_pipeline(scenario="healthy", out_dir=str(tmp_path), provider=get_provider("mock"))
    run_pipeline(scenario="buggy", out_dir=str(tmp_path), provider=get_provider("mock"))
    checks = collect_checks(tmp_path)
    failures = [c for c in checks if not c["passed"]]
    assert not failures, "未通过验收的检查项：\n" + "\n".join(
        " - %s（%s）" % (c["name"], c["detail"]) for c in failures
    )


def test_bug_injection_is_restored(tmp_path):
    from aiqaengine.sut import waitlist_service as ws

    original = ws.WaitlistService._check_deadline
    run_pipeline(scenario="buggy", out_dir=str(tmp_path), provider=get_provider("mock"))
    assert ws.WaitlistService._check_deadline is original
