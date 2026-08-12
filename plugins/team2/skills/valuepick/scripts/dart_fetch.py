#!/usr/bin/env python3
"""DART 오픈API에서 상장사 재무 3개년을 1차 출처로 가져온다.

실행:
    python3 dart_fetch.py 삼성전자
    python3 dart_fetch.py 005930 --years 3
    python3 dart_fetch.py 삼성전자 --json

필요:
    DART_API_KEY 환경변수. 무료 발급 https://opendart.fss.or.kr
    (회원가입 → 오픈API → 인증키 신청. 이메일 인증 후 즉시 발급)

출력:
    valuepick 스코어카드에 그대로 붙일 수 있는 마크다운 표. 모든 값 [1차].

경계 (클럽 절대 규칙):
- 여기서 계산하는 것은 공시된 값에서 바로 나오는 비율뿐이다 — 영업이익률, ROE, 부채비율.
  전망·추정은 만들지 않는다. 없는 해는 빈칸으로 두고 지어내지 않는다(절대 규칙 2).
- 목표주가는 fair_value.py 가 다룬다. 여기서는 공시 재무만 낸다.
"""
import os
import sys
import io
import json
import zipfile
import argparse
import urllib.request
import urllib.parse
import time
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path

KEY = os.environ.get("DART_API_KEY", "").strip()
CACHE_DIR = Path.home() / ".cache" / "team2-valuepick"
CORP_CACHE = CACHE_DIR / "CORPCODE.xml"
BASE = "https://opendart.fss.or.kr/api"

# 사업보고서. 분기·반기는 연간 비교에 섞으면 안 되므로 여기서는 쓰지 않는다.
REPRT_ANNUAL = "11011"

# 일시적 연결 끊김에 대한 재시도 횟수 (지수 백오프)
RETRIES = 4

# 이 값을 넘는 CAGR은 대개 성장이 아니라 바닥에서의 회복이다. 경고만 하고 값은 그대로 둔다.
BASE_EFFECT_THRESHOLD = 60.0

# fnlttSinglAcnt 가 주는 계정명. 회사마다 표기가 조금씩 다르므로 후보를 둔다.
ACCOUNTS = {
    "매출액": ("매출액", "수익(매출액)", "영업수익"),
    "영업이익": ("영업이익", "영업이익(손실)"),
    "당기순이익": ("당기순이익", "당기순이익(손실)", "당기순이익(당기순손실)"),
    "자본총계": ("자본총계",),
    "부채총계": ("부채총계",),
}


def die(msg, code=1):
    print(msg, file=sys.stderr)
    sys.exit(code)


def require_key():
    if not KEY:
        die(
            "DART_API_KEY 가 없습니다.\n"
            "\n"
            "  1) https://opendart.fss.or.kr 회원가입\n"
            "  2) 오픈API → 인증키 신청 (이메일 인증 후 즉시 발급)\n"
            "  3) 클론 루트의 .env 에 아래 한 줄 추가\n"
            "\n"
            "       DART_API_KEY=발급받은키\n"
            "\n"
            "  4) 실행 전에 환경변수로 읽히게 한다\n"
            "\n"
            "       set -a; . ./.env; set +a\n"
            "\n"
            ".env 는 커밋되지 않습니다 — 키를 레포에 넣지 마세요."
        )


def get_json(path, **params):
    """DART는 요청이 몰리면 응답 없이 연결을 끊는다. 재시도하고, 끝내 실패하면
    traceback 대신 무엇이 잘못됐는지 말한다."""
    params["crtfc_key"] = KEY
    url = f"{BASE}/{path}?{urllib.parse.urlencode(params)}"
    last = None
    for attempt in range(RETRIES):
        try:
            with urllib.request.urlopen(url, timeout=30) as r:
                data = json.loads(r.read().decode("utf-8"))
            status = data.get("status")
            # 013 = 조회된 데이터 없음. 그 해 보고서가 아직 없는 정상 상황이다.
            if status not in ("000", "013"):
                die(f"DART 응답 오류 {status}: {data.get('message', '(메시지 없음)')}\n요청: {path}")
            return data
        except urllib.error.HTTPError as e:
            die(f"DART HTTP {e.code} — 요청: {path}\n인증키를 확인하세요.")
        except Exception as e:
            last = type(e).__name__
            time.sleep(0.6 * (2 ** attempt))
    die(f"DART 연결 실패({last}) — 요청: {path}\n"
        f"  {RETRIES}회 재시도했습니다. 다른 조회가 동시에 돌고 있으면 끝난 뒤 다시 시도하세요.")


