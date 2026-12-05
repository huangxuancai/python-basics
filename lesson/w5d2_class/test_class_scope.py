"""class 作用域的最小实验：一个类建一次，类里每条用例共用

为什么要有 class 这个作用域？
    一组"同一个页面/同一批数据"的用例，放在一个 class 里，
    它们共用一个上下文（比如同一个浏览器标签页、同一份登录态），
    又不想像 module 那样跨越整个文件——class 就是"一类用例的共享单位"。

结论（跑完就知道）：
    3 条用例、2 个类 → class 级 fixture 建 2 次（每个类一次）。
"""
import pytest

LOG = []


@pytest.fixture(scope="class")
def page(request):
    """模拟"打开一个页面"。request.cls 是当前测试类。"""
    name = request.cls.__name__
    LOG.append(f"open page for {name}")
    yield f"page-of-{name}"
    LOG.append(f"close page for {name}")


class TestLoginPage:
    def test_login_ok(self, page):
        assert page == "page-of-TestLoginPage"

    def test_login_fail(self, page):
        # 第二条用例拿到的是同一个 page（class 级没有重建）
        assert page == "page-of-TestLoginPage"


class TestOrderPage:
    def test_order_list(self, page):
        assert page == "page-of-TestOrderPage"


def test_log_shows_one_page_per_class():
    print("\nLOG =", LOG)
    assert LOG == [
        "open page for TestLoginPage",
        "close page for TestLoginPage",
        "open page for TestOrderPage",
        "close page for TestOrderPage",
    ]
