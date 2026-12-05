"""conftest.py —— 整个 w5_pytest 目录的"公共工具箱"

三条规则（今天讲义第 5 节展开）：
  1. 文件名必须叫 conftest.py，pytest 自动加载，**测试文件里不用 import**；
  2. 放在哪个目录，就对那个目录**及其所有子目录**生效（子目录可以放自己的 conftest 覆盖）；
  3. 里面放 fixture、hook、公共数据，不放业务代码。

今天定义 5 个 fixture，每个都对应一种真实用法：
    session_token  —— session 级：登录一次，全公司共用（项目1 就靠它）
    module_config  —— module 级：一个测试文件加载一次配置
    fresh_user     —— function 级（默认）：每条用例一份干净数据
    temp_file      —— yield 版：前置造文件 / 后置删文件
    mode           —— 作用域覆盖用：子目录的 conftest 会盖掉这个
"""

import pytest

import fixture_counter as fc


# ══════════════════════════════════════════════════════
# ① session：整个测试会话只创建一次
# ══════════════════════════════════════════════════════
@pytest.fixture(scope="session")
def session_token():
    """模拟"登录一次拿 token"，后面几百条接口用例共用同一个。

    ⚠️ 注意：真实项目里这里会发一次 HTTP 请求，所以**必须**是 session 级，
    否则每条用例都登录一次，200 条用例 = 200 次登录，跑一次半小时。
    """
    seq = fc.bump("session")
    fc.mark("setup", "session_token")
    print(f"\n[session_token] 创建第 {seq} 次（整个会话只该有 1 次）")
    yield f"fake-token-{seq}"
    # session 级的后置清理：整个会话结束后才执行（这里只记账，不打印，免得干扰输出）
    fc.mark("cleanup", "session_token")


# ══════════════════════════════════════════════════════
# ② module：一个测试文件只创建一次
# ══════════════════════════════════════════════════════
@pytest.fixture(scope="module")
def module_config():
    """一个 .py 文件加载一次配置（读 ini / 环境变量这类动作放这里）。"""
    seq = fc.bump("module")
    fc.mark("setup", "module_config")
    return {
        "base_url": "http://demo.local",
        "timeout": 5,
        "seq": seq,          # 第几次创建：用来证明"本文件内只创建了 1 次"
    }


# ══════════════════════════════════════════════════════
# ③ function（默认）：每条用例一份，最干净
# ══════════════════════════════════════════════════════
@pytest.fixture
def fresh_user():
    """每条用例一个新用户对象。改坏了不会污染下一条用例。"""
    seq = fc.bump("function")
    user = {"id": seq, "name": f"user{seq}", "vip": False}
    fc.SEEN.append(user)          # 记对象本身：后面对比用 is
    return user


# ══════════════════════════════════════════════════════
# ④ yield：前置 + 后置清理（今天最重要的一种写法）
# ══════════════════════════════════════════════════════
@pytest.fixture
def temp_file(tmp_path):
    """前置：在 pytest 给的独立临时目录里造一个文件；后置：删掉它。

    tmp_path 是 **pytest 内置 fixture**：每条用例一个全新目录，自动清理，
    不用自己 mkdir、不用担心重名、不用担心污染项目目录。
    """
    fc.mark("setup", "temp_file")
    path = tmp_path / "data.txt"
    path.write_text("待办1\n待办2\n", encoding="utf-8")

    yield path          # ← 交给用例用；yield 之后的代码才是"后置清理"

    if path.exists():
        path.unlink()
    fc.bump("cleanup")
    fc.mark("cleanup", "temp_file")


# ══════════════════════════════════════════════════════
# ⑤ 被覆盖的 fixture：根目录给默认值，子目录可以改
# ══════════════════════════════════════════════════════
@pytest.fixture
def mode():
    """默认环境 = root。w5_pytest/sub/conftest.py 里会把它改成 sub。"""
    return "root"
