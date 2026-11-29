"""day16_practice.py —— W4 Day4：HTTPS 与证书本地靶场

对应执行卡: find-job/02-学习内容/W4/27-W4Day4-HTTPS与证书基础.md 第 5 节
运行: python day16_practice.py
覆盖: TLS 版本/套件、证书字段、域名不匹配拦截、自签证书被拒、HTTP 明文 vs HTTPS
产出: 控制台报告 + tls_cert_drill.txt
说明: 第 1-3 步需要联网（访问公开站点），第 4-5 步纯本地
"""

import json
import os
import shutil
import socket
import ssl
import subprocess
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import requests
import urllib3

sys.stdout.reconfigure(encoding="utf-8")
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

HOSTS = ["www.qq.com", "www.taobao.com", "www.baidu.com", "www.bing.com"]
PORT_HTTP = 8770
PORT_HTTPS = 8771


# ══════════════════════════════════════════════════════
# 本地服务：普通 HTTP + TLS HTTPS，共用同一个 handler
# ══════════════════════════════════════════════════════
class QuietServer(ThreadingHTTPServer):
    daemon_threads = True

    def handle_error(self, request, client_address):
        pass  # 明文打到 TLS 端口时会抛 SSLError，这里静默


class CaptureHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    captured = []          # [(requestline, headers_text, body_bytes)]
    tls_version = None

    def log_message(self, *args):
        pass

    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0) or 0)
        body = self.rfile.read(n) if n else b""
        proto = self.connection.version() if hasattr(self.connection, "version") else "HTTP"
        CaptureHandler.captured.append({
            "line": self.requestline,
            "headers": dict(self.headers),
            "body": body.decode("utf-8", "replace"),
            "tls": proto if isinstance(proto, str) else None,
        })
        payload = b"ok"
        self.send_response(200)
        self.send_header("Content-Type", "text/plain")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    do_GET = do_POST


class TLSServer(QuietServer):
    def __init__(self, addr, handler, ctx):
        self.ctx = ctx
        super().__init__(addr, handler)

    def get_request(self):
        sock, addr = self.socket.accept()
        return self.ctx.wrap_socket(sock, server_side=True), addr


# ══════════════════════════════════════════════════════
# 自签证书：用 openssl 现场生成（带 SAN，否则连 localhost 都会失败）
# ══════════════════════════════════════════════════════
def find_openssl():
    for cand in (shutil.which("openssl"),
                 r"C:\Program Files\Git\usr\bin\openssl.exe",
                 r"C:\Program Files\Git\mingw64\bin\openssl.exe"):
        if cand and os.path.exists(cand):
            return cand
    return None


def make_self_signed(workdir):
    openssl = find_openssl()
    if not openssl:
        return None, None, "未找到 openssl"
    cert = os.path.join(workdir, "cert.pem")
    key = os.path.join(workdir, "key.pem")
    cmd = [
        openssl, "req", "-x509", "-newkey", "rsa:2048", "-nodes",
        "-keyout", key, "-out", cert, "-days", "30",
        "-subj", "/CN=localhost/O=JobHunt Drill",
        "-addext", "subjectAltName=DNS:localhost,IP:127.0.0.1",
    ]
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    if p.returncode != 0:
        return None, None, f"openssl 生成失败: {p.stderr.strip()[:200]}"
    return cert, key, None


def fmt_cert(cert: dict) -> dict:
    """把 getpeercert() 的嵌套元组压成可读结构"""
    def flat(seq):
        out = {}
        for item in seq or ():
            for k, v in item:
                out.setdefault(k, []).append(v)
        return {k: (v[0] if len(v) == 1 else v) for k, v in out.items()}

    return {
        "subject": flat(cert.get("subject")),
        "issuer": flat(cert.get("issuer")),
        "valid_from": cert.get("notBefore"),
        "valid_to": cert.get("notAfter"),
        "SAN": [f"{k}:{v}" for k, v in cert.get("subjectAltName", ())][:8],
        "SAN_count": len(cert.get("subjectAltName", ())),
    }


