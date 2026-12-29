#!/usr/bin/env python3
"""离线基线用例集生成器：产出 fixtures/mock/casegen_waitlist.json。

设计：82 条结构化用例 = 10 个业务聚类 × 边界 / 组合展开（两处时间门槛的全边界、
多用户竞争、消息归属、状态机全分支）。

这是离线模式（Mock Provider）下 casegen 的「模型输出样例」；接真实模型后，
同一 Schema 由 LLM 生成，本文件作为可复现基线随仓库提交。
"""
import json
from pathlib import Path

START = "2026-12-20T09:00:00"
T0 = "2026-12-19T10:00:00"


def shift(sid, start=START, capacity=2, confirmed=(), duration=8):
    return {"id": sid, "start": start, "capacity": capacity,
            "confirmed": list(confirmed), "duration_hours": duration}


def full(confirmed=("A", "B"), capacity=2):
    return shift("S1", capacity=capacity, confirmed=confirmed)


def reg(u, s="S1", now=T0):
    return {"call": "register", "args": {"user_id": u, "shift_id": s, "now": now}}


def algo(rid, dec, now):
    return {"call": "algorithm_callback", "args": {"record_id": rid, "decision": dec, "now": now}}


def conf(rid, now):
    return {"call": "confirm", "args": {"record_id": rid, "now": now}}


def canc(rid):
    return {"call": "cancel", "args": {"record_id": rid}}


def sweep(now):
    return {"call": "sweep", "args": {"now": now}}


def rem(s, u):
    return {"call": "remove_confirmed", "args": {"shift_id": s, "user_id": u}}


def add(s, u):
    return {"call": "add_confirmed", "args": {"shift_id": s, "user_id": u}}


def ccancel(rid):
    return {"call": "conflict_cancel", "args": {"record_id": rid}}


def err(m):
    return {"error": m}


def last(u, status=None, order=None):
    e = {"user_id": u}
    if status is not None:
        e["status"] = status
    if order is not None:
        e["order_created"] = order
    return {"last_record": e}


def rstatus(rid, status):
    return {"record_status": {"record_id": rid, "status": status}}


def rfield(rid, field, is_null=None, equals=None):
    e = {"record_id": rid, "field": field}
    if is_null is not None:
        e["is_null"] = is_null
    if equals is not None:
        e["equals"] = equals
    return {"record_field": e}


def rcount(u, n):
    return {"record_count": {"user_id": u, "count": n}}


def msgs(u, contains=None, excludes=None):
    e = {"user_id": u}
    if contains:
        e["contains"] = contains
    if excludes:
        e["excludes"] = excludes
    return {"messages": e}


def slots(s, n):
    return {"free_slots": {"shift_id": s, "free": n}}


CASES = []


def case(cid, title, feature, prio, shifts, steps, expect):
    CASES.append({"id": cid, "title": title, "priority": prio, "feature": feature,
                  "setup": {"shifts": shifts}, "steps": steps, "expect": expect})


# ---------- 1. 可候补判定（TC-001~008） ----------
case("TC-001", "满员且距开工超过2小时，报名进入候补", "可候补判定", "P0",
     [full()], [reg("u1")], {**last("u1", status=8, order=False), **msgs("u1", contains=[181])})
case("TC-002", "距开工2小时零1分（边界），报名进入候补", "可候补判定", "P1",
     [full()], [reg("u1", now="2026-12-20T06:59:00")], {**last("u1", status=8)})
case("TC-003", "距开工恰好2小时（边界），报名被拒绝", "可候补判定", "P0",
     [full()], [reg("u1", now="2026-12-20T07:00:00")], {**err("已满员"), **rcount("u1", 0)})
case("TC-004", "距开工不足2小时，报名被拒绝", "可候补判定", "P0",
     [full()], [reg("u1", now="2026-12-20T07:30:00")], {**err("已满员")})
case("TC-005", "单名额班次满员后进入候补", "可候补判定", "P1",
     [full(confirmed=("A",), capacity=1)], [reg("u1")], {**last("u1", status=8)})
