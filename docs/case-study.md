# 案例：3 个监控项，一次交付

> 这是一个**可复现的技术案例**，用本地 demo 数据演示完整链路，不代表真实客户营收数据。
> 真实项目只需要把 `demo/demo-config.json` 里的 URL 和选择器换掉。

## 场景

一个做小商品的卖家每天要手动刷新：

1. 自己商品的**价格**有没有被平台改；
2. 竞品店铺有没有**上新**；
3. 主推款页面是不是**缺货**。

每天 3 次 × 6 个页面 ≈ 20 分钟，忙起来就漏。漏一次缺货，可能损失当天订单。

## 方案

用 MonitorKit 配三个监控项，5 分钟跑一轮，变化推到邮件/企微：

| 监控项 | 数据 | 规则 | 通知 |
|---|---|---|---|
| `demo_price` | 商品价格 JSON | 涨跌超过 1% | 邮件 + 文件 |
| `demo_catalog` | 竞品 SKU 列表 | 出现新 SKU | 邮件 + 文件 |
| `demo_page` | 库存状态文本 | 「in stock」消失 | 邮件 + 文件 |

实际配置见 [`demo/demo-config.json`](../demo/demo-config.json)。客户侧只需要一台常开的 Windows 电脑，
或者一台 1 核 1G 的云服务器。

## 实际运行输出

```text
==================================================================
MonitorKit offline demo
local server : http://127.0.0.1:14213
config       : demo/demo-config.json
==================================================================

--- pass 1: build baseline ---
2026-12-07 14:36:11 ok    demo_price     value=100.0  baseline 100.0
2026-12-07 14:36:11 ok    demo_catalog   value=['SKU-100', 'SKU-101']  baseline 2 items
2026-12-07 14:36:11 ok    demo_page      value=in stock  keyword 'in stock' present
alerts: 0 (expected 0)

--- pass 2: values changed ---
2026-12-07 14:36:11 ALERT demo_price     value=104.0  100.0 -> 104.0 (+4.00%) threshold 1.0%
2026-12-07 14:36:11 ALERT demo_catalog   value=['SKU-100', 'SKU-101', 'SKU-102']  new 1 item(s): SKU-102
2026-12-07 14:36:11 ALERT demo_page      value=sold out  keyword 'in stock' absent
alerts: 3 (expected 3)

--- stored alerts (3) ---
  demo_price     100.0 -> 104.0 (+4.00%) threshold 1.0%
  demo_catalog   new 1 item(s): SKU-102
  demo_page      keyword 'in stock' absent

PASS
```

复现：

```bash
pip install -r requirements.txt
python demo/run_demo.py
```

## 交付物

- `config.json`：客户自己的监控项（URL、选择器、阈值）。
- 计划任务 / cron：每 5 分钟跑一次，隐藏窗口。
- 通知通道：邮件或 Webhook（企微/钉钉/Telegram）。
- 一页说明：怎么改阈值、怎么看日志、坏了找谁。
- 7–14 天免费维护：站点改版导致选择器失效时修一次。

## 价值核算（保守）

- 人工：每天 20 分钟 → 每周约 1.5 小时。
- 按 50 元/小时的机会成本，约 75 元/周，一个月 300 元。
- 交付价 399–699 元 + 99–199 元/月维护，对客户是「少漏一单就回本」的逻辑。

这不是暴利生意，优势是**可复制、可复购、交付轻**：同一套代码换配置就能接下一单。

## 这个案例不证明什么

- 不证明有真实客户或真实营收；
- 不证明能绕过反爬/登录/验证码（本项目明确不做）；
- 不证明策略/选品能力，只证明「监控 → 判定 → 通知」这条工程链路可用。

## 可复用点

- 价格/库存 → `pct_change` + `threshold`
- 竞品上新/公告 → `new_items`
- 关键词/状态变化 → `contains` / `regex`
- 交付给非技术客户 → 计划任务 + JSONL 日志 + 邮件，排障成本最低
