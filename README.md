# Vertex Gemini FSP · Codex 代办助手

**给一个 Google Cloud 项目 ID，让 Codex 接着办。** 在你授权的电脑上核对 Vertex Gemini 接入和八折条件，按需生成本机服务账号 JSON，同时向 Google Cloud 申请复核吞吐、降低 429。下次说「继续」即可复用资料并查进度。

[下载 Skill ZIP](https://github.com/SHUJILAI/vertex-gemini-fsp/raw/1658144ba611a9038b502a33510491e2f5f072ea/vertex-gemini-fsp.zip) · [查看源码](skills/vertex-gemini-fsp) · [资料与邮件流程](skills/vertex-gemini-fsp/references/operator.md) · [八折核验](skills/vertex-gemini-fsp/references/fsp.md) · [429 排查](skills/vertex-gemini-fsp/references/diagnose.md)

## 1　安装

把这句发给 Codex：

```text
用 $skill-installer 安装 https://github.com/SHUJILAI/vertex-gemini-fsp/tree/main/skills/vertex-gemini-fsp 。仅安装，暂不操作云端。
```

也可以下载上面的 ZIP，把解压后的 `vertex-gemini-fsp` 放入 `~/.codex/skills/`。如已设置 `CODEX_HOME`，使用其下的 `skills/`。确认目录为 `skills/vertex-gemini-fsp/SKILL.md`，重启 Codex 并新建对话。升级时只更新 Skill 文件夹，不移动用户主目录中的资料和凭证。

## 2　第一次使用

将下方项目 ID 换成自己的，没建项目就填“新建”。这份示例包含保存和发信授权；不需要时删掉相应句子。

```text
使用 $vertex-gemini-fsp。项目 ID 是【填这里】。请直接用我授权的电脑和浏览器代办。
核对项目、结算、Gemini 模型和八折条件，经我确认后在本机生成服务账号 JSON。
同意在本机保存并复用项目、区域、模型、认证偏好及收发邮箱，不保存密码或令牌。
同时授权你从我的企业邮箱给已核实的唯一 Google Cloud 原销售或支持联系人发一次免费吞吐复核申请。
只提供项目 ID、已核实的模型、区域、用途和我给出的目标吞吐。若已有申请先查原邮件，不要重复发送。
不代购承诺，不增费，不变更支出上限，不发付费测试；缺信息时一次问我。
```

**下次直接说：**

```text
$vertex-gemini-fsp 继续上次的项目，检查邮件、凭证和吞吐申请状态，已有的信息不要再问。
```

## 3　哪些事交给 Codex？

| 事项 | Codex 怎么做 |
| --- | --- |
| 项目与结算 | 用已登录的浏览器、Google Cloud CLI 核对项目和账单；按 SKU 区分可抵扣与可打折。 |
| 凭证 | 先预检，经明确确认后创建专用账号及项目级预测角色，签发一把本地 JSON。重复运行先核对，不重复签发。 |
| 发信与跟进 | 先查原线程和已发送；生成英文请求，授权后通过邮箱工具或网页发送，核实已发送记录。发送不确定时不重试。 |
| 本机记忆 | 按项目和用途分开保存经过同意的资料及进度。可说“修改资料”或“忘记这个项目的资料”。 |
| 需要本人时 | 登录与验证、首次授权、关键权限变化或付费决定交给本人；没有授权的联系人或工具时只准备草稿。 |

需要安装环境提供电脑操控、浏览器或相应连接器权限；本包不会安装远控服务，不在 Codex 关闭后运行。自动签发与档案复用适用于 macOS/Linux，需 Python 3.10+。签发还需要 [Google Cloud CLI](https://cloud.google.com/sdk/docs/install)、有结算的项目及允许创建密钥的 IAM 权限和组织策略。Windows 可按[控制台步骤](skills/vertex-gemini-fsp/references/access.md)操作。脚本不保管邮箱密码，不直连 SMTP。

- **本机资料**：`~/.vertex-gemini-fsp/项目ID/app/profile-v1.json`，仅保存白名单字段及申请状态。
- **凭证原件**：同目录下的 `service-account.json`。只给自有受信后端使用，不在聊天、邮件、网盘或代码中分享。优先采用无密钥 ADC。
- **清除资料**不等于撤销密钥、删除已发送邮件或取消云端承诺。卸载前请单独核实这些资源。

## 八折和不限流是两件事

三年 [Gemini Enterprise Flexible Savings Plan](https://docs.cloud.google.com/docs/cuds-flexible-savings-plans) 的 20% 优惠只覆盖符合条件的 SKU 和承诺窗口内的适用用量。JSON 本身没有折扣。未用够仍需补差，超额另计；Skill 不代购承诺。例如月承诺 100 美元，标价用量只有 75 美元，八折后抵扣 60 美元，仍需补差 40 美元，当月共付 100 美元。

```sh
# 在仓库根目录离线试算，不需要云账号
python3 skills/vertex-gemini-fsp/scripts/fsp.py plan --years 3 --window 100 --usage 75
```

[Standard PayGo](https://docs.cloud.google.com/gemini/platform/models/consumption-options/paygo/standard) 使用共享容量。申请会要求 Google 核实模型的优先吞吐阈值、解除可移除的限制并评估免费提额或 Custom Tier 资格。**申请已发不代表获批；没有保证永不出现 429 的开关。**

ZIP SHA-256：`d7927e1a4fc991d6bc82cab09445137c64778468d53fa0b5ed32b05426b6fa89`