case("TC-006", "距开工3小时报名进入候补", "可候补判定", "P1",
     [full()], [reg("u1", now="2026-12-20T06:00:00")], {**last("u1", status=8)})
case("TC-007", "距开工2小时内报名被拦截且不产生报名记录", "可候补判定", "P0",
     [full()], [reg("u1", now="2026-12-20T07:30:00")], {**err("已满员"), **rcount("u1", 0)})
case("TC-008", "进入候补不占用班次名额", "可候补判定", "P1",
     [full()], [reg("u1")], {**last("u1", status=8), **slots("S1", 0)})

# ---------- 2. 正常接单（TC-009~012） ----------
case("TC-009", "班次未满直接接单成功并生成订单", "正常接单", "P0",
     [full(confirmed=("A",))], [reg("u1")], {**last("u1", status=2, order=True), **msgs("u1", excludes=[181])})
case("TC-010", "接单成功后名额减一", "正常接单", "P1",
     [full(confirmed=("A",))], [reg("u1")], {**slots("S1", 0)})
case("TC-011", "仅剩一个名额时正常接单", "正常接单", "P1",
     [full(confirmed=(), capacity=1)], [reg("u1")], {**last("u1", status=2)})
case("TC-012", "未满接单不发送候补类消息", "正常接单", "P1",
     [full(confirmed=("A",))], [reg("u1")], {**msgs("u1", excludes=[181, 183, 184, 11404])})

# ---------- 3. 重复报名拦截（TC-013~020） ----------
case("TC-013", "候补中重复报名同一班次被拦截", "重复报名拦截", "P0",
     [full()], [reg("u1"), reg("u1", now="2026-12-19T10:05:00")],
     {**err("无法继续抢单"), **rcount("u1", 1)})
case("TC-014", "待确认状态重复报名被拦截", "重复报名拦截", "P1",
     [full()], [reg("u1"), algo("R1", "WAIT_CONFIRM", "2026-12-19T15:00:00"), reg("u1", now="2026-12-19T15:05:00")],
     {**err("无法继续抢单")})
case("TC-015", "已确认状态重复报名被拦截", "重复报名拦截", "P1",
     [full(confirmed=("A",))], [reg("u1"), reg("u1", now="2026-12-19T10:05:00")],
     {**err("无法继续抢单")})
case("TC-016", "已拒绝后重新报名同一班次被允许", "重复报名拦截", "P1",
     [full()], [reg("u1"), algo("R1", "REJECT", "2026-12-19T15:00:00"), reg("u1", now="2026-12-19T15:05:00")],
     {**rcount("u1", 2)})
case("TC-017", "用户取消后重新报名同一班次被允许", "重复报名拦截", "P1",
     [full()], [reg("u1"), canc("R1"), reg("u1", now="2026-12-19T10:05:00")],
     {**rcount("u1", 2)})
case("TC-018", "时间冲突取消后重新报名同一班次被允许", "重复报名拦截", "P1",
     [shift("S1", confirmed=()), shift("S2", capacity=1, confirmed=("X",))],
     [reg("u1", "S1"), reg("u1", "S2"), ccancel("R2"), reg("u1", "S2", now="2026-12-19T10:05:00")],
     {**rcount("u1", 3)})
case("TC-019", "不同班次同时报名互不拦截", "重复报名拦截", "P1",
     [full(), shift("S2", capacity=1, confirmed=("X",))],
     [reg("u1"), reg("u1", "S2")], {**rcount("u1", 2)})
case("TC-020", "候补中报名另一满员班次被允许", "重复报名拦截", "P1",
     [full(), shift("S2", confirmed=("C", "D"))],
     [reg("u1"), reg("u1", "S2")], {**last("u1", status=8), **rcount("u1", 2)})

