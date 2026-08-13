#!/usr/bin/env python3
"""토스 Open API로 전종목 투자자별 순매수와 일봉을 수집한다.

실행:
    python3 collect_flow.py --universe              # 유니버스 + 상장주식수만 갱신
    python3 collect_flow.py --since 2023-08-01      # 순매수 수집 (재개 가능)
    python3 collect_flow.py --since 2023-08-01 --limit 300   # 시총 상위 대신 앞 300종목만 (예행)
    python3 collect_flow.py --candles --since 2023-08-01     # 일봉 수집

필요:
    TOSS_CLIENT_ID, TOSS_CLIENT_SECRET (.env). toss_auth.py 참고.

설계 메모:
- **재개 가능**: 종목별로 파일을 나눠 저장한다. 중단됐다 다시 돌리면 이미 받은 종목은 건너뛴다.
  2,600종목 × 3년은 30분 넘게 걸리므로 한 번에 끝난다고 가정하지 않는다.
- **한도 준수**: 응답 헤더의 X-RateLimit-* 를 읽어 남은 횟수가 바닥나면 리셋까지 기다린다.
  실측값은 STOCK_TRADING_TREND 10/초, MARKET_DATA_CHART 20/초였다.
- **생존편향**: 토스는 status=DELISTED 를 0건으로 응답한다(실측). 상장폐지 종목을 넣을 수
  없으므로 이 데이터로 만든 백테스트는 낙관 방향으로 편향된다. 분석 리포트에 반드시 적을 것.
- **상장주식수는 현재 시점 값**이다. 과거 구간에 증자·액면분할이 있었다면 그 시점 주식수와
  다르다. 팩터 분모로 쓸 때 이 오차를 감안한다.
"""
import os
import sys
import json
import time
import argparse
from datetime import datetime, date
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from toss_auth import api_get  # noqa: E402

ROOT = Path.home() / ".cache" / "team2-flow-alpha"
UNIV = ROOT / "universe.json"
FLOW = ROOT / "flow"
CNDL = ROOT / "candles"
PAGE = 100                 # investor-trading count 최대


class Limiter:
    """응답 헤더를 보고 스스로 속도를 맞춘다. 그룹별 한도를 따로 기억한다."""

    def __init__(self):
        self.state = {}

    def wait(self, group):
        lim, rem, reset = self.state.get(group, (None, None, None))
        if rem is not None and rem <= 1:
            time.sleep(float(reset or 1) + 0.15)
        elif lim:
            time.sleep(1.0 / max(lim - 1, 1))   # 한도의 1회분을 여유로 남긴다

    def update(self, group, headers):
        try:
            self.state[group] = (
                int(headers.get("X-RateLimit-Limit", 0)) or None,
                int(headers.get("X-RateLimit-Remaining", 99)),
                int(headers.get("X-RateLimit-Reset", 1)),
            )
        except (TypeError, ValueError):
            pass


LIM = Limiter()


def call(path, params, group):
    LIM.wait(group)
    body, headers = api_get(path, params)
    LIM.update(group, headers)
    return body.get("result", body)


def build_universe():
    ROOT.mkdir(parents=True, exist_ok=True)
    stocks = []
    for mkt in ("KOSPI", "KOSDAQ"):
        r = call("/api/v1/stocks/all",
                 {"market": mkt, "status": "ACTIVE",
                  "securityType": "STOCK", "commonShare": "true"}, "STOCK_ALL")
        lst = r.get("stocks") if isinstance(r, dict) else r
        for s in lst:
            stocks.append({"symbol": s["symbol"], "name": s["name"], "market": mkt})
        print(f"  {mkt}: {len(lst)}건", file=sys.stderr)

    # 상장주식수는 다건 조회(최대 200)로 붙인다.
    by_sym = {s["symbol"]: s for s in stocks}
    syms = list(by_sym)
    for i in range(0, len(syms), 200):
        chunk = syms[i:i + 200]
        r = call("/api/v1/stocks", {"symbols": ",".join(chunk)}, "STOCK")
        lst = r.get("stocks") if isinstance(r, dict) else r
        for s in lst:
            t = by_sym.get(s["symbol"])
            if not t:
                continue
            t["sharesOutstanding"] = int(s["sharesOutstanding"]) if s.get("sharesOutstanding") else None
            t["listDate"] = s.get("listDate")
        print(f"  기본정보 {min(i+200, len(syms))}/{len(syms)}", file=sys.stderr)

    UNIV.write_text(json.dumps(stocks, ensure_ascii=False))
    miss = sum(1 for s in stocks if not s.get("sharesOutstanding"))
    print(f"\n유니버스 {len(stocks)}종목 → {UNIV}", file=sys.stderr)
    print(f"상장주식수 결측 {miss}종목", file=sys.stderr)
    return stocks


def load_universe():
    if not UNIV.exists():
        print("유니버스가 없습니다. --universe 로 먼저 만드세요.", file=sys.stderr)
        sys.exit(1)
    return json.loads(UNIV.read_text())


