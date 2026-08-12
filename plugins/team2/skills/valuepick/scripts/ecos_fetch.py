#!/usr/bin/env python3
"""한국은행 ECOS에서 매크로 지표를 1차 출처로 가져온다.

실행:
    python3 ecos_fetch.py --rate            # 한국은행 기준금리
    python3 ecos_fetch.py --fx              # 원/달러 환율
    python3 ecos_fetch.py --search 산업생산  # 통계표 코드 찾기
    python3 ecos_fetch.py --stat 901Y033 --item I11A --cycle M

필요:
    ECOS_API_KEY 환경변수. 무료 발급 https://ecos.bok.or.kr
    (회원가입 → 오픈API → 인증키 신청. 즉시 발급)

출력:
    최근 관측치 표. 모든 값 [1차].

경계 (클럽 절대 규칙):
- ECOS가 '발표한 값'만 [1차]로 낸다. 전망·예측은 만들지 않는다(절대 규칙 1·2).
- 산업생산지수는 산업마다 항목코드가 다르다. 기본값을 박지 않고 --search 로 직접 찾게 한다 —
  틀린 코드로 조용히 엉뚱한 계열을 가져오는 것이 결측보다 나쁘다.
"""
import os
import sys
import json
import argparse
import urllib.request
import urllib.parse
from datetime import datetime, timedelta

KEY = os.environ.get("ECOS_API_KEY", "").strip()
BASE = "https://ecos.bok.or.kr/api"

# 코드가 흔들리지 않는 두 계열만 단축키로 둔다.
SHORTCUTS = {
    "rate": {"label": "한국은행 기준금리", "stat": "722Y001", "item": "0101000",
             "cycle": "M", "unit": "%"},
    "fx":   {"label": "원/달러 환율",     "stat": "731Y003", "item": "0000001",
             "cycle": "D", "unit": "원"},
}


def die(msg, code=1):
    print(msg, file=sys.stderr)
    sys.exit(code)


def require_key():
    if not KEY:
        die(
            "ECOS_API_KEY 가 없습니다.\n"
            "\n"
            "  1) https://ecos.bok.or.kr 회원가입\n"
            "  2) 오픈API → 인증키 신청 (즉시 발급)\n"
            "  3) 클론 루트의 .env 에 아래 한 줄 추가\n"
            "\n"
            "       ECOS_API_KEY=발급받은키\n"
            "\n"
            "  4) 실행 전에 환경변수로 읽히게 한다\n"
            "\n"
            "       set -a; . ./.env; set +a\n"
            "\n"
            ".env 는 커밋되지 않습니다 — 키를 레포에 넣지 마세요."
        )


def call(path_parts):
    url = f"{BASE}/{'/'.join(urllib.parse.quote(str(p), safe='') for p in path_parts)}"
    with urllib.request.urlopen(url, timeout=30) as r:
        data = json.loads(r.read().decode("utf-8"))

    if "RESULT" in data:  # 에러는 항상 RESULT 로 온다
        res = data["RESULT"]
        die(f"ECOS 응답 오류 {res.get('CODE')}: {res.get('MESSAGE')}\n"
            f"  인증키가 맞는지, 통계표·항목 코드가 맞는지 확인하세요.")
    return data


def span(cycle, n):
    """조회 구간. 주기별 포맷이 달라 ECOS가 형식을 엄격히 본다."""
    today = datetime.now()
    if cycle == "D":
        start = today - timedelta(days=n * 2 + 10)   # 휴장일 감안
        return start.strftime("%Y%m%d"), today.strftime("%Y%m%d")
    if cycle == "M":
        start = today - timedelta(days=n * 31 + 60)
        return start.strftime("%Y%m"), today.strftime("%Y%m")
    if cycle == "Q":
        return str(today.year - 3) + "Q1", f"{today.year}Q4"
    return str(today.year - n), str(today.year)


