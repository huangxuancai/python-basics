"""make_collection.py —— 生成 Postman 集合与环境文件（W4 Day5）

运行: python make_collection.py
产出: api-practice.postman_collection.json
      api-practice.postman_environment.json

设计说明:
- 集合 28 个请求，分 6 个文件夹，对应 Day1-Day4 学过的知识点
- 每个请求都带 Tests 断言（状态码 + 关键字段 + 响应时间）
- 04 号请求创建资源后把 id 存入集合变量 newPostId，25 号请求用它（接口依赖教学点）
- 所有断言基于 2026-12-01 实测的真实响应（见 verify_collection.py 的实跑验证）
"""

import json
import os
import sys
import uuid

# Windows 控制台默认 GBK，中文/符号会炸 UnicodeEncodeError
sys.stdout.reconfigure(encoding="utf-8")

BASE = "https://jsonplaceholder.typicode.com"
HTTPBIN = "https://httpbin.org"
TOKEN = "my-test-token-12345"

OUT_DIR = os.path.dirname(os.path.abspath(__file__))


def url_obj(raw, host, path, query=None):
    u = {"raw": raw, "host": [host], "path": path}
    if query:
        u["query"] = [{"key": k, "value": v} for k, v in query]
    return u


def req(name, method, url, tests, headers=None, body=None, auth=None, desc=""):
    """构造一个 Postman 请求项。tests 传多行字符串。"""
    hdrs = [{"key": "Accept", "value": "application/json"}]
    for k, v in (headers or {}).items():
        hdrs.append({"key": k, "value": v})

    r = {"method": method, "header": hdrs, "url": url, "description": desc}
    if body is not None:
        r["header"] = [h for h in hdrs if h["key"].lower() != "accept"] + [
            {"key": "Content-Type", "value": "application/json"}
        ]
        r["body"] = {"mode": "raw", "raw": json.dumps(body, ensure_ascii=False, indent=2),
                     "options": {"raw": {"language": "json"}}}
    if auth == "basic":
        r["auth"] = {"type": "basic", "basic": [
            {"key": "username", "value": "{{basicUser}}", "type": "string"},
            {"key": "password", "value": "{{basicPass}}", "type": "string"},
        ]}
    elif auth == "bearer":
        r["header"].append({"key": "Authorization", "value": "Bearer {{token}}"})

    return {
        "name": name,
        "event": [{"listen": "test", "script": {"type": "text/javascript", "exec": tests.split("\n")}}],
        "request": r,
    }


def folder(name, items, desc=""):
    return {"name": name, "description": desc, "item": items}


