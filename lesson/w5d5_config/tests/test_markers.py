"""tests/test_markers.py —— Day5 实验 A：marker 是什么、怎么分组、怎么用 -m 筛

marker = 贴在用例上的"标签"。实验室里的样品瓶贴红/蓝/绿标签，
按标签取样品；这里按标签挑用例跑。

三条纪律（团队规范）：
    ① 每个自定义 marker 必须在 pytest.ini 里注册（否则警告，--strict-markers 直接报错）
    ② marker 名字用业务含义，不用 test1/test2
    ③ 一个用例可以贴多个标签（同时测 api 又属于 smoke）
"""

import pytest


@pytest.mark.smoke
def test_health():
    """服务健康检查：每次提交都该跑，跑得快。"""
    assert 1 + 1 == 2


@pytest.mark.smoke
@pytest.mark.api
def test_login_api():
    """既是冒烟又是接口层——两个标签都贴。"""
    assert "token" == "token"


@pytest.mark.api
def test_order_list():
    assert isinstance([], list)


@pytest.mark.api
@pytest.mark.slow
def test_export_report():
    """慢用例：CI 的快速门禁用 -m "not slow" 排掉它。"""
    assert True


def test_ui_render():
    """没贴标签的用例：只会在"全量"里跑。"""
    assert True
