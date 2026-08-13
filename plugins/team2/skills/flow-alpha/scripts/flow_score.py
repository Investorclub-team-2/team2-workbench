#!/usr/bin/env python3
"""외국인·기관 순매수 강도의 '서지'를 재서 오늘의 후보를 뽑는다.

실행:
    python3 flow_score.py                    # 상위 3
    python3 flow_score.py --top 10 --csv out.csv
    python3 flow_score.py --symbols 005930 000660   # 특정 종목만
    python3 flow_score.py --explain 003350          # 한 종목 계산 과정
    python3 flow_score.py --rank-json 3             # 상위 3을 JSON으로 (웹이 읽는 형식)

필요:
    수집된 캐시. collect_flow.py 로 순매수와 일봉을 먼저 받아둔다.

━━━ 지표 ━━━
    강도(t)   = (외국인 + 기관 순매수량) ÷ 그날 거래량
    주간강도  = 최근 5거래일 강도의 평균
    월간강도  = 그 직전 20거래일(6~25일 전) 강도의 평균
    서지율    = (주간강도 ÷ 월간강도 − 1) × 100

거래량으로 나누는 이유: 시총이 크면 순매수 절대량도 크다. 유동성으로 정규화해야
"그날 오간 물량 중 얼마나가 외인·기관의 순매수였나"를 규모와 무관하게 비교할 수 있다.

왜 금액이 아니라 수량인가: 원래 설계는 순매수대금 ÷ 거래대금이다. 그런데
    (순매수량 × P) ÷ (거래량 × P) = 순매수량 ÷ 거래량
로 가격이 약분된다. 토스는 금액 축을 주지 않으므로 종가를 곱해 금액을 만들 수도
있지만, 그러면 **실제 체결가가 아닌 종가를 쓴 오차만 들어온다.** 수량비가 원래
재려던 값 그 자체다. 거래대금은 유동성 하한 필터에만 쓴다.

━━━ 국면에 따라 기준이 바뀐다 ━━━
같은 지표라도 시장이 사는 장이냐 파는 장이냐에 따라 '좋은 신호'가 다르다.

    매수 국면 (시장 외인+기관 순매수 > 0)
        다들 사므로 **가속**이 신호다. 서지율(주간 ÷ 월간)로 순위를 매긴다.

    매도 국면 (시장 외인+기관 순매수 ≤ 0)
        대부분 종목이 순매도라 서지율을 요구하면 통과가 0에 가까워진다.
        이때는 **파는 장에서 그나마 +를 지키는 것** 자체가 신호다.
        주간강도 절대값으로 순위를 매기고, 서지 조건(주간>월간)을 요구하지 않는다.

국면은 종목이 속한 시장으로 각각 판정한다. 실측(2026-08-13)에서 코스피는
+5.10조로 매수 국면, 코스닥은 −0.75조로 매도 국면이었다 — 하나로 묶으면 뒤집힌다.

━━━ 이 지표가 말하지 않는 것 ━━━
서지율이 높다는 것은 **최근 수급이 평소보다 몰렸다**는 뜻일 뿐, 오른다는 뜻이 아니다.
이 신호가 실제로 초과수익으로 이어졌는지는 backtest.py 가 답할 질문이고, 아직 답이 없다.
"""
import os
import sys
import json
import argparse
from dataclasses import dataclass, asdict
from pathlib import Path

try:
    import pandas as pd
    import numpy as np
except ImportError:
    sys.exit("pandas·numpy 가 필요합니다.\n\n    pip install pandas numpy\n")

ROOT = Path.home() / ".cache" / "team2-flow-alpha"

