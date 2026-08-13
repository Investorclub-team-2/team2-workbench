#!/usr/bin/env python3
"""Yahoo Finance에서 밸류에이션·주가 지표를 가져온다.

실행:
    python3 yf_fetch.py 005930
    python3 yf_fetch.py 005930 000660 373220
    python3 yf_fetch.py NVDA TSM --json

필요:
    pip install yfinance   (키 불필요)

출력:
    밸류에이션 축(PER·PBR·EV/EBITDA)과 12개월 주가 추이 표.

라벨 (클럽 절대 규칙 3):
- Yahoo Finance는 거래소·공시 원본을 재가공해 배포하는 곳이다. 따라서 여기서 나온 값은
  발행기관 원본이 아니라 [2차] 다. 원본에 가까운 값이 필요하면 거래소·공시로 확인할 것.
- 조회 실패는 unknown 으로 남긴다. 지어내지 않는다(절대 규칙 2).

애널리스트 컨센서스:
- `--analyst` 로 목표주가 컨센서스·커버리지 수·투자의견을 함께 가져온다.
- 이건 남의 추정치다. [2차] 라벨과 출처를 달고, 내가 계산한 값과 같은 표에 섞지 않는다.
"""
import sys
import json
import argparse
from datetime import datetime

try:
    import yfinance as yf
except ImportError:
    sys.exit(
        "yfinance 가 없습니다.\n\n    pip install yfinance\n\n"
        "키는 필요 없습니다 — 설치만 하면 동작합니다."
    )

SRC = "https://finance.yahoo.com"


def to_symbol(code):
    """6자리 숫자면 한국 종목. 코스피(.KS) → 실패 시 코스닥(.KQ)."""
    c = code.strip().upper()
    if c.isdigit() and len(c) == 6:
        return [f"{c}.KS", f"{c}.KQ"]
    return [c]


def num(v, nd=2):
    if v is None:
        return None
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    # yfinance는 결측을 0이나 거대한 값으로 채우기도 한다. PER 0은 의미가 없다.
    return round(f, nd) if f not in (0, float("inf")) else None


def fmt(v):
    return "unknown" if v is None else f"{v:,.2f}"


def fetch(code):
    last_err = None
    for sym in to_symbol(code):
        try:
            t = yf.Ticker(sym)
            info = t.info or {}
            # Yahoo는 없는 심볼에도 껍데기 응답(symbol만 채워진)을 준다. 코스닥 종목을
            # .KS 로 물으면 정확히 이 상태가 되므로, symbol 유무로 판정하면 안 된다.
            # 값이 실제로 들어있는지로 본다.
            if not (info.get("currentPrice") or info.get("marketCap")):
                continue

            hist = t.history(period="1y")
            ret_1y, price = None, num(info.get("currentPrice"))
            if not hist.empty:
                first, last = hist["Close"].iloc[0], hist["Close"].iloc[-1]
                if first:
                    ret_1y = round((last / first - 1) * 100, 1)
                price = price or num(last)

            mcap = info.get("marketCap")
            ni = info.get("netIncomeToCommon")

            # 국내 종목은 trailingPE·priceToBook이 비어 오는 경우가 많다.
            # forwardPE 는 애널리스트 추정 기반이라 쓰지 않는다 — 전망을 실적인 척 섞게 된다(절대 규칙 1).
            # 대신 보고된 두 값을 직접 나눈다. 적자면 PER이 정의되지 않으므로 unknown.
            per = num(info.get("trailingPE"))
            per_calc = False
            if per is None and mcap and ni and ni > 0:
                per, per_calc = num(mcap / ni), True

            return {
                "입력": code,
                "심볼": sym,
                "회사명": info.get("longName") or info.get("shortName") or "unknown",
                "통화": info.get("currency") or "unknown",
                "현재가": price,
                "시가총액": mcap,
                "당기순이익": ni,
                "PER": per,
                "PER_계산": per_calc,
                "PBR": num(info.get("priceToBook")),
                "EV/EBITDA": num(info.get("enterpriseToEbitda")),
                "12개월수익률": ret_1y,
                "조회일": datetime.now().strftime("%Y-%m-%d"),
                # 애널리스트 컨센서스 — 남의 추정치다. 위 조회값과 성격이 다르므로 따로 담는다.
                "목표주가": num(info.get("targetMeanPrice")),
                "목표주가_최저": num(info.get("targetLowPrice")),
                "목표주가_최고": num(info.get("targetHighPrice")),
                "커버리지": info.get("numberOfAnalystOpinions"),
                "투자의견": info.get("recommendationKey"),
            }
        except Exception as e:  # 비공식 API — 구조 변경·rate limit 모두 여기로 온다
            last_err = e
            continue

    return {"입력": code, "심볼": "unknown", "회사명": "unknown", "오류": str(last_err) if last_err else "조회 실패"}


