#!/usr/bin/env python3
"""적자 기업을 이익이 아닌 축으로 잰다 — 생존력·성장성·매출배수.

실행:
    python3 loss_profile.py 141080
    python3 loss_profile.py 141080 196170 328130 --json

필요:
    pip install yfinance   (키 불필요)

왜 따로 있나:
PER과 EV/EBITDA는 적자 기업에서 음수이거나 정의되지 않는다. "낮을수록 싸다"를
그대로 적용하면 **적자가 심할수록 싸게 채점된다.** 실제로 리가켐바이오의
EV/EBITDA는 −26.08 로, 셀트리온 31.24 보다 "싼" 값이 된다. 그래서 적자 기업은
이 스크립트의 축으로 따로 잰다.

축 (valuepick 적자 프로파일):
    성장성 40  매출 성장률 — 이익 성장률은 정의되지 않는다
    생존력 40  런웨이·유동비율·부채비율 — 흑자 기업의 '수익성 40'을 대체한다
    밸류    20  PSR·PBR — PER·EV/EBITDA는 쓰지 않는다

런웨이가 이 표의 핵심이다. 적자 기업의 첫 번째 위험은 비싼 것이 아니라
**돈이 떨어지는 것**이다.

라벨:
- Yahoo 조회값은 [2차]. 런웨이·PSR 등 계산값은 [추정] 이고 계산식을 함께 낸다.
- 값이 없으면 unknown. 지어내지 않는다.
"""
import sys
import json
import argparse
from datetime import datetime

try:
    import yfinance as yf
except ImportError:
    sys.exit("yfinance 가 없습니다.\n\n    pip install yfinance\n")

SRC = "https://finance.yahoo.com"
RUNWAY_ALERT = 2.0     # 년. 이보다 짧으면 증자·차입이 임박했다고 본다


def to_symbol(code):
    c = code.strip().upper()
    return [f"{c}.KS", f"{c}.KQ"] if (c.isdigit() and len(c) == 6) else [c]


def fetch(code):
    for sym in to_symbol(code):
        try:
            i = yf.Ticker(sym).info or {}
            if not (i.get("currentPrice") or i.get("marketCap")):
                continue

            cash, debt = i.get("totalCash"), i.get("totalDebt")
            net_cash = (cash - debt) if (cash is not None and debt is not None) else None

            # 현금소진은 잉여현금흐름이 음수일 때만 존재한다. 양수면 소진이 없다.
            fcf = i.get("freeCashflow")
            burn = -fcf if (fcf is not None and fcf < 0) else None

            if burn and net_cash is not None:
                runway = net_cash / burn if net_cash > 0 else 0.0
            elif fcf is not None and fcf >= 0:
                runway = float("inf")          # 현금을 벌고 있다
            else:
                runway = None

            rev, mcap = i.get("totalRevenue"), i.get("marketCap")
            psr = (mcap / rev) if (mcap and rev and rev > 0) else None

            return {
                "입력": code, "심볼": sym,
                "회사명": i.get("longName") or i.get("shortName") or code,
                "통화": i.get("currency") or "",
                "시가총액": mcap,
                "매출": rev,
                "매출성장률": i.get("revenueGrowth"),
                "매출총이익률": i.get("grossMargins"),
                "순현금": net_cash,
                "연간소진": burn,
                "런웨이": runway,
                "유동비율": i.get("currentRatio"),
                "부채비율": i.get("debtToEquity"),
                "PSR": psr,
                "영업현금흐름": i.get("operatingCashflow"),
            }
        except Exception:
            continue
    return {"입력": code, "회사명": "unknown", "오류": "조회 실패"}


def eok(v):
    return "unknown" if v is None else f"{v / 1e8:,.0f}"


def pct(v):
    return "unknown" if v is None else f"{v * 100:,.1f}"


def yrs(v):
    if v is None:
        return "unknown"
    if v == float("inf"):
        return "소진없음"
    return f"{v:,.1f}"