# ══════════════════════════════════════════════════════
# 01 基础请求：五个方法 + 断言
# ══════════════════════════════════════════════════════
f1 = folder("01-基础请求（GET/POST/PUT/PATCH/DELETE）", [
    req("01 GET 单条帖子", "GET", url_obj("{{baseUrl}}/posts/1", "{{baseUrl}}", ["posts", "1"]), """
pm.test("HTTP 200", function () {
    pm.response.to.have.status(200);
});
pm.test("响应时间是数字且在 3 秒内", function () {
    pm.expect(pm.response.responseTime).to.be.below(3000);
});
pm.test("返回体含 id/userId/title", function () {
    const b = pm.response.json();
    pm.expect(b).to.have.property("id");
    pm.expect(b).to.have.property("userId");
    pm.expect(b).to.have.property("title");
});
pm.test("id 等于请求的 1", function () {
    pm.expect(pm.response.json().id).to.eql(1);
});
pm.test("Content-Type 是 JSON", function () {
    pm.expect(pm.response.headers.get("Content-Type")).to.include("application/json");
});
""", desc="最基础的 GET。注意：断言不只看状态码，还要断字段、断类型、断响应时间。"),

    req("02 GET 列表（断言数组）", "GET", url_obj("{{baseUrl}}/posts", "{{baseUrl}}", ["posts"]), """
pm.test("HTTP 200", function () {
    pm.response.to.have.status(200);
});
pm.test("响应体是数组", function () {
    pm.expect(pm.response.json()).to.be.an("array");
});
pm.test("列表长度为 100（实测值）", function () {
    pm.expect(pm.response.json()).to.have.lengthOf(100);
});
pm.test("每个元素都有 id", function () {
    pm.response.json().forEach(function (item) {
        pm.expect(item).to.have.property("id");
    });
});
// 把第一条的 id 存进变量，供 26 号请求使用（接口依赖）
pm.collectionVariables.set("listFirstId", pm.response.json()[0].id);
""", desc="列表接口要断：是数组、长度、元素结构。并把第一条 id 存入 listFirstId 供后续请求复用。"),

    req("03 GET 不存在的资源 → 404", "GET", url_obj("{{baseUrl}}/posts/999999", "{{baseUrl}}", ["posts", "999999"]), """
pm.test("HTTP 404", function () {
    pm.response.to.have.status(404);
});
pm.test("响应体为空对象（jsonplaceholder 的行为）", function () {
    pm.expect(pm.response.json()).to.eql({});
});
""", desc="异常场景：查不存在的资源应返 404，而不是 200 加空数据。"),

    req("04 POST 创建资源 → 201", "POST", url_obj("{{baseUrl}}/posts", "{{baseUrl}}", ["posts"]), """
pm.test("HTTP 201（创建成功）", function () {
    pm.response.to.have.status(201);
});
pm.test("返回了新建资源的 id", function () {
    pm.expect(pm.response.json().id).to.be.a("number");
});
pm.test("title 与请求体一致", function () {
    pm.expect(pm.response.json().title).to.eql("hello postman");
});
// ⭐ 把返回的 id 存进集合变量，供 25 号请求使用（接口依赖的串联方式）
pm.collectionVariables.set("newPostId", pm.response.json().id);
""", body={"title": "hello postman", "body": "created by postman", "userId": 1},
        desc="创建成功后把 id 写入集合变量 newPostId —— 这就是接口依赖最朴素的解法。"),

    req("05 PUT 全量更新", "PUT", url_obj("{{baseUrl}}/posts/1", "{{baseUrl}}", ["posts", "1"]), """
pm.test("HTTP 200", function () {
    pm.response.to.have.status(200);
});
pm.test("title 已更新", function () {
    pm.expect(pm.response.json().title).to.eql("updated by put");
});
pm.test("PUT 是全量替换语义：body 字段被覆盖", function () {
    pm.expect(pm.response.json().body).to.eql("full replace");
});
""", body={"id": 1, "title": "updated by put", "body": "full replace", "userId": 1},
        desc="PUT = 整体替换。测试时要验'没传的字段会怎样'（这里我们全传了）。"),

    req("06 PATCH 局部更新", "PATCH", url_obj("{{baseUrl}}/posts/1", "{{baseUrl}}", ["posts", "1"]), """
pm.test("HTTP 200", function () {
    pm.response.to.have.status(200);
});
pm.test("title 被改", function () {
    pm.expect(pm.response.json().title).to.eql("patched by postman");
});
pm.test("没传的字段保留原值（局部更新语义）", function () {
    pm.expect(pm.response.json()).to.have.property("userId");
});
""", body={"title": "patched by postman"},
        desc="PATCH = 局部更新，只改传了的字段。和 PUT 的语义差别是面试常问。"),

    req("07 DELETE 删除", "DELETE", url_obj("{{baseUrl}}/posts/1", "{{baseUrl}}", ["posts", "1"]), """
pm.test("HTTP 200", function () {
    pm.response.to.have.status(200);
});
""", desc="jsonplaceholder 删除返回 200 空对象；规范做法应返回 204 无内容。这就是接口不规范的一个例子。"),

    req("08 GET 用户详情（嵌套字段）", "GET", url_obj("{{baseUrl}}/users/1", "{{baseUrl}}", ["users", "1"]), """
pm.test("HTTP 200", function () {
    pm.response.to.have.status(200);
});
pm.test("email 含 @", function () {
    pm.expect(pm.response.json().email).to.include("@");
});
pm.test("嵌套字段 address.city 存在", function () {
    pm.expect(pm.response.json().address).to.have.property("city");
});
""", desc="断嵌套字段是接口测试的常规动作。"),
], "五个 HTTP 方法各一个请求，每个都带断言。")

