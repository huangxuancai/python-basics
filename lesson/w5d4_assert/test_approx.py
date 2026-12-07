"""test_approx.py —— Day4 实验 B：approx 的两个容差参数与业务选择

approx 不是"随便放过"，它有两个旋钮：
    rel  相对容差（默认 1e-6）：按数值大小比例算，适合"数量级很大"的比较
    abs  绝对容差：固定容差，适合"金额/比例"这类有业务精度的比较
"""

import pytest

from biz import discount, total_amount

# ══════════════════════════════════════════════════════
# ① 默认 rel=1e-6：小数比较够用
# ══════════════════════════════════════════════════════
def test_approx_default():
    assert 0.1 + 0.2 == pytest.approx(0.3)


# ══════════════════════════════════════════════════════
# ② 金额场景：用 abs=0.01 表达"业务精度到分"
# ══════════════════════════════════════════════════════
def test_money_abs_tolerance():
    """财务约定：差一分钱以内算相等。

    ⚠️ 为什么不用 rel：金额小时 rel 会过严、金额大时会过松。
       100 元的 1e-6 是 0.0001 元（过严）；9 万元的 1e-6 是 0.09 元（过松）。
    """
    actual = total_amount([0.1, 0.2, 0.3, 0.4])
    assert actual == pytest.approx(1.0, abs=0.01)


# ══════════════════════════════════════════════════════
# ③ 累加误差：N 次相加后误差会放大，这才是要 approx 的真实原因
# ══════════════════════════════════════════════════════
def test_accumulated_error():
    total = total_amount([0.1] * 10)
    print(f"\n0.1 加 10 次 = {total!r}")
    assert total == pytest.approx(1.0)          # 默认 rel 就够
    assert total != 1.0                          # 直接比一定不等


# ══════════════════════════════════════════════════════
# ④ approx 与 round 的分工：round 改值，approx 改比较方式
# ══════════════════════════════════════════════════════
def test_round_vs_approx():
    raw = discount(199, 0.85)                    # 实现里已经 round 到 2 位
    assert raw == 169.15                         # 业务值本身是精确的两位小数
    assert raw == pytest.approx(169.15, abs=0.001)

    # 反例：不 round 的结果，用 == 直接比 169.15 会失败
    naive = 199 * 0.85
    print(f"\n199*0.85 = {naive!r}")
    assert naive == pytest.approx(169.15, abs=0.001)


# ══════════════════════════════════════════════════════
# ⑤ 写成可读形式：expected/actual 变量名对调也不会错
# ══════════════════════════════════════════════════════
def test_approx_side_note():
    """approx 可以写在任意一边：`actual == approx(expected)` 和
    `approx(expected) == actual` 等价（pytest 支持反向比较）。"""
    assert pytest.approx(0.3) == 0.1 + 0.2
