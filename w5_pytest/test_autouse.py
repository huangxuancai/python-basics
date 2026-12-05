"""test_autouse.py —— W5 Day2 练习 D 区：autouse（不请求也自动生效）

用途只有一个：**每一条用例都要做的事**。
项目1 里的典型用法：每条用例自动记录"用例名 + 耗时"，失败时自动打日志。
坏用途：拿它做"隐式依赖"，用例看起来什么都没要，实际偷偷用了数据——排错会疯。
"""

import time

import pytest

import fixture_counter as fc

HITS = []


@pytest.fixture(autouse=True)
def record_case():
    """autouse=True：本文件每一条用例前自动执行，用例后自动清理。

    ⚠️ fixture 的函数参数会被当成"要另一个 fixture"，所以这里不能带参数。
    """
    start = time.perf_counter()
    yield
    cost = (time.perf_counter() - start) * 1000
    HITS.append(cost)


def test_autouse_applied_1():
    assert len(HITS) == 0          # 本条用例跑的时候，上一条还没执行清理


def test_autouse_applied_2():
    assert len(HITS) == 1, "autouse fixture 应该在每条用例后各记一次"
    assert all(isinstance(c, float) for c in HITS)


def test_autouse_applied_3():
    assert len(HITS) == 2
    assert fc.CALLS["session"] >= 0   # 与本文件无关的 fixture 也能一起用
