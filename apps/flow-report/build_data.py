#!/usr/bin/env python3
"""오늘의 수급 추천 리포트 데이터를 만든다 → ae-match/public/data/report.json

실행:
    set -a; . ../../.env; set +a
    python3 build_data.py

무엇을 합치나:
    flow_score.py   순매수 강도·서지율·국면·유동성 컷   (토스)
    yf_fetch.py     시총·PER·EV/EBITDA·컨센서스        (Yahoo)
    dart_fetch.py   매출·영업이익 3개년                 (DART)

페이지는 이 JSON만 읽는다. 매일 갱신은 이 스크립트를 다시 돌려 JSON을 덮어쓰면 끝이고,
HTML은 건드리지 않는다.
"""
import os
import sys
import json
import subprocess
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILLS = HERE.parent.parent / "plugins" / "team2" / "skills"
OUT = HERE.parent / "ae-match" / "public" / "data" / "report.json"
TOP_N = 3

sys.path.insert(0, str(SKILLS / "flow-alpha" / "scripts"))
sys.path.insert(0, str(SKILLS / "valuepick" / "scripts"))


def die(msg):
    print(msg, file=sys.stderr)
    sys.exit(1)


def main():
    if not os.environ.get("TOSS_CLIENT_ID"):
        die("TOSS_CLIENT_ID 가 없습니다. `set -a; . ../../.env; set +a` 를 먼저 실행하세요.")

    from flow_score import scan, liquidity_floors, MAX_SURGE_CAP
    from regime import judge_all

    reg_raw = judge_all()
    regimes = {m: d["regime"] for m, d in reg_raw.items()}

    res = scan(None, regimes, "KOSPI")
    if not res:
        die("스캔 결과가 없습니다. collect_flow.py 로 데이터를 먼저 받으세요.")

    floors = liquidity_floors(res)
    ok = sorted([r for r in res if r.passed],
                key=lambda r: (r.surge_pct, r.weekly_intensity, r.z_foreign + r.z_inst),
                reverse=True)[:TOP_N]
    if not ok:
        die("통과 종목이 없습니다.")

    codes = [r.symbol for r in ok]

    # 밸류에이션·컨센서스
    from yf_fetch import fetch as yf_fetch
    market = {c: yf_fetch(c) for c in codes}

    # 재무 3개년 — DART는 호출이 비싸므로 상위 3곳만
    import dart_fetch as D
    fin = {}
    try:
        root = D.load_corp_index()
        for c in codes:
            cc, name, stock = D.resolve_corp(c, root)
            rows = [x for x in (D.fetch_year(cc, y) for y in (2023, 2024, 2025)) if x]
            fin[c] = [{
                "year": x["year"],
                "revenue": x["매출액"], "op": x["영업이익"], "ni": x["당기순이익"],
                "opm": D.ratio(x["영업이익"], x["매출액"]),
            } for x in rows]
    except SystemExit:
        pass          # DART 키가 없거나 막히면 재무 없이 낸다 — 지어내지 않는다

    picks = []
    for rank, r in enumerate(ok, 1):
        m = market.get(r.symbol) or {}
        picks.append({
            "rank": rank,
            "name": m.get("회사명") or r.name,
            "korName": r.name,
            "symbol": r.symbol,
            "market": r.market,
            "marketCap": m.get("시가총액"),
            "price": m.get("현재가"),
            "weeklyIntensity": round(r.weekly_intensity, 4),
            "monthlyIntensity": round(r.monthly_intensity, 4),
            "surgePct": round(r.surge_pct, 1),
            "surgeCapped": r.surge_pct >= MAX_SURGE_CAP and r.mode == "buy",
            "zForeign": round(r.z_foreign, 2),
            "zInst": round(r.z_inst, 2),
            "avgValueTraded": int(r.avg_value_traded),
            "per": m.get("PER"), "perComputed": m.get("PER_계산"),
            "evEbitda": m.get("EV/EBITDA"), "return1y": m.get("12개월수익률"),
            "targetMean": m.get("목표주가"), "targetLow": m.get("목표주가_최저"),
            "targetHigh": m.get("목표주가_최고"), "coverage": m.get("커버리지"),
            "financials": fin.get(r.symbol) or [],
        })

    doc = {
        "generatedAt": datetime.now().isoformat(timespec="seconds"),
        "asOf": ok[0].last_date,
        "market": "KOSPI",
        "regime": {m: {"mode": d["regime"], "netTotal": d["net_total"], "days": d["days"]}
                   for m, d in reg_raw.items()},
        "universe": {"scanned": len(res), "passed": len([r for r in res if r.passed])},
        "liquidity": {m: {"percentile": f["percentile"], "absolute": f["absolute"],
                          "floor": f["floor"], "n": f["n"]} for m, f in floors.items()},
        "rejects": _reject_counts(res),
        "picks": picks,
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=2))
    print(f"작성: {OUT}")
    print(f"  {doc['asOf']} 기준 · 스캔 {doc['universe']['scanned']} · 통과 {doc['universe']['passed']}")
    for p in picks:
        print(f"  {p['rank']}위 {p['korName']} ({p['symbol']}) 강도 {p['weeklyIntensity']:.4f}")
    if not fin:
        print("  ⚠️ DART 재무 없음 — 키가 없거나 조회 실패. 재무 없이 발행됩니다.", file=sys.stderr)


def _reject_counts(res):
    c = {}
    for r in res:
        if not r.passed:
            c[r.reject_reason] = c.get(r.reject_reason, 0) + 1
    return dict(sorted(c.items(), key=lambda kv: -kv[1]))


if __name__ == "__main__":
    main()
