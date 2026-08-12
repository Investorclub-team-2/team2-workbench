#!/usr/bin/env python3
"""상장사 전수를 업종코드로 훑어 산업 모집단을 만든다.

"빠짐없이"를 말하려면 모집단이 먼저 정의돼야 한다. 이 스크립트가 그 모집단이다:
**DART에 등록된 상장사 전체**를 업종코드(KSIC)와 함께 색인해두고, 산업별로 긁어낸다.
웹 검색으로 주운 목록과 달리 "이 범위 안에서는 빠진 게 없다"고 말할 수 있다.

실행:
    python3 industry_universe.py --build            # 색인 생성 (처음 한 번, 10~20분)
    python3 industry_universe.py --codes            # 업종코드 목록 (기업 수 + 예시)
    python3 industry_universe.py --codes --grep 반도체
    python3 industry_universe.py --pick 26110,26120 # 그 코드의 상장사 전수
    python3 industry_universe.py --name 반도체       # 사명에 키워드가 든 곳

필요:
    DART_API_KEY 환경변수. 무료 발급 https://opendart.fss.or.kr

한계 (읽고 쓰세요):
- 업종코드는 회사가 **자기 주력으로 신고한 것 하나**다. 반도체 소재사가 '화학'으로,
  장비사가 '기계'로 잡히는 일이 흔하다. 코드 하나만 쓰면 소부장이 통째로 빠진다.
- 그래서 `--codes` 로 코드를 먼저 눈으로 고르고, 여러 코드를 함께 지정하는 것을 전제로 만들었다.
  `--name` 키워드 검색으로 한 번 더 훑으면 누락이 줄어든다.
- 비상장사는 여기 없다. 세메스·SK실트론처럼 밸류체인에 중요한 비상장사는 별도로 챙겨야 한다.
"""
import os
import sys
import json
import argparse
import urllib.request
import urllib.parse
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dart_fetch import require_key, load_corp_index, die, BASE, CACHE_DIR  # noqa: E402

INDEX = CACHE_DIR / "industry_index.json"

# DART는 동시 요청이 몰리면 응답 없이 연결을 끊는다(RemoteDisconnected).
# 6으로 돌렸다가 75%가 실패했다. 2 + 재시도가 실측으로 안정적인 조합이다.
WORKERS = 2
RETRIES = 4
KEY = lambda: os.environ.get("DART_API_KEY", "").strip()


def listed(root):
    """상장사만. 종목코드가 있는 항목이 상장사다."""
    out = []
    for e in root.iter("list"):
        stock = (e.findtext("stock_code") or "").strip()
        if not stock:
            continue
        out.append({
            "corp_code": (e.findtext("corp_code") or "").strip(),
            "corp_name": (e.findtext("corp_name") or "").strip(),
            "stock_code": stock,
        })
    return out


def company(corp_code):
    """실패를 삼키지 않는다. 재시도해도 안 되면 이유를 남긴다."""
    q = urllib.parse.urlencode({"crtfc_key": KEY(), "corp_code": corp_code})
    last = None
    for attempt in range(RETRIES):
        try:
            with urllib.request.urlopen(f"{BASE}/company.json?{q}", timeout=20) as r:
                d = json.loads(r.read().decode("utf-8"))
            st = d.get("status")
            if st == "000":
                return {"induty_code": (d.get("induty_code") or "").strip(),
                        "corp_cls": (d.get("corp_cls") or "").strip()}
            # 013 = 데이터 없음. 폐지된 종목 등 정상적으로 비어 있는 경우다.
            if st == "013":
                return {"induty_code": "", "corp_cls": "", "사유": "데이터없음"}
            last = f"status={st}"
        except Exception as e:
            last = type(e).__name__
        time.sleep(0.6 * (2 ** attempt))    # 0.6 → 1.2 → 2.4 → 4.8초
    return {"induty_code": "", "corp_cls": "", "사유": last or "실패"}


def build(refresh=False):
    require_key()
    rows = listed(load_corp_index(refresh=refresh))
    print(f"상장사 {len(rows):,}곳의 업종코드를 조회합니다. 10~20분 걸립니다.", file=sys.stderr)

    # 중단됐다 다시 돌려도 이어서 하도록, 이미 받은 건 건너뛴다.
    have = {}
    if INDEX.exists():
        have = {r["corp_code"]: r for r in json.loads(INDEX.read_text())}
        print(f"  기존 색인 {len(have):,}건 재사용", file=sys.stderr)

    def pending(r):
        prev = have.get(r["corp_code"])
        if not prev:
            return True
        # 코드를 받았거나, DART가 "데이터없음"이라고 확정한 곳은 다시 묻지 않는다.
        return not prev.get("induty_code") and prev.get("사유") != "데이터없음"

    todo = [r for r in rows if pending(r)]
    print(f"  새로 조회할 곳: {len(todo):,}", file=sys.stderr)

    done = 0
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        for row, info in zip(todo, ex.map(lambda r: company(r["corp_code"]), todo)):
            if info:
                row.update(info)
            have[row["corp_code"]] = row
            done += 1
            if done % 200 == 0:
                print(f"  {done:,}/{len(todo):,}", file=sys.stderr)
                INDEX.write_text(json.dumps(list(have.values()), ensure_ascii=False))

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    INDEX.write_text(json.dumps(list(have.values()), ensure_ascii=False))
    got = sum(1 for r in have.values() if r.get("induty_code"))
    reasons = {}
    for r in have.values():
        if not r.get("induty_code"):
            reasons[r.get("사유") or "미조회"] = reasons.get(r.get("사유") or "미조회", 0) + 1
    print(f"\n색인 완료: {len(have):,}곳 중 업종코드 확보 {got:,}곳 → {INDEX}", file=sys.stderr)
    if reasons:
        print("업종코드 없음 내역:", file=sys.stderr)
        for k, v in sorted(reasons.items(), key=lambda kv: -kv[1]):
            print(f"  {k}: {v:,}", file=sys.stderr)
        print("  ('데이터없음'은 폐지 종목 등 정상. 그 외가 많으면 --build 를 다시 돌리면 이어서 채웁니다.)",
              file=sys.stderr)


