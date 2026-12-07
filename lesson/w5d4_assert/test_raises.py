"""test_raises.py —— Day4 实验 A：pytest.raises 的四种写法与三个误用

为什么要专门学它：
    Day1 只用过 `with pytest.raises(ZeroDivisionError):` 一行。
    真实项目里还要验"报错消息对不对""异常里带的字段对不对"，否则
    只要异常类型对就绿，等于没验内容（消息改了、字段错了也发现不了）。

四种写法：
    ① 只验类型
    ② match= 验消息（**正则**，不是全等）
    ③ as exc_info 捕获异常对象，验字段
    ④ 自定义异常 + 字段断言（项目里最常见）
"""

import pytest

from biz import InsufficientBalance, discount, transfer

# ══════════════════════════════════════════════════════
# ① 只验类型：最弱，只说明"确实炸了"
# ══════════════════════════════════════════════════════
def test_raises_type_only():
    with pytest.raises(ValueError):
        discount(100, 1.5)


# ══════════════════════════════════════════════════════
# ② match= 验消息（re.search 语义：子串/正则可，不是全等）
# ══════════════════════════════════════════════════════
def test_raises_match():
    # 只写片段就行；写全等反而会因为消息里多了"收到 1.5"而失败
    with pytest.raises(ValueError, match="折扣率必须在 0~1"):
        discount(100, 1.5)


def test_raises_match_regex():
    # match 是正则：这里用 .* 通配后半段
    with pytest.raises(ValueError, match=r"折扣率.*收到 1\.5"):
        discount(100, 1.5)


# ══════════════════════════════════════════════════════
# ③ as exc_info：拿到异常对象，验它的字段/类型
# ══════════════════════════════════════════════════════
def test_raises_exc_info():
    with pytest.raises(ValueError) as exc_info:
        discount(100, 1.5)

    err = exc_info.value
    assert isinstance(err, ValueError)
    assert "1.5" in str(err)          # 消息里带上具体的非法值，便于排查


# ══════════════════════════════════════════════════════
# ④ 自定义异常 + 字段断言（项目里最有用的形态）
# ══════════════════════════════════════════════════════
def test_custom_exception_fields():
    with pytest.raises(InsufficientBalance) as exc_info:
        transfer(balance=50, amount=80)

    err = exc_info.value
    assert err.need == 80
    assert err.have == 50
    assert "余额不足" in str(err)


def test_custom_exception_match():
    with pytest.raises(InsufficientBalance, match="需要 80"):
        transfer(balance=50, amount=80)


# ══════════════════════════════════════════════════════
# ⑤ 误用示范（都写成"能通过"的形式，让你看到正确做法长什么样）
# ══════════════════════════════════════════════════════
def test_wrong_way_try_except_swallows():
    """❌ 错：try/except 把异常吞掉，用例永远绿——这是最常见的假绿写法。"""
    try:
        discount(100, 1.5)
    except ValueError:
        pass                     # 吞掉了，什么都没验（本用例能过，但没有任何价值）


def test_right_way_raises_with_match():
    """✅ 对：同样一件事，用 raises + match 才有意义。"""
    with pytest.raises(ValueError, match="折扣率"):
        discount(100, 1.5)


def test_raises_block_should_contain_one_line():
    """✅ 建议：raises 块里只放"应该抛错的那一行"，别放多行。

    多行时你不知道是哪行抛的；而且如果前面的行先抛了别的异常，用例会给你
    一个"看似通过"的假象（类型恰好相同）。
    """
    with pytest.raises(ValueError):
        transfer(balance=50, amount=-1)      # 只有这一行
