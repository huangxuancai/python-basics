"""test_param_basic.py —— Day3 参数化：把"一个用例循环验多组数据"拆成"多组数据 = 多条独立用例"

对照 Day1 的写法（会痛的地方）：

    def test_phone_good():                     # ❌ 循环版
        for n in ["138...", "159...", "199..."]:
            assert is_valid_phone(n)

    @pytest.mark.parametrize("n", ["138...", "159...", "199..."])   # ✅ 参数化版
    def test_phone_good(n):
        assert is_valid_phone(n)

差别（跑完就知道）：
    循环版 = 1 条用例，第 2 个数据挂了，你看不出是哪个数据；
    参数化版 = 3 条独立用例，node id 带 [参数]，挂了直接点名。
"""

import pytest

from biz import discount, is_valid_phone, percent

# ══════════════════════════════════════════════════════
# ① 单参数：一组数据 → 多条用例
# ══════════════════════════════════════════════════════
@pytest.mark.parametrize("phone", ["13812345678", "15912345678", "19912345678"])
def test_phone_valid_single_param(phone):
    assert is_valid_phone(phone)


# ══════════════════════════════════════════════════════
# ② 多参数：逗号分隔的名字 + 元组列表
# ══════════════════════════════════════════════════════
@pytest.mark.parametrize(
    "price, rate, expected",
    [
        (100, 0.8, 80.0),
        (199, 0.85, 169.15),
        (0, 0.5, 0.0),
        (88.8, 0.75, 66.6),
    ],
)
def test_discount_multi_param(price, rate, expected):
    assert discount(price, rate) == pytest.approx(expected)


# ══════════════════════════════════════════════════════
# ③ 自定义 ids：报告里显示人能读的名字
#    ⚠️ id 用英文：写中文会被 pytest 转义成 正常 这种，-v 里根本读不了
# ══════════════════════════════════════════════════════
@pytest.mark.parametrize(
    "text, expected",
    [
        pytest.param("13812345678", True, id="normal-11"),
        pytest.param("1381234567", False, id="too-short-10"),
        pytest.param("12812345678", False, id="bad-prefix"),
        pytest.param("", False, id="empty"),
    ],
)
def test_phone_with_ids(text, expected):
    assert is_valid_phone(text) is expected


# ══════════════════════════════════════════════════════
# ④ 给单条参数打标记：skip / xfail（不是所有参数都该期望通过）
# ══════════════════════════════════════════════════════
@pytest.mark.parametrize(
    "part, total, expected",
    [
        pytest.param(1, 2, "50.0%", id="normal"),
        pytest.param(3, 0, "0.0%", id="zero-total"),
        pytest.param(1, 3, "33.3%", id="round-1"),
        pytest.param(0, 5, "0.0%", marks=pytest.mark.xfail(reason="已知缺陷：0 占比应显示 0.0%，当前实现返回 0.0%，此条故意留作示范"),
                     id="demo-xfail"),
    ],
)
def test_percent_param(part, total, expected):
    assert percent(part, total) == expected
    if part == 0 and total == 5:
        # 故意让它失败，用来看 xfail 的显示效果（xfail = 预期失败，不算红）
        raise AssertionError("这条是演示：xfail 的用例失败时显示 xfailed，不影响整体")
