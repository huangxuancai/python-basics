"""verify_collection.py —— 不装 Postman 也能验证集合是否正确（W4 Day5）

运行: python verify_collection.py
作用:
1. 静态检查集合结构（请求数、断言覆盖、方法/Heder/Token 是否齐全）
2. 逐个真实发送请求，把 Tests 脚本里的断言"求值"出来，给出 PASS/FAIL
   （只支持本集合用到的断言语法；不支持的语句标注 SKIP，不假装通过）

为什么要这个脚本: 断言写错（期望值和真实响应不符）是 Postman 集合最常见的坑，
newman 要装 node 环境，这里用 requests 直接复核。
"""

import json
import os
import re
import time
import sys
from urllib.parse import urlparse

import requests

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
COLLECTION = os.path.join(HERE, "api-practice.postman_collection.json")
ENVIRONMENT = os.path.join(HERE, "api-practice.postman_environment.json")


# ══════════════════════════════════════════════════════
# 变量替换
# ══════════════════════════════════════════════════════
def subst(text, variables):
    """替换 {{var}}。与 Postman 行为对齐：变量不存在或为空时保留字面量，不替换成空串。"""
    if not isinstance(text, str):
        return text

    def rep(m):
        key = m.group(1).strip()
        if key not in variables:
            return m.group(0)
        val = variables.get(key)
        if val is None or val == "":
            return m.group(0)
        return str(val)

    return re.sub(r"\{\{([^}]+)\}\}", rep, text)


# ══════════════════════════════════════════════════════
# 断言求值（覆盖本集合使用的语法）
# ══════════════════════════════════════════════════════
def parse_path(expr):
    """'.userId' / '["X-Request-Id"]' → ['userId','X-Request-Id']"""
    segs = []
    for m in re.finditer(r'\.([A-Za-z_]\w*)|\["([^"]+)"\]|\[(\d+)\]', expr):
        segs.append(m.group(1) or m.group(2) or int(m.group(3)))
    return segs


def get_path(obj, segs):
    cur = obj
    for s in segs:
        if isinstance(cur, dict):
            cur = cur.get(s)
        elif isinstance(cur, list) and isinstance(s, int):
            cur = cur[s] if s < len(cur) else None
        else:
            return None
    return cur


def parse_literal(text, variables):
    t = text.strip().rstrip(";").strip()
    # Number(pm.collectionVariables.get("x")) / Number(pm.environment.get("x"))
    m = re.match(r'Number\(\s*pm\.(?:collectionVariables|environment)\.get\("([^"]+)"\)\s*\)', t)
    if m:
        v = variables.get(m.group(1))
        try:
            return int(v)
        except (TypeError, ValueError):
            try:
                return float(v)
            except (TypeError, ValueError):
                return v
    m = re.match(r'pm\.environment\.get\("([^"]+)"\)', t)
    if m:
        return variables.get(m.group(1))
    m = re.match(r'pm\.collectionVariables\.get\("([^"]+)"\)', t)
    if m:
        return variables.get(m.group(1))
    if t in ("true", "false"):
        return t == "true"
    if t in ("{}", "{ }"):
        return {}
    if t in ("[]", "[ ]"):
        return []
    if t.startswith('"') and t.endswith('"'):
        return t[1:-1]
    if t.startswith("'") and t.endswith("'"):
        return t[1:-1]
    try:
        return int(t)
    except ValueError:
        try:
            return float(t)
        except ValueError:
            return f"<无法解析:{t}>"