WEEK_WINDOW = 5              # 주간: 최근 5거래일
MONTH_WINDOW = 20            # 월간: 그 직전 20거래일 (겹치지 않게 6~25일 전)
Z_WINDOW = 25                # 보조 z-score 기간
# 유동성 하한은 두 가지 다른 목적을 가진다. 하나의 숫자로 겸하면 어느 쪽도 못 맞춘다.
#   신호 안정성 — 거래량이 작으면 주문 한 건에 강도가 튄다      → 시장 내 백분위(상대)
#   실행 가능성 — 내가 넣을 금액을 실제로 살 수 있나            → 원화 금액(절대)
# 실측(2026-08-13): 50억 단일 하한은 코스피 75%, 코스닥 93%를 잘랐다.
# 현재 범위는 코스피만이다. 코스닥은 일봉 수집이 끝나면 --market KOSDAQ 로 되살린다 —
# 로직은 시장 무관하게 짜여 있어 데이터만 채우면 그대로 돈다.
DEFAULT_MARKET = "KOSPI"

LIQ_PERCENTILE = 30                      # 각 시장 상위 30%
LIQ_ABSOLUTE = 500_000_000               # 절대 하한 5억 — 침체장에서만 발동하는 안전판
MAX_SURGE_CAP = 1000.0       # 월간강도가 0에 가까울 때 순위 왜곡을 막는 상한


@dataclass
class ScoreResult:
    symbol: str
    name: str
    market: str
    weekly_intensity: float
    monthly_intensity: float
    surge_pct: float
    z_foreign: float
    z_inst: float
    avg_value_traded: float
    last_date: str
    passed: bool
    reject_reason: str = ""
    reject_detail: str = ""

    mode: str = "buy"

    @property
    def headline(self):
        if self.mode == "sell":
            return (f"시장이 순매도인 가운데 최근 1주 외국인·기관 순매수 강도 "
                    f"{self.weekly_intensity:+.4f} 유지")
        return (f"최근 1주 외국인·기관 순매수 강도가 "
                f"직전 1개월 대비 +{self.surge_pct:.0f}% 증가")


def rolling_z(series, window=Z_WINDOW):
    """마지막 값의 롤링 z-score. 표본이 부족하거나 분산이 0이면 0을 준다 —
    '변화 없음'과 '알 수 없음'을 같은 0으로 두는 것은 의도적이다.
    둘 다 이 지표로는 아무 말도 못 한다는 뜻이기 때문이다."""
    s = pd.Series(series).tail(window).dropna()
    if len(s) < window or s.std(ddof=1) == 0:
        return 0.0
    return float((s.iloc[-1] - s.mean()) / s.std(ddof=1))


def load_symbol(symbol):
    """순매수와 일봉을 날짜로 합친다. 둘 중 하나라도 없으면 None."""
    f, c = ROOT / "flow" / f"{symbol}.json", ROOT / "candles" / f"{symbol}.json"
    if not (f.exists() and c.exists()):
        return None, None
    fd, cd = json.loads(f.read_text()), json.loads(c.read_text())
    if not fd["rows"] or not cd["rows"]:
        return None, None

    flow = pd.DataFrame(fd["rows"])[["date", "foreigner_net", "institution_net"]]
    cand = pd.DataFrame(cd["rows"])[["date", "close", "volume"]]
    df = flow.merge(cand, on="date", how="inner").sort_values("date").reset_index(drop=True)
    return df, fd


def liquidity_floors(scored, pct=LIQ_PERCENTILE, absolute=LIQ_ABSOLUTE):
    """시장별 유동성 컷을 그 시점 유니버스에서 다시 계산한다.

    고정 숫자를 코드에 박지 않는 이유: 시장이 식으면 통과가 0에 수렴하고,
    그때마다 상수를 다시 튜닝하게 된다. 백분위는 스스로 따라 내려간다.
    절대 하한은 그 내려감이 지나칠 때만 걸리는 바닥이다.
    """
    floors = {}
    by_market = {}
    for r in scored:
        if r.avg_value_traded > 0:
            by_market.setdefault(r.market, []).append(r.avg_value_traded)
    for m, vals in by_market.items():
        cut = float(np.percentile(vals, 100 - pct)) if vals else 0.0
        floors[m] = {"percentile": cut, "absolute": float(absolute),
                     "floor": max(cut, float(absolute)), "n": len(vals)}
    return floors