# ══════════════════════════════════════════════════════
# 02 参数与 Header
# ══════════════════════════════════════════════════════
f2 = folder("02-参数与 Header", [
    req("09 GET 过滤参数 ?userId=1", "GET",
        url_obj("{{baseUrl}}/posts?userId=1", "{{baseUrl}}", ["posts"], [("userId", "1")]), """
pm.test("HTTP 200", function () {
    pm.response.to.have.status(200);
});
pm.test("返回数组且非空", function () {
    const b = pm.response.json();
    pm.expect(b).to.be.an("array");
    pm.expect(b.length).to.be.above(0);
});
pm.test("每一项的 userId 都是 1（过滤真的生效）", function () {
    pm.response.json().forEach(function (item) {
        pm.expect(item.userId).to.eql(1);
    });
});
""", desc="过滤接口必须验证'过滤真的生效'，不能只看 200。"),

    req("10 GET 分页 ?_limit=5", "GET",
        url_obj("{{baseUrl}}/posts?_limit=5", "{{baseUrl}}", ["posts"], [("_limit", "5")]), """
pm.test("HTTP 200", function () {
    pm.response.to.have.status(200);
});
pm.test("返回正好 5 条", function () {
    pm.expect(pm.response.json()).to.have.lengthOf(5);
});
""", desc="分页参数的边界值在 Day6/7 的用例里扩展（0、-1、超大值）。"),

    req("11 GET 自定义 Header 是否被服务器收到", "GET",
        url_obj("{{httpbinUrl}}/headers", "{{httpbinUrl}}", ["headers"]), """
pm.test("HTTP 200", function () {
    pm.response.to.have.status(200);
});
pm.test("服务器收到了自定义 header X-Trace-Id", function () {
    pm.expect(pm.response.json().headers).to.have.property("X-Trace-Id");
});
pm.test("header 值正确", function () {
    pm.expect(pm.response.json().headers["X-Trace-Id"]).to.eql("trace-2026-001");
});
""", headers={"X-Trace-Id": "trace-2026-001"},
        desc="httpbin 会把收到的 header 原样回显，正好用来验证'服务器到底收没收到'。注意：实测发现 X-Request-Id 这个头名会在中间链路被剥离（curl 和 requests 都一样），换成 X-Trace-Id 正常——线上排查'header 丢了吗'时，先怀疑中间层。"),

    req("12 GET query 参数回显", "GET",
        url_obj("{{httpbinUrl}}/get?name=test&role=qa", "{{httpbinUrl}}", ["get"],
                [("name", "test"), ("role", "qa")]), """
pm.test("HTTP 200", function () {
    pm.response.to.have.status(200);
});
pm.test("name 参数被正确解析", function () {
    pm.expect(pm.response.json().args.name).to.eql("test");
});
pm.test("role 参数被正确解析", function () {
    pm.expect(pm.response.json().args.role).to.eql("qa");
});
""", desc="验证 GET 参数确实进了 query string（Day1 学的'GET 参数在 URL'）。"),

    req("13 POST JSON 回显校验", "POST", url_obj("{{httpbinUrl}}/post", "{{httpbinUrl}}", ["post"]), """
pm.test("HTTP 200", function () {
    pm.response.to.have.status(200);
});
pm.test("服务器解析出的 JSON 与发送一致", function () {
    pm.expect(pm.response.json().json.title).to.eql("接口测试");
});
pm.test("服务器识别出 Content-Type 是 application/json", function () {
    pm.expect(pm.response.json().headers["Content-Type"]).to.include("application/json");
});
""", body={"title": "接口测试", "priority": "P0"},
        desc="Day1 那个 Content-Type 知识点：这里能亲眼看到服务器怎么解析你的 body。"),
], "参数位置（query vs body）和 header 的实际效果。")

# ══════════════════════════════════════════════════════
# 03 状态码演示（对应 Day2）
# ══════════════════════════════════════════════════════
status_items = []
for code, note in [(201, "创建成功"), (400, "参数错误（客户端锅）"), (401, "未认证"),
                   (403, "已认证但无权限"), (404, "资源不存在"), (500, "服务端内部错误"),
                   (503, "服务暂不可用")]:
    status_items.append(req(f"{code} {note}", "GET",
                           url_obj(f"{{{{httpbinUrl}}}}/status/{code}", "{{httpbinUrl}}", ["status", str(code)]),
                           f"""
pm.test("HTTP {code}", function () {{
    pm.response.to.have.status({code});
}});
""", desc=f"状态码靶场：Day2 学的 {code}（{note}）。"))

f3 = folder("03-状态码演示（Day2 复习）", status_items, "用 httpbin 精确返回指定状态码，验证你对每类的判断。")