def eval_assertions(script_lines, resp, variables):
    """返回 [(描述, 结果, 说明)]，结果 ∈ PASS/FAIL/SKIP"""
    results = []
    body_json = None
    try:
        body_json = resp.json()
    except Exception:
        pass

    for raw in script_lines:
        line = raw.strip()
        if not line or line.startswith("//") or line.startswith("/*"):
            continue

        # 状态码
        m = re.search(r"to\.have\.status\((\d+)\)", line)
        if m:
            exp = int(m.group(1))
            ok = resp.status_code == exp
            results.append((f"状态码 {exp}", "PASS" if ok else "FAIL", f"实际 {resp.status_code}"))
            continue

        # responseTime 上下界
        m = re.search(r"pm\.response\.responseTime\)\.to\.be\.(below|above)\((\d+)\)", line)
        if m:
            op, exp = m.group(1), int(m.group(2))
            rt = resp.elapsed.total_seconds() * 1000
            ok = rt < exp if op == "below" else rt > exp
            results.append((f"响应时间 {op} {exp}ms", "PASS" if ok else "FAIL", f"实际 {rt:.0f}ms"))
            continue

        # json 路径 + eql / a / property / lengthOf / an
        m = re.search(r"pm\.expect\(pm\.response\.json\(\)((?:\.[A-Za-z_]\w*|\[\"[^\"]+\"\])*)\)\.to\.(eql|include|be\.a|be\.an|have\.property|have\.lengthOf)\((.+)\);", line)
        if m:
            path_expr, kind, arg = m.group(1), m.group(2), m.group(3)
            segs = parse_path(path_expr)
            val = get_path(body_json, segs) if body_json is not None else None
            label = f"json{path_expr or '(root)'}"
            if kind == "eql":
                exp = parse_literal(arg, variables)
                ok = val == exp
                results.append((f"{label} == {exp!r}", "PASS" if ok else "FAIL", f"实际 {val!r}"))
            elif kind == "include":
                exp = parse_literal(arg, variables)
                ok = isinstance(val, str) and isinstance(exp, str) and exp in val
                results.append((f"{label} 包含 {exp!r}", "PASS" if ok else "FAIL", f"实际 {val!r}"))
            elif kind in ("be.a", "be.an"):
                t = arg.strip().strip('"')
                typemap = {"number": (int, float), "string": str, "array": list, "object": dict, "boolean": bool}
                ok = isinstance(val, typemap.get(t, object))
                results.append((f"{label} 是 {t}", "PASS" if ok else "FAIL", f"实际 {type(val).__name__}"))
            elif kind == "have.property":
                key = arg.strip().strip('"')
                ok = isinstance(val, dict) and key in val
                results.append((f"{label} 含字段 {key}", "PASS" if ok else "FAIL", f"实际 keys={list(val)[:3] if isinstance(val, dict) else val}"))
            elif kind == "have.lengthOf":
                exp = int(arg)
                n = len(val) if isinstance(val, (list, str, dict)) else None
                ok = n == exp
                results.append((f"{label} 长度 {exp}", "PASS" if ok else "FAIL", f"实际 {n}"))
            continue

        # header 断言
        m = re.search(r'pm\.response\.headers\.get\("([^"]+)"\)\)\.to\.include\((.+)\);', line)
        if m:
            hname, arg = m.group(1), m.group(2)
            exp = parse_literal(arg, variables)
            actual = resp.headers.get(hname) or ""
            ok = isinstance(exp, str) and exp in actual
            results.append((f"响应头 {hname} 含 {exp!r}", "PASS" if ok else "FAIL", f"实际 {actual!r}"))
            continue

        # forEach 等复杂语句：跳过但标注
        if "forEach" in line or "pm.collectionVariables.set" in line:
            results.append(("（循环/变量语句）", "SKIP", line[:48]))
            continue
        if line.startswith("pm.test") or line in ("});", "};") or line.startswith("pm.expect"):
            # 已由上面的具体规则覆盖；纯结构行不单独计
            if "pm.expect" in line and "forEach" not in line:
                results.append(("未支持断言", "SKIP", line[:60]))
            continue

    return results


