#!/usr/bin/env python3
"""二手手机利润/报价/库存汇总计算器（无第三方依赖）。

示例：
  profit.py calc --buy 1200 --parts 100 --shipping-out 15 \
      --fee-rate 0.6% --reserve-rate 3% --sell 1800
  profit.py calc --buy 1200 --parts 100 --target-profit 250
  profit.py summary --file inventory.csv
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from datetime import date, datetime
from pathlib import Path
from typing import Any

VERSION = "1.0"


def money(value: str) -> float:
    if value is None:
        return 0.0
    s = str(value).strip().replace(",", "").replace("¥", "").replace("￥", "").replace("元", "")
    if not s:
        return 0.0
    try:
        number = float(s)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"金额格式不对：{value!r}") from exc
    if not math.isfinite(number):
        raise argparse.ArgumentTypeError(f"金额不是有效数字：{value!r}")
    return number


def rate(value: str) -> float:
    if value is None:
        return 0.0
    s = str(value).strip()
    if not s:
        return 0.0
    try:
        if s.endswith("%"):
            number = float(s[:-1]) / 100.0
        else:
            number = float(s)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"费率格式不对：{value!r}（用 0.006 或 0.6%）") from exc
    if not math.isfinite(number) or number < 0 or number >= 1:
        raise argparse.ArgumentTypeError(f"费率应在 0 到 1 之间：{value!r}（用 0.006 或 0.6%）")
    return number


def pct(value: float | None) -> str:
    if value is None:
        return "—"
    return f"{value * 100:.2f}%"


def yuan(value: float | None) -> str:
    if value is None:
        return "—"
    return f"¥{value:,.2f}"


def rounded(value: float | None, digits: int = 2) -> float | None:
    if value is None:
        return None
    return round(value, digits)


def build_result(args: argparse.Namespace) -> dict[str, Any]:
    amounts = {
        "buy": args.buy,
        "parts": args.parts,
        "labor": args.labor,
        "shipping_in": args.shipping_in,
        "shipping_out": args.shipping_out,
        "fixed_fees": args.fixed_fees,
        "promo": args.promo,
        "misc": args.misc,
    }
    for key, value in amounts.items():
        if value < 0:
            raise ValueError(f"{key} 不能是负数")
    if args.hold_days < 0:
        raise ValueError("--hold-days 不能是负数")

    fee_rate = args.fee_rate
    reserve_rate = args.reserve_rate
    return_loss_rate = args.return_loss_rate
    variable_rate = fee_rate + reserve_rate + return_loss_rate
    if variable_rate >= 1:
        raise ValueError("平台费率 + 售后准备金率 + 退货损耗率必须小于 100%")

    fixed_cost = (
        args.buy + args.parts + args.labor + args.shipping_in
        + args.shipping_out + args.fixed_fees + args.promo + args.misc
    )
    capital = args.buy + args.parts + args.labor + args.shipping_in
    break_even = fixed_cost / (1 - variable_rate) if fixed_cost > 0 else 0.0

    mode = "default"
    if args.sell is not None:
        mode = "sell"
        price = args.sell
        target_label = "按售价"
    elif args.target_profit is not None:
        mode = "target_profit"
        price = (fixed_cost + args.target_profit) / (1 - variable_rate)
        target_label = f"按目标利润 {yuan(args.target_profit)}"
    elif args.target_margin is not None:
        mode = "target_margin"
        if variable_rate + args.target_margin >= 1:
            raise ValueError("费率合计 + 目标净利率必须小于 100%")
        price = fixed_cost / (1 - variable_rate - args.target_margin)
        target_label = f"按目标净利率 {pct(args.target_margin)}"
    else:
        mode = "default"
        default_margin = 0.20
        if variable_rate + default_margin >= 1:
            raise ValueError("费率合计过高，无法按默认 20% 目标净利率试算")
        price = fixed_cost / (1 - variable_rate - default_margin)
        target_label = "未指定售价/目标，按目标净利率 20% 试算"

    if price < 0:
        raise ValueError("计算出的售价为负数，请检查输入")

    net_profit = price - fixed_cost - price * variable_rate
    direct_profit = price - (args.buy + args.parts + args.labor + args.shipping_in)
    margin = net_profit / price if price > 0 else 0.0
    roi = net_profit / capital if capital > 0 else None
    annualized_roi = (roi * 365 / args.hold_days) if (roi is not None and args.hold_days > 0) else None

    return {
        "version": VERSION,
        "mode": mode,
        "label": target_label,
        "inputs": {**amounts, "fee_rate": fee_rate, "reserve_rate": reserve_rate,
                   "return_loss_rate": return_loss_rate, "sell": args.sell,
                   "target_profit": args.target_profit, "target_margin": args.target_margin,
                   "hold_days": args.hold_days},
        "costs": {
            "total_fixed_cost": rounded(fixed_cost),
            "capital_tied": rounded(capital),
            "variable_rate": rounded(variable_rate, 6),
        },
        "result": {
            "price": rounded(price),
            "break_even_price": rounded(break_even),
            "net_profit": rounded(net_profit),
            "direct_profit": rounded(direct_profit),
            "net_margin_rate": rounded(margin, 6),
            "roi": rounded(roi, 6),
            "annualized_roi": rounded(annualized_roi, 6),
        },
    }


def print_calc(result: dict[str, Any]) -> None:
    costs = result["costs"]
    res = result["result"]
    inputs = result["inputs"]
    print(f"=== 成本 ===")
    print(f"收货价        {yuan(inputs['buy'])}")
    print(f"配件/人工      {yuan(inputs['parts'] + inputs['labor'])}")
    print(f"入货运费      {yuan(inputs['shipping_in'])}")
    print(f"出运/固定费/推广/杂费  {yuan(inputs['shipping_out'] + inputs['fixed_fees'] + inputs['promo'] + inputs['misc'])}")
    print(f"总固定成本    {yuan(costs['total_fixed_cost'])}")
    print(f"资金占用      {yuan(costs['capital_tied'])}")
    print(f"费率合计      {pct(costs['variable_rate'])}（平台 {pct(inputs['fee_rate'])} + 售后 {pct(inputs['reserve_rate'])} + 退货损耗 {pct(inputs['return_loss_rate'])}）")
    print("=== 结果 ===")
    print(f"保本售价      {yuan(res['break_even_price'])}")
    print(f"{result['label']}  {yuan(res['price'])}")
    print(f"预计净利      {yuan(res['net_profit'])}")
    print(f"净利率        {pct(res['net_margin_rate'])}")
    print(f"ROI           {pct(res['roi'])}")
    if res["annualized_roi"] is not None:
        print(f"年化 ROI      {pct(res['annualized_roi'])}（按 {inputs['hold_days']} 天持有）")
    print(f"毛利（未扣出运/平台/售后）  {yuan(res['direct_profit'])}")


# ---------- inventory summary ----------

def clean(value: Any) -> str:
    return "" if value is None else str(value).strip()


def num(row: dict[str, str], key: str) -> float:
    raw = clean(row.get(key))
    if not raw:
        return 0.0
    raw = raw.replace(",", "").replace("¥", "").replace("￥", "").replace("元", "")
    try:
        return float(raw)
    except ValueError:
        return 0.0


def parse_date(raw: str) -> date | None:
    s = clean(raw)
    if not s:
        return None
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%Y.%m.%d"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    return None


def summary(args: argparse.Namespace) -> dict[str, Any]:
    path = Path(args.file).expanduser()
    if not path.is_file():
        raise FileNotFoundError(f"找不到台账文件：{path}")

    sold_rows: list[dict[str, Any]] = []
    stock_rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames:
            raise ValueError("CSV 没有表头")
        for raw in reader:
            row = {clean(k).lower(): clean(v) for k, v in raw.items() if k is not None}
            if not any(row.values()):
                continue
            status = row.get("status", "").lower()
            sold_price = num(row, "sold_price")
            sold_status = {"sold", "已售", "已卖", "已卖出", "成交", "已出"}
            stock_status = {"in_stock", "在库", "库存", "待售", "已上架", "未售"}
            if status in sold_status:
                is_sold = True
            elif status in stock_status:
                is_sold = False
            else:
                is_sold = sold_price > 0

            buy = num(row, "buy_price")
            parts = num(row, "parts_cost")
            labor = num(row, "labor_cost")
            shipping_in = num(row, "shipping_in_cost")
            shipping_out = num(row, "shipping_out_cost")
            platform_fee = num(row, "platform_fee")
            other = num(row, "other_cost")
            capital = buy + parts + labor + shipping_in
            total_cost = capital + shipping_out + platform_fee + other

            buy_date = parse_date(row.get("buy_date", ""))
            sold_date = parse_date(row.get("sold_date", ""))
            hold_days_raw = row.get("hold_days", "")
            hold_days: float | None = None
            if hold_days_raw:
                try:
                    hold_days = float(hold_days_raw.replace("天", "").strip())
                except ValueError:
                    hold_days = None
            if hold_days is None and is_sold and buy_date and sold_date:
                hold_days = float((sold_date - buy_date).days)

            item = {
                "sku": row.get("sku", ""),
                "model": row.get("model", ""),
                "status": status or ("sold" if is_sold else "in_stock"),
                "buy_price": rounded(buy),
                "capital": rounded(capital),
                "total_cost": rounded(total_cost),
                "listed_price": rounded(num(row, "listed_price")) if row.get("listed_price") else None,
                "sold_price": rounded(sold_price) if is_sold else None,
                "hold_days": rounded(hold_days, 1) if hold_days is not None else None,
            }

            if is_sold:
                net = sold_price - total_cost
                item["net_profit"] = rounded(net)
                item["net_margin_rate"] = rounded(net / sold_price, 6) if sold_price > 0 else None
                item["roi"] = rounded(net / capital, 6) if capital > 0 else None
                sold_rows.append(item)
            else:
                age_days = None
                if buy_date:
                    age_days = (date.today() - buy_date).days
                item["age_days"] = age_days
                stock_rows.append(item)

    revenue = sum(item["sold_price"] or 0.0 for item in sold_rows)
    total_cost = sum(item["total_cost"] or 0.0 for item in sold_rows)
    net_profit = revenue - total_cost
    capital_sold = sum(item["capital"] or 0.0 for item in sold_rows)
    hold_values = [item["hold_days"] for item in sold_rows if item["hold_days"] is not None]
    stock_capital = sum(item["capital"] or 0.0 for item in stock_rows)
    sell_through = (len(sold_rows) / (len(sold_rows) + len(stock_rows))) if (sold_rows or stock_rows) else None
    total_all = len(sold_rows) + len(stock_rows)

    negative = [item for item in sold_rows if (item["net_profit"] or 0) < 0]
    slow = [item for item in stock_rows if (item.get("age_days") or 0) >= args.slow_days]

    return {
        "version": VERSION,
        "file": str(path),
        "counts": {
            "total": total_all,
            "sold": len(sold_rows),
            "in_stock": len(stock_rows),
            "sell_through": rounded(sell_through, 6) if sell_through is not None else None,
        },
        "sold": {
            "revenue": rounded(revenue),
            "cost": rounded(total_cost),
            "net_profit": rounded(net_profit),
            "net_margin_rate": rounded(net_profit / revenue, 6) if revenue > 0 else None,
            "capital": rounded(capital_sold),
            "roi": rounded(net_profit / capital_sold, 6) if capital_sold > 0 else None,
            "avg_hold_days": rounded(sum(hold_values) / len(hold_values), 1) if hold_values else None,
            "negative_skus": [item["sku"] for item in negative],
        },
        "in_stock": {
            "capital_tied": rounded(stock_capital),
            "slow_days": args.slow_days,
            "slow_skus": [item["sku"] for item in slow],
        },
        "rows": {"sold": sold_rows, "in_stock": stock_rows},
    }


def print_summary(result: dict[str, Any]) -> None:
    c = result["counts"]
    s = result["sold"]
    stock = result["in_stock"]
    print("=== 库存台账汇总 ===")
    print(f"文件          {result['file']}")
    print(f"总条数        {c['total']}（已售 {c['sold']} / 在库 {c['in_stock']}）")
    print(f"售罄率        {pct(c['sell_through'])}")
    print("=== 已售 ===")
    print(f"收入          {yuan(s['revenue'])}")
    print(f"成本          {yuan(s['cost'])}")
    print(f"净利          {yuan(s['net_profit'])}")
    print(f"净利率        {pct(s['net_margin_rate'])}")
    print(f"投入资金      {yuan(s['capital'])}")
    print(f"ROI           {pct(s['roi'])}")
    print(f"平均周转      {s['avg_hold_days'] if s['avg_hold_days'] is not None else '—'} 天")
    print("=== 在库 ===")
    print(f"占用资金      {yuan(stock['capital_tied'])}")
    if stock["slow_skus"]:
        print(f"超过 {stock['slow_days']} 天慢销  {len(stock['slow_skus'])} 台：{', '.join(stock['slow_skus'][:8])}")
    if s["negative_skus"]:
        print(f"亏损单        {len(s['negative_skus'])} 台：{', '.join(s['negative_skus'][:8])}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="二手手机利润/报价/库存汇总计算器",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--version", action="version", version=VERSION)
    sub = parser.add_subparsers(dest="command", required=True)

    calc = sub.add_parser("calc", help="按售价或目标利润计算报价")
    calc.add_argument("--buy", type=money, default=0.0, help="收货价")
    calc.add_argument("--parts", type=money, default=0.0, help="配件成本")
    calc.add_argument("--labor", type=money, default=0.0, help="人工/维修费")
    calc.add_argument("--shipping-in", type=money, default=0.0, help="入货运费")
    calc.add_argument("--shipping-out", type=money, default=0.0, help="出货运费")
    calc.add_argument("--fixed-fees", type=money, default=0.0, help="固定平台费/验货费/保价费")
    calc.add_argument("--promo", type=money, default=0.0, help="推广费")
    calc.add_argument("--misc", type=money, default=0.0, help="杂费/耗材")
    calc.add_argument("--fee-rate", type=rate, default=0.0, help="平台费率，如 0.006 或 0.6%%")
    calc.add_argument("--reserve-rate", type=rate, default=0.0, help="售后准备金率，如 3%%")
    calc.add_argument("--return-loss-rate", type=rate, default=0.0, help="退货损耗率")
    target = calc.add_mutually_exclusive_group()
    target.add_argument("--sell", type=money, help="预计售价")
    target.add_argument("--target-profit", type=money, help="目标利润（元）")
    target.add_argument("--target-margin", type=rate, help="目标净利率，如 20%%")
    calc.add_argument("--hold-days", type=int, default=0, help="预计持有天数，用于年化 ROI")
    calc.add_argument("--json", action="store_true", help="输出 JSON")
    calc.set_defaults(func=run_calc)

    summ = sub.add_parser("summary", help="汇总 inventory.csv")
    summ.add_argument("--file", required=True, help="库存台账 CSV 路径")
    summ.add_argument("--slow-days", type=int, default=30, help="慢销天数阈值（默认 30）")
    summ.add_argument("--json", action="store_true", help="输出 JSON")
    summ.set_defaults(func=run_summary)

    args = parser.parse_args()
    try:
        return args.func(args)
    except (ValueError, FileNotFoundError) as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2


def run_calc(args: argparse.Namespace) -> int:
    result = build_result(args)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print_calc(result)
    return 0


def run_summary(args: argparse.Namespace) -> int:
    if args.slow_days < 0:
        raise ValueError("--slow-days 不能是负数")
    result = summary(args)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print_summary(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
