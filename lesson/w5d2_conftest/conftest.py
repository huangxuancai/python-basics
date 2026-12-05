"""第 0 层（root）：整棵树都能用的 fixture。

conftest.py 的搜索是"按目录树往上找"，不是靠 import：
    测试文件所在目录 → 它的父目录 → ... → rootdir
    找到所有同名 fixture，**最近的赢**。
"""
import pytest


@pytest.fixture
def env():
    return "root"


@pytest.fixture
def base_url():
    return "http://demo.local"
