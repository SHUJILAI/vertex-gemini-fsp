# 什么时候才算“8 折 VT Gemini”

先说结论：满足条件的 Google Cloud 用量由计费系统自动计价，不是 JSON 特权、充值奖励或另一个供应商的折扣。以下为公开规则，使用前以本人当期 [FSP 说明](https://docs.cloud.google.com/docs/cuds-flexible-savings-plans)、合同和账单为准。不要预设月费门槛。

## 从没有承诺到核实生效

1. **找到付费主体。** 在 [Cloud Billing](https://console.cloud.google.com/billing) 的项目与结算账号关联中核对目标项目。共用结算账号的其他项目或其他合格产品也会消耗同一份承诺。别拿 AI Studio 充值、免费试用金、Gemini 席位、支付阈值或 API 等级证明已打折。
2. **先查旧订单。** 选择正确的 Billing account → Committed use discounts (CUDs) → Instance view，找 **Gemini Enterprise Flexible Savings Plan**。核对是否有效、实际开始时间、期限、当月 entitlement window 的金额、已用和剩余。Pending 不是 Active。已订阅时不要重复购买；找不到时先核对账号和查看权限。
3. **按 SKU 逐个对。** 在项目的 Reports / Cost table 按服务、项目、SKU、消费模型和时间拆开。按真实 SKU ID 核对[可消耗承诺清单](https://cloud.google.com/skus/sku-groups/gemini-enterprise-flexible-savings-plan-eligible-skus)和[可享折扣清单](https://cloud.google.com/skus/sku-groups/gemini-enterprise-flexible-savings-plan-discountable-skus)。同一模型的输入、缓存、输出、上下文长度、位置和服务档可能不同。第三方模型即便参与抵扣也不享 FSP 的 20%；不能把 Claude、GPT 或某个 Gemini 全系列一概算八折。
4. **没买时先算风险。** 仅用真实、可持续、可打折、尚未被其他承诺覆盖的低位用量评估。对可折扣 SKU，1 年的公开 FSP 比例为 90%，3 年为 80%。这是实际花费下限而非上限；不与其他协议简单相乘，比较适用的更低净价。按太平洋时间自然月计算，首尾期可能按小时折算，用控制台实际窗口金额。未用完的部分仍需补差，不结转；超出部分回到按需或协议价。通常购买后不能自行修改或取消。先确认实际流量、区域、模型可用性和 429 风险。
5. **仅在用户要看购买流程时引导本人操作。** 具备相应账单权限的用户，在 Billing → Committed use discounts → Purchase CUD 选择上面的准确产品名，输入唯一名称、期限和**每月净承诺额**。如产品不可见、金额单位不同、页面写的是 Compute、小时承诺或吞吐预留，先停下核对。[购买与权限说明](https://docs.cloud.google.com/docs/cuds-multiprice)。展示全期最低成本、使用不足的损失和最终条款。Skill 停在审阅前后，不点击确认购买、不签署、不变更账单关联。询价可问：“Please confirm eligible and discountable SKU IDs, net unit rates, monthly minimum, effective date and shortfall terms for a Gemini Enterprise FSP. Quote only; no order or billing changes.” 发送需另行授权。
6. **实际对账。** 在 [Pricing](https://docs.cloud.google.com/billing/docs/how-to/pricing-table) 找同 SKU、币种、时段和计量单位的基础价、合同价和 FSP 净价。再查已出账明细或已配置的 Billing Export，将消费模型及其承诺实例与该项目用量对应；按[官方查询示例](https://docs.cloud.google.com/docs/cuds-flexible-savings-plans#sample_queries)分开未结算窗口和已结算窗口。不要为此默认开启导出或运行付费查询。只用实际覆盖行计算可比净价，不混入促销金、税、混合档位或未用费；整月节省要再算未用费。只有合同和 SKU 匹配称“符合条件”，有真实覆盖明细再称“该 SKU 实付八折”。不要依据一笔成功调用或页面余额即时推断。

## 账单小算例（美元，仅示意，并非购买建议）

假设全月承诺净额 100、三年、所有后续用量均属八折 SKU、无其他协议。用满 100 能覆盖 125 标价用量。仅用 75 标价时，用量净费 60，加未用费 40，实际仍付 100，比按需贵 25；用到 150 标价时付 100 + 25 = 125，不是 120。

```sh
python3 -B scripts/fsp.py plan --years 3 --window 100 --usage 75
python3 -B scripts/fsp.py plan --years 3 --window 100 --drawn 60 --usage 50
python3 -B scripts/fsp.py rate --list-price 2.50 --net-price 2.00
```

`--window` 用当期真实承诺额，`--drawn` 是已消耗承诺的净额，`--usage` 是**剩下时段预计新增的标价用量**。多重承诺、0% 商品、协议价、税费及汇率请回实际账单核对。例子不代表任何真实账号。