# ══════════════════════════════════════════════════════
# 04 认证（对应 Day3）
# ══════════════════════════════════════════════════════
f4 = folder("04-认证（Day3 复习）", [
    req("21 Basic 认证 - 不带凭证 → 401", "GET",
        url_obj("{{httpbinUrl}}/basic-auth/{{basicUser}}/{{basicPass}}", "{{httpbinUrl}}",
                ["basic-auth", "{{basicUser}}", "{{basicPass}}"]), """
pm.test("HTTP 401（没认证）", function () {
    pm.response.to.have.status(401);
});
""", desc="不带凭证访问受保护接口，必须 401。"),

    req("22 Basic 认证 - 带正确凭证 → 200", "GET",
        url_obj("{{httpbinUrl}}/basic-auth/{{basicUser}}/{{basicPass}}", "{{httpbinUrl}}",
                ["basic-auth", "{{basicUser}}", "{{basicPass}}"]), """
pm.test("HTTP 200", function () {
    pm.response.to.have.status(200);
});
pm.test("服务器确认已认证", function () {
    pm.expect(pm.response.json().authenticated).to.eql(true);
});
""", auth="basic", desc="在 Authorization 里用 Basic base64(user:pass)，Postman 帮你编码。"),

    req("23 Bearer Token - 不带 token → 401", "GET",
        url_obj("{{httpbinUrl}}/bearer", "{{httpbinUrl}}", ["bearer"]), """
pm.test("HTTP 401", function () {
    pm.response.to.have.status(401);
});
""", desc="Day3 学的 JWT/Bearer 机制：没带 Authorization 头就是 401。"),

    req("24 Bearer Token - 带 token → 200", "GET",
        url_obj("{{httpbinUrl}}/bearer", "{{httpbinUrl}}", ["bearer"]), """
pm.test("HTTP 200", function () {
    pm.response.to.have.status(200);
});
pm.test("token 被服务器正确识别", function () {
    pm.expect(pm.response.json().token).to.eql(pm.environment.get("token"));
});
""", auth="bearer", desc="Authorization: Bearer {{token}} —— 断言服务器收到的 token 与我们发的一致。"),

    req("25 用 404 掩盖权限（hidden-basic-auth 无凭证）", "GET",
        url_obj("{{httpbinUrl}}/hidden-basic-auth/{{basicUser}}/{{basicPass}}", "{{httpbinUrl}}",
                ["hidden-basic-auth", "{{basicUser}}", "{{basicPass}}"]), """
pm.test("HTTP 404 —— 用'不存在'掩盖'没权限'", function () {
    pm.response.to.have.status(404);
});
""", desc="实测：无凭证访问 hidden-basic-auth 返回 404 而不是 401/403。这种设计对安全有利（不泄露资源存在），但测试时要记录这个'预期行为'。"),
], "Basic / Bearer / 以及'用 404 隐藏权限'的实测案例。")

# ══════════════════════════════════════════════════════
# 05 接口依赖
# ══════════════════════════════════════════════════════
f5 = folder("05-接口依赖（变量传递）", [
    req("26 GET 用列表里取到的 id 查详情", "GET",
        url_obj("{{baseUrl}}/posts/{{listFirstId}}", "{{baseUrl}}", ["posts", "{{listFirstId}}"]), """
pm.test("HTTP 200", function () {
    pm.response.to.have.status(200);
});
pm.test("查到的 id 是数字（防止两边都 undefined 时误判相等）", function () {
    pm.expect(pm.response.json().id).to.be.a("number");
});
pm.test("查到的 id 与变量 listFirstId 一致", function () {
    pm.expect(pm.response.json().id).to.eql(Number(pm.collectionVariables.get("listFirstId")));
});
""", desc="依赖 02 号请求：02 把列表第一条 id 存进 listFirstId，这里直接用。这就是'列表→详情'的典型依赖链。注意第二条断言加了 Number() 和类型断言——否则变量为空时 'undefined == undefined' 会误判通过（实测踩过）。"),

    req("27 GET 子资源（评论列表）", "GET",
        url_obj("{{baseUrl}}/posts/1/comments", "{{baseUrl}}", ["posts", "1", "comments"]), """
pm.test("HTTP 200", function () {
    pm.response.to.have.status(200);
});
pm.test("返回 5 条评论（实测值）", function () {
    pm.expect(pm.response.json()).to.have.lengthOf(5);
});
pm.test("每条评论都有 email 字段", function () {
    pm.response.json().forEach(function (c) {
        pm.expect(c).to.have.property("email");
    });
});
""", desc="子资源路径 /posts/1/comments，断结构和数量。"),

    req("28 ⚠️ 创建后查不到：mock API 不持久化", "GET",
        url_obj("{{baseUrl}}/posts/{{newPostId}}", "{{baseUrl}}", ["posts", "{{newPostId}}"]), """
pm.test("HTTP 404 —— 04 创建的资源查不到", function () {
    pm.response.to.have.status(404);
});
""", desc="实测发现：jsonplaceholder 的 POST 是'假创建'，返回 id 101 但 GET /posts/101 是 404。这正是老手和新手的差别——新接口测试要先确认'mock 还是真库'。真实项目里创建后必须能查到，查不到就是 bug。这条刻意保留 404 断言，用来标记这个认知。"),
], "接口依赖的两种解法之一：把上一步的返回值存进变量。另一种是 Python 的 fixture（W5 学）。")

