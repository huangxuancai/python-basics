"""为什么 session 级 fixture"只登录一次"？——看到 print 只出现一次就懂了

机制：pytest 把 fixture 的**返回值缓存**在"作用域对应的节点"上。
    session 级 → 缓存挂在 Session 节点（整场一个）
    用例请求 fixture 时，先查缓存：命中就直接给，不再执行函数体。
"""
import pytest

LOGIN = []


@pytest.fixture(scope="session")
def token():
    print("\n>>> 执行登录请求（这一行出现几次，就真的登录了几次）")
    LOGIN.append("login")
    return "token-abc"


@pytest.fixture
def token_per_case():
    print("\n>>> [function 版] 又登录了一次")
    return "token-abc"


def test_a(token):
    assert token == "token-abc"


def test_b(token):
    assert token == "token-abc"


def test_c(token):
    assert token == "token-abc"


def test_report():
    print(f"\n[结论] session 版登录次数 = {len(LOGIN)}")
    assert len(LOGIN) == 1


def test_function_version_logins_once_per_case(token_per_case):
    """对比：function 版每条用例都会重新执行函数体。"""
    assert token_per_case == "token-abc"
