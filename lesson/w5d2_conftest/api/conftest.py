"""第 1 层（api/）：**同名覆盖** env，并新增 api 专用 fixture。

效果：api/ 下面的用例拿到 env='api'，但 base_url 仍然继承 root 的。
"""
import pytest


@pytest.fixture
def env():
    return "api"


@pytest.fixture
def token(env):
    """api 目录专用：依赖 env，拿到的也是 'api'。"""
    return f"token-for-{env}"
