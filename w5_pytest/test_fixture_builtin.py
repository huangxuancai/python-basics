"""test_fixture_builtin.py —— W5 Day2 练习 C 区：pytest 自带的和 conftest 的

今天要认的 4 个内置 fixture（不写就用不上，用上了能省几十行）：
    tmp_path     每条用例一个独立临时目录（自动清理）
    monkeypatch  临时改环境变量 / 改函数实现（用例结束自动还原）
    capsys       抓 print 出来的内容（测"打印对不对"）
    request      拿到当前用例的元信息、动态取其它 fixture

conftest.py 里的 fixture（session_token / mode）在同一目录下**不用 import 就能用**。
"""

import os

import pytest

import calc


# ══════════════════════════════════════════════════════
# conftest 的 fixture：不 import 也能用
# ══════════════════════════════════════════════════════
def test_conftest_fixture_needs_no_import(session_token):
    assert session_token.startswith("fake-token-")


# ══════════════════════════════════════════════════════
# tmp_path：独立临时目录
# ══════════════════════════════════════════════════════
_tmp_dirs = []


def test_tmp_path_writable(tmp_path):
    p = tmp_path / "hello.txt"
    p.write_text("你好", encoding="utf-8")
    assert p.read_text(encoding="utf-8") == "你好"
    _tmp_dirs.append(str(tmp_path))


def test_tmp_path_is_isolated(tmp_path):
    if not _tmp_dirs:
        pytest.skip("需要和上一条用例一起跑才能对比目录")
    assert str(tmp_path) != _tmp_dirs[-1], "两条用例不能共用一个临时目录"
    assert not (tmp_path / "hello.txt").exists(), "上一条用例的文件不能跑过来"


# ══════════════════════════════════════════════════════
# monkeypatch：临时改环境变量 / 换掉函数实现，用例结束自动还原
# ══════════════════════════════════════════════════════
def test_monkeypatch_env(monkeypatch):
    monkeypatch.setenv("BASE_URL", "http://staging.local")
    assert os.environ["BASE_URL"] == "http://staging.local"


def test_env_restored_after_case():
    # 上一条用例设的 BASE_URL 应该被自动撤掉了
    assert os.environ.get("BASE_URL") is None


def test_monkeypatch_replace_impl(monkeypatch):
    """把被测函数换成假实现——不用真发请求就能测"如果接口这样返回，我的代码怎么办"。"""
    monkeypatch.setattr(calc, "percent", lambda part, total: "MOCKED")
    assert calc.percent(1, 2) == "MOCKED"


def test_impl_restored_after_case():
    # monkeypatch 自动还原：真正的实现回来了
    assert calc.percent(1, 2) == "50.0%"


# ══════════════════════════════════════════════════════
# capsys：抓 print
# ══════════════════════════════════════════════════════
def test_capsys_capture(capsys):
    print(f"当前用户额度 {calc.discount(100, 0.8)}")
    out = capsys.readouterr().out
    assert "80.0" in out


# ══════════════════════════════════════════════════════
# request：用例的"遥控器"
# ══════════════════════════════════════════════════════
def test_request_metadata(request):
    assert request.node.name == "test_request_metadata"
    # 同一条用例里两次取同一个 function 级 fixture，拿到的是同一个对象（pytest 会缓存）
    a = request.getfixturevalue("fresh_user")
    b = request.getfixturevalue("fresh_user")
    assert a is b
