"""calc_mini.py —— 给第 6 节实验用的最小被测代码（不依赖 w5_pytest）

为什么单独放一个：教学实验要"自包含"，不能靠目录外的模块，
否则换目录跑就 ModuleNotFoundError（我刚才就踩了这个）。
"""


def discount(price, rate):
    """打折：100 块打八折 = 80.0。"""
    if not 0 <= rate <= 1:
        raise ValueError("折扣率必须在 0~1 之间")
    return round(price * rate, 2)


def percent(part, total):
    if total == 0:
        return "0.0%"
    return f"{part / total * 100:.1f}%"