def flat(rec):
    """중첩 응답을 한 줄로 편다. 기관 세부는 여기서 버리고 합계만 쓴다 —
    세부가 필요해지면 원본이 캐시에 남아 있으니 다시 펴면 된다."""
    out = {"date": rec["date"]}
    for who in ("individual", "foreigner", "institution", "otherCorporation"):
        v = rec.get(who) or {}
        out[f"{who}_net"] = int(v["netBuyVolume"]) if v.get("netBuyVolume") is not None else None
    # 외국인 보유율. 순매수와 달리 '누적 잔고'라 수급의 수준을 보여준다 —
    # 순매수(변화량)와 함께 보면 "이미 많이 들고 있는데 더 사는가"를 구분할 수 있다.
    fh = rec.get("foreignerHolding") or {}
    out["foreigner_holding_rate"] = float(fh["holdingRate"]) if fh.get("holdingRate") else None
    out["foreigner_holding_qty"] = int(fh["holdingQuantity"]) if fh.get("holdingQuantity") else None
    return out


def fetch_flow(symbol, since):
    """since 이전까지 거슬러 올라가며 전부 받는다."""
    rows, until, guard = [], None, 0
    while guard < 200:                      # 100건 × 200 = 2만 거래일. 무한루프 방지
        guard += 1
        r = call(f"/api/v1/stocks/{symbol}/investor-trading",
                 {"count": PAGE, "until": until}, "STOCK_TRADING_TREND")
        recs = r.get("records") or []
        if not recs:
            break
        rows += [flat(x) for x in recs]
        if recs[-1]["date"] <= since:
            break
        until = r.get("nextUntil")
        if not until:
            break
    return [x for x in rows if x["date"] >= since]


def fetch_candles(symbol, since):
    rows, before, guard = [], None, 0
    while guard < 200:
        guard += 1
        r = call("/api/v1/candles",
                 {"symbol": symbol, "market": "KR", "interval": "1d",
                  "count": 100, "before": before}, "MARKET_DATA_CHART")
        cs = r.get("candles") or []
        if not cs:
            break
        for c in cs:
            rows.append({"date": c["timestamp"][:10],
                         "open": float(c["openPrice"]), "close": float(c["closePrice"]),
                         "volume": int(c["volume"])})
        if rows[-1]["date"] <= since:
            break
        before = r.get("nextBefore")
        if not before:
            break
    return [x for x in rows if x["date"] >= since]


def collect(kind, since, limit=None, market=None):
    outdir = FLOW if kind == "flow" else CNDL
    outdir.mkdir(parents=True, exist_ok=True)
    univ = load_universe()
    if market:
        univ = [u for u in univ if u["market"] == market]
    if limit:
        univ = univ[:limit]

    todo = [s for s in univ if not (outdir / f"{s['symbol']}.json").exists()]
    print(f"{kind}: 전체 {len(univ)}종목 · 남은 {len(todo)}종목 (since {since})", file=sys.stderr)
    if not todo:
        print("이미 다 받았습니다.", file=sys.stderr)
        return

    t0, done, fail = time.time(), 0, []
    fn = fetch_flow if kind == "flow" else fetch_candles
    for s in todo:
        try:
            rows = fn(s["symbol"], since)
            (outdir / f"{s['symbol']}.json").write_text(
                json.dumps({"symbol": s["symbol"], "name": s["name"],
                            "market": s["market"], "rows": rows}, ensure_ascii=False))
        except Exception as e:
            fail.append((s["symbol"], str(e)[:80]))
        done += 1
        if done % 50 == 0:
            el = time.time() - t0
            eta = el / done * (len(todo) - done)
            print(f"  {done}/{len(todo)} · 경과 {el/60:.1f}분 · 예상 잔여 {eta/60:.1f}분 "
                  f"· 실패 {len(fail)}", file=sys.stderr, flush=True)

    print(f"\n완료: {done}종목 · 실패 {len(fail)}", file=sys.stderr)
    for sym, err in fail[:10]:
        print(f"  {sym}: {err}", file=sys.stderr)


def main():
    ap = argparse.ArgumentParser(description="토스 순매수·일봉 수집")
    ap.add_argument("--universe", action="store_true", help="유니버스·상장주식수 갱신")
    ap.add_argument("--candles", action="store_true", help="일봉 수집 (기본은 순매수)")
    ap.add_argument("--since", help="수집 시작일 YYYY-MM-DD")
    ap.add_argument("--limit", type=int, help="앞 N종목만 (예행용)")
    ap.add_argument("--market", choices=["KOSPI", "KOSDAQ"],
                    help="한 시장만 수집 (미지정 시 전체)")
    args = ap.parse_args()

    if args.universe:
        return build_universe()
    if not args.since:
        ap.print_help()
        print("\n먼저: --universe 로 유니버스를 만들고, --since 로 수집하세요.", file=sys.stderr)
        return
    date.fromisoformat(args.since)          # 형식 검증
    collect("candles" if args.candles else "flow", args.since, args.limit, args.market)


if __name__ == "__main__":
    main()