# ══════════════════════════════════════════════════════
# 主流程
# ══════════════════════════════════════════════════════
def main():
    col = json.load(open(COLLECTION, encoding="utf-8"))
    env = json.load(open(ENVIRONMENT, encoding="utf-8"))
    variables = {v["key"]: v["value"] for v in env["values"]}
    for v in col.get("variable", []):
        variables.setdefault(v["key"], v.get("value", ""))

    items = []
    for fd in col["item"]:
        for it in fd["item"]:
            items.append((fd["name"], it))

    # ── 静态检查 ──
    print("=" * 92)
    print("第一部分：静态结构检查（对应作战计划的产出物要求）")
    print("=" * 92)
    methods = {it["request"]["method"] for _, it in items}
    has_header = any(h["key"] not in ("Accept", "Content-Type")
                     for _, it in items for h in it["request"].get("header", []))
    has_token = any(k["key"] == "Authorization" and "Bearer" in str(k["value"])
                    for _, it in items for k in it["request"].get("header", []))
    has_basic = any(it["request"].get("auth", {}).get("type") == "basic" for _, it in items)
    all_tested = all(it.get("event") for _, it in items)

    checks = [
        ("请求总数 ≥ 20", len(items) >= 20, f"{len(items)} 个"),
        ("覆盖 GET/POST/PUT/PATCH/DELETE", {"GET", "POST", "PUT", "PATCH", "DELETE"} <= methods, f"{sorted(methods)}"),
        ("有自定义 header 的请求", has_header, ""),
        ("有 Bearer token 的请求", has_token, ""),
        ("有 Basic 认证的请求", has_basic, ""),
        ("每个请求都有 Tests 断言", all_tested, f"{sum(1 for _, it in items if it.get('event'))}/{len(items)}"),
        ("文件夹分组", len(col["item"]) >= 3, f"{len(col['item'])} 个文件夹"),
    ]
    fails = 0
    for name, ok, extra in checks:
        print(f"{'PASS' if ok else 'FAIL'}  {name}  {extra}")
        if not ok:
            fails += 1

    # ── 实跑断言 ──
    print("\n" + "=" * 92)
    print("第二部分：真实发送每个请求，求值 Tests 断言")
    print("=" * 92)
    total_a = total_p = total_f = total_s = 0
    req_fail = []

    for folder_name, it in items:
        r = it["request"]
        raw_url = subst(r["url"]["raw"], variables)
        headers = {subst(h["key"], variables): subst(h["value"], variables) for h in r.get("header", [])}
        body = None
        if r.get("body", {}).get("mode") == "raw":
            raw_body = subst(r["body"]["raw"], variables)
            try:
                body = json.loads(raw_body)
            except Exception:
                body = raw_body

        auth = r.get("auth", {})
        kwargs = {"headers": headers, "timeout": 25}
        if auth.get("type") == "basic":
            kv = {x["key"]: subst(x["value"], variables) for x in auth["basic"]}
            kwargs["auth"] = (kv.get("username"), kv.get("password"))
        if body is not None:
            kwargs["json"] = body

        try:
            resp = None
            last_err = None
            for attempt in range(2):  # 网络抖动重试一次
                try:
                    resp = requests.request(r["method"], raw_url, **kwargs)
                    last_err = None
                    break
                except Exception as e:
                    last_err = e
                    if attempt == 0:
                        time.sleep(1.5)
            if resp is None:
                raise last_err
        except Exception as e:
            print(f"FAIL  {it['name']}  请求异常: {type(e).__name__}")
            req_fail.append(it["name"])
            fails += 1
            continue

        # 让后续请求能用上变量（模拟 pm.collectionVariables.set，支持任意变量名和取数路径）
        script_joined = "".join(it["event"][0]["script"]["exec"])
        for var_name, path_expr in re.findall(
            r'pm\.collectionVariables\.set\("(\w+)",\s*pm\.response\.json\(\)((?:\.[A-Za-z_]\w*|\[\d+\])*)',
            script_joined
        ):
            try:
                variables[var_name] = get_path(resp.json(), parse_path(path_expr))
            except Exception:
                pass

        lines = it["event"][0]["script"]["exec"]
        results = eval_assertions(lines, resp, variables)
        p = sum(1 for _, st, _ in results if st == "PASS")
        f = sum(1 for _, st, _ in results if st == "FAIL")
        s = sum(1 for _, st, _ in results if st == "SKIP")
        total_a += len(results)
        total_p += p
        total_f += f
        total_s += s

        flag = "PASS" if f == 0 else "FAIL"
        print(f"{flag}  [{folder_name[:12]}] {it['name']}  → HTTP {resp.status_code}  断言 {p}/{p+f}" + (f"，跳过 {s}" if s else ""))
        for desc, st, detail in results:
            if st == "FAIL":
                print(f"        ✗ {desc}  （{detail}）")
        if f:
            req_fail.append(it["name"])

    print("\n" + "=" * 92)
    print(f"断言汇总：{total_p} PASS / {total_f} FAIL / {total_s} SKIP（共 {total_a} 条）")
    print(f"请求汇总：{len(items) - len(req_fail)}/{len(items)} 个请求断言全绿")
    print(f"结构检查：{'全过' if fails == 0 else str(fails) + ' 项未过'}")

    # ── 工作簿式验收结论 ──
    print("\n" + "=" * 92)
    print("结论：", "✅ 集合可用（结构与断言实跑均通过）" if total_f == 0 and fails == 0
          else "⚠️ 有失败项，见上方 ✗ 明细")

    return 0 if (total_f == 0 and fails == 0) else 1


if __name__ == "__main__":
    sys.exit(main())
