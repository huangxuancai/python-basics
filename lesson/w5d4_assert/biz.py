"""biz.py —— Day4 实验的被测代码（自包含）

故意包含三类"会抛异常"的场景，用来练 pytest.raises：
    1. 参数越界（ValueError）      → discount(100, 1.5)
    2. 除零（ZeroDivisionError）   → 内置异常，不用自定义
    3. 余额不足（自定义异常）      → InsufficientBalance，带余额字段
"""


class InsufficientBalance(Exception):
    """自定义业务异常：余额不足。带两个字段，方便测试断言。"""

    def __init__(self, need, have):
        self.need = need
        self.have = have
        super().__init__(f"余额不足：需要 {need}，实际 {have}")


def discount(price, rate):
    """打折。rate 必须在 0~1，否则 ValueError。"""
    if not 0 <= rate <= 1:
        raise ValueError(f"折扣率必须在 0~1 之间，收到 {rate}")
    return round(price * rate, 2)


def transfer(balance, amount):
    """转账。amount <= 0 抛 ValueError；余额不足抛 InsufficientBalance。"""
    if amount <= 0:
        raise ValueError(f"转账金额必须大于 0，收到 {amount}")
    if amount > balance:
        raise InsufficientBalance(need=amount, have=balance)
    return round(balance - amount, 2)


def total_amount(items):
    """把多笔金额相加——浮点累加的误差来源。"""
    total = 0.0
    for x in items:
        total += x
    return total
