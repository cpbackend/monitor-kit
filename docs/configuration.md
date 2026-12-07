# 配置说明

所有监控项都放在一份 JSON 里。`monitor.py` 只依赖 `settings`、`channels`、`monitors` 三段。

## `settings`

| 字段 | 默认 | 说明 |
|---|---|---|
| `user_agent` | `MonitorKit/1.0 ...` | 建议写清用途和联系方式，方便对方站识别 |
| `min_host_interval_sec` | `1.0` | 同一域名两次请求的最小间隔；对方 `Crawl-delay` 更大时自动放大 |
| `respect_robots` | `true` | 是否读取并遵守 `robots.txt`；不建议关闭 |
| `timeout_sec` | `15` | 单次请求超时 |
| `retries` | `2` | 失败重试次数（指数退避：1s、2s） |
| `proxy` | `null` | 可选代理，例如 `http://127.0.0.1:7890`；只对需要代理的站点开 |

## `channels`

```json
{
  "console": true,
  "file": true,
  "email": {
    "enabled": false,
    "smtp_host": "smtp.example.com",
    "smtp_port": 465,
    "use_ssl": true,
    "username": "you@example.com",
    "password_env": "MONITOR_SMTP_PASS",
    "from": "you@example.com",
    "to": ["you@example.com"]
  },
  "webhook": {
    "enabled": false,
    "url": "https://example.com/hook",
    "headers": { "Authorization": "Bearer <从环境变量注入>" }
  }
}
```

- `console`：打印到终端。
- `file`：追加到 `logs/alerts.jsonl`，每行一个 JSON。
- `email`：密码只从 `password_env` 指定的环境变量读取；配置文件里不要写密码。
- `webhook`：POST JSON `{monitor, alert, reason, current}`。

## `monitors[]`

公共字段：

| 字段 | 必填 | 说明 |
|---|---|---|
| `name` | 是 | 唯一标识，同时作为状态键；改名会丢历史基线 |
| `title` | 否 | 通知里展示的可读名称 |
| `type` | 是 | `http_json` / `http_html` / `http_regex` |
| `url` | 是 | 公开可访问的地址 |
| `extract` | 是 | 提取规则，见下 |
| `rule` | 否 | 判定规则，缺省为 `change` |
| `enabled` | 否 | 默认 `true`；临时停用设为 `false` |
| `unit` | 否 | 仅展示用（如 `USDT`、`元`） |
| `value_type` | 否 | 提示值类型，当前不强制转换 |

### 提取

**JSON 点路径**

```json
{ "type": "http_json", "extract": { "path": "data.items[0].price" } }
```

`path` 为空时返回整个 JSON（适合 `new_items`）。

如果 `path` 返回的是对象数组，可用 `pluck` 取其中一个字段，避免把整个对象塞进告警：

```json
{ "type": "http_json", "extract": { "path": "hits", "pluck": "title" } }
```

**HTML CSS 选择器**

```json
{ "type": "http_html", "extract": { "selector": "h1" } }
{ "type": "http_html", "extract": { "selector": "ul li a", "attr": "href", "many": true } }
```

- `attr`：取属性而不是文本。
- `many`：返回数组；配合 `new_items` 使用。
- 选择器没有匹配会报错，先用 `test` 调。

**正则**

```json
{ "type": "http_regex", "extract": { "regex": "库存[:：]\\s*(\\d+)" } }
```

有捕获组时取第 1 组，否则取整个匹配；`many: true` 返回全部匹配。

### 规则

#### `change`

值变了就告警。第一次只建基线。

```json
{ "kind": "change" }
```

#### `pct_change`

```json
{ "kind": "pct_change", "threshold": 1.0, "direction": "any", "alert_on_first_run": false }
```

- `threshold`：百分比，`1.0` 表示 1%。
- `direction`：`any` / `up` / `down`。
- `alert_on_first_run`：首次是否推当前值（适合「先告诉我现在多少」）。

#### `threshold`

```json
{ "kind": "threshold", "op": "<=", "value": 5 }
```

`op` 支持 `>=`、`<=`、`>`、`<`、`==`、`!=`。每次命中都会告警，适合库存低于阈值。

#### `contains`

```json
{ "kind": "contains", "keyword": "补货", "occurrence": "appear" }
```

`occurrence`：`appear`（出现时）或 `disappear`（消失时）。

#### `regex`

```json
{ "kind": "regex", "pattern": "已售罄", "occurrence": "appear" }
```

和 `contains` 类似，只是用正则匹配文本。

#### `new_items`

```json
{ "kind": "new_items", "alert_on_first_run": false }
```

把当前值和上次的数组比较，出现新元素就告警。适合热榜、职位、公告、商品列表。
`extract` 必须返回数组（`many: true` 或 JSON 数组）。

## 状态与去重

状态在 `state.db`：

- `monitor_state`：每个监控项上次的值和时间。
- `alerts`：告警历史，方便审计。

想重新建立基线，删掉对应 `name` 的状态或整个 `state.db`。不同配置可以共用状态库，
只要 `name` 不冲突；也可以 `--state` 指定独立库：

```bash
python monitor.py run --config demos/btc-price.json --state state.btc.db
```

## 调试顺序

1. `test`：只抓取并打印值，不写状态、不告警。
2. 确认选择器/路径/正则正确。
3. `run` 两次：第一次基线，第二次才可能触发「相对上次」的规则。
4. 看 `logs/alerts.jsonl` 和 `state.db`。
5. 再挂计划任务。
