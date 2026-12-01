"""har_analyzer.py —— 把抓包导出的 HAR 变成可读的链路分析（W4 Day6）

用法:
    python har_analyzer.py login-chain.har
    python har_analyzer.py login-chain.har --full      # 打印所有请求（默认只打前 30 条）

HAR 是什么: 浏览器/Fiddler/Charles 都能把抓到的流量导出成 HTTP Archive (.har)，
它就是一个 JSON，结构是 {"log": {"entries": [每条请求...]}}。

这个脚本做四件事:
1. 概览: 总请求数、域名分布、时间跨度
2. 链路表: 按时间顺序列出 方法/路径/状态/大小/耗时
3. 慢请求 Top 5: 性能线索
4. 安全体检: 明文密码字段、认证头位置（对应 W3 占位用例 TC-LOGIN-W4-01）
"""

import base64
import json
import os
import sys
from collections import Counter
from datetime import datetime
from urllib.parse import urlparse

sys.stdout.reconfigure(encoding="utf-8")


def decode_body(content):
    """HAR 规范允许 content.encoding == 'base64'，此时 text 需要解码才能读。"""
    text = content.get("text") or ""
    if content.get("encoding") == "base64" and text:
        try:
            return base64.b64decode(text).decode("utf-8", "replace")
        except Exception:
            return text
    return text

# 疑似登录/认证相关的路径关键字
AUTH_HINTS = ("login", "signin", "sign-in", "auth", "token", "session", "passport", "oauth", "captcha")
# 明文字段关键字
SECRET_FIELDS = ("password", "passwd", "pwd", "secret", "pass")


