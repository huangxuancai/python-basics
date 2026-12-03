"""test_calc.py —— W5 Day1 示范测试：8 条用例，对着 calc.py 写

运行（在 python-basics 目录下）：
    venv\\Scripts\\python.exe -m pytest w5_pytest -v

这个文件是给"照着写"用的模板。注意三件事：
    1. 函数名一律 test_ 开头 —— 不叫 test_ 的函数 pytest 不会跑（Day1 最重要的规则）；
    2. 一个函数只验一件事 —— 崩了能一眼看出是哪条业务坏了；
    3. 断言写法：assert 实际值 == 期望值，失败信息里 pytest 会自动标出哪边不一样。

⚠️ 函数名为什么用英文：中文在 Windows 终端里会显示成乱码（GBK 解码问题），
   测试报告要给人看，所以"名字英文 + 注释中文"是这条路的标准做法。
"""

import pytest

from calc import add, discount, div, is_valid_phone, parse_kv, percent


# ── 1. 最基础：整数相等 ────────────────────────────────
def test_add_int():
    assert add(1, 2) == 3


# ── 2. 浮点数：为什么不能直接用 == ─────────────────────
def test_add_float_need_approx():
    # add(0.1, 0.2) 的真实结果是 0.30000000000000004
    assert add(0.1, 0.2) != 0.3                  # 直接比：不相等（浮点存储方式决定，不是 bug）
    assert add(0.1, 0.2) == pytest.approx(0.3)   # 用 approx：允许微小误差，这才是正确写法


# ── 3. 正常路径 ────────────────────────────────────────
def test_div_normal():
    assert div(10, 4) == 2.5


# ── 4. 异常路径：除零必须抛错（Day4 会拆开细讲 pytest.raises）──
def test_div_by_zero_raises():
    with pytest.raises(ZeroDivisionError):
        div(1, 0)


# ── 5. 参数校验：多个输入集，今天用循环，Day3 换成 @parametrize ──
def test_is_valid_phone_good():
    good = ["13812345678", "19900001111", " 15912345678 "]   # 第三个带前后空格，应被 strip
    for number in good:
        assert is_valid_phone(number) is True, f"这个号码应该合法：{number!r}"


def test_is_valid_phone_bad():
    bad = ["", "1381234567", "138123456789", "12812345678", "abc", "1381234567a", None]
    for number in bad:
        assert is_valid_phone(number) is False, f"这个号码不该通过：{number!r}"


# ── 6. 业务约定：total=0 返回 '0.0%'，不是抛异常 ────────
def test_percent_zero_total():
    assert percent(0, 0) == "0.0%"
    assert percent(1, 2) == "50.0%"


# ── 7. 解析 query string：值里带 '=' 也不能被切坏 ────────
def test_parse_kv_value_with_equal():
    assert parse_kv("a=b=c") == {"a": "b=c"}
    assert parse_kv("") == {}


# ── 8. 金额计算：浮点 + round 的组合，还是一次 approx 才安全 ──
def test_discount_money():
    assert discount(100, 0.8) == pytest.approx(80.0)
    assert discount(199, 0.85) == pytest.approx(169.15)
    with pytest.raises(ValueError):
        discount(100, 1.5)     # 折扣率越界 → 接口层面就是 400


# 合计 8 条用例。跑出来应该是 "8 passed"。
