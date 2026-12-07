# 架构与取舍

```mermaid
flowchart LR
    A[config.json] --> B[monitor.py CLI]
    B --> C[PoliteClient]
    C -->|robots.txt / 限速 / 重试| D[目标站点]
    C --> E[Extractor]
    E -->|JSON / CSS / Regex| F[Rule engine]
    F -->|命中| G[Notifier]
    G --> H[Console]
    G --> I[logs/alerts.jsonl]
    G --> J[SMTP]
    G --> K[Webhook]
    F -->|每次| L[(SQLite state.db)]
    L -->|上次值| F
```

## 为什么是配置驱动

接这类小单，80% 的工作是「换站点、换选择器、换阈值」，不是写新逻辑。
把差异收敛到 JSON，交付时只改配置，客户也能自己调阈值。

代码分层：

| 层 | 文件 | 职责 |
|---|---|---|
| 入口 | `monitor.py` | 参数解析、单轮/循环、日志 |
| 抓取 | `kit/http.py` | UA、按域名限速、robots、429/网络重试、可选代理 |
| 提取 | `kit/extract.py` | 点路径、CSS、正则 |
| 判定 | `kit/rules.py` | 六种规则，纯函数，易测试 |
| 状态 | `kit/state.py` | SQLite 上次值与告警历史 |
| 通知 | `kit/notify.py` | 控制台、JSONL、SMTP、Webhook |

## 关键决定

**1. 直连优先，代理按需**
默认 `trust_env = False`，不继承系统代理，避免本机代理配置把国内站点也绕出去；
需要代理的站点在 `settings.proxy` 单独开。

**2. 限速按域名，而不是全局**
不同站点互不影响；同一域名的请求串行并等待 `Crawl-delay`。
对 429 先退避重试，不硬闯。

**3. 状态与告警分离**
`set_state` 每轮都写，`record` 只在告警时写。这样「值变了但没到阈值」也能作为下次比较的基线，
不会因为阈值没触发而一直拿旧值比较。

**4. 单点失败不影响整体**
每个监控项包在 `try/except` 里，一个选择器失效只记 `ERROR`，其余项继续跑。

**5. 密钥不落盘**
SMTP 密码从环境变量读；Webhook token 建议放自己的转发层。
仓库里只有占位符，`.env`、`state.db`、`logs/` 都在 `.gitignore`。

## 已知边界

- 不做 JS 渲染页面（需要浏览器内核；这类需求应换 Playwright，不在本项目范围）。
- 不做登录、验证码、付费墙、反爬绕过。
- 不做分布式调度；单机 Windows 计划任务 / cron 足够覆盖小客户。
- `change` 对浮点数可能因末位抖动反复告警，价格类建议用 `pct_change`。
- 站点改版会导致选择器失效，需要维护；订阅服务本质上卖的是「持续维护」。

## 扩展点

- 新通知渠道：在 `kit/notify.py` 的 `send()` 里加一个分支。
- 新提取方式：在 `kit/extract.py` 加类型，并在 `docs/configuration.md` 补文档。
- 新规则：`kit/rules.py` 是纯函数，加分支 + 单测即可。
- 多实例：用 `--state` 给不同客户/配置分开状态库。
