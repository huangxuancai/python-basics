"""sub/conftest.py —— 子目录的"局部工具箱"

规则：conftest.py 只对**自己所在目录及子目录**生效。
这里重名定义了 mode，pytest 用"离用例最近的那个"，所以 sub 目录下拿到的是 sub。

真实场景对应：项目1 里 tests/ 放全局 fixture（登录），
             tests/ui/ 里放 UI 专用的 driver fixture，互不干扰。
"""

import pytest


@pytest.fixture
def mode():
    """覆盖父目录 conftest.py 里的同名 fixture。"""
    return "sub"


@pytest.fixture
def sub_only():
    """只在 sub 目录里存在，父目录的用例用不到它。"""
    return "只有 sub 目录能用"
