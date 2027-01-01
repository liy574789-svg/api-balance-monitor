---
name: api-balance-monitor
description: 监控多个 AI 模型 API 的余额和免费额度，快用完时提前预警并给出充值链接；支持 DeepSeek、Kimi、通义千问（百炼）、OpenAI、Grok、豆包、Gemini、Claude。适用于给 Muse 的多模型协作空间（牛马大厦）做额度看板。
---

# API 额度监控（API Balance Monitor）

多个模型一起干活时，最怕的就是某个模型的钱悄悄用完、任务卡在半路。这个 skill 每天检查一次各家 API 的余额和免费额度，快没钱时提前提醒，并给出充值链接；也可以搭一个直观的看板，一眼看到每个模型还剩多少、大概还能跑多少次任务。

## 它可以做什么

- **每天自动检查余额**：DeepSeek、Kimi 走官方余额接口实测；通义千问走阿里云百炼 CLI（`bl benefit free-tier`）读免费额度；OpenAI、Grok、豆包、Gemini、Claude 没有公开余额接口，标记为控制台查看，不瞎编数字。
- **分级预警**：每个模型设“偏低”和“快没钱”两档阈值（默认：DeepSeek 低于 5 元提醒、低于 2 元紧急；Kimi 低于 10 元提醒、低于 5 元紧急；通义千问免费额度低于 10 万 token 提醒、低于 2 万 token 紧急）。低于阈值就打印 ALERT 行，附充值链接。
- **给出充值链接**：每个模型一条直达充值的链接，不用再去翻控制台。
- **估算还能跑多少次**：按一次普通任务的平均消耗估算（DeepSeek 约 0.01 元/次、Kimi 约 0.05 元/次、通义千问约 1000 token/次），数字标明是估算。
- **免费额度防扣费**：通义千问免费额度用完会默认转付费——记得开“用完即停”（`bl benefit free-tier free-quota-only --all --on`），用完就停住，不会悄悄扣钱。
- **配一个额度看板**：把快照做成一页看板，每模型一张卡（余额、状态颜色、充值按钮、上次检查时间），另有“立即刷新”手动重查。

## 什么时候用

- 你同时接了多个模型的 API，想在没钱之前就被提醒，而不是等任务失败才发现。
- 你想知道每个模型还剩多少钱、免费额度到哪天过期。
- 你在 Muse 里搭了一个多模型协作空间（比如牛马大厦），想给它配一块额度仪表盘。

## 快速开始

1. 先把各家模型的 API 接好（只存凭证，不把 Key 写进代码或聊天记录）：
   - DeepSeek：https://platform.deepseek.com ，余额接口 `GET /user/balance`。
   - Kimi（国内平台）：https://platform.moonshot.cn ，余额接口 `GET /v1/users/me/balance`。
   - 通义千问：装阿里云百炼 CLI（`npm install -g bailian-cli`），`bl auth login --oauth` 登录后 `bl benefit free-tier` 可查免费额度。
   - OpenAI、Grok、豆包、Gemini、Claude：没有公开余额接口，余额只能去各自控制台看。
2. 复制 `scripts/check_balances.py`，按你的环境改路径和凭证读取方式（默认读 Muse 的 connector helper；不用 Muse 的话，改成直接读你自己的 Key）。
3. 跑一次：`python3 scripts/check_balances.py`，它会写出 `balances.json` 快照并打印每家状态和 ALERT。
4. 设每天早上跑一次（cron 或 Muse 的定时任务），只在有模型变“偏低/紧急”或刚充过钱时才发消息通知，没事就安静。
5. （可选）把快照做成看板页：每模型一张卡 + 充值按钮 + “立即刷新”。

## 各家余额接口一览

| 模型 | 余额怎么查 | 备注 |
| --- | --- | --- |
| DeepSeek | `GET /user/balance` | 实测余额，单位 CNY |
| Kimi（国内） | `GET /v1/users/me/balance` | 分代金券余额和现金余额 |
| 通义千问 | `bl benefit free-tier` | 免费额度约 100 万 token/模型，90 天有效；默认用完转付费，记得开用完即停 |
| OpenAI | 无（API Key 调余额接口返回 403） | 只能去控制台看；余额为 0 时报错 `insufficient_quota` |
| Grok | 无公开接口 | 控制台看账单 |
| 豆包 | 无公开接口 | 火山方舟控制台；每模型 50 万 token 免费体验额度 |
| Gemini | 免费 tier，无余额概念 | 看每日请求限额 |
| Claude | 无免费 tier | 最低充值 $5 |

## 常见坑

- **模型爱“思考”，思考 token 也占预算**：豆包、DeepSeek、通义千问默认会思考，max_tokens 给少了会只返回思考过程、正文为空。办法：默认关掉思考（`thinking: {"type": "disabled"}` 或 `--enable-thinking false`），需要深度推理时再开并给足预算。
- **第一次调新接口可能超时**：个别环境首次建立连接会超时，重试一次就好，不是 Key 的问题。
- **免费额度不是无限的**：豆包 50 万 token、通义千问约 100 万 token 都是有限免费额度，用完要么停、要么转付费——先确认好再用。
- **余额快照是本地文件**：`balances.json` 里是你真实的余额，别把它提交到公开仓库。本仓库只放 `balances.example.json` 做格式示例。

## 安全

- 任何 API Key、密钥都不进代码、不进聊天记录、不进仓库；用系统的安全凭证存储。
- 本 skill 只做只读的余额查询，不发任何扣费调用；检查本身不花钱。
- 充值只走各家官网控制台链接，不点来路不明的充值页面。