def load_index():
    if not INDEX.exists():
        die("색인이 없습니다. 먼저 만드세요:\n\n    python3 industry_universe.py --build\n")
    return json.loads(INDEX.read_text())


def show_codes(grep=None):
    rows = load_index()
    buckets = {}
    for r in rows:
        c = r.get("induty_code")
        if not c:
            continue
        buckets.setdefault(c, []).append(r["corp_name"])

    items = sorted(buckets.items(), key=lambda kv: -len(kv[1]))
    if grep:
        items = [(c, ns) for c, ns in items if any(grep in n for n in ns)]
        if not items:
            print(f"'{grep}' 가 사명에 든 기업이 속한 업종코드가 없습니다.")
            return

    print(f"### 업종코드 목록{f' — 사명에 「{grep}」 포함' if grep else ''}\n")
    print("| 업종코드 | 상장사 수 | 예시 |")
    print("|---|---|---|")
    for code, names in items[:60]:
        sample = ", ".join(sorted(names, key=lambda n: (grep or "") not in n)[:4])
        print(f"| `{code}` | {len(names)} | {sample} |")
    print("\n- 업종코드는 회사가 신고한 **주력 업종 하나**입니다. "
          "소재사가 화학으로, 장비사가 기계로 잡히니 **여러 코드를 함께 고르세요.**")
    print("- 고른 뒤: `python3 industry_universe.py --pick 코드1,코드2`")


def pick(codes=None, name=None):
    rows = load_index()
    sel = []
    for r in rows:
        if codes and r.get("induty_code") in codes:
            sel.append(r)
        elif name and name in r["corp_name"]:
            sel.append(r)

    if not sel:
        die("걸리는 상장사가 없습니다. `--codes` 로 코드를 다시 확인하세요.")

    seen, uniq = set(), []
    for r in sel:
        if r["corp_code"] not in seen:
            seen.add(r["corp_code"])
            uniq.append(r)
    uniq.sort(key=lambda r: r["corp_name"])

    cls = {"Y": "유가증권", "K": "코스닥", "N": "코넥스", "E": "기타"}
    what = f"업종코드 {', '.join(sorted(codes))}" if codes else f"사명에 「{name}」 포함"
    print(f"### 모집단 — {what} `[1차]`\n")
    print(f"*DART 상장사 전수 · 조회 {datetime.now():%Y-%m-%d} · **{len(uniq)}곳***\n")
    print("| 회사명 | 종목코드 | 시장 | 업종코드 |")
    print("|---|---|---|---|")
    for r in uniq:
        print(f"| {r['corp_name']} | {r['stock_code']} | "
              f"{cls.get(r.get('corp_cls'), '-')} | {r.get('induty_code') or 'unknown'} |")

    print(f"\n- **이 목록은 위 조건 안에서 전수입니다.** 조건 밖은 여전히 빠져 있습니다.")
    print("- 비상장사(세메스·SK실트론 등)는 DART 상장사 목록에 없어 포함되지 않습니다 — 따로 챙기세요.")
    print(f"- 종목코드를 밸류에이션에 넘기려면: "
          f"`python3 yf_fetch.py {' '.join(r['stock_code'] for r in uniq[:8])} ...`")


def main():
    ap = argparse.ArgumentParser(description="상장사 업종코드 전수 색인")
    ap.add_argument("--build", action="store_true", help="색인 생성/갱신")
    ap.add_argument("--refresh-corp", action="store_true", help="기업코드 원본까지 새로 받기")
    ap.add_argument("--codes", action="store_true", help="업종코드 목록 보기")
    ap.add_argument("--grep", metavar="키워드", help="--codes 와 함께: 사명 키워드로 코드 좁히기")
    ap.add_argument("--pick", metavar="코드,코드", help="그 업종코드의 상장사 전수")
    ap.add_argument("--name", metavar="키워드", help="사명에 키워드가 든 상장사")
    args = ap.parse_args()

    if args.build:
        return build(refresh=args.refresh_corp)
    if args.codes:
        return show_codes(args.grep)
    if args.pick:
        return pick(codes={c.strip() for c in args.pick.split(",") if c.strip()})
    if args.name:
        return pick(name=args.name)

    ap.print_help()
    print("\n처음이면 `--build` 부터. 그다음 `--codes` 로 코드를 고르고 `--pick` 으로 뽑습니다.")


if __name__ == "__main__":
    main()