# ---------- 4. 算法回调（TC-021~030） ----------
case("TC-021", "WAIT_CONFIRM 转入待确认并记录成功时间", "算法回调", "P0",
     [full()], [reg("u1"), algo("R1", "WAIT_CONFIRM", "2026-12-19T15:00:00")],
     {**rstatus("R1", 9), **rfield("R1", "waitlist_success_time", is_null=False), **msgs("u1", contains=[183])})
case("TC-022", "WAIT_CONFIRM 对已确认状态报错", "算法回调", "P1",
     [full(confirmed=("A",))], [reg("u1"), algo("R1", "WAIT_CONFIRM", "2026-12-19T15:00:00")],
     {**err("不接收")})
case("TC-023", "WAIT_CONFIRM 对已拒绝状态报错", "算法回调", "P1",
     [full()], [reg("u1"), algo("R1", "REJECT", "2026-12-19T15:00:00"), algo("R1", "WAIT_CONFIRM", "2026-12-19T15:01:00")],
     {**err("不接收")})
case("TC-024", "HIRE 直接录取生成订单且无需确认", "算法回调", "P0",
     [full()], [reg("u1"), rem("S1", "B"), algo("R1", "HIRE", "2026-12-19T15:00:00")],
     {**rstatus("R1", 2), **rfield("R1", "order_id", is_null=False), **msgs("u1", contains=[182], excludes=[183])})
case("TC-025", "HIRE 名额不足时报错", "算法回调", "P1",
     [full()], [reg("u1"), algo("R1", "HIRE", "2026-12-19T15:00:00")],
     {**err("名额已满")})
case("TC-026", "HIRE 对非候补状态报错", "算法回调", "P1",
     [full()], [reg("u1"), algo("R1", "WAIT_CONFIRM", "2026-12-19T15:00:00"), algo("R1", "HIRE", "2026-12-19T15:01:00")],
     {**err("不接收")})
case("TC-027", "REJECT 拒绝候补", "算法回调", "P0",
     [full()], [reg("u1"), algo("R1", "REJECT", "2026-12-19T15:00:00")],
     {**rstatus("R1", 3), **msgs("u1", excludes=[182, 184])})
case("TC-028", "REJECT 对非候补状态报错", "算法回调", "P1",
     [full()], [reg("u1"), algo("R1", "WAIT_CONFIRM", "2026-12-19T15:00:00"), algo("R1", "REJECT", "2026-12-19T15:01:00")],
     {**err("不接收")})
case("TC-029", "未知算法决策报错", "算法回调", "P1",
     [full()], [reg("u1"), algo("R1", "UNKNOWN", "2026-12-19T15:00:00")],
     {**err("未知算法决策")})
case("TC-030", "候补成功时间精确等于回调时间", "算法回调", "P1",
     [full()], [reg("u1"), algo("R1", "WAIT_CONFIRM", "2026-12-19T15:00:00")],
     {**rfield("R1", "waitlist_success_time", equals="2026-12-19T15:00:00")})

# ---------- 5. 确认截止时间（TC-031~042） ----------
def _wl():  # 通用前置：报名 → 9 → 释放名额
    return [reg("u1"), algo("R1", "WAIT_CONFIRM", "2026-12-19T15:00:00"), rem("S1", "B")]

case("TC-031", "15分钟窗口内确认成功（窗口中间时刻）", "确认截止时间", "P0",
     [full()], _wl() + [conf("R1", "2026-12-19T15:05:00")],
     {**rstatus("R1", 2), **msgs("u1", contains=[181, 183, 182]), **slots("S1", 0)})
case("TC-032", "获得确认资格后1秒即可确认", "确认截止时间", "P1",
     [full()], _wl() + [conf("R1", "2026-12-19T15:00:01")], {**rstatus("R1", 2)})
case("TC-033", "恰好15分钟整仍可确认（边界含）", "确认截止时间", "P0",
     [full()], _wl() + [conf("R1", "2026-12-19T15:15:00")], {**rstatus("R1", 2)})
case("TC-034", "超过15分钟1秒确认被拒绝并自动取消", "确认截止时间", "P0",
     [full()], _wl() + [conf("R1", "2026-12-19T15:15:01")],
     {**err("超时"), **rstatus("R1", 5), **msgs("u1", contains=[184])})
