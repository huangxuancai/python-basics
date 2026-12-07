"""test_skip_xfail.py —— Day4 实验 C：skip / skipif / xfail / xpass 的完整体系

四个东西的区别（这是面试高频，也是团队规范）：
    skip           无条件跳过（"这个功能本期不做"）
    skipif(条件)   条件成立才跳过（"只在 Windows 跳过""没连数据库就跳过"）
    xfail          预期失败：*会执行*，失败了不算红（"已知 bug，挂着不阻塞流水线"）
    xpass          打了 xfail 却通过了 → 提醒你"这个预期该更新了"

选择标准一句话：
    不该跑 → skip / skipif；该跑但现在一定挂 → xfail(strict=False)；修好了没 → strict=True 兜住。
"""

import sys

import pytest

from biz import discount

# ══════════════════════════════════════════════════════
# ① 无条件跳过
# ══════════════════════════════════════════════════════
@pytest.mark.skip(reason="功能未上线，V2 再做（工单 QA-102）")
def test_not_implemented_yet():
    assert discount(100, 0.8) == 80.0


# ══════════════════════════════════════════════════════
# ② 条件跳过：skipif
# ══════════════════════════════════════════════════════
@pytest.mark.skipif(sys.platform == "win32", reason="该用例只在 Linux CI 上跑（路径分隔符相关）")
def test_posix_only():
    assert "/" in "/tmp/x"


@pytest.mark.skipif(sys.platform != "win32", reason="Windows 专属：盘符路径")
def test_windows_only():
    assert ":" in "C:\\temp"


# ══════════════════════════════════════════════════════
# ③ 用例内部运行时跳过：pytest.skip()
# ══════════════════════════════════════════════════════
def test_skip_at_runtime():
    """适用：跳过条件要在运行时才知道（比如"测试库连不上就不跑"）。"""
    db_available = False          # 模拟环境探测结果
    if not db_available:
        pytest.skip("测试库未连接，跳过依赖库的用例")
    assert True


# ══════════════════════════════════════════════════════
# ④ xfail：预期失败（会执行，失败不算红）
# ══════════════════════════════════════════════════════
@pytest.mark.xfail(reason="已知缺陷 QA-201：产品要求文案是\"折扣率必须介于 0 到 1\"，实现里写的是另一种", strict=False)
def test_known_bug_in_message():
    with pytest.raises(ValueError, match="折扣率必须介于 0 到 1"):
        discount(100, 1.5)          # 实际消息不含这句话 → 断言失败 → XFAIL（符合预期）


@pytest.mark.xfail(reason="已知缺陷 QA-202：0 元折扣应返回 0.0 而当前实现返回 0", strict=False)
def test_known_bug_zero_price():
    from biz import discount as d
    assert d(0, 0.5) == 0.0


# ══════════════════════════════════════════════════════
# ⑤ XPASS 演示：打了 xfail 却通过
#    全等断言故意写错，让 xfail 那条真的失败（XFAIL）；
#    这条则故意通过，用来看 XPASS（strict=False 下不算红）。
# ══════════════════════════════════════════════════════
@pytest.mark.xfail(reason="strict=False：通过时只显示 XPASS，不影响整体", strict=False)
def test_xpass_demo():
    assert discount(100, 0.8) == 80.0        # 真的会通过 → XPASS
