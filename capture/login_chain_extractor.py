"""login_chain_extractor.py —— 从 HAR 里自动定位登录链路并给出复现建议（W4 Day7）

用法:
    python login_chain_extractor.py login.har
    python login_chain_extractor.py login.har --md      # 同时输出 login-chain-report.md

它做六件事:
1. 定位登录请求（POST + 路径含 login/auth + body 含 password）
2. 判断密码字段形态（明文 / MD5 / SHA / Base64 / 疑似加密）
3. 从响应体与 Set-Cookie 里提取认证凭证（token/sessionid/ticket）
4. 找出登录后的请求，判断凭证放在 header 还是 cookie
5. 识别风控参数（验证码、CSRF、设备指纹、签名）
6. 输出在 Postman 里复现需要填哪些字段

安全: 所有 token/cookie 值在输出里自动打码，只留前 4 位。
"""

import base64
import json
import os
import re
import sys
from urllib.parse import urlparse

sys.stdout.reconfigure(encoding="utf-8")

LOGIN_PATH_HINTS = ("login", "signin", "sign-in", "sign_in", "auth", "passport", "session", "token")
PWD_FIELDS = ("password", "passwd", "pwd", "pass")
RISK_FIELDS = ("captcha", "verify", "csrf", "_csrf", "csrf_token", "token", "sign", "signature",
               "timestamp", "_ts", "nonce", "device", "fingerprint", "risk", "gee", "geetest")
AUTH_RESP_KEYS = ("token", "access_token", "accessToken", "ticket", "sessionid", "session_id",
                  "sessdata", "sid", "jwt", "refresh_token", "authorization")


def mask(v, keep=4):
    if v is None:
        return "<空>"
    s = str(v)
    if len(s) <= keep:
        return "*" * len(s)
    return s[:keep] + "*" * min(len(s) - keep, 12)


def decode_body(content):
    text = content.get("text") or ""
    if content.get("encoding") == "base64" and text:
        try:
            return base64.b64decode(text).decode("utf-8", "replace")
        except Exception:
            return text
    return text


def load_entries(path):
    data = json.load(open(path, encoding="utf-8"))
    return data.get("log", {}).get("entries", [])


def parse_kv(text):
    """把 body 解析成 dict。支持 JSON、form-urlencoded、query string。"""
    if not text:
        return {}
    text = text.strip()
    if text.startswith("{"):
        try:
            return json.loads(text)
        except Exception:
            pass
    out = {}
    for part in re.split(r"[&\n]", text):
        if "=" in part:
            k, _, v = part.partition("=")
            out[k.strip()] = v.strip()
    return out