def main():
    ap = argparse.ArgumentParser(description="적자 기업 생존력·성장성 프로파일")
    ap.add_argument("codes", nargs="+", help="종목코드 6자리 또는 티커")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    rows = [fetch(c) for c in args.codes]
    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2, default=str))
        return

    ok = [r for r in rows if "오류" not in r]
    cur = (ok[0].get("통화") if ok else "") or ""

    print("### 적자 기업 프로파일 — 생존력 축\n")
    print(f"*Yahoo Finance · 조회 {datetime.now():%Y-%m-%d} · [출처]({SRC})*\n")
    print(f"| 기업 | 순현금(억{cur}) | 연간소진(억{cur}) | **런웨이(년)** | 유동비율 | 부채비율(%) |")
    print("|---|---|---|---|---|---|")
    for r in ok:
        print(f"| {r['회사명']} | {eok(r['순현금'])} | {eok(r['연간소진'])} "
              f"| **{yrs(r['런웨이'])}** | {r['유동비율'] or 'unknown'} | {r['부채비율'] or 'unknown'} |")

    print("\n### 성장성·밸류에이션 축\n")
    print(f"| 기업 | 매출(억{cur}) | 매출성장률(%) | 매출총이익률(%) | PSR |")
    print("|---|---|---|---|---|")
    for r in ok:
        psr = f"{r['PSR']:,.1f}" if r["PSR"] else "unknown"
        print(f"| {r['회사명']} | {eok(r['매출'])} | {pct(r['매출성장률'])} "
              f"| {pct(r['매출총이익률'])} | {psr} |")

    print()
    print("- 조회값은 `[2차]`, **런웨이·PSR은 계산값 `[추정]`** 입니다.")
    print("  런웨이 = 순현금 ÷ 연간 현금소진(잉여현금흐름의 음수분) · PSR = 시가총액 ÷ 매출")
    print("- **PER·EV/EBITDA를 일부러 뺐습니다.** 적자에서는 음수가 되어 "
          "'적자가 심할수록 싸다'로 뒤집힙니다.")

    short = [r for r in ok if isinstance(r["런웨이"], float)
             and r["런웨이"] != float("inf") and r["런웨이"] < RUNWAY_ALERT]
    if short:
        names = ", ".join(f"{r['회사명']}({yrs(r['런웨이'])}년)" for r in short)
        print(f"- ⚠️ **런웨이가 {RUNWAY_ALERT:g}년 미만: {names}.** "
              f"증자나 차입이 임박했다는 뜻이고, 증자는 기존 주주 지분을 희석시킵니다. "
              f"공시에서 자금조달 계획을 먼저 확인하세요.")

    noburn = [r for r in ok if r["런웨이"] == float("inf")]
    if noburn:
        print(f"- {', '.join(r['회사명'] for r in noburn)} 는 잉여현금흐름이 양수라 "
              f"현금소진이 없습니다 — 회계상 적자여도 현금은 벌고 있습니다. "
              f"이 경우 런웨이는 위험 신호가 아닙니다.")

    # 순현금이 음수면 현금보다 차입이 많다. FCF가 양수라 '소진없음'으로 찍히는 바람에
    # 이 신호가 묻히기 쉬워 따로 짚는다.
    netdebt = [r for r in ok if r["순현금"] is not None and r["순현금"] < 0]
    if netdebt:
        names = ", ".join(f"{r['회사명']}({eok(r['순현금'])}억)" for r in netdebt)
        print(f"- ⚠️ **순현금이 음수인 곳: {names}.** 현금보다 차입이 많은 순차입 상태입니다. "
              f"지금은 현금을 벌고 있어 런웨이가 '소진없음'으로 나오지만, "
              f"**영업현금흐름이 꺾이면 곧바로 상환 부담이 됩니다.** 차입 만기 구조를 공시에서 확인하세요.")

    norev = [r for r in ok if not r.get("매출")]
    if norev:
        print(f"- ⚠️ {', '.join(r['회사명'] for r in norev)} 는 매출이 없습니다. "
              f"PSR도 정의되지 않으므로 **스코어를 매기지 마세요.** "
              f"파이프라인 단계·기술이전 실적 같은 비재무 축은 사람이 판단해야 합니다.")

    failed = [r["입력"] for r in rows if "오류" in r]
    if failed:
        print(f"- 조회 실패: {', '.join(failed)}")


if __name__ == "__main__":
    main()
