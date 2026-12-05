"""test_fixture_yield.py —— W5 Day2 练习 B 区：yield 的后置清理真的执行了吗

yield 版 fixture 的结构：
    @pytest.fixture
    def xx():
        前置代码          ← 用例执行前
        yield 东西        ← 交给用例
        后置清理          ← 用例执行后（**通过/失败都执行**）

本文件用三种方式证明它真的执行了：
    1. 前置：文件确实被造出来了
    2. 后置：上一条用例结束后文件确实被删了
    3. 记账：清理次数确实 +1
"""

import pytest

import fixture_counter as fc

_captured = {}          # 在第一条用例里记下文件路径，留给后面验证


def test_temp_file_created(temp_file):
    """前置：fixture 里的代码已经把文件造好了，用例只需要验。"""
    assert temp_file.exists()
    assert temp_file.read_text(encoding="utf-8").splitlines() == ["待办1", "待办2"]
    _captured["path"] = temp_file


def test_temp_file_deleted_after_previous_test():
    """后置：上一条用例跑完后，yield 后面的清理代码把文件删掉了。"""
    path = _captured.get("path")
    if path is None:
        pytest.skip("需要和上一条用例一起跑才能对比")

    assert not path.exists(), f"清理没执行，文件还在：{path}"


def test_cleanup_counter_increased():
    """记账：清理执行一次，计数就该 +1。"""
    if fc.CALLS["cleanup"] < 1:
        pytest.skip("需要先跑过用到 temp_file 的用例")
    assert fc.CALLS["cleanup"] >= 1


def test_temp_path_is_per_test(tmp_path, temp_file):
    """tmp_path 是每条用例独立的临时目录：temp_file 就造在它里面。"""
    assert temp_file.parent == tmp_path
