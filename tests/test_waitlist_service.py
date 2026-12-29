"""手写基线测试：传统方式编写的单元测试，作为与 AI 生成用例的覆盖对照（效果评估基线）。"""
from datetime import datetime

import pytest

from aiqaengine.sut.waitlist_service import (
    MSG_CUTOFF_CANCEL,
    MSG_ENTER_WAITLIST,
    MSG_HIRE_OK,
    MSG_WAITLIST_CLOSED,
    MSG_WAIT_CONFIRM,
    STATUS_CONFIRMED,
    STATUS_CONFLICT_CANCEL,
    STATUS_REJECTED,
    STATUS_USER_CANCEL,
    STATUS_WAITLIST,
    STATUS_WAIT_CONFIRM,
    ServiceError,
    WaitlistService,
)

START = "2026-12-20T09:00:00"
T = "2026-12-19T10:00:00"


def _full_service():
    svc = WaitlistService()
    svc.create_shift("S1", START, 2, 8, ["A", "B"])
    return svc


def _msg_types(svc, uid="u1"):
    return [m.type for m in svc.messages_of(uid)]


def test_register_waitlist_when_full_and_early():
    svc = _full_service()
    rec = svc.register("u1", "S1", T)
    assert rec.status == STATUS_WAITLIST
    assert rec.order_id is None
    assert _msg_types(svc) == [MSG_ENTER_WAITLIST]


def test_register_rejected_when_full_and_late():
    svc = _full_service()
    with pytest.raises(ServiceError, match="已满员"):
        svc.register("u1", "S1", "2026-12-20T07:30:00")
    assert svc.records_of("u1") == []


def test_register_confirmed_when_not_full():
    svc = WaitlistService()
    svc.create_shift("S1", START, 2, 8, ["A"])
    rec = svc.register("u1", "S1", T)
    assert rec.status == STATUS_CONFIRMED
    assert rec.order_id is not None


def test_duplicate_register_blocked():
    svc = _full_service()
    svc.register("u1", "S1", T)
    with pytest.raises(ServiceError, match="无法继续抢单"):
        svc.register("u1", "S1", "2026-12-19T10:05:00")


def test_algorithm_wait_confirm():
    svc = _full_service()
    svc.register("u1", "S1", T)
    rec = svc.algorithm_callback("R1", "WAIT_CONFIRM", "2026-12-19T15:00:00")
    assert rec.status == STATUS_WAIT_CONFIRM
    assert rec.waitlist_success_time == datetime.fromisoformat("2026-12-19T15:00:00")
    assert MSG_WAIT_CONFIRM in _msg_types(svc)


def test_algorithm_hire_creates_order():
    svc = _full_service()
    svc.register("u1", "S1", T)
    svc.remove_confirmed("S1", "B")
    rec = svc.algorithm_callback("R1", "HIRE", "2026-12-19T15:00:00")
    assert rec.status == STATUS_CONFIRMED
    assert rec.order_id is not None
    assert MSG_HIRE_OK in _msg_types(svc)


def test_algorithm_reject():
    svc = _full_service()
    svc.register("u1", "S1", T)
    rec = svc.algorithm_callback("R1", "REJECT", "2026-12-19T15:00:00")
    assert rec.status == STATUS_REJECTED


def test_confirm_within_window():
    svc = _full_service()
    svc.register("u1", "S1", T)
    svc.algorithm_callback("R1", "WAIT_CONFIRM", "2026-12-19T15:00:00")
    svc.remove_confirmed("S1", "B")
    rec = svc.confirm("R1", "2026-12-19T15:05:00")
    assert rec.status == STATUS_CONFIRMED
    assert rec.order_id is not None
    assert MSG_HIRE_OK in _msg_types(svc)


def test_confirm_after_deadline_rejected():
    svc = _full_service()
    svc.register("u1", "S1", T)
    svc.algorithm_callback("R1", "WAIT_CONFIRM", "2026-12-19T15:00:00")
    svc.remove_confirmed("S1", "B")
    with pytest.raises(ServiceError, match="超时"):
        svc.confirm("R1", "2026-12-19T15:16:00")
    assert svc.get_record("R1").status == STATUS_USER_CANCEL
    assert MSG_WAITLIST_CLOSED in _msg_types(svc)


def test_confirm_slot_stolen_returns_waitlist():
    svc = _full_service()
    svc.register("u1", "S1", T)
    svc.algorithm_callback("R1", "WAIT_CONFIRM", "2026-12-19T15:00:00")
    svc.remove_confirmed("S1", "B")
    svc.add_confirmed("S1", "C")
    with pytest.raises(ServiceError, match="已恢复为候补中"):
        svc.confirm("R1", "2026-12-19T15:05:00")
    assert svc.get_record("R1").status == STATUS_WAITLIST


def test_sweep_cancels_stale_waitlist():
    svc = WaitlistService()
    svc.create_shift("S1", START, 1, 8, ["A"])
    svc.register("u1", "S1", T)
    changed = svc.sweep("2026-12-20T07:00:00")
    assert changed == ["R1"]
    assert svc.get_record("R1").status == STATUS_USER_CANCEL
    assert MSG_CUTOFF_CANCEL in _msg_types(svc)


def test_sweep_cancels_expired_wait_confirm():
    svc = _full_service()
    svc.register("u1", "S1", T)
    svc.algorithm_callback("R1", "WAIT_CONFIRM", "2026-12-19T15:00:00")
    changed = svc.sweep("2026-12-19T15:16:00")
    assert changed == ["R1"]
    assert svc.get_record("R1").status == STATUS_USER_CANCEL


def test_user_cancel_from_waitlist():
    svc = _full_service()
    svc.register("u1", "S1", T)
    rec = svc.cancel("R1")
    assert rec.status == STATUS_USER_CANCEL
    assert MSG_WAITLIST_CLOSED in _msg_types(svc)


def test_conflict_cancel():
    svc = WaitlistService()
    svc.create_shift("S1", START, 2, 8, [])
    svc.create_shift("S2", START, 1, 8, ["X"])
    svc.register("u1", "S1", T)
    svc.register("u1", "S2", T)
    rec = svc.conflict_cancel("R2")
    assert rec.status == STATUS_CONFLICT_CANCEL
    assert MSG_WAITLIST_CLOSED in _msg_types(svc)
