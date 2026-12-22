# Vertex Gemini FSP

**给 Codex 的中文 Skill：配置 Google Cloud 上的 Vertex AI Gemini，核对八折条件，按需在本机生成服务账号 JSON。**

[下载 Skill 安装包](https://github.com/SHUJILAI/vertex-gemini-fsp/raw/refs/heads/main/vertex-gemini-fsp.zip) · [查看源码](skills/vertex-gemini-fsp) · [折扣核验](skills/vertex-gemini-fsp/references/fsp.md) · [429 排查](skills/vertex-gemini-fsp/references/diagnose.md)

## 1. 安装

复制下面这句发给 Codex：

```text
用 $skill-installer 安装 https://github.com/SHUJILAI/vertex-gemini-fsp/tree/main/skills/vertex-gemini-fsp 。只安装，不操作云端。
```

也可以下载上方的 ZIP，将解压出的 `vertex-gemini-fsp` 文件夹放到 `~/.codex/skills/`。设置了 `CODEX_HOME` 则使用其下的 `skills/`。确认目录结构是 `skills/vertex-gemini-fsp/SKILL.md`，然后重启 Codex 并新建对话。

## 2. 填项目 ID

把方括号里的内容换成自己 Google Cloud 控制台的 **Project ID**，不是项目名称或数字编号。

```text
使用 $vertex-gemini-fsp。我的项目 ID 是【填项目 ID，或填新建】。
请先检查结算、权限和八折条件；经我确认后，在本机生成供自有后端使用的服务账号 JSON。
不购买消费承诺，不发付费测试请求，不在聊天中显示私钥。
```

首次使用需本人登录 Google。自动签发支持 macOS / Linux，需 Python 3.10+、[Google Cloud CLI](https://cloud.google.com/sdk/docs/install)、已启用结算的项目、相应 IAM 权限及允许签发密钥的组织策略。Windows 或未装 CLI 时可按[控制台步骤](skills/vertex-gemini-fsp/references/access.md)操作。

## 3. 查看结果

| 要确认什么 | 如何判断 |
| --- | --- |
| 凭证 | 默认路径为 `~/.vertex-gemini-fsp/项目ID/app/service-account.json`。脚本核对本地文件和云端密钥 ID，不输出私钥。 |
| 模型 | 核对发布方、模型 ID、区域和端点。预览不会发送请求；实际生成需单独确认，可能收费。 |
| 价格 | 核对结算账号、有效承诺、可打折 SKU、当期剩余金额和实际账单。 |
| 吞吐 | 429 需对照地区、容量及限额排查。价格折扣不等于预留吞吐。 |

## 八折是否划算？

JSON 是身份凭证，**没有自带折扣**。根据 [Google Cloud FSP 说明](https://docs.cloud.google.com/docs/cuds-flexible-savings-plans)，三年 Gemini Enterprise Flexible Savings Plan 的 20% 优惠只覆盖合格 SKU 和承诺窗口内的相应用量。未用够仍需补差，超额另计。Skill 不代购承诺。

例如：若月承诺为 100 美元，本月可打折的标价用量只有 75 美元，八折后抵扣 60 美元，仍需补差 40 美元，合计 100 美元。先用离线计算器试算，无需登录：

```sh
python3 skills/vertex-gemini-fsp/scripts/fsp.py plan --years 3 --window 100 --usage 75
```

> **不要把凭证发到 GitHub、群聊或第三方网站。** 应用支持时优先使用无密钥的 ADC。组织禁止签发时不更改策略。卸载 Skill 不会撤销已签发的密钥或取消已有消费承诺。

安装包 SHA-256：`875d716f53f907784cce78fd378820e6636ec0d36e6b03f238817a01ef3788c5`。
