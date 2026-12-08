"""tests/test_xfail_strict.py —— Day5 实验 B：pytest.ini 的 xfail_strict 全局开关

Day4 学过 xfail 四象限。今天多一层：**默认值可以写在 pytest.ini 里**。
本目录的 pytest.ini 写着 xfail_strict = true，所以：

    @pytest.mark.xfail              → 继承 ini 的 strict=True（通过就红）
    @pytest.mark.xfail(strict=False) → 单条覆盖回宽松（通过只算 XPASS）
"""

import pytest


@pytest.mark.xfail(reason="已知缺陷 QA-301：并发下单不幂等（继承 ini 的 strict=true）")
def test_known_bug_inherits_strict():
    """真的失败 → XFAIL，不红。"""
    assert 1 == 2


@pytest.mark.xfail(reason="这条其实已修好，用 strict=False 局部关掉，避免把 CI 弄红", strict=False)
def test_fixed_but_kept_xfail():
    """通过 → XPASS，不红（因为单条覆盖成了 strict=False）。"""
    assert 1 == 1
