"""sub/test_override.py —— W5 Day2 练习 E 区：fixture 覆盖 / 就近生效

跑法（在 python-basics 目录下）：
    .\\venv\\Scripts\\python.exe -m pytest w5_pytest\\sub -v
"""


def test_mode_is_overridden(mode):
    """父目录 conftest 写的是 root，这里拿到 sub —— 就近覆盖。"""
    assert mode == "sub"


def test_sub_only_fixture_available(sub_only):
    assert sub_only == "只有 sub 目录能用"


def test_parent_fixtures_still_work(session_token):
    """覆盖只针对同名 fixture，父目录其它 fixture 照样可以用。"""
    assert session_token.startswith("fake-token-")
