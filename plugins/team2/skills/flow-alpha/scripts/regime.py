#!/usr/bin/env python3
"""시장이 지금 사는 국면인지 파는 국면인지 판정한다.

실행:
    python3 regime.py                 # 코스피·코스닥 각각
    python3 regime.py --days 10       # 판정 기간 조정

왜 필요한가:
같은 순매수 지표라도 국면에 따라 무엇이 '좋은 신호'인지가 달라진다.
- 시장이 사는 국면: 다들 사므로 **가속(서지)** 이 신호다. 얼마나 더 몰리는가.
- 시장이 파는 국면: 대부분 종목이 순매도라 서지율을 재면 통과가 0에 가깝다.
  이때는 **파는 장에서 그나마 +를 지키는 것** 자체가 신호다.

왜 시장별로 따로 보나:
실측(2026-08-13)에서 코스피는 최근 5일 +5.10조로 매수 국면인데
코스닥은 -0.75조로 매도 국면이었다. 하나로 뭉뚱그리면 코스닥 종목이
"다들 사는데 얘만 판다"로 잘못 읽힌다.

라벨: 여기서 나오는 값은 토스가 집계한 [1차] 이고, 국면 판정은 [추정] 이다.
"""
import sys
import os
import json
import argparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from toss_auth import api_get  # noqa: E402

MARKETS = ("KOSPI", "KOSDAQ")
DEFAULT_DAYS = 5


def _net(v):
    """매수대금 − 매도대금 (원). 잠정치라 값이 없으면 None."""
    if not v or v.get("buyAmount") is None:
        return None
    return int(v["buyAmount"]) - int(v["sellAmount"])


def market_flow(symbol, days=DEFAULT_DAYS):
    b, _ = api_get(f"/api/v1/market-indicators/{symbol}/investor-trading",
                   {"interval": "1d", "count": max(days, 1)})
    rows = []
    for r in b["result"]["records"][:days]:
        f, i = _net(r.get("foreigner")), _net(r.get("institution"))
        rows.append({"date": r["date"], "foreigner": f, "institution": i,
                     "net": (f or 0) + (i or 0),
                     "provisional": r.get("individual") is None})
    return rows


def judge(symbol, days=DEFAULT_DAYS):
    rows = market_flow(symbol, days)
    total = sum(r["net"] for r in rows)
    return {
        "market": symbol,
        "days": len(rows),
        "net_total": total,
        "regime": "buy" if total > 0 else "sell",
        "rows": rows,
        "provisional": any(r["provisional"] for r in rows),
    }


def judge_all(days=DEFAULT_DAYS):
    return {m: judge(m, days) for m in MARKETS}


def main():
    ap = argparse.ArgumentParser(description="시장 국면 판정")
    ap.add_argument("--days", type=int, default=DEFAULT_DAYS, help=f"판정 기간 (기본 {DEFAULT_DAYS})")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    out = judge_all(args.days)
    if args.json:
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return

    print(f"### 시장 국면 — 최근 {args.days}거래일 외국인+기관 순매수 `[1차]`\n")
    for m, d in out.items():
        mark = "매수 국면" if d["regime"] == "buy" else "매도 국면"
        print(f"**{m} — {mark}** (합계 {d['net_total']/1e12:+.2f}조)\n")
        print("| 날짜 | 외국인(조) | 기관(조) | 합계(조) |")
        print("|---|---|---|---|")
        for r in d["rows"]:
            p = " *(잠정)*" if r["provisional"] else ""
            print(f"| {r['date']}{p} | {(r['foreigner'] or 0)/1e12:+.2f} "
                  f"| {(r['institution'] or 0)/1e12:+.2f} | {r['net']/1e12:+.2f} |")
        print()

    if out["KOSPI"]["regime"] != out["KOSDAQ"]["regime"]:
        print("- ⚠️ **두 시장의 국면이 다릅니다.** 종목이 속한 시장 기준으로 각각 판정해야 합니다 — "
              "코스닥 종목을 코스피 국면으로 재면 신호가 뒤집힙니다.")
    if any(d["provisional"] for d in out.values()):
        print("- 오늘 기록은 **장중 잠정치**입니다. 확정치는 저녁에 갱신됩니다.")
    print("- 국면 판정 자체는 `[추정]` 입니다 — 합계의 부호로 나눈 것이고, 기간을 바꾸면 결과가 바뀝니다.")


if __name__ == "__main__":
    main()