def parse_har(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    entries = data.get("log", {}).get("entries", [])
    if not entries:
        sys.exit("❌ 这个 HAR 里没有 entries，可能导出时没勾选 'with content'，或文件不是 HAR 格式")
    return data, entries


def entry_brief(e):
    req = e.get("request", {})
    res = e.get("response", {})
    url = req.get("url", "")
    u = urlparse(url)
    return {
        "method": req.get("method", "?"),
        "host": u.netloc,
        "path": u.path + (("?" + u.query) if u.query else ""),
        "status": res.get("status", 0),
        "mime": (res.get("content", {}).get("mimeType") or "").split(";")[0],
        "size": res.get("content", {}).get("size") or 0,
        "time": e.get("time") or 0,
        "started": e.get("startedDateTime", ""),
        "req_headers": {h.get("name", "").lower(): h.get("value", "") for h in req.get("headers", [])},
        "post": req.get("postData", {}),
        "text": decode_body(req.get("postData", {})) if req.get("postData") else "",
        "resp_text": decode_body(res.get("content", {})),
        "resp_size": len(decode_body(res.get("content", {}))),
    }


def fmt_time(ms):
    return f"{ms:.0f} ms" if ms < 1000 else f"{ms / 1000:.2f} s"


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)

    path = sys.argv[1]
    full = "--full" in sys.argv
    if not os.path.exists(path):
        sys.exit(f"❌ 找不到文件：{path}\n   先在 F12 里导出：Network 空白处右键 → Save all as HAR with content")

    data, entries = parse_har(path)
    briefs = [entry_brief(e) for e in entries]

    # ── 1. 概览 ──
    print("=" * 96)
    print(f"HAR 链路分析：{os.path.basename(path)}")
    print("=" * 96)
    creator = data.get("log", {}).get("creator", {})
    hosts = Counter(b["host"] for b in briefs)
    total_time = sum(b["time"] for b in briefs)
    print(f"抓包工具 : {creator.get('name', '未知')} {creator.get('version', '')}")
    print(f"请求总数 : {len(briefs)}")
    print(f"域名数   : {len(hosts)}")
    print(f"总耗时   : {fmt_time(total_time)}（各请求耗时之和，非墙钟）")
    print(f"时间范围 : {briefs[0]['started']} → {briefs[-1]['started']}")
    print("\n按域名分布：")
    for h, n in hosts.most_common(10):
        print(f"  {n:>3} 个  {h}")

    # ── 2. 链路表 ──
    print("\n" + "=" * 96)
    print("链路表（按抓包时间顺序）")
    print("=" * 96)
    print(f"{'#':<4}{'方法':<8}{'状态':<7}{'大小':<10}{'耗时':<11}{'路径'}")
    print("-" * 96)
    limit = len(briefs) if full else min(30, len(briefs))
    for i, b in enumerate(briefs[:limit], 1):
        size = f"{b['size'] / 1024:.1f} kB" if b["size"] >= 1024 else f"{b['size']} B"
        mark = " ⬅ 疑似认证" if any(h in b["path"].lower() for h in AUTH_HINTS) else ""
        path_show = b["path"][:52] + ("…" if len(b["path"]) > 52 else "")
        print(f"{i:<4}{b['method']:<8}{b['status']:<7}{size:<10}{fmt_time(b['time']):<11}{path_show}{mark}")
    if len(briefs) > limit:
        print(f"… 还有 {len(briefs) - limit} 条，加 --full 查看")

    # ── 3. 慢请求 ──
    print("\n" + "=" * 96)
    print("慢请求 Top 5（性能线索）")
    print("=" * 96)
    for b in sorted(briefs, key=lambda x: x["time"], reverse=True)[:5]:
        print(f"  {fmt_time(b['time']):<10}{b['method']:<7}{b['host']}{b['path'][:50]}")

    # ── 4. 安全体检 ──
    print("\n" + "=" * 96)
    print("安全体检（对照 W3 占位用例 TC-LOGIN-W4-01：密码是否明文传输）")
    print("=" * 96)
    plain_hits = []
    auth_forms = []
    for b in briefs:
        txt = b["text"].lower()
        if txt and any(f in txt for f in SECRET_FIELDS):
            # 判断是否像一个真正的密码字段赋值
            for f in SECRET_FIELDS:
                if f'{f}=' in txt or f'"{f}"' in txt:
                    plain_hits.append((b, f))
                    break
        hdrs = b["req_headers"]
        if hdrs.get("authorization"):
            auth_forms.append((b, "Authorization: " + hdrs["authorization"][:24] + "…"))
        elif hdrs.get("cookie"):
            auth_forms.append((b, "Cookie（长度 %d）" % len(hdrs["cookie"])))

    if plain_hits:
        print("⚠️ 发现疑似明文密码字段：")
        for b, f in plain_hits:
            print(f"   {b['method']} {b['path'][:50]}  字段={f}")
            print(f"   postData: {b['text'][:120]}")
        print("   → 若是 HTTP 明文则是严重问题；HTTPS 下也要确认 body 是否另外加密")
    else:
        print("✅ 未在请求体中发现明文 password/pwd 字段")

    if auth_forms:
        print("\n认证信息出现位置：")
        seen = set()
        for b, desc in auth_forms:
            key = desc.split("（")[0]
            if key in seen:
                continue
            seen.add(key)
            print(f"   {b['method']} {b['path'][:44]:<46}{desc}")
        print("   → 对应 Day3：token 在 header（Bearer）说明是 JWT 类；在 Cookie 说明可能是 Session")
    else:
        print("\n未发现 Authorization/Cookie（可能抓的是公开接口，或认证在别处）")

    # ── 5. SSR 检测（数据是否直接内嵌在 HTML 里）──
    html_entries = [b for b in briefs if "html" in b["mime"] and b["resp_size"] > 50_000]
    print("\n" + "=" * 96)
    print("SSR 检测（大体积 HTML 通常意味着数据直接内嵌，不走接口）")
    print("=" * 96)
    if html_entries:
        for b in html_entries:
            hits = sum(1 for kw in ("keyword", "title", "items", "__INITIAL_STATE__", "__pinia__") if kw in b["resp_text"])
            print(f"  {b['resp_size'] / 1024:>7.1f} kB  {b['host']}{b['path'][:44]}")
            print(f"           响应体命中数据关键词 {hits}/5 个 → 这是服务端渲染页面，搜索结果就藏在 HTML 里")
    else:
        print("  没抓到大体积 HTML（可能过滤器只看了 Fetch/XHR，或这页是纯 SPA）")

    # ── 6. 疑似登录链路 ──
    auth_chain = [b for b in briefs if any(h in b["path"].lower() for h in AUTH_HINTS)]
    print("\n" + "=" * 96)
    print(f"疑似认证链路（{len(auth_chain)} 条）")
    print("=" * 96)
    if auth_chain:
        for b in auth_chain:
            print(f"  {b['method']:<7}{b['status']:<6}{b['host']}{b['path'][:56]}")
    else:
        print("  没找到含 login/auth/token 的路径。可能：①抓的不是登录场景 ②路径用词不同（如 /api/v1/sign）")

    print("\n" + "=" * 96)
    print("下一步：按讲义第 6 节模板，把这份输出整理成抓包分析笔记")
    print("=" * 96)


if __name__ == "__main__":
    main()