def main():
    out = []
    add = out.append
    add("=" * 90)
    add("HTTPS 与证书靶场 —— W4 Day4")
    add("=" * 90)

    # ══ 第 1 步：TLS 连接信息 ══
    add("\n【第 1 步】连一个真实站点，看 TLS 版本和加密套件")
    add("-" * 90)
    host, peer = None, None
    for h in HOSTS:
        try:
            sock = socket.create_connection((h, 443), timeout=10)
            ctx = ssl.create_default_context()
            peer = ctx.wrap_socket(sock, server_hostname=h)
            host = h
            break
        except Exception as e:
            add(f"   {h} 连接失败: {type(e).__name__}")
    if not peer:
        add("   ❌ 所有候选站点都连不上：第 1-3 步跳过（4-5 步是纯本地，仍可做）")
    else:
        add(f"   目标: {host}:443")
        add(f"   TLS 版本     : {peer.version()}")
        add(f"   加密套件     : {peer.cipher()[0]}")
        add(f"   套件协议版本 : {peer.cipher()[1]}")
        if peer.version() == "TLSv1.3":
            add("   观察：这是现代配置——TLSv1.3 把握手压到 1 个往返，且废掉了 RSA 密钥交换等老算法；")
            add("         套件名带 GCM/CHACHA20 表示是 AEAD 加密（同时保证机密性和完整性）")
        else:
            add(f"   观察：该站点仍是 {peer.version()}（不少国内站点如此）。TLS1.3 需服务器主动升级，")
            add("         不是客户端单方面能决定的。套件名带 GCM 表示 AEAD 加密（机密性 + 完整性）")

    # ══ 第 2 步：解剖证书 ══
    add("\n【第 2 步】证书里装了什么（Subject / Issuer / 有效期 / SAN）")
    add("-" * 90)
    if peer:
        info = fmt_cert(peer.getpeercert())
        add(f"   Subject    : {info['subject']}")
        add(f"   Issuer     : {info['issuer']}")
        add(f"   生效时间   : {info['valid_from']}")
        add(f"   过期时间   : {info['valid_to']}")
        try:
            left = (ssl.cert_time_to_seconds(info["valid_to"]) - time.time()) / 86400
            add(f"   剩余天数   : {left:.0f} 天")
        except Exception:
            pass
        add(f"   SAN（前8条，共 {info['SAN_count']} 条）: {info['SAN']}")
        add("   观察：证书 = 公钥 + 域名(SAN) + 有效期 + CA 签名。")
        add("         SAN 里列了哪些域名，这张证书就只能用于这些域名——域名不匹配就报错")

    # ══ 第 3 步：域名不匹配 ══
    add("\n【第 3 步】用错误域名去连 → 证书校验拦截（钓鱼被挡住的原理）")
    add("-" * 90)
    if host:
        try:
            s2 = socket.create_connection((host, 443), timeout=10)
            ctx2 = ssl.create_default_context()
            ctx2.wrap_socket(s2, server_hostname="evil-bank.example.com")
            add("   ⚠️ 居然连上了——说明没有做主机名校验（异常）")
        except ssl.SSLCertVerificationError as e:
            add(f"   连接 {host}:443 但声称自己是 evil-bank.example.com")
            add(f"   ❌ 校验失败：{e.verify_message}")
            add(f"      错误码: {e.verify_code}")
            add("   观察：服务器返回的是真证书，但 SAN 里没有 evil-bank.example.com")
            add("         → 客户端判定'你不是我要找的那家'。这就是证书挡住钓鱼的机制")
        except Exception as e:
            add(f"   其他错误: {type(e).__name__}: {e}")

    # ══ 第 4 步：自签证书 ══
    add("\n【第 4 步】自签证书：能加密，但客户端不认（加密 ≠ 认证）")
    add("-" * 90)
    # 证书临时目录：优先系统 temp，不可用时回退到脚本同目录（某些环境下 Temp 不可写）
    try:
        workdir = tempfile.mkdtemp(prefix="tls_drill_")
    except Exception:
        workdir = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".tls_drill_tmp")
        os.makedirs(workdir, exist_ok=True)
    cert_path, key_path, err = make_self_signed(workdir)
    tls_srv = None
    if err:
        add(f"   跳过：{err}")
    else:
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(cert_path, key_path)
        tls_srv = TLSServer(("127.0.0.1", PORT_HTTPS), CaptureHandler, ctx)
        threading.Thread(target=tls_srv.serve_forever, daemon=True).start()
        time.sleep(0.3)
        url = f"https://127.0.0.1:{PORT_HTTPS}/"
        add(f"   已生成自签证书并起 HTTPS 服务: {url}")
        add(f"   证书 Subject: CN=localhost, SAN=DNS:localhost,IP:127.0.0.1")

        try:
            requests.get(url, timeout=5, verify=True)
            add("   verify=True  → 居然成功（异常，自签本应被拒）")
        except requests.exceptions.SSLError as e:
            raw = str(e)
            low = raw.lower()
            if "self-signed" in low or "self signed" in low:
                reason = "certificate verify failed: self-signed certificate"
            elif "unable to get local issuer" in low:
                reason = "certificate verify failed: unable to get local issuer certificate"
            else:
                reason = raw.split("\n")[0][:100]
            add(f"   verify=True  → ❌ 被拒: {reason}")
            add("      （这条报错就是内网自签环境最常见的字符串，抄进 daily）")

        r = requests.get(url, timeout=5, verify=False)
        add(f"   verify=False → {r.status_code} 成功拿到响应")
        add("   观察：数据确实被加密了（能通信），但客户端无法确认'对面是谁'。")
        add("         自签证书任何人几分钟就能生成一张写着银行域名的 → 所以浏览器必须拒")

    # ══ 第 5 步：HTTP 明文 vs HTTPS ══
    add("\n【第 5 步】同一份密码：HTTP 明文裸奔 vs HTTPS 端口拒绝明文")
    add("-" * 90)
    plain_srv = QuietServer(("127.0.0.1", PORT_HTTP), CaptureHandler)
    threading.Thread(target=plain_srv.serve_forever, daemon=True).start()
    time.sleep(0.3)

    body = b"user=admin&pwd=Passw0rd2026"
    req = (b"POST /login HTTP/1.1\r\n"
           b"Host: 127.0.0.1\r\n"
           b"Content-Type: application/x-www-form-urlencoded\r\n"
           b"Content-Length: " + str(len(body)).encode() + b"\r\n\r\n" + body)

    # 5a：明文 HTTP
    CaptureHandler.captured.clear()
    s = socket.create_connection(("127.0.0.1", PORT_HTTP), timeout=5)
    s.sendall(req)
    s.recv(4096)
    s.close()
    time.sleep(0.2)
    if CaptureHandler.captured:
        cap = CaptureHandler.captured[-1]
        add("   ① 发往 HTTP 端口（8770），服务端在 socket 层收到的原始内容：")
        add(f"      {cap['line']}")
        add(f"      body = {cap['body']}")
        add("      ⚠️ 密码明文可见。中间人、同 WiFi 的人、运营商日志都能读到")

    # 5b：同样字节打 TLS 端口
    add("\n   ② 把同样的明文字节直接发往 HTTPS 端口（8771）：")
    try:
        s = socket.create_connection(("127.0.0.1", PORT_HTTPS), timeout=5)
        s.sendall(req)
        s.settimeout(3)
        data = s.recv(4096)
        s.close()
        if not data:
            add("      连接被关闭，服务端拒绝了这段明文（TLS 端口只认 TLS 记录）")
        else:
            add(f"      收到 {len(data)} 字节非预期响应（服务端在等 TLS 握手）")
    except Exception as e:
        add(f"      {type(e).__name__}: 连接被拒绝或中断")
    add("      观察：HTTPS 端口不会处理明文 HTTP。真实网络上，你看到的是 TLS 记录（二进制）")
    add("            ——这就是为什么抓包工具解不开 HTTPS，除非它自己当中间人装根证书")

    # ══ 第 6 步：结论 ══
    add("\n【第 6 步】三条结论 + 证书校验失败五原因")
    add("-" * 90)
    add("   ① HTTPS = HTTP + TLS：HTTP 层完全不变，报文被塞进加密管道")
    add("   ② 混合加密：非对称只用来安全递会话密钥，之后全程对称（快）")
    add("   ③ 证书解决'公钥属于谁'：CA 签名 + SAN + 有效期，缺一不可")
    add("")
    add("   证书校验失败五原因（测试清单）：")
    add("   - 证书过期        certificate has expired")
    add("   - 域名不匹配      hostname mismatch / no alternative certificate subject name")
    add("   - 自签名/不受信   self signed certificate / unable to get local issuer")
    add("   - 证书链不完整    unable to get local issuer certificate（浏览器可能正常，App/curl 会挂）")
    add("   - 系统时间错误    certificate is not yet valid")

    # ── 收尾 ──
    plain_srv.shutdown()
    plain_srv.server_close()
    if tls_srv:
        tls_srv.shutdown()
        tls_srv.server_close()
    shutil.rmtree(workdir, ignore_errors=True)
    if peer:
        peer.close()

    report = "\n".join(out)
    print(report)
    with open("tls_cert_drill.txt", "w", encoding="utf-8") as f:
        f.write(report + "\n")
    print("\n✅ 已存档到 tls_cert_drill.txt（临时证书已清理）")


if __name__ == "__main__":
    main()
