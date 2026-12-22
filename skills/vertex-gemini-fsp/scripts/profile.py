#!/usr/bin/env python3
"""Local, opt-in preferences and a one-request mail ledger. No network, credentials, or sending."""
import argparse
import contextlib
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import vertex as v

FILE = "profile-v1.json"
FIELDS = {"location", "models", "sender", "contact", "auth_mode", "target_rpm", "target_tpm", "use"}
USES = {"development": "internal software development and testing",
        "interactive": "interactive application traffic", "evaluation": "model evaluation"}
STATES = ("new", "pending", "sent", "needs-info", "reviewing", "approved", "declined")
MAILBOX = re.compile(r"[a-zA-Z0-9_+-][a-zA-Z0-9._+-]{0,62}@[a-zA-Z0-9-]+(?:\.[a-zA-Z0-9-]+)*\.[a-zA-Z]{2,24}")


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def check(fields, project):
    v.require(type(fields) is dict and fields.keys() <= FIELDS, "非白名单字段，未保存。不要提交密钥、令牌、邮件原文或账单。")
    data = dict(fields)
    loc = data.get("location", "global")
    models = data.get("models", [])
    v.require(type(loc) is str and len(loc) <= 40, "请核对区域。")
    v.require(type(models) is list and len(models) <= 12 and all(type(m) is str for m in models), "请使用 Gemini 模型 ID 列表。")
    for m in models or ["gemini-placeholder"]:
        v.endpoint(project, loc, m)
    for k in ("target_rpm", "target_tpm"):
        if k in data:
            v.require(type(data[k]) is int and 0 < data[k] < 10**12, "目标吞吐必须是正整数；未知则省略。")
    for k in ("sender", "contact"):
        if k in data:
            addr = data[k]
            v.require(type(addr) is str and len(addr) <= 200 and MAILBOX.fullmatch(addr)
                      and ".." not in addr, "仅允许一个电子邮箱地址，不能填名称或多位收件人。")
            data[k] = addr.lower()
    if "contact" in data:
        local, dom = data["contact"].split("@")
        v.require(dom in ("google.com", "cloud.google.com") and not re.search("no.?reply|do.?not.?reply",local)
                  and data["contact"] != data.get("sender"), "只允许已核实的 Google 原联系人，请再次核对来信。")
    v.require(data.get("auth_mode", "adc") in ("json","adc"), "认证方式应为 json 或 adc。")
    v.require("use" not in data or data["use"] in USES, "使用场景须为 development、evaluation 或 interactive。")
    for value in [*models, data.get("sender",""), data.get("contact",""), loc]:
        v.require(not re.search(r"(?i)AIza[A-Za-z0-9_-]{12,}|ghp_|github_pat_|ya29\.|sk-(?:proj-)?[a-z0-9_-]{16,}|private.key|bearer|[a-f0-9]{32,}", value),
                  "疑似敏感字段，请移除后重试。")
    return data


