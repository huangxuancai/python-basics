"""test_day17_drill.py —— W5 Day1 练习：18 条用例，A / B / C 三个区

运行（在 python-basics 目录下）：
    venv\\Scripts\\python.exe -m pytest w5_pytest\\test_day17_drill.py -v
    venv\\Scripts\\python.exe -m pytest w5_pytest -v -k "test_a"     # 只跑 A 区（B/C 区换 test_b / test_c）

三个区各有分工：
    A 区（8 条）：assert 的 8 种写法 —— 每一种对应一类"要验的东西"
    B 区（6 条）：拿 calc.py 的业务函数练真实断言（手机号/占比/query/金额）
    C 区（4 条）：断言的陷阱 —— 断言通过 ≠ 逻辑正确，这 4 条专门让你踩一次

判据：18 条全绿，并且你能对着任意一条说出"它在验什么业务规则"。
"""

import pytest

from calc import add, discount, div, is_valid_phone, parse_kv, percent

# ══════════════════════════════════════════════════════
# A 区 · assert 的 8 种写法
# ══════════════════════════════════════════════════════


def test_a1_equal():
    """A1 相等：== 是最常用的断言，验"结果是不是这个值"。"""
    assert div(10, 4) == 2.5


def test_a2_not_equal():
    """A2 不等：!= 用来验"绝对不能等于什么"（比如错误码不能是 500）。"""
    assert percent(1, 3) != "33%"


def test_a3_truthy():
    """A3 真假：assert 变量 直接判真假。验"有没有返回东西"。"""
    result = parse_kv("a=1")
    assert result          # 非空 dict 为真


def test_a4_contains():
    """A4 包含：in 验"里面有没有这个元素/这段文字"。"""
    assert "50.0%" in f"当前完成度 {percent(1, 2)}"


def test_a5_key_in_dict():
    """A5 成员：in 用在 dict 上是验"有没有这个 key"。"""
    data = parse_kv("a=1&b=2")
    assert "a" in data
    assert "c" not in data


def test_a6_approx():
    """A6 近似：浮点比较的唯一正确写法。"""
    assert add(0.1, 0.2) == pytest.approx(0.30000000000000004)


def test_a7_range():
    """A7 区间：Python 支持链式比较，验"在某个范围内"。"""
    value = len(parse_kv("a=1&b=2&c=3"))
    assert 1 <= value <= 5


def test_a8_isinstance():
    """A8 类型：isinstance 验"返回的是不是该类型"——接口测试里专治"返回字符串 200 而不是数字"。"""
    assert isinstance(div(10, 2), float)
    assert isinstance(is_valid_phone("13812345678"), bool)


# ══════════════════════════════════════════════════════
# B 区 · 用业务函数练真实断言
# ══════════════════════════════════════════════════════


def test_b1_phone_valid_set():
    """B1 合法手机号：6 个真实号段，全部应通过。"""
    good = ["13012345678", "14412345678", "15512345678", "16612345678", "17712345678", "19912345678"]
    for number in good:
        assert is_valid_phone(number), f"号段合法却被拒：{number}"


def test_b2_phone_invalid_set():
    """B2 非法手机号：长度/号段/字符/空值四类边界，全部应被拒。"""
    bad = ["1301234567", "130123456789", "12012345678", "1301234567x", "", "130 1234 5678"]
    for number in bad:
        assert not is_valid_phone(number), f"非法号码却通过了：{number}"


def test_b3_percent_zero_divide():
    """B3 占比的零分母：业务约定返回 '0.0%'，不能抛异常（抛了就是线上 500）。"""
    assert percent(3, 0) == "0.0%"


def test_b4_parse_kv_empty():
    """B4 空 query：返回 {}，不是 None，不是报错。"""
    assert parse_kv("") == {}
    assert parse_kv(None) == {}


def test_b5_parse_kv_multiple_equal():
    """B5 值里带 '='：只按第一个 = 切，token 这类 base64 值经常带 '='。"""
    assert parse_kv("token=abc==&page=2") == {"token": "abc==", "page": "2"}


def test_b6_discount_money():
    """B6 金额：浮点运算 + 两位小数，必须用 approx 才稳。"""
    assert discount(88.8, 0.75) == pytest.approx(66.6)
    assert discount(0, 0.5) == pytest.approx(0)


# ══════════════════════════════════════════════════════
# C 区 · 断言的陷阱（这 4 条会"通过"，但每一条都在提醒你一件事）
# ══════════════════════════════════════════════════════


def test_c1_bool_trap():
    """C1 陷阱：0 == False 为 True —— 断言写宽了，"没算出结果"会被当成"算对了"。"""
    assert 0 == False          # noqa: E712  真的相等
    assert not (0 is False)    # 但类型不同：is 比的是"是不是同一个对象"


def test_c2_str_number_trap():
    """C2 陷阱：'200' != 200 —— 接口返回的状态码是字符串还是数字，必须单独断言类型。"""
    assert "10" != 10
    assert int("10") == 10     # 想让它相等，得先转换（或让开发改返回值）


def test_c3_dict_order_free():
    """C3 陷阱：dict 比较不在乎顺序 —— 所以"响应 JSON 字段顺序不对"不算 bug。"""
    assert {"a": 1, "b": 2} == {"b": 2, "a": 1}


def test_c4_list_vs_tuple():
    """C4 陷阱：[1, 2] != (1, 2) —— 列表和元组不相等，JSON 解析出来永远是 list。"""
    assert [1, 2] != (1, 2)
    assert list((1, 2)) == [1, 2]


# 合计 8 + 6 + 4 = 18 条。
