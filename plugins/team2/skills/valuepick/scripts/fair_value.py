#!/usr/bin/env python3
"""적정주가를 가정별 민감도 표로 계산한다.

실행:
    python3 fair_value.py 005930
    python3 fair_value.py 005930 --per 6 8 10 12
    python3 fair_value.py 005930 --eps 44000 --price 255500
    python3 fair_value.py 005930 --pbr 1.0 1.5 2.0 --method pbr

필요:
    pip install yfinance   (키 불필요)

출력:
    배수 시나리오별 적정주가와 현재가 대비 괴리율. 전부 [추정].

━━━ 읽고 쓰세요 ━━━
클럽 절대 규칙 1은 "AI는 매수·매도 추천, 목표가, 기대수익률을 생성하지 않는다"이다.
이 스크립트는 그 규칙에서 **의도적으로 벗어난다** — 소유자가 직접 계산해보기로 결정했다.

그래서 설계를 이렇게 했다:
- 단일 목표주가를 내놓지 않는다. 배수를 가정으로 받고 그 가정별 결과를 나란히 낸다.
  숫자의 주인은 계산기가 아니라 배수를 고른 사람이다.
- 배수를 대신 골라주지 않는다. 기본값은 편의일 뿐이고 출력에 "이건 가정"이라고 적힌다.
- 모든 산출값은 [추정] 이고 계산식과 가정이 함께 나온다.
- 그래도 이건 '이 가격이 맞다'는 주장이 아니라 '이 배수를 믿으면 이 값이 된다'는 산수다.

클럽에 제출할 산출물에는 이 표를 빼는 것을 기본으로 하라. 넣을 거면 가정을 함께 보여라.
"""
import sys
import json
import argparse
from datetime import datetime

try:
    import yfinance as yf
except ImportError:
    sys.exit("yfinance 가 없습니다.\n\n    pip install yfinance\n")

DEFAULT_PER = [6, 8, 10, 12, 14]
DEFAULT_PBR = [0.8, 1.0, 1.3, 1.6, 2.0]


def to_symbol(code):
    c = code.strip().upper()
    return [f"{c}.KS", f"{c}.KQ"] if (c.isdigit() and len(c) == 6) else [c]


def load(code):
    for sym in to_symbol(code):
        try:
            t = yf.Ticker(sym)
            i = t.info or {}
            if not i.get("marketCap") and not i.get("currentPrice"):
                continue
            price = i.get("currentPrice")
            if price is None:
                h = t.history(period="5d")
                price = float(h["Close"].iloc[-1]) if not h.empty else None
            return {
                "심볼": sym,
                "회사명": i.get("longName") or i.get("shortName") or code,
                "통화": i.get("currency") or "",
                "현재가": price,
                "주식수": i.get("sharesOutstanding"),
                "당기순이익": i.get("netIncomeToCommon"),
                "시가총액": i.get("marketCap"),
            }
        except Exception:
            continue
    return None


def main():
    ap = argparse.ArgumentParser(description="적정주가 민감도 계산 (전부 [추정])")
    ap.add_argument("code", help="종목코드 6자리 또는 티커")
    ap.add_argument("--method", choices=["per", "pbr"], default="per")
    ap.add_argument("--per", type=float, nargs="+", help=f"PER 시나리오 (기본 {DEFAULT_PER})")
    ap.add_argument("--pbr", type=float, nargs="+", help=f"PBR 시나리오 (기본 {DEFAULT_PBR})")
    ap.add_argument("--eps", type=float, help="EPS 직접 지정 (미지정 시 당기순이익÷주식수)")
    ap.add_argument("--bps", type=float, help="BPS 직접 지정 (PBR 방식에 필요)")
    ap.add_argument("--price", type=float, help="현재가 직접 지정")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    d = load(args.code)
    if not d:
        sys.exit(f"'{args.code}' 조회 실패. 심볼을 직접 지정해보세요 (예: 005930.KS).")

    price = args.price or d["현재가"]
    if not price:
        sys.exit("현재가를 못 가져왔습니다. --price 로 지정하세요.")

    cur = d["통화"]
    if args.method == "per":
        base = args.eps
        base_label, base_note = "EPS", "당기순이익 ÷ 주식수"
        if base is None:
            ni, sh = d["당기순이익"], d["주식수"]
            if not ni or not sh:
                sys.exit("당기순이익·주식수를 못 가져왔습니다. --eps 로 직접 지정하세요.")
            if ni <= 0:
                sys.exit(f"{d['회사명']} 는 당기순이익이 적자입니다 — PER 방식이 정의되지 않습니다.\n"
                         f"  --method pbr 로 시도하거나, 흑자 전환 후 다시 보세요.")
            base = ni / sh
        multiples = args.per or DEFAULT_PER
        mlabel = "PER"
    else:
        base = args.bps
        base_label, base_note = "BPS", "자본총계 ÷ 주식수 (DART 자본총계 사용 권장)"
        if base is None:
            sys.exit("BPS 를 --bps 로 지정하세요. DART 자본총계 ÷ 주식수로 계산합니다.")
        multiples = args.pbr or DEFAULT_PBR
        mlabel = "PBR"

    rows = []
    for m in sorted(multiples):
        fv = base * m
        rows.append({"배수": m, "적정주가": fv, "괴리율": (fv / price - 1) * 100})

    if args.json:
        print(json.dumps({**d, "기준값": base, "기준": base_label,
                          "시나리오": rows, "현재가": price}, ensure_ascii=False, indent=2))
        return

    print(f"### {d['회사명']} ({d['심볼']}) — 적정주가 민감도 `[추정]`\n")
    print(f"*조회 {datetime.now():%Y-%m-%d} · 현재가 {price:,.0f}{cur} · "
          f"{base_label} {base:,.0f}{cur} ({base_note})*\n")
    print(f"| {mlabel} 가정 | 적정주가({cur}) | 현재가 대비 |")
    print("|---|---|---|")
    for r in rows:
        sign = "+" if r["괴리율"] >= 0 else ""
        print(f"| {r['배수']:g}배 | {r['적정주가']:,.0f} | {sign}{r['괴리율']:.1f}% |")

    print()
    print(f"- **이 표의 모든 값은 `[추정]` 입니다.** 계산식: 적정주가 = {base_label} × {mlabel} 가정")
    print(f"- {base_label} {base:,.0f}{cur} 은 최근 실적 기준입니다 — 미래 실적이 아닙니다.")
    print(f"- **{mlabel} 배수는 가정입니다. 이 스크립트가 고른 게 아니라 사용자가 고르는 값입니다.**")
    print("  동종업계 배수·과거 밴드를 근거로 직접 정하고, 그 근거를 산출물에 함께 적으세요.")
    print("- 이 표는 '이 가격이 맞다'는 주장이 아니라 '이 배수를 믿으면 이 값이 된다'는 산수입니다.")
    print("- ⚠️ 클럽 절대 규칙 1(목표가 생성 금지)에서 벗어난 계산입니다. "
          "제출물에 넣을지는 직접 판단하세요.")


if __name__ == "__main__":
    main()
