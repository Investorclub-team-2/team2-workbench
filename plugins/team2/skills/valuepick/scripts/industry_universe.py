#!/usr/bin/env python3
"""상장사 전수를 산업별로 긁는다 — 모집단을 정의하기 위한 스크립트.

"빠짐없이"를 말하려면 모집단이 먼저 있어야 한다. 이 스크립트가 그 모집단이다:
한국거래소(KIND)가 배포하는 **상장법인 목록 전체**(코스피+코스닥 약 2,800곳)를
받아 업종·주요제품으로 검색한다.

실행:
    python3 industry_universe.py --update            # 목록 갱신 (요청 1회)
    python3 industry_universe.py 반도체               # 업종·주요제품에서 검색
    python3 industry_universe.py 반도체 --market 코스닥
    python3 industry_universe.py 반도체 --codes-only  # 종목코드만 (다음 단계로 넘기기용)
    python3 industry_universe.py --industries 반도체  # 걸린 업종 분포 보기

필요:
    pip install pandas lxml      (API 키 불필요)

왜 DART가 아니라 KRX인가:
처음엔 DART company.json 으로 기업당 1콜씩 3,981회를 돌렸다. 75%가 실패했고
결국 키가 차단됐다. KRX 목록은 **요청 1회**로 같은 일을 하고 키도 필요 없다.

왜 '주요제품'까지 보는가:
업종은 회사가 신고한 주력 하나뿐이라 소부장이 엉뚱한 데로 간다.
솔브레인은 업종이 「기타 화학제품 제조업」이지만 주요제품이 「반도체 및 디스플레이
관련 화학재료」다. 업종만 보면 반도체 밸류체인에서 통째로 빠진다.
그래서 업종과 주요제품을 **함께** 검색한다.

한계:
- 비상장사는 없다. 세메스·SK실트론처럼 밸류체인에 중요한 곳은 따로 챙겨야 한다.
- 키워드 검색이므로 사명·제품 설명에 그 말이 없으면 안 걸린다. 여러 키워드로 훑을 것.
"""
import sys
import argparse
import urllib.request
from datetime import datetime
from pathlib import Path

try:
    import pandas as pd
except ImportError:
    sys.exit("pandas 가 없습니다.\n\n    pip install pandas lxml\n")

KIND = "https://kind.krx.co.kr/corpgeneral/corpList.do?method=download&searchType=13"
CACHE = Path.home() / ".cache" / "team2-valuepick" / "krx_listed.html"
COLS = ["회사명", "시장구분", "종목코드", "업종", "주요제품"]


def die(msg):
    print(msg, file=sys.stderr)
    sys.exit(1)


def update():
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(KIND, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        payload = r.read()
    if len(payload) < 10000:
        die(f"목록이 너무 작습니다({len(payload)} bytes). KIND 응답을 확인하세요.")
    CACHE.write_bytes(payload)
    df = load()
    print(f"상장법인 목록 갱신: {len(df):,}곳 → {CACHE}", file=sys.stderr)


def load():
    if not CACHE.exists():
        die("목록이 없습니다. 먼저 받으세요:\n\n    python3 industry_universe.py --update\n")
    df = pd.read_html(CACHE, encoding="cp949")[0]
    # 종목코드는 앞자리 0이 살아 있어야 한다 (005930).
    df["종목코드"] = df["종목코드"].astype(str).str.zfill(6)
    for c in ("업종", "주요제품", "회사명"):
        df[c] = df[c].fillna("")
    return df


def search(df, kw, market=None):
    hit = df[df["업종"].str.contains(kw, na=False)
             | df["주요제품"].str.contains(kw, na=False)
             | df["회사명"].str.contains(kw, na=False)]
    if market:
        hit = hit[hit["시장구분"].str.contains(market, na=False)]
    return hit.sort_values("회사명")


def main():
    ap = argparse.ArgumentParser(description="상장사 전수에서 산업 모집단 뽑기")
    ap.add_argument("keyword", nargs="?", help="업종·주요제품·사명에서 찾을 키워드")
    ap.add_argument("--update", action="store_true", help="KRX 목록 새로 받기")
    ap.add_argument("--market", help="시장 필터 (유가증권 / 코스닥 / 코넥스)")
    ap.add_argument("--codes-only", action="store_true", help="종목코드만 한 줄로")
    ap.add_argument("--industries", metavar="키워드", help="걸린 업종 분포만 보기")
    args = ap.parse_args()

    if args.update:
        return update()

    df = load()

    if args.industries:
        hit = search(df, args.industries)
        counts = hit["업종"].value_counts()
        print(f"### 「{args.industries}」 로 걸리는 업종 분포 — {len(hit)}곳\n")
        print("| 업종 | 기업 수 |")
        print("|---|---|")
        for ind, n in counts.items():
            print(f"| {ind} | {n} |")
        print("\n- 업종이 여러 갈래로 흩어지는 게 정상입니다. "
              "소재는 화학, 장비는 기계로 신고돼 있습니다.")
        return

    if not args.keyword:
        ap.print_help()
        print("\n예: python3 industry_universe.py 반도체")
        return

    hit = search(df, args.keyword, args.market)
    if hit.empty:
        die(f"'{args.keyword}' 로 걸리는 상장사가 없습니다. 더 짧은 키워드로 시도해보세요.")

    if args.codes_only:
        print(" ".join(hit["종목코드"].tolist()))
        return

    mkt = f" · {args.market}" if args.market else ""
    print(f"### 모집단 — 「{args.keyword}」{mkt} `[1차]`\n")
    print(f"*KRX 상장법인 목록 · 조회 {datetime.now():%Y-%m-%d} · "
          f"전체 {len(df):,}곳 중 **{len(hit)}곳***\n")
    print("| 회사명 | 종목코드 | 시장 | 업종 | 주요제품 |")
    print("|---|---|---|---|---|")
    for _, r in hit.iterrows():
        prod = r["주요제품"][:44] + ("…" if len(r["주요제품"]) > 44 else "")
        print(f"| {r['회사명']} | {r['종목코드']} | {r['시장구분']} | {r['업종']} | {prod} |")

    print(f"\n- **KRX 상장법인 {len(df):,}곳 전수에서 업종·주요제품·사명에 "
          f"「{args.keyword}」 가 든 곳을 모두 뽑았습니다.**")
    print("- 비상장사(세메스·SK실트론 등)는 이 목록에 없습니다 — 따로 챙기세요.")
    print("- 키워드에 안 걸리는 기업은 여전히 빠집니다. "
          "다른 키워드로도 훑어보세요 (예: 반도체 → 웨이퍼, 패키징, 소재).")
    print(f"- 다음 단계로 넘기려면: "
          f"`python3 industry_universe.py {args.keyword} --codes-only` "
          f"→ `python3 yf_fetch.py $(...)`")


if __name__ == "__main__":
    main()
