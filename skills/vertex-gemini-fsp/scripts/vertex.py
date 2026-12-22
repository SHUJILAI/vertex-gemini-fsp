#!/usr/bin/env python3
"""Vertex Gemini 本机配置。仅调用本机 Google Cloud CLI；默认只读。"""
import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import time

PREDICT = "aiplatform.endpoints.predict"
APIS = ("iam.googleapis.com", "aiplatform.googleapis.com")
ROOT = Path.home() / ".vertex-gemini-fsp"


class Stop(Exception):
    pass


def require(condition, advice):
    if not condition:
        raise Stop(advice)


def names(project, slot):
    require(re.fullmatch(r"[a-z][a-z0-9-]{4,28}[a-z0-9]", project),
            "请填 6–30 位项目 ID，不是项目名、编号、账号或密钥。")
    require(re.fullmatch(r"[a-z][a-z0-9]{0,11}", slot),
            "用途名应为 1–12 位小写英数字，字母开头。")
    sa = "vt-gemini-" + slot
    return sa, f"{sa}@{project}.iam.gserviceaccount.com", ROOT / project / slot


def endpoint(project, location, model):
    names(project, "app")
    require(location == "global" or re.fullmatch(r"[a-z]{2,16}(?:-[a-z0-9]+)+[0-9]", location),
            "区域须为 global 或合法 Google Cloud 区域。")
    require(re.fullmatch(r"gemini-[a-z0-9][a-z0-9.-]{0,91}", model), "请核对 Google Gemini 的官方模型 ID。")
    host = ("" if location == "global" else location + "-") + "aiplatform.googleapis.com"
    return f"https://{host}/v1/projects/{project}/locations/{location}/publishers/google/models/{model}:generateContent"


def secure_dir(folder, create=False):
    require(os.name == "posix", "自动落盘只支持 macOS / Linux；Windows 请走控制台流程。")
    for path in [ROOT, folder.parent, folder]:
        if create:
            path.mkdir(mode=0o700, exist_ok=True)
        if path.is_symlink():
            raise Stop("凭证目录含符号链接，停止。")
        if path.exists():
            st = path.stat()
            require(stat.S_ISDIR(st.st_mode) and st.st_uid == os.getuid() and st.st_mode & 0o077 == 0,
                    "凭证目录需要属于当前用户且权限为 0700；请人工检查。")


def private_file(path):
    st = path.lstat()
    require(stat.S_ISREG(st.st_mode) and st.st_uid == os.getuid() and
            st.st_nlink == 1 and st.st_mode & 0o077 == 0 and st.st_size < 65536,
            "本地文件类型、所有者或权限异常；停止，不覆盖。")
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def read_key(path, project, email):
    v = private_file(path)
    require(isinstance(v, dict) and v.get("type") == "service_account" and v.get("project_id") == project
            and v.get("client_email") == email and re.fullmatch("[a-f0-9]{40}", str(v.get("private_key_id", "")))
            and v.get("token_uri") == "https://oauth2.googleapis.com/token"
            and str(v.get("private_key", "")).startswith("-----BEGIN PRIVATE KEY-----"),
            "服务账号文件或令牌端点不匹配，停止。")
    return v


def cloud(args, as_json=True, allow_missing=False):
    # Prevent secret-bearing diagnostics/tracebacks and never print raw CLI output.
    env = dict(os.environ, CLOUDSDK_CORE_DISABLE_PROMPTS="1",
               CLOUDSDK_CORE_DISABLE_USAGE_REPORTING="true", CLOUDSDK_CORE_LOG_HTTP="false",
               CLOUDSDK_CORE_DISABLE_FILE_LOGGING="true", CLOUDSDK_AUTH_DISABLE_SSL_VALIDATION="false",
               CLOUDSDK_CORE_UNIVERSE_DOMAIN="googleapis.com", CLOUDSDK_AUTH_TOKEN_HOST="https://oauth2.googleapis.com/token")
    cmd = ["gcloud", *args, "--quiet", "--verbosity=error", "--format=" + ("json" if as_json else "none")]
    try:
        proc = subprocess.run(cmd, env=env, capture_output=True, stdin=subprocess.DEVNULL,
                              encoding="utf-8", errors="replace", timeout=120, check=False)
    except subprocess.TimeoutExpired:
        raise Stop("gcloud 超时。写操作可能已经生效，先重新检查，切勿重复签发。") from None
    if proc.returncode:
        reason = proc.stderr.upper()
        if allow_missing and ("NOT_FOUND" in reason or "DOES NOT EXIST" in reason):
            return None
        operation = " ".join(args[:2])
        if "DISABLESERVICEACCOUNTKEYCREATION" in reason or "ORG_POLICY" in reason or "FAILED_PRECONDITION" in reason:
            raise Stop(f"{operation} 受策略或前置条件限制；请检查组织规则，改用 ADC 或联邦身份。")
        if "SERVICE_DISABLED" in reason or "HAS NOT BEEN USED" in reason:
            raise Stop(f"{operation} 依赖的管理 API 未启用；请项目管理员核对相关服务。")
        if "PERMISSION_DENIED" in reason or "FORBIDDEN" in reason:
            raise Stop(f"{operation} 权限不足；请项目管理员核对该步骤的最小权限。")
        raise Stop(f"{operation} 未成功（退出码 {proc.returncode}）。在本机核对 gcloud 登录和资源状态。")
    if as_json:
        return json.loads(proc.stdout)
    return None


