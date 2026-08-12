#!/usr/bin/env python3
"""DART 공시로 밸류체인 근거를 [1차]로 가져온다.

실행:
    python3 dart_business.py 삼성SDI                # 최근 사업보고서 원문 링크
    python3 dart_business.py 삼성SDI --invest       # + 타법인 출자현황
    python3 dart_business.py 005930 --invest --year 2025

필요:
    DART_API_KEY 환경변수. 무료 발급 https://opendart.fss.or.kr

왜 이게 밸류체인에 쓸모있나:
- 사업보고서 "사업의 내용"에는 매출 구성·주요 거래처·원재료 조달처가 적혀 있다.
  웹 기사로 잡은 대표 플레이어를 [2차]에서 [1차]로 올릴 수 있는 거의 유일한 소스다.
- 타법인 출자현황은 그 회사가 어느 단계 기업에 실제로 지분을 넣었는지 보여준다.
  수직계열화가 기사보다 정확하게 드러난다.

경계 (클럽 절대 규칙):
- 공시에 적힌 것만 옮긴다. 요약·해석·전망을 만들지 않는다.
- 원문을 읽는 것은 사람의 몫이다 — 이 스크립트는 어디를 읽어야 하는지까지만 알려준다.
"""
import os
import sys
import json
import argparse
import urllib.request
import urllib.parse
from datetime import datetime

# 같은 폴더의 dart_fetch에서 기업코드 해석을 재사용한다 — 같은 로직을 두 번 두지 않는다.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dart_fetch import (  # noqa: E402
    require_key, get_json, load_corp_index, resolve_corp, die, BASE, REPRT_ANNUAL,
)

VIEWER = "https://dart.fss.or.kr/dsaf001/main.do?rcpNo="


def recent_filings(corp_code, kind="A", count=5):
    """kind A = 정기공시(사업·반기·분기보고서)."""
    today = datetime.now()
    data = get_json(
        "list.json",
        corp_code=corp_code,
        bgn_de=f"{today.year - 3}0101",
        end_de=today.strftime("%Y%m%d"),
        pblntf_ty=kind,
        page_count=str(count),
    )
    return data.get("list") or []


def investments(corp_code, year):
    data = get_json("otrCprInvstmntSttus.json", corp_code=corp_code,
                    bsns_year=str(year), reprt_code=REPRT_ANNUAL)
    return data.get("list") or []


def num(raw):
    """DART 금액·비율은 콤마 낀 문자열로 온다. '-' 는 해당없음. 금액 단위는 원."""
    s = (raw or "").replace(",", "").strip()
    if s in ("", "-"):
        return None
    try:
        return float(s)
    except ValueError:
        return None


def main():
    ap = argparse.ArgumentParser(description="DART 공시로 밸류체인 근거 조회")
    ap.add_argument("company", help="회사명 또는 종목코드 6자리")
    ap.add_argument("--invest", action="store_true", help="타법인 출자현황도 조회")
    ap.add_argument("--year", type=int, default=datetime.now().year - 1,
                    help="출자현황 사업연도 (기본: 작년)")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    require_key()
    corp_code, name, stock = resolve_corp(args.company, load_corp_index())

    filings = recent_filings(corp_code)
    invs = investments(corp_code, args.year) if args.invest else []

    if args.json:
        print(json.dumps({"회사명": name, "종목코드": stock,
                          "공시": filings, "출자현황": invs},
                         ensure_ascii=False, indent=2))
        return

    print(f"### {name} ({stock}) — 밸류체인 근거 `[1차]`\n")
    print(f"*DART 공시 · 조회 {datetime.now():%Y-%m-%d}*\n")

    print("**정기공시 원문** — 「사업의 내용」에 매출 구성·주요 거래처·원재료 조달처가 있다\n")
    if not filings:
        print("최근 3년 정기공시를 찾지 못했습니다.\n")
    else:
        print("| 접수일 | 보고서명 | 원문 |")
        print("|---|---|---|")
        for f in filings:
            rcp = f.get("rcept_no", "")
            nm = (f.get("report_nm") or "").strip()
            print(f"| {f.get('rcept_dt')} | {nm} | [열기]({VIEWER}{rcp}) |")
        print()

    if not args.invest:
        print("- 타법인 출자현황도 보려면 `--invest` 를 붙이세요 — 수직계열화가 드러납니다.")
        return

    print(f"\n**타법인 출자현황 ({args.year}년 사업보고서)** — "
          f"어느 단계 기업에 지분을 넣었는지\n")
    if not invs:
        print(f"{args.year}년 출자현황 데이터가 없습니다. "
              f"`--year {args.year - 1}` 로 이전 연도를 시도해보세요.")
        return

    rows = [{
        "법인명": (v.get("inv_prm") or "").strip(),
        "취득일": (v.get("frst_acqs_de") or "").strip(),
        "지분율": num(v.get("trmend_blce_qota_rt")),
        "장부가액": num(v.get("trmend_blce_acntbk_amount")),
        "목적": (v.get("invstmnt_purps") or "").strip(),
    } for v in invs]
    rows.sort(key=lambda r: r["장부가액"] or 0, reverse=True)

    def ok(v, unit=""):
        if v is None:
            return "unknown"
        return f"{v / 1e8:,.0f}" if unit == "억" else f"{v:g}"

    print("| 피출자 법인 | 지분율(%) | 기말 장부가액(억원) | 최초취득 | 출자목적 |")
    print("|---|---|---|---|---|")
    for r in rows[:25]:
        print(f"| {r['법인명']} | {ok(r['지분율'])} | {ok(r['장부가액'], '억')} "
              f"| {r['취득일'] or '-'} | {r['목적'] or '-'} |")

    if len(rows) > 25:
        print(f"\n- 상위 25개만 표시했습니다 (전체 {len(rows)}개). 전체는 `--json` 으로 보세요.")
    print("\n- 출자목적이 「경영참여」인 곳은 단순 투자가 아니라 **밸류체인 편입**일 가능성이 높습니다.")
    print("- 최초취득일은 그 회사가 그 단계에 **언제 발을 걸쳤는지**를 알려줍니다.")
    print("- 이 표는 공시에 적힌 그대로입니다 `[1차]`. 해석은 붙이지 않았습니다.")


if __name__ == "__main__":
    main()
