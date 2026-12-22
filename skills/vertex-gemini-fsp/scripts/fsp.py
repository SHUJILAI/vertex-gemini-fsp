#!/usr/bin/env python3
"""离线估算 Google Cloud FSP 窗口成本，或复算同 SKU 的账单单价比。"""
import argparse
from decimal import Decimal as D, ROUND_HALF_UP
import re


def amount(x):
    if not re.fullmatch(r"[0-9]{1,12}(?:\.[0-9]{1,12})?", x):
        raise argparse.ArgumentTypeError("使用非负数字，不带美元符号或千位逗号。")
    return D(x)


def money(x):
    return str(x.quantize(D("0.01"), rounding=ROUND_HALF_UP))


def estimate(years, window, used, usage):
    ratio = D("0.8") if years == 3 else D("0.9")
    remain = window - used
    covered_net = min(usage * ratio, remain)
    overage = max(usage - covered_net / ratio, D(0))
    billed = covered_net + overage
    short = remain - covered_net
    return {"ratio": ratio, "remain": remain, "full": remain / ratio, "covered_net": covered_net,
            "overage": overage, "billed": billed, "short": short, "total": used + billed + short}


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    sub = parser.add_subparsers(dest="mode", required=True)
    sim = sub.add_parser("plan", help="忽略税费和其他协议，模拟一个结算窗口")
    sim.add_argument("--years", type=int, choices=(1, 3), required=True)
    sim.add_argument("--window", type=amount, required=True, help="本窗口实际承诺金额，非标价用量")
    sim.add_argument("--drawn", type=amount, default=D("0"), help="本窗口已抵扣承诺的净额")
    sim.add_argument("--usage", type=amount, required=True, help="后续可打折 SKU 的预计按需原价")
    chk = sub.add_parser("rate", help="同一计量单位、币种和档位的单价对比")
    chk.add_argument("--list-price", type=amount, required=True)
    chk.add_argument("--net-price", type=amount, required=True)
    opts = parser.parse_args()
    if opts.mode == "rate":
        if not opts.list_price:
            parser.error("目录单价须大于零。")
        k = opts.net_price / opts.list_price
        print(f"实付比例 {money(k*100)}%（{money(k*10)} 折），降幅 {money((1-k)*100)}%。")
        print("只复算单价比，不证明折扣来源、其他 SKU 或全月节省。")
        return
    if opts.drawn > opts.window:
        parser.error("已抵扣金额超过窗口承诺；请勿填入超额消费或标价金额。")
    s = estimate(opts.years, opts.window, opts.drawn, opts.usage)
    print(f"假设：后续用量全部可打折，{opts.years} 年方案，超额按原价，不叠加其他折扣。")
    print(f"本窗口剩余承诺 {money(s['remain'])}；若全用于该种单价，覆盖的原价用量上限约 {money(s['full'])}。")
    print(f"本次预计折后抵扣 {money(s['covered_net'])}；超出部分 {money(s['overage'])}；预计期末未用补差 {money(s['short'])}。")
    print(f"窗口合计估算 {money(s['total'])}（已抵扣 + 后续折后 + 超额 + 未用补差），不含税费、非覆盖项或先前额外费用。")
    if not opts.drawn:
        print("相对纯按需预计节省（负值即更贵）:", money(opts.usage - s["total"]))
    print("这是测算，不读取账户、不下单，也不建议为耗尽承诺制造请求。")


if __name__ == "__main__":
    main()