def detect_pwd_form(value):
    """判断密码字段的形态。先做 URL 解码，因为 form-urlencoded 会把 +/= 编码成 %2B/%3D。"""
    if not value:
        return "空值"
    v = str(value)
    # form 提交时密码常是 URL 编码后的 base64，先解码
    import urllib.parse
    decoded_form = urllib.parse.unquote(v)

    # 长串优先判断：明文密码不会超过 100 字符
    for cand in (decoded_form, v):
        if len(cand) > 100 and re.fullmatch(r"[A-Za-z0-9+/=]+", cand):
            return f"疑似非对称加密（RSA/ECC）——长度 {len(cand)} 字符，远超明文密码"
        if len(cand) > 60 and re.fullmatch(r"[A-Za-z0-9+/=]+", cand):
            return f"疑似对称加密或哈希拼接——长度 {len(cand)} 字符"

    v = decoded_form
    if re.fullmatch(r"[0-9a-f]{32}", v):
        return "疑似 MD5（32 位十六进制）"
    if re.fullmatch(r"[0-9a-f]{40}", v):
        return "疑似 SHA1（40 位十六进制）"
    if re.fullmatch(r"[0-9a-f]{64}", v):
        return "疑似 SHA256（64 位十六进制）"
    if re.fullmatch(r"[A-Za-z0-9+/]{24,}={0,2}", v):
        try:
            dec = base64.b64decode(v + "=" * (-len(v) % 4)).decode("utf-8")
            if dec.isprintable():
                return f"疑似 Base64（解码后: {dec[:12]}…）"
        except Exception:
            pass
    if len(v) >= 16 and re.fullmatch(r"[A-Za-z0-9+/=]+", v):
        return f"长串字母数字（{len(v)} 字符），疑似加密（非明文）"
    return f"明文（长度 {len(v)}）"


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)

    path = sys.argv[1]
    if not os.path.exists(path):
        sys.exit(f"❌ 找不到 {path}\n   先在 F12 里导出：Network 工具栏 ⬇ 图标")

    entries = load_entries(path)
    if not entries:
        sys.exit("❌ HAR 里没有请求记录")

    lines = []
    add = lines.append

    add("=" * 96)
    add(f"登录链路分析：{os.path.basename(path)}（共 {len(entries)} 条请求）")
    add("=" * 96)

    # ── 1. 定位登录请求 ──
    login_reqs = []
    for i, e in enumerate(entries):
        req = e.get("request", {})
        url = req.get("url", "")
        method = req.get("method", "")
        post = req.get("postData") or {}
        body_text = decode_body(post) if post else ""
        kv = parse_kv(body_text)
        low_url = url.lower()
        has_pwd = any(k.lower() in PWD_FIELDS for k in kv) or any(
            p in body_text.lower() for p in ("password", "passwd", "pwd")
        )
        score = 0
        if method == "POST":
            score += 2
        if any(h in low_url for h in LOGIN_PATH_HINTS):
            score += 2
        if has_pwd:
            score += 3
        if score >= 4:
            login_reqs.append((i, e, kv, body_text, score))

    if not login_reqs:
        add("\n⚠️ 没找到明显的登录请求。可能原因：")
        add("   ① 抓包时已经是登录状态（没走登录流程）")
        add("   ② 登录用了 WebSocket / 加密 body（看不到 password 关键字）")
        add("   ③ 路径不含 login/auth 等关键词")
        add("\n建议：退出登录 → 开 Preserve log → 重新登录一次再导出。")
        print("\n".join(lines))
        return

    login_reqs.sort(key=lambda x: -x[4])
    idx, entry, kv, body_text, score = login_reqs[0]
    req = entry["request"]
    res = entry["response"]
    url = req["url"]
    u = urlparse(url)

    add(f"\n【① 登录请求定位】共找到 {len(login_reqs)} 个候选，最可能是第 {idx + 1} 条")
    add("-" * 96)
    add(f"   方法 : {req['method']}")
    add(f"   URL  : {u.scheme}://{u.netloc}{u.path}")
    add(f"   状态 : {res.get('status')}  耗时 {entry.get('time', 0):.0f} ms")
    add(f"   判定依据 : 得分 {score}/7（POST+2, 路径关键词+2, body 含密码字段+3）")

    # ── 2. 密码字段形态 ──
    add("\n【② 密码字段分析（对应 W3 用例 TC-LOGIN-W4-01）】")
    add("-" * 96)
    pwd_found = False
    for k, v in kv.items():
        if k.lower() in PWD_FIELDS:
            pwd_found = True
            form = detect_pwd_form(v)
            is_plain = form.startswith("明文")
            add(f"   字段 {k} = {mask(v, 8)}（原始长度 {len(str(v))}）")
            add(f"   形态判定 : {form}")
            add(f"   是否明文 : {'❌ 是明文（危险）' if is_plain else '✅ 非明文（已加密）'}")
    if not pwd_found:
        add("   没在 body 里找到 password 字段（可能 body 是加密的 / 在 multipart 里）")
    add("   ⚠️ 注意：即使字段值不是明文，也要确认整条链路是 HTTPS（否则上层加密无意义）")

    # ── 3. 认证凭证 ──
    add("\n【③ 认证凭证提取】")
    add("-" * 96)
    resp_body = decode_body(res.get("content", {}))
    creds = []
    try:
        rj = json.loads(resp_body)
        def walk(obj, prefix=""):
            if isinstance(obj, dict):
                for k, v in obj.items():
                    if k.lower() in [x.lower() for x in AUTH_RESP_KEYS] and isinstance(v, (str, int)):
                        creds.append((f"{prefix}{k}", str(v)))
                    walk(v, f"{prefix}{k}.")
            elif isinstance(obj, list) and obj:
                walk(obj[0], prefix + "[0].")
        walk(rj)
    except Exception:
        pass

    set_cookies = []
    for h in res.get("headers", []):
        if h.get("name", "").lower() == "set-cookie":
            name = h.get("value", "").split("=")[0]
            set_cookies.append(name)

    if creds:
        for k, v in creds[:8]:
            add(f"   响应体字段 {k} = {mask(v)}")
    if set_cookies:
        add(f"   Set-Cookie 里的凭证名: {', '.join(set_cookies[:8])}")
    if not creds and not set_cookies:
        add("   ⚠️ 响应体没找到明显 token，Set-Cookie 也为空")
        add("      → 可能凭证在响应头其他地方，或需要再发一个请求才下发")

    # ── 4. 后续请求怎么带凭证 ──
    add("\n【④ 登录后请求怎么带凭证】")
    add("-" * 96)
    after = entries[idx + 1:]
    auth_hdr = 0
    cookie_hdr = 0
    sample = None
    for e in after[:80]:
        hdrs = {h.get("name", "").lower(): h.get("value", "") for h in e["request"].get("headers", [])}
        if "authorization" in hdrs:
            auth_hdr += 1
            sample = sample or ("Authorization", hdrs["authorization"])
        elif "cookie" in hdrs:
            cookie_hdr += 1
            sample = sample or ("Cookie", hdrs["cookie"])
    add(f"   登录后 80 条请求里：带 Authorization {auth_hdr} 条，带 Cookie {cookie_hdr} 条")
    if sample:
        add(f"   示例 {sample[0]}: {mask(sample[1], 20)}")
        add("   → " + ("用 Bearer/Token 认证，Postman 里配 Authorization 头"
                       if sample[0] == "Authorization" else
                       "用 Cookie 认证，Postman 里要么配 Cookie 头，要么用 Cookie 管理器"))

    # ── 5. 风控参数 ──
    add("\n【⑤ 风控/校验参数】")
    add("-" * 96)
    risk = [k for k in kv if any(r in k.lower() for r in RISK_FIELDS)]
    if risk:
        for k in risk:
            add(f"   {k} = {mask(kv[k], 12)}")
        add("   → 这些参数通常一次性或需要算法生成，复现时容易卡在'签名错误'")
    else:
        add("   未发现明显风控参数（可能较容易复现）")

    # ── 6. 复现建议 ──
    add("\n【⑥ Postman 复现建议】")
    add("-" * 96)
    add(f"   1. 方法 : {req['method']}")
    add(f"   2. URL  : {url[:100]}")
    ct = ""
    for h in req.get("headers", []):
        if h.get("name", "").lower() == "content-type":
            ct = h.get("value", "")
    add(f"   3. Content-Type : {ct or '(未设置)'}")
    if kv:
        add(f"   4. Body 字段（{len(kv)} 个）:")
        for k in list(kv)[:12]:
            add(f"        {k} = {mask(kv[k], 10)}")
    add("   5. 必带 Header : Referer / Origin / User-Agent（缺了常返 403）")
    if creds or set_cookies:
        add("   6. 成功后把 token 存进环境变量：")
        add("        pm.environment.set(\"token\", pm.response.json().data.token);")
    add("\n   最省事的做法：Postman → Import → 选这个 HAR → 自动生成集合 → 改参数再发")

    report = "\n".join(lines)
    print(report)

    if "--md" in sys.argv:
        md_path = os.path.join(os.path.dirname(os.path.abspath(path)), "login-chain-report.md")
        with open(md_path, "w", encoding="utf-8") as f:
            f.write("# 登录链路自动分析报告\n\n```\n" + report + "\n```\n")
        print(f"\n✅ 已写出 {md_path}")


if __name__ == "__main__":
    main()