def policy_status(g):
    result = []
    for constraint in ("iam.disableServiceAccountKeyCreation", "iam.managed.disableServiceAccountKeyCreation"):
        try:
            v = g(["org-policies", "describe", "constraints/" + constraint, "--effective"])
            rules = v.get("spec", {}).get("rules", [])
            if v.get("booleanPolicy", {}).get("enforced") is True or any(r.get("enforce") is True for r in rules):
                return "禁止或有条件禁止"
            clear = (v.get("booleanPolicy", {}).get("enforced") is False or
                     (rules and all(r.get("enforce") is False and not r.get("condition") for r in rules)))
            result.append(bool(clear))
        except (Stop, ValueError, AttributeError):
            result.append(False)
    return "两项未见强制禁止" if all(result) else "未完全查明；由 IAM 最终判定"


def direct_bindings(g, project, email, role):
    policy = g(["projects", "get-iam-policy", project])
    matches = [b for b in policy.get("bindings", []) if "serviceAccount:" + email in b.get("members", [])]
    require(all(b.get("role") == role and not b.get("condition") for b in matches),
            "发现额外或条件式项目绑定，请管理员先核对；本工具不扩权。")
    return bool(matches)


def validate_role(role, full_name):
    require(role and role.get("name") == full_name and not role.get("deleted") and
            role.get("stage") == "GA" and role.get("includedPermissions") == [PREDICT],
            "自定义角色重名、停用或权限不符，停止。")


def account_lookup(g, email):
    # describe may return PERMISSION_DENIED for an account that does not exist.
    rows = g(["iam", "service-accounts", "list", "--filter=email=" + email])
    require(isinstance(rows, list), "服务账号列表返回异常。")
    matches = [sa for sa in rows if sa.get("email") == email]
    require(len(matches) <= 1, "服务账号身份不唯一。")
    return matches[0] if matches else None


def list_keys(g, email):
    result = g(["iam", "service-accounts", "keys", "list", "--iam-account=" + email, "--managed-by=user"])
    require(isinstance(result, list), "密钥列表不完整，停止。")
    return result


def verify_file(g, path, project, email):
    kid = read_key(path, project, email)["private_key_id"]
    found = [k for k in list_keys(g, email) if k["name"].split("/")[-1] == kid]
    require(len(found) == 1 and not found[0].get("disabled"), "云端尚未列出该密钥或已停用；稍后只读复核，勿重发。")
    expiry = found[0].get("validBeforeTime")
    if expiry:
        require(dt.datetime.fromisoformat(expiry.replace("Z", "+00:00")) > dt.datetime.now(dt.timezone.utc),
                "密钥已过期，需单独安排轮换。")
    print(f"本地 JSON 与云端启用密钥 ID 一致（尾号 {kid[-6:]}）：{path}")
    print("只核对文件与 IAM 元数据；模型调用未测，折扣另验。")


