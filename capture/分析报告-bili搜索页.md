# 抓包分析：B 站搜索页（search.bilibili.com）

> 执行卡：[`02-学习内容/W4/30-W4Day6-抓包工具与原理.md`](../../../project_Job-Hunt_20251108_v1.0/02-学习内容/W4/30-W4Day6-抓包工具与原理.md) 第 6 节模板
> 原始 HAR：`search.bilibili.com.har`（33 MB，未入库；本文件是分析结果）

## 环境

| 项 | 值 |
|---|---|
| 工具 | Chrome DevTools（WebInspector 537.36） |
| 浏览器 | Chrome 158 |
| 页面 | `https://search.bilibili.com/all?keyword=软件测试` |
| 时间 | 2026-12-01 15:39 - 15:53（期间刷新了 3 次） |
| 抓包设置 | Preserve log ✅ / Disable cache ✅ |

## 概览

| 指标 | 数值 |
|---|---|
| 请求总数 | **563** |
| 域名数 | 11 |
| 传输总量 | 10.9 MB（HAR 文件 33 MB，含 base64 膨胀） |
| 页面加载 | Finish 8.4 min（因为挂着 DevTools 开着记录） |

### 按域名分布（关键发现）

| 域名 | 请求数 | 类型 | 说明 |
|---|---|---|---|
| `s1.hdslb.com` | **213** | 静态资源 CDN | JS / CSS |
| `i0.hdslb.com` | **211** | 图片 CDN | 封面图、头像 |
| `data.bilibili.com` | **50** | **埋点** | `/v2/log/web`、`/log/web` |
| `api.bilibili.com` | **37** | **业务接口** | 导航、推荐等 |
| `security.bilibili.com` | 24 | 风控/安全 | 设备指纹、验证 |
| `archive.biliimg.com` | 12 | 图片 CDN | 归档图 |
| `manga.bilibili.com` | 6 | 业务（漫画推荐） | Twirp 协议 |
| `search.bilibili.com` | **3** | **页面文档（SSR）** | 搜索结果本体 |
| 其他 | 7 | — | — |

> ⭐ **真实构成**：563 个请求里，**424 个是静态资源**（图片+JS/CSS）、**50 个是埋点**、**37 个是业务接口**、**只有 3 个是页面文档**（因为刷新了 3 次）。
> 真正承载搜索结果的，是那 3 个 330 kB 的 HTML —— 不是任何接口。

## 链路（截取关键部分，完整 563 条在 HAR 里）

| # | 方法 | 路径 | 状态 | 作用 |
|---|---|---|---|---|
| 1 | POST | `data.bilibili.com/v2/log/web?content_type=pbrequest&logid=021436` | 200 | 埋点（曝光上报，protobuf 编码） |
| 2-5 | POST | `data.bilibili.com/log/web?0000161796110762...` | 200 | 埋点（点击/曝光，带时间戳） |
| 6 | GET | `s1.hdslb.com/.../event.cnf` | 200 | 埋点事件配置（哪些事件、上报频率上限） |
| 12 | GET | `search.bilibili.com/all?keyword=软件测试` | 200 | **353.7 kB 的 HTML，搜索结果全在这里** |
| 13 | GET | `api.bilibili.com/x/pc/game/nav/info?web_location=333.337` | 200 | 业务接口（游戏导航） |
| 14 | OPTIONS | `manga.bilibili.com/twirp/comic.v1.Comic/Recommend` | 0 | **CORS 预检**（跨域正式请求前的探测） |

## 关键发现

### 1. 搜索结果是 SSR，不在任何接口里

三条 `search.bilibili.com/all?keyword=软件测试` 响应各 **330-353 kB**，解码后 "软件测试" 出现 **332 次** —— 与浏览器 Ctrl+F 的命中数完全一致。

> 结论：**B 站搜索页是服务端渲染**，数据直接写在 HTML 里。所以在 Fetch/XHR 里永远找不到"搜索结果接口"。

### 2. 埋点只占 50/563（8.9%），大头是静态资源

一开始我凭印象以为"一页几百个请求、大部分是埋点"，实测数据推翻了：

```
静态资源（s1 + i0 + archive）: 436 个  = 77%
埋点（data）                  : 50 个  = 8.9%
业务接口（api + manga）        : 43 个  = 7.6%
页面文档（search）             :  3 个  = 0.5%
```

> 教训：**"感觉"不能当数据**。要看数字就得导 HAR 统计。

### 3. 埋点请求的三个特征全部验证

| 特征 | 实测 |
|---|---|
| 体积小 | 响应体 **2 字节**（就是个 "ok"） |
| 响应空 | `200` 但 content-length 为 2 |
| 参数含事件标识 | `logid=021436`、`content_type=pbrequest`、body 里 `333.337.top_right_bar_window.all.show` |

### 4. 出现 OPTIONS 请求 = CORS 预检

`manga.bilibili.com` 那条 `OPTIONS ... /twirp/comic.v1.Comic/Recommend` 状态码 0、耗时 376 ms。

> 跨域请求前浏览器会先发 OPTIONS 问服务器"允不允许"，这就是 **CORS 预检（preflight）**。
> 对应 Day1 学的 `Access-Control-*` 响应头。**测试时如果只看到 OPTIONS 没看到正式请求，说明预检失败。**

### 5. 慢请求都是页面文档

Top 5 慢请求里前 3 条都是 `search.bilibili.com/all?keyword=...`（727 / 691 / 665 ms），因为 HTML 有 330 kB 且是 SSR（服务端要查数据再渲染）。

> 优化方向：CDN 缓存、减少首屏数据量、骨架屏。这是**性能测试**的切入点。

### 6. 安全体检：无明文密码（不是登录场景）

`✅ 未在请求体中发现明文 password/pwd 字段` —— 因为搜的是公开页面，没有登录。

> 这条检查要留给 Day7 的登录场景：**登录接口的密码字段是明文还是密文**，对应 W3 占位用例 TC-LOGIN-W4-01。

## 附件

- `search.bilibili.com.har`（33 MB，本地保留，不入库）
- `har_analyzer.py`（分析脚本）

## 面试能用的说法

> "我抓过 B 站搜索页，563 个请求。有意思的是**真正承载搜索结果的不是任何接口，而是那个 330 KB 的 HTML**——它是服务端渲染，数据直接写在页面里。所以想找'搜索接口'会找不到，得去 Doc 里看响应体。
>
> 另外这 563 个请求里，436 个是静态资源、50 个是埋点、43 个才是业务接口。埋点的特征很明显：请求体积小、响应就 2 个字节、参数里带 `logid` 和事件名。"