case("TC-035", "超过15分钟1分钟确认被拒绝", "确认截止时间", "P1",
     [full()], _wl() + [conf("R1", "2026-12-19T15:16:00")],
     {**err("超时"), **rstatus("R1", 5)})
case("TC-036", "超过15分钟30分钟确认被拒绝", "确认截止时间", "P1",
     [full()], _wl() + [conf("R1", "2026-12-19T15:30:00")],
     {**err("超时"), **rstatus("R1", 5)})
case("TC-037", "超过15分钟2小时确认被拒绝", "确认截止时间", "P1",
     [full()], _wl() + [conf("R1", "2026-12-19T17:00:00")],
     {**err("超时"), **rstatus("R1", 5)})
case("TC-038", "确认成功消息链完整且不含关闭消息", "确认截止时间", "P1",
     [full()], _wl() + [conf("R1", "2026-12-19T15:05:00")],
     {**msgs("u1", contains=[181, 183, 182], excludes=[184])})
case("TC-039", "确认成功生成订单", "确认截止时间", "P1",
     [full()], _wl() + [conf("R1", "2026-12-19T15:05:00")],
     {**rfield("R1", "order_id", is_null=False)})
case("TC-040", "对候补中状态确认报错", "确认截止时间", "P1",
     [full()], [reg("u1"), conf("R1", "2026-12-19T15:05:00")], {**err("不可确认")})
case("TC-041", "已确认后重复确认报错", "确认截止时间", "P1",
     [full()], _wl() + [conf("R1", "2026-12-19T15:05:00"), conf("R1", "2026-12-19T15:06:00")],
     {**err("不可确认")})
case("TC-042", "对已取消状态确认报错", "确认截止时间", "P1",
     [full()], [reg("u1"), algo("R1", "WAIT_CONFIRM", "2026-12-19T15:00:00"), canc("R1"), conf("R1", "2026-12-19T15:05:00")],
     {**err("不可确认")})

# ---------- 6. 名额抢占（TC-043~050） ----------
case("TC-043", "确认时名额已被他人占用回退候补", "名额抢占", "P0",
     [full()], [reg("u1"), algo("R1", "WAIT_CONFIRM", "2026-12-19T15:00:00"), rem("S1", "B"), add("S1", "C"), conf("R1", "2026-12-19T15:05:00")],
     {**err("已恢复为候补中"), **rstatus("R1", 8)})
case("TC-044", "名额被抢回退后不生成订单", "名额抢占", "P1",
     [full()], [reg("u1"), algo("R1", "WAIT_CONFIRM", "2026-12-19T15:00:00"), rem("S1", "B"), add("S1", "C"), conf("R1", "2026-12-19T15:05:00")],
     {**err("已恢复为候补中"), **rfield("R1", "order_id", is_null=True)})
case("TC-045", "名额释放后确认成功", "名额抢占", "P1",
     [full()], _wl() + [conf("R1", "2026-12-19T15:05:00")], {**rstatus("R1", 2)})
case("TC-046", "两名候补者竞争一个名额先到先得", "名额抢占", "P0",
     [full()], [reg("u1"), reg("u2"), algo("R1", "WAIT_CONFIRM", "2026-12-19T15:00:00"),
                algo("R2", "WAIT_CONFIRM", "2026-12-19T15:00:00"), rem("S1", "B"),
                conf("R1", "2026-12-19T15:05:00"), conf("R2", "2026-12-19T15:06:00")],
     {**err("已恢复为候补中"), **rstatus("R1", 2), **rstatus("R2", 8), **msgs("u1", contains=[182])})
case("TC-047", "竞争失败方不收到候补成功消息", "名额抢占", "P1",
     [full()], [reg("u1"), reg("u2"), algo("R1", "WAIT_CONFIRM", "2026-12-19T15:00:00"),
                algo("R2", "WAIT_CONFIRM", "2026-12-19T15:00:00"), rem("S1", "B"),
                conf("R1", "2026-12-19T15:05:00"), conf("R2", "2026-12-19T15:06:00")],
     {**err("已恢复为候补中"), **msgs("u2", excludes=[182, 184])})
