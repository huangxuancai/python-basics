"""calc.py —— W5 Day1 的被测代码（pytest 练习用的"靶子"）

为什么要单独一个文件放"被测代码"？
    测试代码（test_*.py）和被测代码分开放，是 pytest 社区最基础的一条约定：
      - test_*.py 里只写"怎么验"，不写"业务怎么算"；
      - 业务改了，测试文件不用动；测试改坏了，业务不受影响。

这 6 个函数不是随便写的，每个都对应接口测试里真会遇到的坑：
    add      → 浮点数不能直接用 == 比（要 approx）
    div      → 除零要抛异常，不是返回 0
    percent  → total=0 是"业务约定"，不是数学结果
    is_valid_phone → 正则是接口参数校验的主力
    parse_kv → 解析 query string，值里可能还有 '='
    discount → 金额计算，浮点误差再出现一次

运行测试：见同目录 test_calc.py
"""

import re

_PHONE_RE = re.compile(r"1[3-9]\d{9}")


def add(a, b):
    """普通加法。整数没问题，浮点数有坑（0.1 + 0.2 != 0.3）。"""
    return a + b


def div(a, b):
    """除法。b 为 0 时抛 ZeroDivisionError —— 这是"预期行为"，测试要验它确实抛了。"""
    if b == 0:
        raise ZeroDivisionError("除数不能为 0")
    return a / b


def percent(part, total):
    """占比，返回 '12.5%' 这样的字符串，保留 1 位小数。

    total == 0 时返回 '0.0%'：
        这是**业务约定**（页面上显示 0.0% 比显示 -- 或报错更友好），不是数学结论。
        测试要锁住这个约定，否则哪天有人改成抛异常，前端就白屏了。
    """
    if total == 0:
        return "0.0%"
    return f"{part / total * 100:.1f}%"


def is_valid_phone(text):
    """中国大陆手机号校验：1 开头 + 第二位 3-9 + 共 11 位数字，允许前后空格。

    返回 True / False（不抛异常）—— 校验函数的惯例是可以问任意垃圾，只回答真假。
    """
    return bool(_PHONE_RE.fullmatch(str(text).strip()))


def parse_kv(query):
    """把 'a=1&b=2' 解析成 {'a': '1', 'b': '2'}。

    三条约定：
      空串 / None        → {}
      '&' 切分后空片段   → 跳过（'a=1&&b=2' 也能解析）
      值里还能有 '='     → 'a=b=c' → {'a': 'b=c'}（只按**第一个** '=' 切）
    """
    if not query:
        return {}
    result = {}
    for pair in query.split("&"):
        if not pair:
            continue
        key, _, value = pair.partition("=")
        result[key] = value
    return result


def discount(price, rate):
    """打折：price 是原价，rate 是折扣率（0.8 = 八折），返回两位小数的金额。

    rate 超出 0~1 抛 ValueError：这类"参数越界"在接口里就是 400，测试要验住。
    """
    if not 0 <= rate <= 1:
        raise ValueError("折扣率必须在 0~1 之间")
    return round(price * rate, 2)


if __name__ == "__main__":
    # 直接 python calc.py 跑，看到的是"人在手动验"——这就是 pytest 要替代的东西
    print("add(1, 2) =", add(1, 2))
    print("add(0.1, 0.2) =", add(0.1, 0.2), "（注意不是 0.3）")
    print("percent(1, 3) =", percent(1, 3))
    print("is_valid_phone('13812345678') =", is_valid_phone("13812345678"))
    print("parse_kv('a=1&b=2') =", parse_kv("a=1&b=2"))
    print("discount(100, 0.8) =", discount(100, 0.8))