def score(symbol, name, market, df, mode="buy"):
    need = WEEK_WINDOW + MONTH_WINDOW
    base = dict(symbol=symbol, name=name, market=market,
                weekly_intensity=0.0, monthly_intensity=0.0, surge_pct=0.0,
                z_foreign=0.0, z_inst=0.0, avg_value_traded=0.0,
                last_date=df["date"].iloc[-1] if len(df) else "", mode=mode)

    if len(df) < need:
        return ScoreResult(**base, passed=False,
                           reject_reason=f"데이터 부족 ({len(df)} < {need}일)")

    vol = df["volume"].replace(0, np.nan)
    intensity = (df["foreigner_net"].fillna(0) + df["institution_net"].fillna(0)) / vol

    weekly = intensity.tail(WEEK_WINDOW)
    monthly = intensity.iloc[-need:-WEEK_WINDOW]
    w, m = float(weekly.mean()), float(monthly.mean())

    avg_vt = float((df["close"] * df["volume"]).tail(MONTH_WINDOW).mean())
    base.update(weekly_intensity=w, monthly_intensity=m, avg_value_traded=avg_vt,
                z_foreign=rolling_z(df["foreigner_net"] / vol),
                z_inst=rolling_z(df["institution_net"] / vol))

    if not np.isfinite(w) or not np.isfinite(m):
        return ScoreResult(**base, passed=False, reject_reason="거래량 0인 날이 많아 강도 계산 불가")
    # 어느 국면이든 주간이 +여야 한다. 파는 장에서 찾는 것도 '그나마 +를 지키는' 종목이다.
    if w <= 0:
        return ScoreResult(**base, passed=False, reject_reason="주간 순매수 0 이하")

    if mode == "sell":
        # 매도 국면: 서지를 요구하지 않는다. 파는 장에서 +를 지킨 것 자체가 신호다.
        base["surge_pct"] = ((w / m - 1.0) * 100.0) if m > 0 else float("nan")
        return ScoreResult(**base, passed=True)

    # 매수 국면: 가속이 신호다.
    if m <= 0:
        # 월간이 순매도였다가 주간에 들어오는 '신규 유입'은 서지율로 잴 수 없다
        # (음수로 나누면 부호가 뒤집힌다). z-score 트랙에서 따로 봐야 한다.
        return ScoreResult(**base, passed=False, reject_reason="월간 순매수 0 이하 — 신규 유입은 z-score로 별도 판단")
    if w <= m:
        return ScoreResult(**base, passed=False, reject_reason="주간 강도가 월간 대비 미증가")

    base["surge_pct"] = min((w / m - 1.0) * 100.0, MAX_SURGE_CAP)
    return ScoreResult(**base, passed=True)


def apply_liquidity(scored, floors):
    """2패스 중 두 번째: 컷이 정해진 뒤 유동성으로 거른다.
    어느 컷에 걸렸는지 사유에 남긴다 — '하한 미달' 만으로는 튜닝할 곳을 모른다."""
    for r in scored:
        f = floors.get(r.market)
        if not f or r.avg_value_traded >= f["floor"]:
            continue
        which = ("절대 하한" if f["absolute"] >= f["percentile"] else f"시장 상위 {LIQ_PERCENTILE}%")
        r.passed = False
        # 집계가 금액별로 쪼개지지 않도록 사유는 짧게 고정하고, 금액은 별도 필드에 둔다.
        r.reject_reason = f"유동성 미달 ({which} {f['floor']/1e8:,.0f}억)"
        r.reject_detail = f"20일 평균 거래대금 {r.avg_value_traded/1e8:,.0f}억"
    return scored


def scan(symbols=None, regimes=None, market=None):
    """regimes: {"KOSPI": "buy"|"sell", "KOSDAQ": ...}. 없으면 전부 매수 국면으로 본다."""
    univ = json.loads((ROOT / "universe.json").read_text())
    if market:
        univ = [u for u in univ if u["market"] == market]
    if symbols:
        want = set(symbols)
        univ = [u for u in univ if u["symbol"] in want]

    out = []
    for u in univ:
        df, _ = load_symbol(u["symbol"])
        if df is None:
            continue
        mode = (regimes or {}).get(u["market"], "buy")
        out.append(score(u["symbol"], u["name"], u["market"], df, mode))

    # 유동성 컷은 유니버스 전체를 봐야 정해지므로 두 번째 패스에서 적용한다.
    return apply_liquidity(out, liquidity_floors(out))