def execute(opts):
    project, slot = opts.project, opts.slot
    sa, email, folder = names(project, slot)
    role_id = "vtGeminiPrompt_" + slot
    role = "projects/" + project + "/roles/" + role_id
    path, marker = folder / "service-account.json", folder / "identity.json"
    if opts.model:
        print("请求地址（仅拼接）:", endpoint(project, opts.location, opts.model))
    else:
        endpoint(project, opts.location, "gemini-placeholder")
    secure_dir(folder)
    require(not os.path.lexists(folder / ".issuing"), "发现签发锁，请先核实上一次操作。")
    require(shutil.which("gcloud"), "未找到 Google Cloud CLI，请从 https://cloud.google.com/sdk/docs/install 安装并在本机 gcloud auth login。")
    require(not any(v and (k.startswith("CLOUDSDK_API_ENDPOINT_OVERRIDES_") or
                        k in ("CLOUDSDK_AUTH_IMPERSONATE_SERVICE_ACCOUNT", "CLOUDSDK_AUTH_ACCESS_TOKEN",
                              "CLOUDSDK_AUTH_ACCESS_TOKEN_FILE", "CLOUDSDK_AUTH_CREDENTIAL_FILE_OVERRIDE"))
                    for k, v in os.environ.items()), "请使用无身份/端点重写的独立、可信 gcloud 配置。")
    rows = cloud(["config", "configurations", "list", "--filter=is_active:true"])
    require(len(rows) == 1 and rows[0].get("is_active") is True and rows[0].get("name"),
            "请先在本机选择一个已登录的 gcloud 配置。")
    config = rows[0]["name"]
    conf = rows[0].get("properties", {})
    require(not any(conf.get("api_endpoint_overrides", {}).values()) and
            not any(conf.get("auth", {}).get(k) for k in ("impersonate_service_account", "access_token_file", "credential_file_override")),
            "请使用无身份模拟、无端点重写的 gcloud 配置。")
    active = cloud(["auth", "list", "--filter=status:ACTIVE", "--configuration=" + config])
    require(len(active) == 1 and re.fullmatch(r"[\w.+-]+@[\w.-]+", active[0].get("account", "")),
            "请先在本机使用自己的 Google 用户账号执行 gcloud auth login。")
    account = active[0]["account"]
    require(not account.endswith(".gserviceaccount.com"), "请使用项目管理员授权的个人登录，不接受服务账号代办。")
    def g(args, **kw):
        return cloud([*args, "--project=" + project, "--account=" + account, "--configuration=" + config], **kw)
    def write(args):
        g(args, as_json=False)
    detail = g(["projects", "describe", project])
    require(detail.get("projectId") == project and detail.get("lifecycleState") == "ACTIVE", "项目身份或状态异常。")
    b = g(["billing", "projects", "describe", project])
    local, domain = account.rsplit("@", 1)
    masked = local[0] + "***" + (local[-1] if len(local) > 2 else "") + "@" + domain
    print("操作身份:", masked, "| 项目:", project, "| 服务账号:", email)
    require(b.get("billingEnabled") is True and b.get("billingAccountName"), "项目未确认已关联有效结算账号，请先在 Billing 核对。")
    print("结算已关联，尾号:", b["billingAccountName"][-4:], "| FSP: 未核验 | 未调用模型")
    enabled = {row.get("config", {}).get("name") or row["name"].split("/")[-1]
               for row in g(["services", "list", "--enabled"])}
    missing = [v for v in APIS if v not in enabled]
    print("待启用:", ", ".join(missing) or "无")
    hasfile = os.path.lexists(path)
    hasstate = os.path.lexists(marker)
    require(not hasfile or hasstate, "存在未登记凭证，停止且不覆盖。")
    state = private_file(marker) if hasstate else None
    if hasstate:
        require(isinstance(state, dict) and state.get("email") == email and state.get("project") == project and state.get("uid"), "本地身份记录不匹配。")
    if "iam.googleapis.com" in missing:
        require(not hasstate, "已记录的服务账号无法核实，请检查 IAM API。")
        print("IAM API 未启用。第一阶段只启用所列服务，之后重新预检，不签发。")
        policy, action, user, custom, bound = "待查", "enable", None, None, False
    else:
        user = account_lookup(g, email)
        require(bool(user) == bool(state), "同名账号非本机登记或云端身份缺失；请人工核实，拒绝接管已有账号。")
        if user:
            require(user.get("email") == email and user.get("uniqueId") == state["uid"] and not user.get("disabled"),
                    "云端账号已变化或已停用。")
        custom = g(["iam", "roles", "describe", role_id], allow_missing=True)
        if custom is not None:
            validate_role(custom, role)
        bound = direct_bindings(g, project, email, role)
        require(not bound or (user and custom), "存在未核实的绑定，不接管。")
        if hasfile:
            require(user and custom and bound and not missing, "已有 JSON 但服务/角色不完整，请核对，不自动修复或重发。")
            verify_file(g, path, project, email)
            return
        require(not user or not list_keys(g, email), "该服务账号已有云端密钥，停止；请先核实原件和轮换需求。")
        policy = policy_status(g)
        print("组织密钥策略:", policy)
        require(not policy.startswith("禁止"), "不更改或绕过组织规则。请使用无密钥 ADC / 工作负载身份。")
        action = "issue"
        print("项目角色:", role, "| 权限:", PREDICT, "（项目级，可用于其他预测端点，不锁单模型）")
        print("新建角色:", not bool(custom), "| 新建专用账号:", not bool(user), "| 绑定角色:", not bound)
        print("将签发 1 把可长期使用并产生调用费的私钥，只写本机:", path)
    fields = [config, account, project, detail.get("projectNumber"), b["billingAccountName"], slot, action,
              missing, policy, state, bool(custom), bound, str(path)]
    tag = action + "-" + hashlib.sha256(json.dumps(fields, sort_keys=True).encode()).hexdigest()[:12]
    if not opts.approve:
        print("只读检查完成。确认以上计划后，原命令末尾追加 --approve " + tag)
        return
    require(opts.approve == tag, "计划或登录身份已变化。请去掉 --approve 后重新核对。")
    if missing:
        write(["services", "enable", *missing])
        if action == "enable":
            print("已申请启用服务，未签发。请重新只读检查。")
            return
    secure_dir(folder, create=True)
    lock = folder / ".issuing"
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        raise Stop("发现未完成的操作锁，先人工核实云端和本地，勿并发签发。") from None
    os.close(fd)
    uncertain = False
    try:
        require(not os.path.lexists(path), "目标文件已存在，停止。")
        if not custom:
            write(["iam", "roles", "create", role_id, "--title=Vertex Gemini prompt " + slot,
                   "--permissions=" + PREDICT, "--stage=GA"])
        if not user:
            require(not os.path.lexists(marker), "存在身份记录，需重新预检。")
            created = g(["iam", "service-accounts", "create", sa, "--display-name=Vertex Gemini " + slot])
            require(created.get("email") == email and created.get("uniqueId"), "账号创建结果待人工核实，未签发。")
            state = {"project": project, "email": email, "uid": created["uniqueId"]}
            with marker.open("x", encoding="utf-8") as out:
                json.dump(state, out)
        # Only retry read-only lookups for IAM propagation, never a key creation call.
        for pause in (0, 2, 4, 8, 16, 30):
            if pause:
                time.sleep(pause)
            sa_now = account_lookup(g, email)
            role_now = g(["iam", "roles", "describe", role_id], allow_missing=True)
            if sa_now and role_now:
                break
        require(sa_now and sa_now.get("uniqueId") == state["uid"] and not sa_now.get("disabled"),
                "IAM 身份未同步，请稍后重新预检。")
        validate_role(role_now, role)
        if not bound:
            write(["projects", "add-iam-policy-binding", project, "--member=serviceAccount:" + email,
                   "--role=" + role, "--condition=None"])
        require(direct_bindings(g, project, email, role), "授权未同步，尚未签发，请稍后重新预检。")
        validate_role(g(["iam", "roles", "describe", role_id]), role)
        current = account_lookup(g, email)
        require(current and current.get("uniqueId") == state["uid"] and not current.get("disabled"),
                "签发前服务账号身份有变。")
        require(not list_keys(g, email) and not os.path.lexists(path), "签发前检测到已有密钥，停止。")
        uncertain = True
        write(["iam", "service-accounts", "keys", "create", str(path), "--iam-account=" + email, "--key-file-type=json"])
        uncertain = not os.path.lexists(path)
        print("签发命令已返回；若后续核验失败，先核对 IAM，切勿重复签发。")
        verify_file(g, path, project, email)
    finally:
        if uncertain:
            print("签发结果不确定，保留本地锁。先在 IAM 核对密钥，禁止盲目重试。", file=sys.stderr)
        else:
            lock.unlink(missing_ok=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    ap.add_argument("--project", help="Google Cloud 项目 ID")
    ap.add_argument("--slot", default="app", help="专用服务账号后缀，默认 app")
    ap.add_argument("--location", default="global")
    ap.add_argument("--model", help="选填；仅展示请求地址，不调用")
    ap.add_argument("--approve", help="本人核对计划后使用的确认值")
    args = ap.parse_args()
    if not args.project:
        require(sys.stdin.isatty(), "请提供 --project 项目ID")
        args.project = input("请输入自己的 Google Cloud 项目 ID：").strip()
    execute(args)


if __name__ == "__main__":
    os.umask(0o077)
    try:
        main()
    except Stop as e:
        sys.exit("已停止：" + str(e))
    except (OSError, ValueError, TypeError, AttributeError, IndexError, KeyError, EOFError):
        sys.exit("已停止：本机文件、权限或 CLI 返回异常。请核对 IAM、项目和本地路径，勿重发或粘贴敏感输出。")
