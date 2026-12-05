"""glossary_demo.py —— 为 W5Day2 生词本提供真实输出（每个概念 3-8 行）

跑法：.\venv\Scripts\python.exe lesson\w5d2_glossary\glossary_demo.py
"""
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")

print("=" * 60)
print("1. 装饰器：@xxx 就是把函数塞进另一个函数里跑")
print("=" * 60)


def shout(func):
    def wrapper():
        print("[装饰器] 执行前加一句话")
        func()
        print("[装饰器] 执行后加一句话")
    return wrapper


@shout
def hello():
    print("[原函数] hello")

hello()

print()
print("=" * 60)
print("2. 生成器 / yield：函数执行到 yield 就暂停，下次从那里继续")
print("=" * 60)


def counter(n):
    print("[生成器] 开始")
    for i in range(n):
        print(f"[生成器] 准备交出 {i}")
        yield i
        print(f"[生成器] 从 {i} 之后继续")
    print("[生成器] 结束")


for value in counter(2):
    print(f"[外面] 拿到 {value}")

print()
print("=" * 60)
print("3. lambda：只有一行的匿名函数")
print("=" * 60)
double = lambda x: x * 2
print("double(21) =", double(21))
print("sorted 里当钥匙:", sorted(["bb", "a", "ccc"], key=lambda s: len(s)))

print()
print("=" * 60)
print("4. time.perf_counter()：高精度秒表，返回一个秒数（小数）")
print("=" * 60)
t0 = time.perf_counter()
time.sleep(0.05)
t1 = time.perf_counter()
print(f"耗时 = {(t1 - t0) * 1000:.1f} 毫秒")

print()
print("=" * 60)
print("5. id() 与 is：id 是内存地址，is 判断是不是同一个对象")
print("=" * 60)
a = {"vip": False}
b = {"vip": False}
print("内容相等 a == b ->", a == b)
print("身份相同 a is b ->", a is b)
print("a 的 id =", id(a), " b 的 id =", id(b))

print()
print("=" * 60)
print("6. setattr 与 getattr：用字符串名字去改/取一个属性")
print("=" * 60)


class Box:
    def __init__(self):
        self.size = 1


box = Box()
print("改之前 box.size =", getattr(box, "size"))
setattr(box, "size", 99)
print("改之后 box.size =", getattr(box, "size"))

print()
print("=" * 60)
print("7. round(x, n)：四舍五入到 n 位小数")
print("=" * 60)
print("round(66.59999999999999, 2) =", round(66.59999999999999, 2))
print("round(2.5) =", round(2.5), " round(3.5) =", round(3.5), "（银行家舍入，不是四舍五入）")
