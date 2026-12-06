"""biz.py —— Day3 实验的被测代码（自包含，不依赖别的目录）

被测代码和测试分开，是 pytest 社区的基础约定（Day1 已经讲过）。
"""

import re

_PHONE = re.compile(r"1[3-9]\d{9}")


def discount(price, rate):
    """打折：price 原价，rate 折扣率（0.8 = 八折），返回两位小数。"""
    if not 0 <= rate <= 1:
        raise ValueError("折扣率必须在 0~1 之间")
    return round(price * rate, 2)


def is_valid_phone(text):
    return bool(_PHONE.fullmatch(str(text).strip()))


def percent(part, total):
    if total == 0:
        return "0.0%"
    return f"{part / total * 100:.1f}%"