def main():
    ap = argparse.ArgumentParser(description="Yahoo Finance 밸류에이션 조회")
    ap.add_argument("codes", nargs="+", help="종목코드 6자리 또는 티커")
    ap.add_argument("--json", action="store_true", help="마크다운 대신 JSON")
    ap.add_argument("--analyst", action="store_true", help="애널리스트 컨센서스도 표시")
    args = ap.parse_args()

    rows = [fetch(c) for c in args.codes]

    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
        return

    print("### 밸류에이션\n")
    print(f"*Yahoo Finance · 조회 {datetime.now():%Y-%m-%d} · [출처]({SRC})*\n")
    print("| 기업 | 심볼 | 현재가 | PER | PBR | EV/EBITDA | 12개월(%) |")
    print("|---|---|---|---|---|---|---|")
    for r in rows:
        if "오류" in r:
            print(f"| {r['입력']} | unknown | unknown | unknown | unknown | unknown | unknown |")
            continue
        per = fmt(r["PER"]) + ("*" if r.get("PER_계산") else "")
        print(f"| {r['회사명']} | `{r['심볼']}` | {fmt(r['현재가'])} | {per} "
              f"| {fmt(r['PBR'])} | {fmt(r['EV/EBITDA'])} | {fmt(r['12개월수익률'])} |")

    print("\n- Yahoo Finance는 거래소·공시를 재가공해 배포하는 곳이므로 조회값은 `[2차]` 입니다.")
    if any(r.get("PER_계산") for r in rows):
        print("- `*` 표시된 PER은 **시가총액 ÷ 당기순이익으로 직접 계산**한 값입니다 `[추정]`. "
              "Yahoo가 국내 종목의 trailingPE를 비워 보내는 경우가 잦습니다. "
              "forwardPE는 애널리스트 추정 기반이라 쓰지 않았습니다.")
    if any(r.get("PER") is None and "오류" not in r for r in rows):
        print("- PER이 `unknown` 인 기업은 당기순이익이 적자이거나 결측입니다 — PER이 정의되지 않습니다.")
    if any(r.get("PBR") is None and "오류" not in r for r in rows):
        print("- PBR이 `unknown` 인 기업은 Yahoo에 자본총계가 없습니다. "
              "**DART 자본총계로 계산하세요**: 시가총액 ÷ 자본총계 `[추정]`.")

    failed = [r["입력"] for r in rows if "오류" in r]
    if failed:
        print(f"- ⚠️ 조회 실패: {', '.join(failed)} — `unknown` 으로 두었습니다. "
              f"심볼을 직접 지정하거나(예: `005930.KS`) 거래소에서 확인하세요.")

    if not args.analyst:
        return

    ok = [r for r in rows if "오류" not in r]
    print("\n### 애널리스트 컨센서스 `[2차]`\n")
    print(f"*Yahoo Finance 집계 · 조회 {datetime.now():%Y-%m-%d} · [출처]({SRC})*\n")
    print("| 기업 | 현재가 | 목표주가(평균) | 범위 | 커버리지 | 투자의견 |")
    print("|---|---|---|---|---|---|")
    for r in ok:
        lo, hi = r.get("목표주가_최저"), r.get("목표주가_최고")
        rng = f"{fmt(lo)} ~ {fmt(hi)}" if (lo and hi) else "unknown"
        cov = r.get("커버리지")
        print(f"| {r['회사명']} | {fmt(r['현재가'])} | {fmt(r['목표주가'])} | {rng} "
              f"| {cov if cov else 'unknown'} | {r.get('투자의견') or 'unknown'} |")

    print("\n- **이 표는 애널리스트가 만든 추정치입니다 `[2차]`.** 위 밸류에이션 표의 조회값과 성격이 다릅니다.")
    print("- 커버리지가 적을수록(3 미만) 평균값이 한두 명 의견에 좌우됩니다 — 숫자보다 범위를 보세요.")
    print("- 내가 계산한 적정주가와 비교하려면 `fair_value.py` 를 함께 돌리고, **두 값을 같은 칸에 넣지 마세요.**")


if __name__ == "__main__":
    main()
