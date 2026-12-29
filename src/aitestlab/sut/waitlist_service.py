"""计时任务候补领域服务 —— 演示用被测对象（SUT）。

业务规则：与真实灵活用工平台「计时任务候补」同构的简化实现，代码全新编写、不含任何生产代码。

状态机（对应报名明细状态字段）：
  8  候补中         —— 报名时班次已满员且距开工超过 2 小时
  9  候补成功待确认  —— 算法选中，等待用户在 15 分钟内确认
  2  已确认         —— 确认成功 / 算法直接录取 / 班次未满直接接单（生成订单）
  3  已拒绝         —— 算法明确拒绝
  5  用户取消       —— 主动退出候补 / 超时未确认 / 距开工不足两小时被清理
  7  时间冲突自动取消

消息 type：
  181 进入候补 · 183 候补成功待确认 · 182 候补成功 · 184 候补已关闭 · 11404 开工前两小时候补取消

设计要点：所有方法显式传入 now（ISO 字符串或 datetime），保证测试完全可复现。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta

# ---- 业务常量 ----
CONFIRM_WINDOW_MINUTES = 15   # 候补成功后必须在 15 分钟内确认
WAITLIST_CUTOFF_HOURS = 2     # 距开工 <=2 小时不能再候补，未处理的候补被清理
DEFAULT_SHIFT_DURATION_HOURS = 8

STATUS_APPLYING = 1
STATUS_CONFIRMED = 2
STATUS_REJECTED = 3
STATUS_USER_CANCEL = 5
STATUS_CONFLICT_CANCEL = 7
STATUS_WAITLIST = 8
STATUS_WAIT_CONFIRM = 9

MSG_ENTER_WAITLIST = 181
MSG_HIRE_OK = 182
MSG_WAIT_CONFIRM = 183
MSG_WAITLIST_CLOSED = 184
MSG_CUTOFF_CANCEL = 11404


class ServiceError(Exception):
    """业务拒绝异常，message 即用户可见提示文案。"""


def _ts(value):
    """接受 ISO 字符串或 datetime，统一返回 datetime（用例里的时间以字符串传入）。"""
    if isinstance(value, str):
        return datetime.fromisoformat(value)
    return value


@dataclass
class Shift:
    shift_id: str
    start: datetime
    capacity: int
    duration_hours: int = DEFAULT_SHIFT_DURATION_HOURS
    confirmed: set = field(default_factory=set)

    @property
    def end(self):
        return self.start + timedelta(hours=self.duration_hours)

    @property
    def free_slots(self):
        return self.capacity - len(self.confirmed)

    @property
    def is_full(self):
        return self.free_slots <= 0


@dataclass
class Record:
    record_id: str
    user_id: str
    shift_id: str
    status: int
    waitlist_success_time: object = None   # datetime | None
    order_id: object = None


@dataclass
class Message:
    type: int
    user_id: str
    record_id: str


class WaitlistService:
    """内存版计时任务候补服务。"""

    def __init__(self):
        self.shifts = {}        # shift_id -> Shift
        self.records = {}       # record_id -> Record（插入有序）
        self.messages = []      # 消息流水
        self.orders = {}        # order_id -> record_id
        self._seq = 0

    # ---------- 造数 / 测试辅助 ----------
    def create_shift(self, shift_id, start, capacity, duration_hours=DEFAULT_SHIFT_DURATION_HOURS, confirmed=None):
        self.shifts[shift_id] = Shift(shift_id, _ts(start), capacity, duration_hours, set(confirmed or []))
        return shift_id

    def add_confirmed(self, shift_id, user_id):
        """模拟另一位用户确认占位（如候补确认名额被抢）。"""
        self.shifts[shift_id].confirmed.add(user_id)

    def remove_confirmed(self, shift_id, user_id):
        """模拟已确认用户取消，释放名额。"""
        self.shifts[shift_id].confirmed.discard(user_id)

    # ---------- 内部工具 ----------
    def _next_id(self):
        self._seq += 1
        return "R%d" % self._seq

    def _shift(self, shift_id):
        sh = self.shifts.get(shift_id)
        if sh is None:
            raise ServiceError("班次不存在")
        return sh

    def _record(self, record_id):
        rec = self.records.get(record_id)
        if rec is None:
            raise ServiceError("报名记录不存在")
        return rec

    def _msg(self, type_, rec):
        self.messages.append(Message(type_, rec.user_id, rec.record_id))

    def _create_order(self, rec, shift):
        rec.order_id = "O%d" % (len(self.orders) + 1)
        self.orders[rec.order_id] = rec.record_id
        shift.confirmed.add(rec.user_id)

    def _has_conflict(self, user_id, shift):
        """用户是否已有一份时间窗重叠的已确认记录（不同班次）。"""
        for rec in self.records.values():
            if rec.user_id != user_id or rec.status != STATUS_CONFIRMED:
                continue
            other = self.shifts.get(rec.shift_id)
            if other is None or other.shift_id == shift.shift_id:
                continue
            # 时间窗 [start, end) 重叠判定
            if not (other.end <= shift.start or shift.end <= other.start):
                return True
        return False

    # ---------- 业务接口 ----------
    def register(self, user_id, shift_id, now):
        """报名接单。班次未满直接确认；已满且距开工 >2h 落候补；已满且 <=2h 拒绝。"""
        now = _ts(now)
        shift = self._shift(shift_id)
        for rec in self.records.values():
            if (
                rec.user_id == user_id
                and rec.shift_id == shift_id
                and rec.status in (STATUS_APPLYING, STATUS_WAITLIST, STATUS_WAIT_CONFIRM, STATUS_CONFIRMED)
            ):
                raise ServiceError("存在已经抢过的子订单，无法继续抢单")
        if not shift.is_full:
            rec = Record(self._next_id(), user_id, shift_id, STATUS_CONFIRMED)
            self._create_order(rec, shift)
            self.records[rec.record_id] = rec
            return rec
        # 班次已满
        if shift.start - now <= timedelta(hours=WAITLIST_CUTOFF_HOURS):
            raise ServiceError("所选班次存在已满员，无法继续接单，请重新选择")
        rec = Record(self._next_id(), user_id, shift_id, STATUS_WAITLIST)
        self.records[rec.record_id] = rec
        self._msg(MSG_ENTER_WAITLIST, rec)
        return rec

    def algorithm_callback(self, record_id, decision, now):
        """算法匹配结果回调。WAIT_CONFIRM: 8->9；HIRE: 8->2 直接录取；REJECT: 8->3。"""
        now = _ts(now)
        rec = self._record(record_id)
        if rec.status != STATUS_WAITLIST:
            raise ServiceError("当前状态不接收算法结果")
        if decision == "WAIT_CONFIRM":
            rec.status = STATUS_WAIT_CONFIRM
            rec.waitlist_success_time = now
            self._msg(MSG_WAIT_CONFIRM, rec)
        elif decision == "HIRE":
            shift = self._shift(rec.shift_id)
            if shift.free_slots <= 0:
                raise ServiceError("班次名额已满，无法直接录取")
            rec.status = STATUS_CONFIRMED
            self._create_order(rec, shift)
            self._msg(MSG_HIRE_OK, rec)
        elif decision == "REJECT":
            rec.status = STATUS_REJECTED
        else:
            raise ServiceError("未知算法决策")
        return rec

    def _check_deadline(self, rec, now):
        """确认截止校验：候补成功后 15 分钟内必须确认。（演示缺陷注入点）"""
        if now > rec.waitlist_success_time + timedelta(minutes=CONFIRM_WINDOW_MINUTES):
            rec.status = STATUS_USER_CANCEL
            self._msg(MSG_WAITLIST_CLOSED, rec)
            raise ServiceError("候补确认已超时，系统自动取消")

    def confirm(self, record_id, now):
        """候补成功待确认（9）时确认接单：过 15 分钟拒绝；名额被抢回退 8；时间冲突转 7。"""
        now = _ts(now)
        rec = self._record(record_id)
        if rec.status != STATUS_WAIT_CONFIRM:
            raise ServiceError("当前状态不可确认")
        self._check_deadline(rec, now)
        shift = self._shift(rec.shift_id)
        if self._has_conflict(rec.user_id, shift):
            rec.status = STATUS_CONFLICT_CANCEL
            self._msg(MSG_WAITLIST_CLOSED, rec)
            raise ServiceError("与已录取班次时间冲突，系统自动取消")
        if shift.free_slots <= 0:
            rec.status = STATUS_WAITLIST
            raise ServiceError("班次名额已满，已恢复为候补中")
        rec.status = STATUS_CONFIRMED
        self._create_order(rec, shift)
        self._msg(MSG_HIRE_OK, rec)
        return rec

    def cancel(self, record_id):
        """用户主动退出候补：8 / 9 -> 5。"""
        rec = self._record(record_id)
        if rec.status not in (STATUS_WAITLIST, STATUS_WAIT_CONFIRM):
            raise ServiceError("当前状态不可取消")
        rec.status = STATUS_USER_CANCEL
        self._msg(MSG_WAITLIST_CLOSED, rec)
        return rec

    def sweep(self, now):
        """定时清理：8 且距开工 <=2h -> 5（11404）；9 且超过 15 分钟 -> 5（184）。返回变更记录 id。"""
        now = _ts(now)
        changed = []
        for rec in list(self.records.values()):
            if rec.status == STATUS_WAITLIST:
                shift = self.shifts[rec.shift_id]
                if shift.start - now <= timedelta(hours=WAITLIST_CUTOFF_HOURS):
                    rec.status = STATUS_USER_CANCEL
                    self._msg(MSG_CUTOFF_CANCEL, rec)
                    changed.append(rec.record_id)
            elif rec.status == STATUS_WAIT_CONFIRM and rec.waitlist_success_time is not None:
                if now > rec.waitlist_success_time + timedelta(minutes=CONFIRM_WINDOW_MINUTES):
                    rec.status = STATUS_USER_CANCEL
                    self._msg(MSG_WAITLIST_CLOSED, rec)
                    changed.append(rec.record_id)
        return changed

    def conflict_cancel(self, record_id):
        """系统判定与已录取班次时间冲突：8 / 9 -> 7。"""
        rec = self._record(record_id)
        if rec.status not in (STATUS_WAITLIST, STATUS_WAIT_CONFIRM):
            raise ServiceError("当前状态不可冲突取消")
        rec.status = STATUS_CONFLICT_CANCEL
        self._msg(MSG_WAITLIST_CLOSED, rec)
        return rec

    # ---------- 查询 ----------
    def get_record(self, record_id):
        return self.records.get(record_id)

    def records_of(self, user_id):
        return [r for r in self.records.values() if r.user_id == user_id]

    def messages_of(self, user_id):
        return [m for m in self.messages if m.user_id == user_id]
