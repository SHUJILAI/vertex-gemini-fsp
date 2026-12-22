#!/usr/bin/env python3
"""可选付费单次生成：仅用当前安装者的专用本地 JSON。"""
import argparse
import sys
from vertex import names, endpoint, secure_dir, read_key, Stop


def run(opts):
    url = endpoint(opts.project, opts.location, opts.model)
    _, email, folder = names(opts.project, opts.slot)
    print("服务账号:", email, "\n请求地址:", url)
    print("输入: Reply OK. | 输出上限: 64 tokens | 单次、不自动重试；费用按实际模型计。")
    if not opts.one_paid_call:
        print("仅预览；未发请求。")
        return 0
    secure_dir(folder)
    info = read_key(folder / "service-account.json", opts.project, email)
    try:
        from google.oauth2.service_account import Credentials
        from google.auth.transport.requests import Request
        import requests
    except ImportError:
        raise Stop("请先在本机隔离环境安装 google-auth 和 requests。") from None
    with requests.Session() as session:
        session.trust_env = False
        session.mount("https://", requests.adapters.HTTPAdapter(max_retries=0))
        credentials = Credentials.from_service_account_info(info, scopes=["https://www.googleapis.com/auth/cloud-platform"])
        credentials.refresh(Request(session=session))
        result = session.post(url, headers={"Authorization": "Bearer " + credentials.token},
                              json={"contents": [{"role": "user", "parts": [{"text": "Reply OK."}]}],
                                    "generationConfig": {"maxOutputTokens": 64}},
                              timeout=(8, 65), allow_redirects=False)
    print("HTTP", result.status_code)
    if result.status_code != 200:
        advice = {400: "检查请求字段及模型版本。", 401: "检查凭证、系统时间与 IAM 生效延迟。",
                  403: "检查 IAM、项目、API、结算和模型准入。", 404: "核对模型 ID 与区域。",
                  429: "查原始错误、容量和配额；不自动重试，不换 Key。"}
        print(advice.get(result.status_code, "请核对服务状态，不自动重试。"))
        return 2
    data = result.json()
    candidates = data.get("candidates") or []
    parts = candidates[0].get("content", {}).get("parts", []) if candidates else []
    answer = "".join(str(p.get("text", "")) for p in parts if not p.get("thought")).strip()
    count = data.get("usageMetadata", {}).get("totalTokenCount")
    print("正文非空:", bool(answer), "| 返回 OK:", answer.upper().rstrip(".") == "OK",
          "| 总 tokens:", count if type(count) is int else "未报告")
    print("仅验证本次请求；不会据此判定折扣或持续容量。")
    return 0 if answer else 3


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("--project", required=True)
    cli.add_argument("--slot", default="app")
    cli.add_argument("--location", default="global")
    cli.add_argument("--model", required=True)
    cli.add_argument("--one-paid-call", action="store_true", help="明确授权后才加此项，仅发送一次模型请求")
    try:
        sys.exit(run(cli.parse_args()))
    except Stop as e:
        sys.exit(str(e))
    except Exception:
        sys.exit("文件、认证、网络或响应格式异常。若请求已发可能计费；请先查日志，不重试。")
