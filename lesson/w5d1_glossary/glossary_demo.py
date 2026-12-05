"""为 W5Day1 生词本提供真实输出。"""
import re
import sys

import pytest

sys.stdout.reconfigure(encoding="utf-8")

print("1. f\"{x!r}\" —— !r 表示用 repr() 显示，字符串会带引号")
print(f'   普通: {"abc"}')
print(f'   !r  : {"abc"!r}')

print()
print("2. str.partition(sep) —— 按第一个 sep 切成三段 (前, sep, 后)")
print("   'a=b=c'.partition('=') ->", "a=b=c".partition("="))

print()
print("3. re.fullmatch(规则, 文本) —— 整段文本完全符合规则才返回匹配对象，否则 None")
print("   fullmatch(r'1[3-9]\d{9}', '13812345678') ->", bool(re.fullmatch(r"1[3-9]\d{9}", "13812345678")))
print("   fullmatch(r'1[3-9]\d{9}', '1381234567')  ->", bool(re.fullmatch(r"1[3-9]\d{9}", "1381234567")))

print()
print("4. __name__ == '__main__' —— 直接运行本文件时为 True，被 import 时为 False")
print("   当前 __name__ =", __name__)

print()
print("5. isinstance(x, 类型) —— 判断 x 是不是该类型")
print("   isinstance(2.5, float) ->", isinstance(2.5, float))
print("   isinstance(True, bool)  ->", isinstance(True, bool))
print("   isinstance(True, int)   ->", isinstance(True, int), "（bool 是 int 的子类，这是坑）")

print()
print("6. pytest.approx —— 浮点近似比较")
print("   0.1+0.2 == 0.3 ->", 0.1 + 0.2 == 0.3)
print("   0.1+0.2 == approx(0.3) ->", 0.1 + 0.2 == pytest.approx(0.3))

print()
print("7. pytest.raises —— 断言'这段代码必须抛某个异常'")
try:
    with pytest.raises(ZeroDivisionError):
        1 / 0
    print("   1/0 抛了 ZeroDivisionError，断言通过")
except Exception as e:
    print("   没通过：", e)

print()
print("8. round 的坑：round(2.675, 2) 不是 2.68")
print("   round(2.675, 2) ->", round(2.675, 2), "（浮点存不下 2.675）")