case("TC-048", "名额被抢后候补成功时间保留", "名额抢占", "P1",
     [full()], [reg("u1"), algo("R1", "WAIT_CONFIRM", "2026-12-19T15:00:00"), rem("S1", "B"), add("S1", "C"), conf("R1", "2026-12-19T15:05:00")],
     {**err("已恢复为候补中"), **rfield("R1", "waitlist_success_time", is_null=False)})
case("TC-049", "并发竞争：用户确认与算法直接录取同时抢占最后名额", "名额抢占", "P1",
     [full()], [reg("u1"), algo("R1", "WAIT_CONFIRM", "2026-12-19T15:00:00"), rem("S1", "B"), algo("R1", "HIRE", "2026-12-19T15:00:00")],
     {**err("不接收")})
case("TC-050", "并发竞争：两名候补者同一毫秒确认", "名额抢占", "P1",
     [full()], [reg("u1"), reg("u2"), algo("R1", "WAIT_CONFIRM", "2026-12-19T15:00:00"),
                algo("R2", "WAIT_CONFIRM", "2026-12-19T15:00:00"), rem("S1", "B"),
                conf("R1", "2026-12-19T15:05:00"), conf("R2", "2026-12-19T15:05:00")],
     {**err("已恢复为候补中"), **rstatus("R2", 8)})

# ---------- 7. 定时清理（TC-051~060） ----------
case("TC-051", "距开工不足2小时候补被系统清理", "定时清理", "P0",
     [full(confirmed=("A",), capacity=1)], [reg("u1"), sweep("2026-12-20T07:30:00")],
     {**rstatus("R1", 5), **msgs("u1", contains=[11404])})
case("TC-052", "距开工恰好2小时被清理（边界含）", "定时清理", "P1",
     [full(confirmed=("A",), capacity=1)], [reg("u1"), sweep("2026-12-20T07:00:00")],
     {**rstatus("R1", 5), **msgs("u1", contains=[11404])})
case("TC-053", "距开工超过2小时不被清理", "定时清理", "P1",
     [full(confirmed=("A",), capacity=1)], [reg("u1"), sweep("2026-12-20T06:59:00")],
     {**rstatus("R1", 8), **msgs("u1", excludes=[11404])})
case("TC-054", "待确认超过15分钟被定时清理", "定时清理", "P0",
     [full()], [reg("u1"), algo("R1", "WAIT_CONFIRM", "2026-12-19T15:00:00"), sweep("2026-12-19T15:16:00")],
     {**rstatus("R1", 5), **msgs("u1", contains=[184])})
case("TC-055", "待确认恰好15分钟不被清理（边界）", "定时清理", "P1",
     [full()], [reg("u1"), algo("R1", "WAIT_CONFIRM", "2026-12-19T15:00:00"), sweep("2026-12-19T15:15:00")],
     {**rstatus("R1", 9), **msgs("u1", excludes=[184])})
case("TC-056", "已确认记录不被误清理", "定时清理", "P1",
     [full()], _wl() + [conf("R1", "2026-12-19T15:05:00"), sweep("2026-12-19T15:20:00")],
     {**rstatus("R1", 2)})
case("TC-057", "被清理的候补不生成订单", "定时清理", "P1",
     [full(confirmed=("A",), capacity=1)], [reg("u1"), sweep("2026-12-20T07:30:00")],
     {**rfield("R1", "order_id", is_null=True)})
case("TC-058", "距开工清理消息为11404且不叠加184", "定时清理", "P1",
     [full(confirmed=("A",), capacity=1)], [reg("u1"), sweep("2026-12-20T07:30:00")],
     {**msgs("u1", contains=[11404], excludes=[184])})