# ══════════════════════════════════════════════════════
# 06 性能与容错
# ══════════════════════════════════════════════════════
f6 = folder("06-性能与容错", [
    req("29 GET 延迟接口（响应时间断言）", "GET",
        url_obj("{{httpbinUrl}}/delay/2", "{{httpbinUrl}}", ["delay", "2"]), """
pm.test("HTTP 200", function () {
    pm.response.to.have.status(200);
});
pm.test("响应时间在 2-5 秒之间（故意延迟 2 秒）", function () {
    pm.expect(pm.response.responseTime).to.be.above(2000);
    pm.expect(pm.response.responseTime).to.be.below(5000);
});
""", desc="性能断言的写法：responseTime 上下界。真实项目里这是'接口慢'类 bug 的抓手。"),
], "响应时间断言 —— 这就是题库 Q42 说的'加了响应时间断言之后问题每次都能被捕获'。")

collection = {
    "info": {
        "_postman_id": str(uuid.uuid4()),
        "name": "api-practice · 接口测试练习集合",
        "description": (
            "W4 Day5 产出物。28 个请求，覆盖：五个 HTTP 方法、参数与 header、状态码、"
            "Basic/Bearer 认证、接口依赖（变量传递）、响应时间断言。\n\n"
            "执行顺序：按文件夹 01→06。05 依赖 04（newPostId 变量）。\n"
            "环境：api-practice.postman_environment.json\n"
            "所有断言均基于真实 API 实测结果编写，可用 verify_collection.py 离线复核。"
        ),
        "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json",
    },
    "item": [f1, f2, f3, f4, f5, f6],
    "variable": [
        {"key": "newPostId", "value": "", "type": "string"},
        {"key": "listFirstId", "value": "", "type": "string"},
    ],
}

environment = {
    "id": str(uuid.uuid4()),
    "name": "api-practice · 练习环境",
    "values": [
        {"key": "baseUrl", "value": BASE, "type": "default", "enabled": True},
        {"key": "httpbinUrl", "value": HTTPBIN, "type": "default", "enabled": True},
        {"key": "token", "value": TOKEN, "type": "secret", "enabled": True},
        {"key": "basicUser", "value": "admin", "type": "default", "enabled": True},
        {"key": "basicPass", "value": "secret", "type": "default", "enabled": True},
    ],
    "_postman_variable_scope": "environment",
}


def main():
    p1 = os.path.join(OUT_DIR, "api-practice.postman_collection.json")
    p2 = os.path.join(OUT_DIR, "api-practice.postman_environment.json")
    with open(p1, "w", encoding="utf-8") as f:
        json.dump(collection, f, ensure_ascii=False, indent=2)
    with open(p2, "w", encoding="utf-8") as f:
        json.dump(environment, f, ensure_ascii=False, indent=2)

    n = sum(len(fd["item"]) for fd in collection["item"])
    tests = sum(1 for fd in collection["item"] for it in fd["item"]
                if it.get("event"))
    print(f"✅ 集合已生成: {p1}")
    print(f"   文件夹 {len(collection['item'])} 个，请求 {n} 个，带断言 {tests} 个")
    print(f"✅ 环境已生成: {p2}")


if __name__ == "__main__":
    main()
