# 示例配置

三个配置都能直接跑，先 `test` 看值，再用 `run` 建立基线：

```bash
python monitor.py test --config demos/btc-price.json
python monitor.py run  --config demos/btc-price.json
python monitor.py run  --config demos/btc-price.json
```

| 文件 | 数据源 | 规则 | 说明 |
|---|---|---|---|
| `btc-price.json` | Binance `data-api.binance.vision` | 涨跌 ±0.5% | 直连可用；`alert_on_first_run` 打开，首次会推当前价 |
| `hn-new-stories.json` | Hacker News Algolia API | 新条目 | 热榜变化快，适合演示 `new_items` + `pluck` |
| `python-jobs.json` | Python 官方招聘页 | 新职位 | CSS 选择器取职位链接；遵守 robots.txt |

`demo/` 下还有一个完全离线的本地 demo：

```bash
python demo/run_demo.py
```

注意：

- 示例里的联系方式统一指向仓库地址；自建时换成自己的域名或邮箱。
- `run` 会把状态写到根目录 `state.db`；不同示例的监控项名称不冲突，可以共用。
- 真实站点改版后选择器会失效，先跑 `test`，报 `selector matched nothing` 就更新选择器。
- 不要把带 token 的 URL 写进配置；Webhook 密钥走环境变量或自己的转发层。
