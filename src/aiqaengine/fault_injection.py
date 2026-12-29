"""已知缺陷注入（故障演练）：模拟研发缺陷，用于 AI 执行辅助（失败根因分析）。"""
from __future__ import annotations


def patch_confirm_ignore_deadline():
    """注入缺陷：confirm 不再校验 15 分钟确认截止时间。

    效果：「确认截止时间」聚类 4 条用例（TC-034/035/036/037）失败——超时后仍能确认接单并生成订单。
    返回还原函数。
    """
    from .sut import waitlist_service as ws

    original = ws.WaitlistService._check_deadline

    def noop(self, rec, now):  # 缺陷：直接跳过截止校验
        return None

    ws.WaitlistService._check_deadline = noop

    def restore():
        ws.WaitlistService._check_deadline = original

    return restore