def rank_key(r):
    # 매도 국면은 '얼마나 +를 지켰나'(주간강도), 매수 국면은 '얼마나 가속됐나'(서지율).
    # 매수 국면에서 서지율이 상한에 걸린 종목이 여럿 나오는데(월간강도가 0에 가까우면
    # 나눗셈이 폭발한다), 그때는 서지율로 못 가린다. 주간강도를 다음 키로 둬서
    # "월간에 없다가 이번 주에 얼마나 들어왔나"로 갈리게 한다.
    if r.mode == "sell":
        return (r.weekly_intensity, r.z_foreign + r.z_inst)
    return (r.surge_pct, r.weekly_intensity, r.z_foreign + r.z_inst)


def rank_basis(r):
    """순위가 무엇으로 갈렸는지 한 마디. 화면에 그대로 나가는 문구다."""
    if r.mode == "sell":
        return "파는 장에서 +를 지킨 강도"
    return "서지율(상한) → 주간강도" if r.surge_pct >= MAX_SURGE_CAP else "서지율"


def flows_block(r):
    """investor-data-contract 의 flows 블록. --contract 와 --rank-json 이 함께 쓴다.

    두 출력이 같은 숫자를 다른 이름·다른 자리수로 내면 읽는 쪽이 갈린다.
    필드를 늘릴 일이 있으면 여기 한 곳만 고친다."""
    ok = r.passed or "유동성" in r.reject_reason   # 유동성 미달이어도 값 자체는 유효
    return {
        "intensity_5d": round(r.weekly_intensity, 4) if ok else None,
        "intensity_20d": round(r.monthly_intensity, 4) if ok else None,
        "surge_pct": round(r.surge_pct, 1) if (ok and np.isfinite(r.surge_pct)) else None,
        "surge_capped": bool(ok and r.mode == "buy" and r.surge_pct >= MAX_SURGE_CAP),
        "z_foreign": round(r.z_foreign, 2) if ok else None,
        "z_inst": round(r.z_inst, 2) if ok else None,
        "market_regime": r.mode,
        "avg_value_traded_20d": int(r.avg_value_traded) if ok else None,
        "as_of": r.last_date,
    }


def explain(symbol):
    univ = {u["symbol"]: u for u in json.loads((ROOT / "universe.json").read_text())}
    u = univ.get(symbol)
    if not u:
        sys.exit(f"{symbol} 을 유니버스에서 찾지 못했습니다.")
    df, _ = load_symbol(symbol)
    if df is None:
        sys.exit(f"{symbol} 의 수집 데이터가 없습니다 (순매수 또는 일봉 누락).")

    r = score(symbol, u["name"], u["market"], df)
    need = WEEK_WINDOW + MONTH_WINDOW
    vol = df["volume"].replace(0, np.nan)
    inten = (df["foreigner_net"].fillna(0) + df["institution_net"].fillna(0)) / vol

    print(f"### {r.name} ({symbol}) — 계산 과정\n")
    print(f"| 날짜 | 외국인 | 기관 | 거래량 | 강도 |")
    print("|---|---|---|---|---|")
    for i in range(max(0, len(df) - need), len(df)):
        mark = " ←주간" if i >= len(df) - WEEK_WINDOW else ""
        print(f"| {df['date'][i]} | {df['foreigner_net'][i]:>10,.0f} | {df['institution_net'][i]:>9,.0f} "
              f"| {df['volume'][i]:>11,.0f} | {inten[i]:+.4f}{mark} |")
    print(f"\n- 주간강도(최근 {WEEK_WINDOW}일 평균) = **{r.weekly_intensity:+.4f}**")
    print(f"- 월간강도(6~{need}일 전 평균) = **{r.monthly_intensity:+.4f}**")
    print(f"- 서지율 = ({r.weekly_intensity:+.4f} ÷ {r.monthly_intensity:+.4f} − 1) × 100 = "
          f"**{r.surge_pct:+.0f}%** `[추정]`")
    print(f"- 보조 z-score: 외인 {r.z_foreign:+.2f} / 기관 {r.z_inst:+.2f}")
    print(f"- 20일 평균 거래대금 {r.avg_value_traded/1e8:,.0f}억")
    print(f"\n판정: {'통과' if r.passed else '제외 — ' + r.reject_reason}")