def search(keyword):
    data = call(["StatisticTableList", KEY, "json", "kr", 1, 200, ""])
    rows = data.get("StatisticTableList", {}).get("row", [])
    hits = [r for r in rows if keyword in (r.get("STAT_NAME") or "")]
    if not hits:
        print(f"'{keyword}' 로 걸리는 통계표가 없습니다. 더 짧은 키워드로 시도해보세요.")
        return
    print(f"### '{keyword}' 통계표 후보\n")
    print("| 통계표코드 | 통계표명 | 주기 |")
    print("|---|---|---|")
    for r in hits[:30]:
        print(f"| `{r.get('STAT_CODE')}` | {r.get('STAT_NAME')} | {r.get('CYCLE') or '-'} |")
    print("\n항목코드는 아래로 확인하세요:")
    print(f"  python3 ecos_fetch.py --items {hits[0].get('STAT_CODE')}")


def items(stat):
    data = call(["StatisticItemList", KEY, "json", "kr", 1, 200, stat])
    rows = data.get("StatisticItemList", {}).get("row", [])
    if not rows:
        die(f"통계표 {stat} 의 항목을 찾지 못했습니다.")
    print(f"### 통계표 {stat} 항목\n")
    print("| 항목코드 | 항목명 | 단위 |")
    print("|---|---|---|")
    for r in rows[:40]:
        print(f"| `{r.get('ITEM_CODE')}` | {r.get('ITEM_NAME')} | {r.get('UNIT_NAME') or '-'} |")


def series(stat, item, cycle, n, label=None, unit=""):
    start, end = span(cycle, n)
    data = call(["StatisticSearch", KEY, "json", "kr", 1, 500, stat, cycle, start, end, item])
    rows = data.get("StatisticSearch", {}).get("row", [])
    if not rows:
        die(f"조회 결과가 없습니다 (통계표 {stat} / 항목 {item} / 주기 {cycle}).\n"
            f"  --search 로 코드를 다시 확인하세요.")

    rows = rows[-n:]
    name = label or rows[-1].get("ITEM_NAME1") or stat
    unit = unit or (rows[-1].get("UNIT_NAME") or "")
    src = "https://ecos.bok.or.kr"

    print(f"### {name} [1차]\n")
    print(f"*한국은행 ECOS · 통계표 {stat} · 조회 {datetime.now():%Y-%m-%d} · [출처]({src})*\n")
    print(f"| 시점 | 값{f' ({unit})' if unit else ''} |")
    print("|---|---|")
    for r in rows:
        print(f"| {r.get('TIME')} | {r.get('DATA_VALUE')} |")
    latest = rows[-1]
    print(f"\n- 최신: **{latest.get('DATA_VALUE')}{unit}** ({latest.get('TIME')} 기준) [1차]")


def main():
    ap = argparse.ArgumentParser(description="한국은행 ECOS 조회")
    ap.add_argument("--rate", action="store_true", help="한국은행 기준금리")
    ap.add_argument("--fx", action="store_true", help="원/달러 환율")
    ap.add_argument("--search", metavar="키워드", help="통계표 코드 검색")
    ap.add_argument("--items", metavar="통계표코드", help="항목코드 목록")
    ap.add_argument("--stat", help="통계표코드 직접 지정")
    ap.add_argument("--item", help="항목코드 직접 지정")
    ap.add_argument("--cycle", default="M", choices=["D", "M", "Q", "A"], help="주기 (기본 M)")
    ap.add_argument("-n", type=int, default=6, help="관측치 개수 (기본 6)")
    args = ap.parse_args()

    require_key()

    if args.search:
        return search(args.search)
    if args.items:
        return items(args.items)

    for flag in ("rate", "fx"):
        if getattr(args, flag):
            s = SHORTCUTS[flag]
            return series(s["stat"], s["item"], s["cycle"], args.n, s["label"], s["unit"])

    if args.stat and args.item:
        return series(args.stat, args.item, args.cycle, args.n)

    ap.print_help()
    print("\n산업생산지수처럼 산업마다 다른 계열은 --search 로 먼저 코드를 찾으세요.")


if __name__ == "__main__":
    main()
