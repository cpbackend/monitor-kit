# MonitorKit

[![tests](https://github.com/cpbackend/monitor-kit/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/cpbackend/monitor-kit/actions/workflows/tests.yml)

**配置驱动的网页 / API 监控 → 变化检测 → 多渠道告警。**

给「价格监控、库存提醒、竞品上新、关键词出现、招聘/公告更新」这类重复检查做自动化：
不用改代码，写一份 JSON 配置就能跑；状态存 SQLite，不会重复轰炸；密钥只从环境变量读取。

> 这是一个可运行的作品集项目。`demo/` 内置离线演示服务器，不联网也能完整跑通。
>
> 需要现成的监控 / 自动化小工具？服务范围与价格：<https://cpbackend.github.io/>

![demo preview](docs/preview.png)

## 能做什么

| 场景 | 监控对象 | 规则 |
|---|---|---|
| 价格 / 库存 | JSON 接口、商品页 | 涨跌百分比、数值阈值 |
| 竞品 / 新上架 | 列表页、搜索接口 | 出现新条目 |
| 关键词 / 公告 | 页面文本、公告栏 | 关键词出现或消失 |
| 接口字段变化 | 任意公开 JSON | 任意变动、正则命中 |

支持三种提取方式：`http_json`（点路径）、`http_html`（CSS 选择器）、`http_regex`（正则）。
支持四种通知出口：控制台、JSONL 文件、SMTP 邮件、Webhook（Telegram / Slack / 钉钉 / 飞书）。

## 60 秒跑起来（离线）

```bash
git clone https://github.com/cpbackend/monitor-kit.git
cd monitor-kit

python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
# source .venv/bin/activate

pip install -r requirements.txt
python demo/run_demo.py
```

预期输出：第一轮建立基线，第二轮检测到 3 个变化（价格涨 4%、目录新增 1 项、页面关键词消失），
并写入 `logs/alerts.jsonl`。整个过程只访问 `127.0.0.1`。

## 用真实站点

```bash
# 先看抓到的值，不告警、不写状态
python monitor.py test  --config demos/btc-price.json

# 跑一轮：检测变化、发通知、存状态
python monitor.py run   --config demos/btc-price.json

# 常驻，每 5 分钟一轮
python monitor.py loop  --config demos/btc-price.json --interval 300
```

仓库自带三个真实数据源示例：

- `demos/btc-price.json`：Binance 现货价格，涨跌超过 0.5% 告警（直连可用）。
- `demos/hn-new-stories.json`：Hacker News 热榜出现新条目时告警。
- `demos/python-jobs.json`：Python 官方招聘页出现新职位时告警。

先用 `test` 调通，再交给计划任务。`run` 至少跑两次才会触发「相对上次」的规则。

## 配置长什么样

```json
{
  "settings": {
    "user_agent": "MonitorKit/1.0 (+https://github.com/cpbackend/monitor-kit)",
    "min_host_interval_sec": 1.0,
    "respect_robots": true,
    "timeout_sec": 15,
    "retries": 2,
    "proxy": null
  },
  "channels": { "console": true, "file": true },
  "monitors": [
    {
      "name": "btc_price",
      "title": "BTC/USDT",
      "type": "http_json",
      "url": "https://data-api.binance.vision/api/v3/ticker/price?symbol=BTCUSDT",
      "extract": { "path": "price" },
      "rule": {
        "kind": "pct_change",
        "threshold": 0.5,
        "direction": "any",
        "alert_on_first_run": true
      }
    }
  ]
}
```

规则类型：

| `rule.kind` | 触发条件 | 关键参数 |
|---|---|---|
| `change` | 值发生变化 | — |
| `pct_change` | 相对上次涨跌幅超阈值 | `threshold`、`direction` |
| `threshold` | 数值比较 | `op`、`value` |
| `contains` | 关键词出现 / 消失 | `keyword`、`occurrence` |
| `regex` | 正则命中 / 消失 | `pattern`、`occurrence` |
| `new_items` | 列表里出现新条目 | `alert_on_first_run` |

完整字段见 [`config.example.json`](config.example.json)，逐项说明见 [`docs/configuration.md`](docs/configuration.md)。

## 邮件 / Webhook

邮件密码不写配置文件，只读环境变量：

```bash
export MONITOR_SMTP_PASS="邮箱授权码"   # Windows: $env:MONITOR_SMTP_PASS = "..."
```

Webhook 收到：

```json
{
  "monitor": "btc_price",
  "alert": true,
  "reason": "100.0 -> 104.0 (+4.00%) threshold 0.5%",
  "current": "104.0"
}
```

Telegram 示例：把 bot token 放在环境变量里，配置中只写 `https://api.telegram.org/bot<TOKEN>/sendMessage`
时也不要提交到仓库——推荐用一层自己的转发服务，避免 token 进入配置文件。

## 部署

Windows 计划任务（隐藏窗口，不开控制台）：

```powershell
powershell -ExecutionPolicy Bypass -File scripts\install_task.ps1 `
  -WorkDir "C:\path\to\monitor-kit" `
  -IntervalMinutes 5
```

Linux / macOS 用 cron：

```cron
*/5 * * * * cd /path/to/monitor-kit && .venv/bin/python monitor.py run >> logs/cron.log 2>&1
```

长期运行也可以 `python monitor.py loop --interval 300`，用 systemd / supervisor 托管。

## 设计取舍

- **礼貌优先**：默认识别 UA、按域名限速、读取 `robots.txt` 的 `Crawl-delay`，429 自动重试。
- **状态去重**：SQLite 记录上次值，只有规则命中才告警，避免每轮重复推送。
- **配置与密钥分离**：密码只从环境变量读；`.env`、`state.db`、`logs/` 都在 `.gitignore` 里。
- **失败不炸**：单个监控项异常只记日志，不影响其他项；HTTP 失败按指数退避重试。
- **依赖少**：`requests` + `beautifulsoup4` + `lxml`，没有数据库服务、没有消息队列。

## 测试

```bash
python -m unittest discover -s tests -v
```

覆盖规则判定、JSON/HTML/正则提取、配置校验，以及本地 HTTP 服务器的端到端告警流程。

## 合规边界

只用于**公开数据**和**获得授权**的页面：

- 遵守目标站 `robots.txt` 与服务条款，默认限速。
- 不绕过登录、付费墙、验证码、反爬机制。
- 不采集个人隐私数据；不转售抓取到的原始数据库。
- 交付脚本 / 分析结果，数据来源合法性由使用方确认。

## 定制

需要「多站监控 + 邮件/企微通知 + 定时报表」这类小项目，可以按
[`docs/service.md`](docs/service.md) 的方式联系。仓库里的 `demo/` 就是最小可交付样例。

## License

MIT，见 [LICENSE](LICENSE)。
