"""结构化用例执行器：把 AI 生成的 JSON 用例翻译为对 SUT 的确定性调用与断言。"""
from __future__ import annotations

import html
import time
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path

from .sut.waitlist_service import ServiceError, WaitlistService


@dataclass
class CaseResult:
    case_id: str
    title: str
    feature: str
    status: str      # pass / fail / error
    detail: str
    duration_ms: int = 0


def _build_service(setup):
    svc = WaitlistService()
    for sh in setup.get("shifts", []):
        svc.create_shift(
            sh["id"], sh["start"], sh["capacity"],
            duration_hours=sh.get("duration_hours", 8),
            confirmed=sh.get("confirmed", []),
        )
    return svc


def _check(expect, svc, raised, failures):
    """断言解释器：支持 error / last_record / record_status / record_field / record_count / messages / free_slots。"""
    if "error" in expect:
        want = expect["error"]
        if raised is None:
            failures.append("期望报错包含 %r，但步骤未抛错" % want)
        elif want not in str(raised):
            failures.append("期望报错包含 %r，实际报错 %r" % (want, str(raised)))
    elif raised is not None:
        failures.append("未期望报错，但步骤抛出：%s" % raised)
    if "last_record" in expect:
        spec = expect["last_record"]
        recs = svc.records_of(spec["user_id"])
        if not recs:
            failures.append("用户 %s 没有任何报名记录" % spec["user_id"])
        else:
            rec = recs[-1]
            if "status" in spec and rec.status != spec["status"]:
                failures.append("记录状态期望 %s，实际 %s" % (spec["status"], rec.status))
            if "order_created" in spec and (rec.order_id is not None) != bool(spec["order_created"]):
                failures.append("订单创建期望 %s，实际 %s" % (spec["order_created"], rec.order_id is not None))
    if "record_status" in expect:
        spec = expect["record_status"]
        rec = svc.get_record(spec["record_id"])
        if rec is None:
            failures.append("记录 %s 不存在" % spec["record_id"])
        elif rec.status != spec["status"]:
            failures.append("记录 %s 状态期望 %s，实际 %s" % (spec["record_id"], spec["status"], rec.status))
    if "record_field" in expect:
        spec = expect["record_field"]
        rec = svc.get_record(spec["record_id"])
        if rec is None:
            failures.append("记录 %s 不存在" % spec["record_id"])
        else:
            value = getattr(rec, spec["field"], None)
            if "is_null" in spec and (value is None) != bool(spec["is_null"]):
                failures.append("字段 %s 为空的期望 %s，实际 %s" % (spec["field"], spec["is_null"], value is None))
            if "equals" in spec:
                actual = value.isoformat() if isinstance(value, datetime) else value
                if actual != spec["equals"]:
                    failures.append("字段 %s 期望 %r，实际 %r" % (spec["field"], spec["equals"], actual))
    if "record_count" in expect:
        spec = expect["record_count"]
        got = len(svc.records_of(spec["user_id"]))
        if got != spec["count"]:
            failures.append("用户 %s 记录数期望 %s，实际 %s" % (spec["user_id"], spec["count"], got))
    if "messages" in expect:
        spec = expect["messages"]
        types = [m.type for m in svc.messages_of(spec["user_id"])]
        for t in spec.get("contains", []):
            if t not in types:
                failures.append("消息期望包含 %s，实际 %s" % (t, types))
        for t in spec.get("excludes", []):
            if t in types:
                failures.append("消息不应包含 %s，实际 %s" % (t, types))
    if "free_slots" in expect:
        spec = expect["free_slots"]
        sh = svc.shifts.get(spec["shift_id"])
        if sh is None:
            failures.append("班次 %s 不存在" % spec["shift_id"])
        elif sh.free_slots != spec["free"]:
            failures.append("班次 %s 剩余名额期望 %s，实际 %s" % (spec["shift_id"], spec["free"], sh.free_slots))


def run_case(case):
    t0 = time.time()
    svc = _build_service(case.get("setup", {}))
    raised = None
    try:
        for step in case.get("steps", []):
            fn = getattr(svc, step["call"])
            fn(**step["args"])
    except ServiceError as e:
        raised = e
    except Exception as e:  # noqa: BLE001 —— 解释器把一切异常转为失败详情
        return CaseResult(case["id"], case.get("title", ""), case.get("feature", "未分类"), "error",
                          "%s: %s" % (type(e).__name__, e), int((time.time() - t0) * 1000))
    failures = []
    _check(case.get("expect", {}), svc, raised, failures)
    status = "pass" if not failures else "fail"
    detail = "通过" if not failures else "; ".join(failures)
    return CaseResult(case["id"], case.get("title", ""), case.get("feature", "未分类"), status, detail,
                      int((time.time() - t0) * 1000))


def run_cases(cases):
    return [run_case(c) for c in cases]


def write_junit(path, results):
    """输出简易 JUnit XML，便于 CI 消费。"""
    fails = [r for r in results if r.status != "pass"]
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<testsuite name="aiqaengine" tests="%d" failures="%d">' % (len(results), len(fails)),
    ]
    for r in results:
        t = r.duration_ms / 1000.0
        if r.status == "pass":
            lines.append('  <testcase name="%s" classname="%s" time="%.3f"/>' % (r.case_id, r.feature, t))
        else:
            lines.append(
                '  <testcase name="%s" classname="%s" time="%.3f"><failure message="%s"/></testcase>'
                % (r.case_id, r.feature, t, html.escape(r.detail, quote=True)),
            )
    lines.append("</testsuite>")
    Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8")


def results_to_jsonable(results):
    return [asdict(r) for r in results]
