"""第 6 节补充：pytest 自带 fixture 逐个跑一遍

这些 fixture 不是谁写的，是 pytest 自带插件注册进来的（`--fixtures` 里能看到来源文件），
所以任何测试文件都能直接用，不用 import、不用定义。

跑法（在 python-basics 目录下）：
    .\\venv\\Scripts\\python.exe -m pytest lesson\\w5d2_builtin -v -s
"""

import os

import pytest

import calc_mini as calc

# ══════════════════════════════════════════════════════
# ① tmp_path：每条用例一个独立临时目录
# ══════════════════════════════════════════════════════
_seen_dirs = []


def test_tmp_path_is_real_dir(tmp_path):
    print(f"\n[tmp_path] {tmp_path}")
    (tmp_path / "a.txt").write_text("hi", encoding="utf-8")
    assert (tmp_path / "a.txt").exists()
    _seen_dirs.append(str(tmp_path))


def test_tmp_path_changes_every_time(tmp_path):
    print(f"[tmp_path] {tmp_path}")
    assert str(tmp_path) != _seen_dirs[-1], "每条用例都是新目录"
    assert not (tmp_path / "a.txt").exists(), "上一条用例的文件不会跑过来"


# ══════════════════════════════════════════════════════
# ② monkeypatch：临时改环境变量 / 换函数实现，用例结束自动还原
# ══════════════════════════════════════════════════════
def test_monkeypatch_setenv(monkeypatch):
    monkeypatch.setenv("API_BASE_URL", "http://staging.local")
    print(f"\n[monkeypatch] API_BASE_URL={os.environ.get('API_BASE_URL')}")
    assert os.environ["API_BASE_URL"] == "http://staging.local"


def test_env_is_gone_next_case():
    print(f"[monkeypatch] 下一条用例里 API_BASE_URL={os.environ.get('API_BASE_URL')}")
    assert os.environ.get("API_BASE_URL") is None, "上一条设的环境变量已被自动撤销"


def test_monkeypatch_setattr(monkeypatch):
    """把业务函数换成假实现 = 打桩（stub）。真实现一行不用改。"""
    monkeypatch.setattr(calc, "discount", lambda price, rate: 0.01)
    print(f"\n[monkeypatch] 打桩后 discount(100, 0.8) = {calc.discount(100, 0.8)}")
    assert calc.discount(100, 0.8) == 0.01


def test_real_impl_is_back():
    print(f"[monkeypatch] 还原后 discount(100, 0.8) = {calc.discount(100, 0.8)}")
    assert calc.discount(100, 0.8) == 80.0


# ══════════════════════════════════════════════════════
# ③ capsys：抓 print（stdout 和 stderr 分开）
# ══════════════════════════════════════════════════════
def test_capsys(capsys):
    print("正常输出：订单已创建")
    print("错误输出：库存不足", file=__import__("sys").stderr)

    captured = capsys.readouterr()
    assert "订单已创建" in captured.out
    assert "库存不足" in captured.err
    assert "库存不足" not in captured.out


# ══════════════════════════════════════════════════════
# ④ request：用例的遥控器
# ══════════════════════════════════════════════════════
@pytest.fixture
def whoami(request):
    """fixture 里也能拿到"当前是哪条用例"——记日志、按用例名分支都用它。"""
    return request.node.name


def test_request_node_name(request):
    print(f"\n[request] 当前用例名 = {request.node.name}")
    assert request.node.name == "test_request_node_name"


def test_request_getfixturevalue(request):
    """动态取 fixture：名字是变量时用它（普通写法是写死在参数里）。"""
    name = "tmp_path"
    path = request.getfixturevalue(name)
    assert path.exists()


def test_request_in_fixture(whoami):
    print(f"[request] fixture 里读到用例名 = {whoami}")
    assert whoami == "test_request_in_fixture"


# ══════════════════════════════════════════════════════
# ⑤ autouse + 执行顺序（谁先建）
# ══════════════════════════════════════════════════════
ORDER = []


@pytest.fixture(autouse=True)
def auto_one():
    ORDER.append("auto setup")
    yield
    ORDER.append("auto teardown")


@pytest.fixture
def explicit_one():
    ORDER.append("explicit setup")
    yield "x"
    ORDER.append("explicit teardown")


def test_order(explicit_one):
    # 本文件前 10 条用例，autouse 每条都跑一遍，所以看最后两条就够
    print(f"\n[order] 用例正文执行时，最后两条 = {ORDER[-2:]}")
    assert ORDER[-2:] == ["auto setup", "explicit setup"], "autouse 先于普通 fixture"
