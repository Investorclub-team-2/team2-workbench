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
                "컨센_평균": i.get("targetMeanPrice"),
                "컨센_하방": i.get("targetLowPrice"),
                "컨센_상방": i.get("targetHighPrice"),
                "커버리지": i.get("numberOfAnalystOpinions"),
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
    ap.add_argument("--pick", choices=["low", "mean", "high"],
                    help="컨센서스 범위 안에서 목표주가를 확정한다 (shinhan-style-report 용)")
    ap.add_argument("--reason", help="--pick 과 함께: 그 지점을 고른 근거")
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

    # 컨센서스가 있으면 그 하방·평균·상방을 시나리오로 쓴다.
    # 임의 배수보다 근거가 분명하고, 범위가 곧 애널리스트 간 이견의 폭이다.
    cons = [(k, d.get("컨센_" + k)) for k in ("하방", "평균", "상방")]
    cov = d.get("커버리지") or 0
    # 커버리지가 1이면 상방=하방=평균이라 세 줄이 같은 값이 된다. 범위가 없는 걸
    # 범위인 척 보여주느니 배수 방식으로 넘어간다.
    degenerate = all(v for _, v in cons) and cons[0][1] == cons[2][1]
    use_cons = (args.method == "per" and not args.per and not args.bps
                and all(v for _, v in cons) and cov >= 2 and not degenerate)

    if use_cons:
        rows = [{"라벨": f"컨센 {k}", "적정주가": v, "함의배수": v / base,
                 "괴리율": (v / price - 1) * 100} for k, v in cons]
        head, note = "컨센서스 기준", "targetLow / targetMean / targetHigh"
    else:
        rows = [{"라벨": f"{m:g}배", "적정주가": base * m, "함의배수": m,
                 "괴리율": (base * m / price - 1) * 100} for m in sorted(multiples)]
        head, note = "배수 가정별", "사용자가 고른 배수"

    if args.json:
        print(json.dumps({**d, "기준값": base, "기준": base_label, "방식": head,
                          "시나리오": rows, "현재가": price}, ensure_ascii=False, indent=2))
        return

    cov = d.get("커버리지")
    print(f"### {d['회사명']} ({d['심볼']}) — 적정주가 {head} `[추정]`\n")
    print(f"*조회 {datetime.now():%Y-%m-%d} · 현재가 {price:,.0f}{cur} · "
          f"{base_label} {base:,.0f}{cur} ({base_note})"
          f"{f' · 커버리지 {cov}명' if use_cons and cov else ''}*\n")

    print(f"| 시나리오 | 적정주가({cur}) | 함의 {mlabel} | 현재가 대비 |")
    print("|---|---|---|---|")
    for r in rows:
        sign = "+" if r["괴리율"] >= 0 else ""
        print(f"| {r['라벨']} | {r['적정주가']:,.0f} | {r['함의배수']:.1f}배 "
              f"| {sign}{r['괴리율']:.1f}% |")
    print(f"| **현재가** | {price:,.0f} | **{price / base:.1f}배** | — |")

    print()
    if use_cons:
        print(f"- **시나리오를 애널리스트 컨센서스로 잡았습니다** ({note}) `[2차]`. "
              f"적정주가는 남의 추정치이고, **함의 {mlabel}는 그 추정치를 {base_label}로 나눈 제 계산** `[추정]` 입니다.")
        spread = rows[2]["적정주가"] / rows[0]["적정주가"]
        if spread >= 2:
            print(f"- ⚠️ **상방이 하방의 {spread:.1f}배입니다.** 애널리스트끼리 의견이 크게 갈린다는 뜻이라, "
                  f"평균값 하나만 보면 그 이견이 지워집니다. 범위를 함께 보세요.")
        if cov and cov < 3:
            print(f"- ⚠️ 커버리지가 {cov}명뿐입니다 — 평균이 한두 명 의견에 좌우됩니다.")
        print(f"- 배수를 직접 고르고 싶으면: `--per 8 10 12 14`")
    else:
        print(f"- **{mlabel} 배수는 가정입니다.** 이 스크립트가 고른 게 아니라 사용자가 고르는 값입니다. "
              f"동종업계 배수·과거 밴드·컨센서스를 근거로 정하고, 그 근거를 산출물에 함께 적으세요.")
        if args.method == "per" and not args.per:
            if degenerate or (cov and cov < 2):
                mean = d.get("컨센_평균")
                print(f"- ⚠️ **컨센서스를 쓰지 않았습니다: 커버리지가 {cov or 0}명입니다.** "
                      f"{f'목표주가 {mean:,.0f}{cur} 는 애널리스트 한 명의 값이고 ' if mean else ''}"
                      f"상방·하방이 같아 범위가 없습니다 — 범위 없는 값을 범위인 척 보여주지 않았습니다.")
            elif not any(v for _, v in cons):
                print("- 컨센서스가 없어 기본 배수를 썼습니다 — 커버리지가 없는 종목입니다.")

    print(f"- {base_label} {base:,.0f}{cur} 은 **최근 실적 기준**입니다 — 미래 실적이 아닙니다.")
    print("- 이 표는 '이 가격이 맞다'는 주장이 아니라 '이 배수를 믿으면 이 값이 된다'는 산수입니다.")

    if not args.pick:
        if use_cons:
            print("\n- 목표주가를 확정하려면: `--pick low|mean|high --reason \"고른 이유\"` "
                  "— shinhan-style-report 로 넘길 값이 됩니다.")
        return

    # 2단계: 범위 안에서 확정. 범위 밖은 컨센서스를 근거로 댈 수 없으므로 애초에 고를 수 없게 한다.
    if not use_cons:
        sys.exit("--pick 은 컨센서스 범위가 있을 때만 씁니다. "
                 "이 종목은 커버리지가 없어 배수 방식으로 계산됐습니다.\n"
                 "  배수 기준으로 목표주가를 정하려면 --per 로 고른 배수와 그 근거를 직접 적으세요.")

    label = {"low": "컨센 하방", "mean": "컨센 평균", "high": "컨센 상방"}[args.pick]
    row = next(r for r in rows if r["라벨"] == label)
    lo, hi = rows[0]["적정주가"], rows[2]["적정주가"]

    print(f"\n### 확정 목표주가 `[추정]`\n")
    print(f"| 항목 | 값 |")
    print("|---|---|")
    print(f"| **목표주가** | **{row['적정주가']:,.0f}{cur}** |")
    print(f"| 선택 지점 | {label} (범위 {lo:,.0f} ~ {hi:,.0f}{cur}) |")
    print(f"| 함의 {mlabel} | {row['함의배수']:.1f}배 |")
    print(f"| 현재가 대비 | {'+' if row['괴리율'] >= 0 else ''}{row['괴리율']:.1f}% |")
    print(f"| 근거 | {args.reason or '⚠️ 미기재 — --reason 으로 반드시 적으세요'} |")

    if not args.reason:
        print("\n- ⚠️ **근거 없이 고른 목표주가는 근거 없는 숫자입니다.** "
              "`--reason` 으로 왜 그 지점인지 적으세요.")
    if args.pick == "mean" and hi / lo >= 2:
        print(f"- ⚠️ 상방이 하방의 {hi/lo:.1f}배인데 평균을 골랐습니다. "
              f"**이견이 큰 종목에서 평균은 그 이견을 지웁니다** — 그래도 평균이 맞다고 보는 이유를 적으세요.")
    print(f"- 이 값은 컨센서스 범위 **안에서** 고른 것입니다 `[2차 기반]`. "
          f"shinhan-style-report 에 넘길 때 근거를 함께 넘기세요.")


if __name__ == "__main__":
    main()