def main():
    ap = argparse.ArgumentParser(description="순매수 서지 스캔")
    ap.add_argument("--top", type=int, default=3, help="상위 N (기본 3)")
    ap.add_argument("--symbols", nargs="+", help="특정 종목만")
    ap.add_argument("--explain", metavar="종목코드", help="한 종목의 계산 과정")
    ap.add_argument("--csv", help="전체 결과를 CSV로")
    ap.add_argument("--contract", metavar="종목코드", nargs="+",
                    help="investor-data-contract 의 flows 블록 형식으로 출력")
    ap.add_argument("--rank-json", type=int, metavar="N",
                    help="상위 N 을 JSON 으로 출력 (웹·자동화가 읽는 형식)")
    ap.add_argument("--no-regime", action="store_true",
                    help="국면 판정 없이 전부 매수 국면 기준으로")
    ap.add_argument("--market", choices=["KOSPI", "KOSDAQ"], default=DEFAULT_MARKET,
                    help=f"대상 시장 (기본 {DEFAULT_MARKET}). --market '' 로 전체")
    args = ap.parse_args()

    if args.explain:
        return explain(args.explain)

    if args.contract:
        # 4인 에이전트가 읽는 계약 형식. 값이 없으면 null 로 낸다 —
        # 계약 3항이 "빠진 값을 지어내는 것이 가장 비싼 실수"라고 못박고 있다.
        from regime import judge_all
        reg = {m: d["regime"] for m, d in judge_all().items()}
        res = scan(args.contract, reg, None)
        out = {r.symbol: flows_block(r) for r in res}
        missing = [c for c in args.contract if c not in out]
        for c in missing:
            out[c] = None      # 수집 데이터 없음 → 통째로 null
        print(json.dumps({"flows": out}, ensure_ascii=False, indent=2))
        if missing:
            print(f"\n# 수집 데이터 없음 → null: {', '.join(missing)}", file=sys.stderr)
        return

    if args.rank_json:
        # 순위까지 매겨서 JSON 으로 낸다. 웹이 읽는 형식이다.
        #
        # --contract 는 심볼을 받아 flows 만 낸다. 순위는 아래 마크다운 출력에만 있어서
        # 읽는 쪽이 마크다운을 파싱하거나 CSV 를 다시 정렬해야 했다. 그러면 rank_key 가
        # 두 곳으로 갈리고, 언젠가 화면 순위와 스킬 순위가 어긋난다. 정렬은 여기서만 한다.
        regimes = {}
        if not args.no_regime:
            from regime import judge_all
            regimes = {m: d["regime"] for m, d in judge_all().items()}
        res = scan(args.symbols, regimes, args.market or None)
        if not res:
            sys.exit("계산 가능한 종목이 없습니다. collect_flow.py 로 순매수와 일봉을 먼저 받으세요.")

        ranked = sorted([r for r in res if r.passed], key=rank_key, reverse=True)
        top = ranked[:args.rank_json]
        print(json.dumps({
            "as_of": res[0].last_date,
            "market": args.market or "ALL",
            # 국면은 시장별로 다르다. 코스피만 볼 때도 어느 시장의 국면인지 밝혀둔다.
            "regime": regimes.get(args.market) if args.market else None,
            "scanned": len(res),
            "passed": len(ranked),
            "picks": [{
                "rank": i,
                "symbol": r.symbol,
                "name": r.name,
                "market": r.market,
                "rank_basis": rank_basis(r),
                "headline": r.headline,
                "flows": flows_block(r),
            } for i, r in enumerate(top, 1)],
        }, ensure_ascii=False, indent=2))
        if len(top) < args.rank_json:
            print(f"\n# 통과 종목이 {len(ranked)}개뿐입니다 (요청 {args.rank_json}).", file=sys.stderr)
        return

    regimes = {}
    if not args.no_regime:
        from regime import judge_all
        rj = judge_all()
        if args.market:
            rj = {m: d for m, d in rj.items() if m == args.market}
        regimes = {m: d["regime"] for m, d in rj.items()}
        print("### 시장 국면 `[1차]`\n")
        for m, d in rj.items():
            print(f"- **{m}: {'매수' if d['regime']=='buy' else '매도'} 국면** "
                  f"(최근 {d['days']}일 외인+기관 {d['net_total']/1e12:+.2f}조)")
        if len(set(regimes.values())) > 1:
            print("- ⚠️ 두 시장의 국면이 달라 **시장별로 다른 기준**을 적용합니다.")
        print()

    res = scan(args.symbols, regimes, args.market or None)
    if res:
        fl = liquidity_floors(res)
        print("### 유동성 컷 `[추정]`\n")
        print("| 시장 | 종목수 | 상위 30% 컷 | 절대 하한 | **적용 컷** |")
        print("|---|---|---|---|---|")
        for m, f in sorted(fl.items()):
            print(f"| {m} | {f['n']} | {f['percentile']/1e8:,.0f}억 | "
                  f"{f['absolute']/1e8:,.0f}억 | **{f['floor']/1e8:,.0f}억** |")
        print("\n- 컷은 **이번 실행의 유니버스에서 다시 계산**합니다. 고정 숫자를 박지 않아 "
              "시장이 식으면 컷도 따라 내려갑니다.")
        print("- 절대 하한은 그 내려감이 지나칠 때만 걸리는 바닥입니다.\n")
    if not res:
        sys.exit("계산 가능한 종목이 없습니다. collect_flow.py 로 순매수와 일봉을 먼저 받으세요.")

    ok = sorted([r for r in res if r.passed], key=rank_key, reverse=True)

    print(f"### 오늘의 추천 {min(args.top, len(ok))}\n")
    print(f"*{res[0].last_date} 기준 · 스캔 {len(res)}종목 · 통과 {len(ok)}종목*\n")
    for rank, r in enumerate(ok[:args.top], 1):
        print(f"**{rank}순위 · {r.name} ({r.symbol}, {r.market})**\n")
        print(f"- {r.headline} `[추정]`")
        capped = r.mode == "buy" and r.surge_pct >= MAX_SURGE_CAP
        print(f"- 순위 기준: **{rank_basis(r)}** ({r.market} {'매도' if r.mode=='sell' else '매수'} 국면)")
        print(f"- 주간강도 {r.weekly_intensity:+.4f} / 월간강도 {r.monthly_intensity:+.4f}")
        if capped:
            print(f"  - ⚠️ **서지율이 상한({MAX_SURGE_CAP:.0f}%)에 걸렸습니다** — "
                  f"월간강도 {r.monthly_intensity:+.4f}가 0에 가까워 배수가 폭발한 경우입니다. "
                  f"'가속'이 아니라 **'직전 한 달엔 거의 없었다'**로 읽으세요.")
        print(f"- 보조 z-score: 외인 {r.z_foreign:+.2f} · 기관 {r.z_inst:+.2f}")
        print(f"- 20일 평균 거래대금 {r.avg_value_traded/1e8:,.0f}억\n")

    why = {}
    for r in res:
        if not r.passed:
            why[r.reject_reason] = why.get(r.reject_reason, 0) + 1
    print("**제외 사유별 종목 수**\n")
    for k, v in sorted(why.items(), key=lambda kv: -kv[1]):
        print(f"- {k}: {v}")

    print(f"\n- 강도 = (외국인+기관 순매수량) ÷ 거래량. 유동성으로 정규화해 규모 편향을 없앴습니다.")
    print(f"- **서지율이 높다는 것은 최근 수급이 평소보다 몰렸다는 뜻이지 오른다는 뜻이 아닙니다.** "
          f"초과수익으로 이어지는지는 backtest.py 가 답할 질문이고 아직 답이 없습니다.")

    if args.csv:
        pd.DataFrame([asdict(r) for r in res]).to_csv(args.csv, index=False)
        print(f"- 전체 결과: {args.csv}")


if __name__ == "__main__":
    main()
