"""assertion_cost_demo.py —— 断言的代价：松断言放过 bug，紧断言抓住 bug

对应执行卡 W4 Day5 第 4.2 节
运行: python assertion_cost_demo.py

三个真实场景，都是 HTTP 200，但业务结果完全不同：
1. 真成功
2. 登录失败，但接口返 200（Day2 学的"200 ≠ 业务成功"）
3. 成功，但字段类型被改（id 从数字变成字符串）

用两种断言强度去判定，看谁能抓住问题。
"""

import sys

sys.stdout.reconfigure(encoding="utf-8")

# ── 三种服务器响应（都是 HTTP 200）──
SCENARIOS = [
    ("① 真成功", {"code": 0, "msg": "ok", "data": {"id": 1, "user": "admin"}}),
    ("② 登录失败但返 200", {"code": 50001, "msg": "用户名或密码错误", "data": None}),
    ("③ 成功但 id 变成字符串", {"code": 0, "msg": "ok", "data": {"id": "1", "user": "admin"}}),
]


def loose(status, body):
    """松断言：只看状态码 200 —— 很多人的默认写法"""
    return status == 200, "只断了 status==200"


def tight(status, body):
    """紧断言：状态码 + 业务码 + 字段存在 + 字段类型"""
    if status != 200:
        return False, f"状态码 {status} != 200"
    if body.get("code") != 0:
        return False, f"业务码 {body.get('code')} != 0（{body.get('msg')}）"
    data = body.get("data")
    if data is None:
        return False, "data 为 null（业务失败）"
    if not isinstance(data.get("id"), int):
        return False, f"data.id 类型是 {type(data.get('id')).__name__}，期望 int"
    return True, "状态码/业务码/字段类型 全通过"


def main():
    print("=" * 84)
    print("断言的代价：同一份 HTTP 200 响应，两种断言强度的判定结果")
    print("=" * 84)
    print(f"{'场景':<26}{'松断言':<12}{'紧断言':<12}{'真实情况'}")
    print("-" * 84)

    loose_missed = 0
    for name, body in SCENARIOS:
        ok_l, why_l = loose(200, body)
        ok_t, why_t = tight(200, body)
        real = "正常" if (body.get("code") == 0 and body.get("data") and isinstance(body["data"].get("id"), int)) else "有问题"
        if ok_l and real == "有问题":
            loose_missed += 1
        print(f"{name:<26}{'PASS' if ok_l else 'FAIL':<12}{'PASS' if ok_t else 'FAIL':<12}{real}")

    print("\n" + "=" * 84)
    print("逐条解释")
    print("=" * 84)
    for name, body in SCENARIOS:
        print(f"\n{name}")
        print(f"  响应体: {body}")
        ok_l, why_l = loose(200, body)
        ok_t, why_t = tight(200, body)
        print(f"  松断言 → {'PASS' if ok_l else 'FAIL'}  （{why_l}）")
        print(f"  紧断言 → {'PASS' if ok_t else 'FAIL'}  （{why_t}）")

    print("\n" + "=" * 84)
    print(f"结论：松断言放过了 {loose_missed} 个真实问题；紧断言全部抓住。")
    print("=" * 84)
    print("""
这就是'断言的代价'：
  · 断言写松  → 测试报告一片绿，bug 上线，用户先发现（最贵的代价）
  · 断言写紧  → 能在提测阶段拦住，改一行代码的成本
  · 断言写死值（如 expect(id).to.eql(101)）→ 环境一变全红，团队开始不信测试结果

三种典型写法对照（同一个登录接口）：
  松：pm.response.to.have.status(200);
  中：pm.expect(pm.response.json().code).to.eql(0);
  紧：pm.expect(pm.response.json().code).to.eql(0);
      pm.expect(pm.response.json().data).to.not.be.null;
      pm.expect(pm.response.json().data.id).to.be.a("number");
""")


if __name__ == "__main__":
    main()