case("TC-059", "多记录批量清理", "定时清理", "P1",
     [full(confirmed=("A",), capacity=1), shift("S2", capacity=1, confirmed=("X",))],
     [reg("u1"), reg("u1", "S2"), sweep("2026-12-20T07:30:00")],
     {**rstatus("R1", 5), **rstatus("R2", 5)})
case("TC-060", "无候补记录时空跑无副作用", "定时清理", "P1",
     [], [sweep("2026-12-20T07:00:00")], {**rcount("u1", 0)})

# ---------- 8. 用户取消（TC-061~066） ----------
case("TC-061", "候补中用户主动取消", "用户取消", "P0",
     [full()], [reg("u1"), canc("R1")], {**rstatus("R1", 5), **msgs("u1", contains=[184])})
case("TC-062", "待确认用户主动取消", "用户取消", "P0",
     [full()], [reg("u1"), algo("R1", "WAIT_CONFIRM", "2026-12-19T15:00:00"), canc("R1")],
     {**rstatus("R1", 5), **msgs("u1", contains=[184])})
case("TC-063", "已确认订单不可通过候补取消", "用户取消", "P1",
     [full(confirmed=("A",))], [reg("u1"), canc("R1")], {**err("不可取消")})
case("TC-064", "已取消记录重复取消报错", "用户取消", "P1",
     [full()], [reg("u1"), canc("R1"), canc("R1")], {**err("不可取消")})
case("TC-065", "取消后可重新报名同一班次", "用户取消", "P1",
     [full()], [reg("u1"), canc("R1"), reg("u1", now="2026-12-19T10:05:00")], {**rcount("u1", 2)})
case("TC-066", "待确认取消消息包含181、183、184", "用户取消", "P1",
     [full()], [reg("u1"), algo("R1", "WAIT_CONFIRM", "2026-12-19T15:00:00"), canc("R1")],
     {**msgs("u1", contains=[181, 183, 184])})

# ---------- 9. 时间冲突（TC-067~076） ----------
case("TC-067", "候补记录时间冲突被系统自动取消", "时间冲突", "P0",
     [shift("S1", confirmed=()), shift("S2", capacity=1, confirmed=("X",))],
     [reg("u1", "S1"), reg("u1", "S2"), ccancel("R2")],
     {**rstatus("R2", 7), **msgs("u1", contains=[184])})
case("TC-068", "确认时发现与已录取班次时间冲突", "时间冲突", "P0",
     [shift("S1", confirmed=()), shift("S2", capacity=1, confirmed=("X",))],
     [reg("u1", "S1"), reg("u1", "S2"), algo("R2", "WAIT_CONFIRM", "2026-12-19T15:00:00"), conf("R2", "2026-12-19T15:05:00")],
     {**err("时间冲突"), **rstatus("R2", 7), **msgs("u1", contains=[184])})
case("TC-069", "部分重叠时间窗判定冲突", "时间冲突", "P1",
     [shift("S1", confirmed=()), shift("S2", start="2026-12-20T15:00:00", capacity=1, confirmed=("X",))],
     [reg("u1", "S1"), reg("u1", "S2"), ccancel("R2")], {**rstatus("R2", 7)})
case("TC-070", "时间窗首尾相接不判定冲突", "时间冲突", "P1",
     [shift("S1", confirmed=()), shift("S2", start="2026-12-20T17:00:00", capacity=1, confirmed=("X",))],
     [reg("u1", "S1"), reg("u1", "S2")], {**rstatus("R2", 8), **msgs("u1", excludes=[184])})
case("TC-071", "冲突取消后不生成订单", "时间冲突", "P1",
     [shift("S1", confirmed=()), shift("S2", capacity=1, confirmed=("X",))],
     [reg("u1", "S1"), reg("u1", "S2"), ccancel("R2")],
     {**rfield("R2", "order_id", is_null=True)})
