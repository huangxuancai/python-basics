"""test_fixture_basics.py —— W5 Day2 练习 A 区：作用域到底"作用"了几次

要证的三件事：
    session  → 整个会话 1 次（token 永远一样）
    module   → 每个测试文件 1 次（本文件内 seq 恒为 1）
    function → 每条用例 1 次（两条用例拿到的是两个不同对象）

证据不止断言，看真实调用序列更直观：
    .\\venv\\Scripts\\python.exe -m pytest w5_pytest -v --setup-show
"""

import pytest

import fixture_counter as fc


# ══════════════════════════════════════════════════════
# session 作用域：两条用例拿到的是**同一个** token
# ══════════════════════════════════════════════════════
def test_session_scope_1(session_token):
    assert session_token == "fake-token-1", f"实际拿到 {session_token}"
    assert fc.CALLS["session"] == 1


def test_session_scope_2(session_token):
    # 如果 fixture 被重建，这里会变成 fake-token-2 —— 它是稳定的
    assert session_token == "fake-token-1"
    assert fc.CALLS["session"] == 1, "session 级 fixture 在同一会话里只能创建一次"


# ══════════════════════════════════════════════════════
# module 作用域：本文件内创建 1 次
# ══════════════════════════════════════════════════════
class TestModuleScope:
    """用类把相关用例归组；module 级 fixture 在本文件里只会创建 1 次。"""

    def test_module_config_1(self, module_config):
        assert module_config["seq"] == 1
        assert module_config["timeout"] == 5

    def test_module_config_2(self, module_config):
        assert module_config["seq"] == 1, "module 级 fixture 在本文件里只能创建一次"


# ══════════════════════════════════════════════════════
# function 作用域（默认）：每条用例一个新对象
# ══════════════════════════════════════════════════════
def test_function_scope_new_object_1(fresh_user):
    assert fresh_user["id"] >= 1
    fresh_user["vip"] = True          # 故意改脏，看会不会污染下一条用例


def test_function_scope_new_object_2(fresh_user):
    if len(fc.SEEN) < 2:
        pytest.skip("需要和上一条用例一起跑才能对比两个对象")

    # 用 is 比"是不是同一个对象"；== 比的是"内容相等"，可能有巧合，is 没有
    assert fc.SEEN[-1] is not fc.SEEN[-2], "两条用例必须拿到不同的对象"
    assert fresh_user["vip"] is False, "上一条用例改脏的数据不能传过来"


# ══════════════════════════════════════════════════════
# 同名 fixture 的默认值（子目录里会覆盖它）
# ══════════════════════════════════════════════════════
def test_mode_default_is_root(mode):
    assert mode == "root"
