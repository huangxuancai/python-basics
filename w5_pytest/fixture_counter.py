"""fixture_counter.py —— 只做一件事：给 fixture 记账

为什么单独一个文件（而不是写在 conftest.py 里）：
    conftest.py 里的东西 pytest 会自动加载，但**测试文件不应该 import conftest**
    （官方不建议，容易循环导入）。所以把"共享状态"放普通模块，
    conftest 和测试文件都 import 它，谁都不依赖谁。

账本记三样：
    CALLS  —— 每个 fixture 被创建了几次（证明作用域：session 只 1 次，function 每次 1 次）
    ORDER  —— setup / cleanup 的先后顺序（证明 yield 的后置清理真的执行了）
    SEEN   —— 各用例拿到的 user 对象本身（证明 function 作用域每次给的是新对象：
              用 `is` 比身份，比 `id()` 可靠——旧对象被回收后 id 可能被复用）
"""

CALLS = {
    "session": 0,     # session_token 创建次数
    "module": 0,      # module_config 创建次数
    "function": 0,    # fresh_user 创建次数
    "cleanup": 0,     # temp_file 的后置清理执行次数
}

ORDER = []            # [("setup", "temp_file"), ("cleanup", "temp_file"), ...]
SEEN = []             # fresh_user 每次返回的对象本身（直接比 is，避免 id 复用）


def bump(key: str) -> int:
    """记一次创建，返回"第几次"。"""
    CALLS[key] += 1
    return CALLS[key]


def mark(kind: str, name: str) -> None:
    """记一次 setup/cleanup 事件。"""
    ORDER.append((kind, name))


def reset() -> None:
    """手动清零（正常跑测试不需要）。"""
    for k in CALLS:
        CALLS[k] = 0
    ORDER.clear()
    SEEN.clear()
