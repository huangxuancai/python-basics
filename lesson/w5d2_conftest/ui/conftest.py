"""第 1 层（ui/）：**不覆盖** env，只新增 driver。

效果：ui/ 下面的用例 env 仍是 root 的 'root'，但能用 driver。
"""
import pytest


@pytest.fixture
def driver():
    return "fake-browser"
