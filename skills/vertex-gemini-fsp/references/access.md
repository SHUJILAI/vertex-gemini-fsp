# 自己的项目，自己的凭证

## 新用户和准备工作

1. 打开 [Google Cloud 项目选择器](https://console.cloud.google.com/projectselector2/home/dashboard)，本人登录，选择自己有权管理且信任的项目，或手工创建独立项目。记录 **Project ID** 而不是显示名或纯数字项目编号。再核对 [Billing](https://console.cloud.google.com/billing) 中实际关联的账号。新建结算、付款验证、条款都由本人处理；没有结算时先停，不自动开试用或采购。
2. 在 [Model Garden](https://console.cloud.google.com/vertex-ai/model-garden) 查看本人可用的 Google 模型和[支持的位置](https://docs.cloud.google.com/gemini/platform/resources/locations)。只选择明确支持目标调用方法和位置的准确版本 ID。global 不是地区驻留保证。
3. Mac/Linux 的本机方式需要 [Google Cloud CLI](https://cloud.google.com/sdk/docs/install) 和 Python 3.10+。使用可信配置，终端运行 `gcloud auth login`，浏览器登录由本人完成。不要把授权码发给助手。不改变默认项目；命令会固定项目和当前身份。Cloud Shell 中的文件不等于用户本机文件。本机不方便装 CLI 可以走下面的控制台。
4. 操作者与运行时身份不同。操作者需要项目及结算关联读取、服务查询、IAM 角色与账号查询、查看项目 IAM，以及计划涉及的服务启用、创建自定义角色、创建专用账号、为该账号做项目绑定、创建和列出密钥等权限。权限不足由管理员处理，不给运行账号 Owner、Editor 或账单管理权限。可读组织策略时预检查两种禁用规则；读不到不代表允许，仍由 IAM 判定。
5. [最小权限](https://docs.cloud.google.com/gemini/platform/models/access-control)：仅发提示的专用运行账号使用含 `aiplatform.endpoints.predict` 的项目自定义角色。它不是限制到一个模型，其他资源授权和继承权限需要另外核查。合作方模型、列模型、显式跨项目配额与导入数据不在此方案内。不要收到 403 就扩大角色。

## 本机签发

Skill 以这三个参数为准（后两项通常保持默认）：

```sh
python3 -B scripts/vertex.py --project example-prod-123 --slot app --location global
```

先看输出，再让项目负责人核准准确账户、项目、影响和保存路径。确认后在原命令末尾追加刚显示的 `--approve` 和核对值。不要从网站或他人的命令复制核对值。如仅启用服务，稍后重做只读检查，再单独核准签发。不会购买 FSP，也不会更改组织规则。若预检显示“未完全查明”，请负责人先向管理员确认允许长效密钥。

默认账号名 `vt-gemini-app`，自定义角色 `vtGeminiPrompt_app`，本机目录 `~/.vertex-gemini-fsp/项目ID/app/`（0700）。只使用其中的 **service-account.json**（0600），不是辅助身份记录 identity.json。不要复制到代码、网盘、网页、日志、聊天、Skill 包或不受控第三方。勿将此私钥从安装者机器传给他人；不同人用自己的项目和身份完成安装。

- 工具会复核本地 JSON 字段和云端 key ID。重复运行发现已有文件只做核对；有同名陌生账号、额外直接角色、异常路径或未知写入结果时停下。
- IAM 变更可能有延迟，第一次失败先等同步再预检。启用服务、角色、绑定等不是同一事务，中途失败可能已有部分资源。看到 `.issuing` 时，不删除锁后盲目重跑；请管理员先查 IAM → 服务账号 → 密钥和审计记录，核实是否已生成或已有进程。仅在确认没有并发、已处理没有原件的云端密钥及旧状态后，由本人解除本机锁并重新预检。

## 不使用 CLI 时

本人在本地浏览器操作。选定相同项目，检查 [Vertex API](https://console.cloud.google.com/apis/library/aiplatform.googleapis.com) 和 [IAM API](https://console.cloud.google.com/apis/library/iam.googleapis.com)。经授权后启用缺失项。在 IAM 与管理 → 角色建仅含上述权限的角色；在[服务账号](https://console.cloud.google.com/iam-admin/serviceaccounts)创建专用账号，只授该角色。检查项目身份无误后，在该账号的「密钥 → 添加密钥 → 创建新密钥 → JSON」由本人下载到受保护的本机目录，移除多余副本。浏览器生成的文件不会被脚本自动接管。Windows 使用当前用户的私有目录和访问控制。禁止创建时停止，不改组织政策，不创建替代项目绕过。详见[密钥创建说明](https://docs.cloud.google.com/iam/docs/keys-create-delete)。

## 给自有后端或 Agent

- 选择 **Google Cloud Vertex AI**（部分界面显示 Gemini platform），不是 AI Studio / Gemini Developer API。Project ID、Location 和 Model ID 与预检一致。支持服务账号路径时给路径；只支持 API Key 时不要把 JSON 填入 Key 框。客户端必须明确使用 Vertex 后端，只有凭证变量并不能选择产品。
- 对采用 ADC 的受信后端，通过其进程环境设置 `GOOGLE_APPLICATION_CREDENTIALS` 指向绝对路径即可。示例仅在该进程所在的本机终端生效：

```sh
export GOOGLE_APPLICATION_CREDENTIALS="$HOME/.vertex-gemini-fsp/example-prod-123/app/service-account.json"
export GOOGLE_CLOUD_PROJECT="example-prod-123"
export GOOGLE_CLOUD_LOCATION="global"
```

- 没有长期私钥需求时，优先本机 [ADC 登录](https://docs.cloud.google.com/docs/authentication/set-up-adc-local-dev-environment)、云资源绑定服务账号或[工作负载身份联合](https://docs.cloud.google.com/iam/docs/workload-identity-federation)。本机 `gcloud auth application-default login` 与 CLI 登录独立；[ADC 查找顺序](https://docs.cloud.google.com/docs/authentication/application-default-credentials)中环境变量优先，排查旧设置。拒绝私钥的项目不用上面的 JSON 环境变量。
- 官方 REST 路径：`https://aiplatform.googleapis.com/v1/projects/PROJECT_ID/locations/global/publishers/google/models/MODEL_ID:generateContent`。指定区域则以 `REGION-aiplatform.googleapis.com` 为域名，路径中换成对应 REGION。授权用 OAuth 访问令牌，由库自动获取；不要外发令牌。

## 本人撤销 / 轮换

只在有明确任务时操作。先核实项目、账号、目标 key ID 及依赖；正常轮换先切换到新的经批准身份，测试完成再停用旧 key。疑似泄漏则优先处理暴露风险，通知管理员核查使用日志。本人在 IAM 的密钥页先[停用](https://docs.cloud.google.com/iam/docs/keys-disable-enable)，确认无依赖并另行核准后再[永久删除](https://docs.cloud.google.com/iam/docs/keys-create-delete)。停用不等于即时撤销已签发令牌。删除本地文件不撤销云端密钥；单纯卸载 Skill 也不撤销授权或取消计费承诺。清理时核对是否仍有其他调用方再考虑移除该专用绑定，勿自动删除账号或关闭共享 API。
