# API 额度监控 · api-balance-monitor

> 多个 AI 模型一起干活，钱别悄悄用完才发现。
> 一个 Muse skill：每天检查各家 API 余额和免费额度，快没钱时提前预警，附充值链接；还能搭一块直观的额度看板。

## 简介

接了七八个模型的 API 之后，最烦的不是贵，是**不知道谁快没钱了**：任务派到一半才发现余额为 0，或者免费额度用完悄悄转成了付费。

这个 skill 每天早上自动查一次各家余额：DeepSeek、Kimi 实测余额接口，通义千问读百炼免费额度，OpenAI、Grok、豆包、Gemini、Claude 没有公开接口的就标明去控制台看——**没有接口的绝不瞎编数字**。余额低于阈值就预警，附上充值链接；还能估算每个模型大概还能跑多少次普通任务。

它最初是给 [牛马大厦](https://www.douyin.com/video/7723603766490902921)（一个让 Muse、GPT、Claude、Gemini、Grok、豆包、DeepSeek 等模型同楼办公的 Muse Space）做的配套看板，现在整理成 skill 分享出来。

## 它可以做什么

- ✅ **每天自动查余额**：DeepSeek、Kimi 走官方余额接口；通义千问走百炼 CLI 查免费额度
- ✅ **分级预警**：低于阈值就提醒（DeepSeek < 5 元、Kimi < 10 元、通义千问 < 10 万 token），快没钱了再升一级紧急提醒
- ✅ **充值链接直达**：每个模型一条充值链接，不用翻控制台
- ✅ **估算剩余次数**：按一次普通任务的平均消耗，估算每个模型还能跑多少次（标明是估算）
- ✅ **免费额度防扣费**：提醒你给通义千问开“用完即停”，免费额度用完就停住，不会悄悄转付费
- ✅ **额度看板**：每模型一张卡，余额、状态颜色、充值按钮、上次检查时间一目了然，支持手动“立即刷新”
- ✅ **没事不打扰**：余额都正常时安静，只有变低、紧急或刚充过钱时才通知你

## 支持的模型

| 模型 | 余额查询方式 | 备注 |
| --- | --- | --- |
| DeepSeek | `GET /user/balance` | 实测余额，单位 CNY |
| Kimi（国内平台） | `GET /v1/users/me/balance` | 分代金券余额和现金余额 |
| 通义千问 | `bl benefit free-tier` | 免费额度约 100 万 token/模型，90 天有效 |
| OpenAI | 无公开接口 | 控制台查看；余额为 0 时报错 `insufficient_quota` |
| Grok | 无公开接口 | 控制台查看账单 |
| 豆包 | 无公开接口 | 火山方舟控制台；每模型 50 万 token 免费体验额度 |
| Gemini | 免费 tier | 无余额概念，看每日请求限额 |
| Claude | 无免费 tier | 最低充值 $5 |

## 快速开始

```bash
# 1. 把脚本拿去用（按你的环境改路径和凭证读取方式）
python3 scripts/check_balances.py

# 2. 每天早上跑一次（cron / Muse 定时任务）
# 3. （可选）把 balances.json 做成看板页，见 SKILL.md
```

详细说明见 [SKILL.md](SKILL.md)。

## 文件

```
api-balance-monitor/
├── SKILL.md                  # skill 说明：能做什么、怎么搭、常见坑
├── scripts/
│   └── check_balances.py     # 余额检查脚本（只读查询，不花钱）
├── balances.example.json     # 快照格式示例（别把真实 balances.json 提交上来）
└── LICENSE                   # MIT
```

## 安全

- API Key 不进代码、不进聊天记录、不进仓库，用系统安全凭证存储。
- 检查本身是只读查询，不产生扣费调用。
- 充值只走各家官网控制台链接。

## License

MIT