def load_corp_index(refresh=False):
    """corpCode.xml 은 8만 건짜리 zip이라 매번 받지 않고 캐시한다."""
    if CORP_CACHE.exists() and not refresh:
        return ET.parse(CORP_CACHE).getroot()

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    url = f"{BASE}/corpCode.xml?{urllib.parse.urlencode({'crtfc_key': KEY})}"
    with urllib.request.urlopen(url, timeout=60) as r:
        payload = r.read()

    # 키가 틀리면 zip 대신 에러 XML이 온다.
    if not payload[:2] == b"PK":
        try:
            msg = ET.fromstring(payload.decode("utf-8")).findtext("message")
        except Exception:
            msg = payload[:200].decode("utf-8", "replace")
        die(f"기업코드 내려받기 실패: {msg}\nDART_API_KEY 를 확인하세요.")

    with zipfile.ZipFile(io.BytesIO(payload)) as z:
        CORP_CACHE.write_bytes(z.read(z.namelist()[0]))
    return ET.parse(CORP_CACHE).getroot()


def resolve_corp(query, root):
    """회사명 또는 6자리 종목코드 → (corp_code, corp_name, stock_code)."""
    q = query.strip()
    by_stock, exact, partial = [], [], []

    for e in root.iter("list"):
        name = (e.findtext("corp_name") or "").strip()
        stock = (e.findtext("stock_code") or "").strip()
        code = (e.findtext("corp_code") or "").strip()
        if not stock:          # 비상장은 주가 지표를 못 붙이므로 제외
            continue
        if stock == q:
            by_stock.append((code, name, stock))
        elif name == q:
            exact.append((code, name, stock))
        elif q in name:
            partial.append((code, name, stock))

    for bucket in (by_stock, exact, partial):
        if len(bucket) == 1:
            return bucket[0]
        if len(bucket) > 1:
            opts = ", ".join(f"{n}({s})" for _, n, s in bucket[:10])
            die(f"'{query}' 에 여러 회사가 걸립니다. 종목코드로 지정하세요.\n  후보: {opts}")

    die(f"'{query}' 를 상장사 목록에서 찾지 못했습니다. 종목코드 6자리로 시도해보세요.")


def pick(rows, names):
    """연결(CFS) 우선, 없으면 별도(OFS). 계정명 표기 흔들림을 후보로 흡수한다."""
    for fs in ("CFS", "OFS"):
        for r in rows:
            if r.get("fs_div") != fs:
                continue
            if (r.get("account_nm") or "").strip() in names:
                raw = (r.get("thstrm_amount") or "").replace(",", "").strip()
                if raw in ("", "-"):
                    continue
                try:
                    return int(raw), fs
                except ValueError:
                    continue
    return None, None


def fetch_year(corp_code, year):
    data = get_json("fnlttSinglAcnt.json", corp_code=corp_code,
                    bsns_year=str(year), reprt_code=REPRT_ANNUAL)
    rows = data.get("list") or []
    if not rows:
        return None
    out = {"year": year}
    for label, names in ACCOUNTS.items():
        val, fs = pick(rows, names)
        out[label] = val
        out.setdefault("fs_div", fs)
    return out


def ratio(num, den):
    if num is None or den in (None, 0):
        return None
    return num / den * 100


def cagr(series):
    """series: [(year, value)] 오름차순. 음수·0 시작은 CAGR이 정의되지 않는다."""
    pts = [(y, v) for y, v in series if v is not None]
    if len(pts) < 2:
        return None
    (y0, v0), (y1, v1) = pts[0], pts[-1]
    if v0 <= 0 or v1 <= 0:
        return None
    n = y1 - y0
    return ((v1 / v0) ** (1 / n) - 1) * 100 if n else None


def fmt(v, unit="", nd=1):
    if v is None:
        return "unknown"
    if unit == "억원":
        return f"{v / 1e8:,.0f}"
    return f"{v:,.{nd}f}"


