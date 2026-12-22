# 验证与排错

## 单次最小调用

仅在脚本签发的文件与 IAM 匹配后使用。控制台手工下载的文件不冒充脚本签发。先用准确项目、用途名、区域、模型替换以下示例；不带付费开关只输出预览，不登录、不联网：

```sh
python3 -B scripts/check_call.py --project example-prod-123 --slot app --location global --model gemini-example
```

`gemini-example` 是占位符。实际调用需本机独立的 Python 环境及 `google-auth`、`requests`，经本人同意可用同一解释器的 `python3 -m pip install google-auth requests`。先查[官方价格](https://cloud.google.com/vertex-ai/generative-ai/pricing)，确认所选型号支持文本、位置、64 token 上限及可接受费用。只有明确同意该次后，给上面命令追加 `--one-paid-call`。仅向 Google OAuth 验证身份并向官方 Vertex 端点发一次模型生成，输入 Reply OK.，无历史、附件或工具。非流式，对生成请求禁自动重试和重定向；上限不是美元硬封顶。超时不代表未计费。不要输出令牌、HTTP 原文、授权头或客户请求。

必须用指定身份实测，不能用浏览器用户登录成功代替。HTTP 200 但没有正文不算任务完成；短响应成功不等于持续可用，更不是八折凭据。

## 出错怎么分

- **400**：核实 schema、工具字段、最大输出和上下文；若代理续写已达累计上限，先停止续写。不要照搬其他厂商的请求格式。
- **401/403**：核对机器时钟、凭证身份、账号状态、密钥是否停用、绑定传播、API、结算及模型准入。换 Key 不能解决模型权限。账号新建后可能需等待同步。
- **404**：核对发布方、项目、精确模型版本、调用方法和[模型支持地区](https://docs.cloud.google.com/gemini/platform/resources/locations)。域名和路径要属于同一区域。
- **429**：先辨明是自家网关限流、项目配额、消费限制还是共享推理容量。看原始 Google 错误类型、请求时间、模型、区域、非敏感 request ID。不要根据某个 Key 的名称或一个 Unlimited 就认定容量无限。不要重复签发密钥、切换身份规避限流，或擅自调高开支上限。

在 [Metrics Explorer](https://console.cloud.google.com/monitoring/metrics-explorer) 按模型、请求档和状态码分组。实际地区用调用记录核实，不用聚合的 PayGo 指标反推。可查 `aiplatform.googleapis.com/publisher/online_serving/paygo_request_count`、`paygo_limit`（有序列时）。`OPPORTUNISTIC` 提示共享优先阈值外的请求，仍需结合实际错误判断；缺指标不代表额度为零。不要把时间序列点数当作请求总量。Standard PayGo 的组织层级、优先阈值与 FSP、AI Studio 付费档和账单授信不同。

实际应用要减小突发，跨进程共享排队，减少冗长上下文；遵守驻留条件时可评估 global。仅对未输出且可安全重试的 429 采用有上限的随机指数退避。对照同模型、同流量窗口的 429 比例、完成率、延迟及费用。需要联系支持时，只在获得授权后发脱敏证据，请其核对层级与优先阈值；不附原始提示词、私钥或账单。

官方：[429 处理](https://docs.cloud.google.com/gemini/platform/models/deploy/error-code-429) · [Standard PayGo](https://docs.cloud.google.com/gemini/platform/models/consumption-options/paygo/standard) · [监控](https://docs.cloud.google.com/gemini/platform/models/model-observability)

## 给 Google 的申请依据

[Standard PayGo](https://docs.cloud.google.com/gemini/platform/models/consumption-options/paygo/standard) 通常按组织滚动 30 日合格消费决定层级；优先吞吐按模型折算，不是通用的项目 RPM 硬上限。适用型号、区域和 Custom Tier 以当前官方页面为准。提交前核对是否存在独立的可调配额。若实际 429 密集，先在本机整理 UTC 时段、请求总数和失败数、突发与持续吞吐、退避效果。仅经额外批准后才分享必要的脱敏诊断证据，不把客户请求体写进邮件。预估吞吐是目标，不是历史证明。

[监控说明](https://docs.cloud.google.com/gemini/platform/models/model-observability) · [官方工单建议](https://docs.cloud.google.com/support/docs/best-practices) · [可调配额管理](https://docs.cloud.google.com/docs/quotas/view-manage)