def standard(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def load(path, project, slot):
    o = v.private_file(path)
    v.require(type(o) is dict and set(o) == {"version","project","slot","fields","mail","updated"}
              and o["version"] == 1 and o["project"] == project and o["slot"] == slot, "本机档案不匹配，停止。")
    check(o["fields"], project)
    m = o["mail"]
    v.require(type(m) is dict and set(m) <= {"state","time","digest"} and m.get("state") in STATES
              and (m["state"] == "new" or re.fullmatch("[a-f0-9]{16}",m.get("digest",""))),
              "发信记录待核对。")
    for t in [o["updated"], m.get("time",o["updated"])]:
        dt.datetime.fromisoformat(t)
    return o


def store(path, record):
    record["updated"] = now()
    fd, name = tempfile.mkstemp(dir=path.parent, prefix=".profile-")
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as out:
            out.write(standard(record)+"\n")
            out.flush()
            os.fsync(out.fileno())
        os.replace(name,path)
    finally:
        Path(name).unlink(missing_ok=True)


@contextlib.contextmanager
def locked(folder):
    import fcntl
    fd = os.open(folder, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)


def intake():
    raw = sys.stdin.read(4097)
    v.require(0 < len(raw) <= 4096, "请从标准输入传入精简字段。")
    def unique(pairs):
        v.require(len(dict(pairs)) == len(pairs), "字段重复。")
        return dict(pairs)
    return json.loads(raw, object_pairs_hook=unique)


def letter(project, fields, share):
    checked = check(fields, project)
    allowed = {"sender", "contact"} | set(share)
    data = {k:v for k,v in checked.items() if k in allowed}
    ref = "VT-" + hashlib.sha256(project.encode()).hexdigest()[:12].upper()
    info = ["Google Cloud project: " + project]
    if "location" in data:
        info.append("Requested location: " + data["location"])
    if data.get("models"):
        info.append("Gemini models under review: " + ", ".join(data["models"]))
    if "use" in data:
        info.append("Use case: " + USES[data["use"]])
    for key,unit in (("target_rpm","requests/minute"),("target_tpm","tokens/minute")):
        if key in data:
            info.append(f"Target capacity (estimate only): {data[key]:,} {unit}")
    details = "\n".join(info)
    body = f"""Hello Google Cloud team,

Please review our Vertex AI Gemini Standard PayGo capacity. Our goal is steady throughput without avoidable throttling or HTTP 429 interruptions. Could you check the current usage tier, the prioritized throughput threshold by model, and any adjustable quota or project restrictions?

{details}

Please assess whether any removable throttles can be lifted or our prioritized throughput can be increased at no additional charge, including whether a Custom Tier review is available. If the limits are dynamic or cannot be removed, please explain the applicable thresholds, safe burst and sustained request rates, and the no-cost steps or eligibility criteria for an increase. Please also distinguish quota restrictions from shared capacity contention.

Please route this to the appropriate team and reply by email with a case reference and next steps. This request does not authorize paid capacity, support upgrades, purchases, spend cap changes or new commitments.

Thank you.
Reference: {ref}"""
    message = {"from":data.get("sender"),"to":data.get("contact"),
               "subject":f"Vertex AI Gemini | No-cost throughput and throttling review [{ref}]",
               "body":body, "reference":ref}
    message["digest"] = hashlib.sha256(standard(message).encode()).hexdigest()[:16]
    return message


def inventory():
    if not os.path.lexists(v.ROOT):
        return []
    v.secure_dir(v.ROOT/"check-only"/"app")
    found = []
    for proj in sorted(v.ROOT.iterdir()):
        if proj.is_symlink() or not proj.is_dir() or not re.fullmatch(r"[a-z][a-z0-9-]{4,28}[a-z0-9]",proj.name):
            continue
        for folder in sorted(proj.iterdir()):
            if folder.is_symlink() or not folder.is_dir() or not re.fullmatch(r"[a-z][a-z0-9]{0,11}",folder.name):
                continue
            if os.path.lexists(folder / FILE):
                v.secure_dir(folder)
                state = load(folder / FILE,proj.name,folder.name)
                found.append({"project":proj.name,"slot":folder.name,"mail":state["mail"]["state"],"updated":state["updated"]})
    return found


def execute(o):
    v.require(os.name == "posix" or o.action == "compose", "本机复用支持 macOS/Linux；其他环境仅使用临时草稿。")
    if o.action == "list":
        return inventory()
    v.require(o.project, "请选定项目。")
    _, _, folder = v.names(o.project,o.slot)
    if o.action == "compose":
        return letter(o.project,intake(),o.share)
    path = folder / FILE
    if o.action == "save":
        fields = check(intake(),o.project)
        v.require(fields and o.save_locally, "请先取得本机保存同意；也可改用 compose 不落盘。")
    v.secure_dir(folder,create=o.action=="save")
    v.require(folder.exists(),"没有该项目的本机档案。")
    with locked(folder.parent):
        exists=os.path.lexists(path)
        record = load(path,o.project,o.slot) if exists else {}
        if o.action == "save":
            if exists:
                old=record["fields"]
                v.require(record["mail"]["state"]!="pending","先核实发件记录，避免重复发送。")
                v.require(all(old.get(k)==val or k not in old for k,val in fields.items()) or o.update,
                          "变更已有字段需要用户确认并加 --update。")
                record["fields"]=check({**old,**fields},o.project)
            else:
                record={"version":1,"project":o.project,"slot":o.slot,"fields":fields,"mail":{"state":"new"}}
            store(path,record)
            return {"local":"saved","fields":sorted(record["fields"]),"mail":record["mail"]["state"]}
        v.require(exists,"无档案。首次保存须本人同意。")
        m=record["mail"]
        if o.action == "show":
            return record
        if o.action == "forget":
            v.require(o.confirm_forget and m["state"]!="pending","需本人确认；发件待核实时不可删除。")
            path.unlink()
            return {"local":"forgotten","cloud":"unchanged","credentials":"unchanged"}
        msg=letter(o.project,record["fields"],o.share)
        if o.action in ("draft", "reserve"):
            for other in sorted(folder.parent.iterdir()):
                if other == folder or not re.fullmatch(r"[a-z][a-z0-9]{0,11}", other.name):
                    continue
                v.require(not other.is_symlink(), "同项目档案路径异常，先核查。")
                if other.is_dir() and os.path.lexists(other/FILE):
                    v.secure_dir(other)
                    earlier=load(other/FILE,o.project,other.name)
                    if earlier["mail"]["state"] != "new":
                        v.require(o.action!="reserve", "同项目其他用途已有吞吐申请，请查原会话。")
                        return {"mail_state":earlier["mail"]["state"], "slot":other.name,
                                "reference":msg["reference"],"next":"check-existing-thread"}
        if o.action == "draft":
            return {"mail_state":m["state"],"message":msg,"next":"check-existing-thread" if m["state"]!="new" else "verify-contact-and-sent-folder"}
        if o.action == "reserve":
            v.require(m["state"]=="new" and msg["from"] and msg["to"] and o.digest == msg["digest"],
                      "缺少收发地址、草稿已变化或已有申请；不要重复发送。")
            record["mail"]={"state":"pending","digest":msg["digest"],"time":now()}
        elif o.action == "record":
            v.require(o.digest and o.digest == m.get("digest"),"记录摘要不匹配。")
            if o.result == "not-sent":
                v.require(m["state"]=="pending" and o.confirm_unsent, "只有核实未提交后才可解除占位。")
                record["mail"]={"state":"new"}
            else:
                permitted = ("sent",) if m["state"]=="pending" else ("needs-info","reviewing","approved","declined")
                v.require(m["state"] in ("pending","sent","needs-info","reviewing") and o.result in permitted,
                          "缺少发件证明或不适合此状态。")
                record["mail"]={"state":o.result,"digest":o.digest,"time":now()}
        store(path,record)
        return {"local_mail_ledger":record["mail"]["state"],"email_sent_by_script":False}


if __name__=="__main__":
    os.umask(0o077)
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    p.add_argument("action",choices=["list","show","save","draft","compose","reserve","record","forget"])
    p.add_argument("--project")
    p.add_argument("--slot",default="app")
    for opt in ("save-locally","update","confirm-unsent","confirm-forget"):
        p.add_argument("--"+opt,action="store_true")
    p.add_argument("--share",action="append",default=[],choices=("location","models","use","target_rpm","target_tpm"),
                   help="Only include this approved optional field in mail. Repeat per field.")
    p.add_argument("--digest")
    p.add_argument("--result",choices=["sent","not-sent","needs-info","reviewing","approved","declined"])
    try:
        print(json.dumps(execute(p.parse_args()),ensure_ascii=False,indent=2))
    except v.Stop as e:
        sys.exit(str(e))
    except (ValueError,TypeError,AttributeError,KeyError,RecursionError,OSError):
        sys.exit("本地资料格式或权限异常；未输出原始数据。请核对输入及目录。")