def main():
    ap = argparse.ArgumentParser(description="DART 재무 3개년 조회")
    ap.add_argument("company", help="회사명 또는 종목코드 6자리")
    ap.add_argument("--years", type=int, default=3, help="조회 연수 (기본 3)")
    ap.add_argument("--json", action="store_true", help="마크다운 대신 JSON")
    ap.add_argument("--refresh-index", action="store_true", help="기업코드 캐시 갱신")
    args = ap.parse_args()

    require_key()

    root = load_corp_index(refresh=args.refresh_index)
    corp_code, name, stock = resolve_corp(args.company, root)

    # 올해 사업보고서는 보통 미공시라 작년부터 거슬러 올라간다.
    last = datetime.now().year - 1
    years = list(range(last - args.years + 1, last + 1))

    rows = [r for r in (fetch_year(corp_code, y) for y in years) if r]
    if not rows:
        die(f"{name}({stock}) 의 {years[0]}~{years[-1]} 사업보고서를 찾지 못했습니다.")

    for r in rows:
        r["영업이익률"] = ratio(r["영업이익"], r["매출액"])
        r["ROE"] = ratio(r["당기순이익"], r["자본총계"])
        r["부채비율"] = ratio(r["부채총계"], r["자본총계"])

    result = {
        "회사명": name,
        "종목코드": stock,
        "corp_code": corp_code,
        "연결기준": rows[0].get("fs_div") or "unknown",
        "출처": f"{BASE}/fnlttSinglAcnt.json",
        "조회일": datetime.now().strftime("%Y-%m-%d"),
        "연도별": rows,
        "매출_3Y_CAGR": cagr([(r["year"], r["매출액"]) for r in rows]),
        "영업이익_3Y_CAGR": cagr([(r["year"], r["영업이익"]) for r in rows]),
    }

    # 시작연도가 업황 바닥이면 CAGR이 성장이 아니라 회복을 재게 된다.
    # 사이클 산업에서 흔하고, 그대로 스코어에 넣으면 성장성 축이 통째로 왜곡된다.
    result["기저경고"] = [
        label for label, key in (("매출", "매출_3Y_CAGR"), ("영업이익", "영업이익_3Y_CAGR"))
        if (result[key] or 0) > BASE_EFFECT_THRESHOLD
    ]

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return

    fs_note = "연결" if result["연결기준"] == "CFS" else "별도"
    print(f"### {name} ({stock}) — DART 재무\n")
    print(f"*{fs_note}기준 · 조회 {result['조회일']} · 출처: [DART 사업보고서]({result['출처']})*\n")

    # 공시에 그대로 적힌 값과 내가 계산한 값을 섞지 않는다.
    # [1차]는 발행기관 발표를 직접 읽은 값에만 붙는다(source-checker 기준).
    print("**보고값** `[1차]` — 사업보고서에 그대로 적힌 숫자\n")
    print("| 연도 | 매출액(억원) | 영업이익(억원) | 당기순이익(억원) | 자본총계(억원) | 부채총계(억원) |")
    print("|---|---|---|---|---|---|")
    for r in rows:
        print(f"| {r['year']} | {fmt(r['매출액'], '억원')} | {fmt(r['영업이익'], '억원')} "
              f"| {fmt(r['당기순이익'], '억원')} | {fmt(r['자본총계'], '억원')} | {fmt(r['부채총계'], '억원')} |")
    print()
    print("**계산값** `[추정]` — 위 보고값을 나눈 것. 계산식을 함께 적었다\n")
    print("| 연도 | 영업이익률(%) | ROE(%) | 부채비율(%) |")
    print("|---|---|---|---|")
    for r in rows:
        print(f"| {r['year']} | {fmt(r['영업이익률'])} | {fmt(r['ROE'])} | {fmt(r['부채비율'])} |")
    print()
    print("- 영업이익률 = 영업이익 ÷ 매출액 · ROE = 당기순이익 ÷ 자본총계 · 부채비율 = 부채총계 ÷ 자본총계")
    print()
    print(f"- 매출 {len(rows)}개년 CAGR: **{fmt(result['매출_3Y_CAGR'])}%** `[추정]` "
          f"(= (마지막해÷첫해)^(1/{len(rows) - 1}) − 1)")
    print(f"- 영업이익 {len(rows)}개년 CAGR: **{fmt(result['영업이익_3Y_CAGR'])}%** `[추정]` (동일 계산식)")

    if result["매출_3Y_CAGR"] is None or result["영업이익_3Y_CAGR"] is None:
        print("- ⚠️ CAGR이 `unknown` 인 항목은 시작연도 값이 0 이하이거나 결측입니다 — 지어내지 않았습니다.")

    for label in result["기저경고"]:
        print(f"- ⚠️ **{label} CAGR은 기저효과로 부풀려졌을 수 있습니다.** "
              f"시작연도({rows[0]['year']})가 업황 바닥이면 이 값은 성장성이 아니라 회복을 재는 것입니다. "
              f"스코어에 그대로 쓰기 전에 연도별 값을 눈으로 확인하세요.")


if __name__ == "__main__":
    main()