case("TC-072", "确认时仅已确认记录参与冲突判定，已取消记录不参与", "时间冲突", "P1",
     [shift("S1", duration=6, confirmed=()), shift("S2", start="2026-12-20T15:00:00", capacity=1, confirmed=("X",)),
      shift("S3", capacity=1, confirmed=("Y",))],
     [reg("u1", "S1"), reg("u1", "S2"), reg("u1", "S3"), canc("R3"),
      algo("R2", "WAIT_CONFIRM", "2026-12-19T15:00:00"), rem("S2", "X"), conf("R2", "2026-12-19T15:05:00")],
     {**rstatus("R2", 2)})
case("TC-073", "冲突判定按用户隔离，不同用户互不影响", "时间冲突", "P1",
     [shift("S1", confirmed=("A", "C")), shift("S2", capacity=2, confirmed=("B",))],
     [reg("u2", "S2"), reg("u1", "S1"), algo("R2", "WAIT_CONFIRM", "2026-12-19T15:00:00"), rem("S1", "C"), conf("R2", "2026-12-19T15:05:00")],
     {**rstatus("R2", 2)})
case("TC-074", "冲突取消消息为184", "时间冲突", "P1",
     [shift("S1", confirmed=()), shift("S2", capacity=1, confirmed=("X",))],
     [reg("u1", "S1"), reg("u1", "S2"), ccancel("R2")],
     {**msgs("u1", contains=[184])})
case("TC-075", "长窗口包含短窗口判定冲突", "时间冲突", "P1",
     [shift("S1", duration=10, confirmed=()), shift("S2", start="2026-12-20T10:00:00", duration=2, capacity=1, confirmed=("X",))],
     [reg("u1", "S1"), reg("u1", "S2"), ccancel("R2")], {**rstatus("R2", 7)})
case("TC-076", "冲突取消不发送11404", "时间冲突", "P1",
     [shift("S1", confirmed=()), shift("S2", capacity=1, confirmed=("X",))],
     [reg("u1", "S1"), reg("u1", "S2"), ccancel("R2")],
     {**msgs("u1", excludes=[11404])})

# ---------- 10. 消息触达（TC-077~082） ----------
case("TC-077", "完整候补链路消息181→183→182", "消息触达", "P0",
     [full()], _wl() + [conf("R1", "2026-12-19T15:05:00")],
     {**msgs("u1", contains=[181, 183, 182])})
case("TC-078", "直接录取链路不发送183", "消息触达", "P1",
     [full()], [reg("u1"), rem("S1", "B"), algo("R1", "HIRE", "2026-12-19T15:00:00")],
     {**msgs("u1", contains=[181, 182], excludes=[183])})
case("TC-079", "拒绝链路不发送182与184", "消息触达", "P1",
     [full()], [reg("u1"), algo("R1", "REJECT", "2026-12-19T15:00:00")],
     {**msgs("u1", excludes=[182, 184])})
case("TC-080", "距开工清理消息11404不叠加184", "消息触达", "P1",
     [full(confirmed=("A",), capacity=1)], [reg("u1"), sweep("2026-12-20T07:30:00")],
     {**msgs("u1", contains=[11404], excludes=[184])})
case("TC-081", "多用户消息归属正确", "消息触达", "P1",
     [full()], [reg("u1"), reg("u2")],
     {**msgs("u1", contains=[181]), **msgs("u2", contains=[181]), **rstatus("R1", 8), **rstatus("R2", 8)})
case("TC-082", "超时清理发送184不发送11404", "消息触达", "P1",
     [full()], [reg("u1"), algo("R1", "WAIT_CONFIRM", "2026-12-19T15:00:00"), sweep("2026-12-19T15:16:00")],
     {**msgs("u1", contains=[184], excludes=[11404])})


def main():
    ids = [c["id"] for c in CASES]
    assert len(ids) == 82, "期望 82 条，实际 %d" % len(ids)
    assert len(set(ids)) == 82, "用例 id 重复"
    out = Path(__file__).resolve().parent / "mock" / "casegen_waitlist.json"
    out.write_text(json.dumps(CASES, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("已生成 %d 条用例 -> %s" % (len(CASES), out))


if __name__ == "__main__":
    main()
