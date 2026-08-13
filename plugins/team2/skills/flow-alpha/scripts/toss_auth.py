#!/usr/bin/env python3
"""토스증권 Open API 액세스 토큰을 발급·캐싱한다.

실행:
    python3 toss_auth.py            # 토큰 상태 확인 (값은 가리고 출력)
    python3 toss_auth.py --force    # 강제 재발급

필요:
    TOSS_CLIENT_ID, TOSS_CLIENT_SECRET 환경변수.
    발급: https://developers.tossinvest.com (토스증권 계좌 필요)

왜 캐싱하나:
스펙에 "client 당 유효한 access token 은 1 개이며, 재발급 시 이전 token 은 즉시
무효화됩니다"라고 적혀 있다. 수집 스크립트가 매번 새로 발급하면 **먼저 돌던
프로세스의 토큰이 죽는다.** 그래서 파일에 캐싱하고 만료 전까지 재사용한다.

다른 스크립트에서:
    from toss_auth import get_token, api_get
"""
import os
import sys
import gzip
import json
import time
import argparse
import urllib.parse
import urllib.request
import urllib.error
from pathlib import Path

BASE = "https://openapi.tossinvest.com"
CACHE = Path.home() / ".cache" / "team2-flow-alpha" / "toss_token.json"
SKEW = 60          # 만료 몇 초 전에 미리 갱신할지
RETRIES = 4


def die(msg, code=1):
    print(msg, file=sys.stderr)
    sys.exit(code)


def _creds():
    cid = os.environ.get("TOSS_CLIENT_ID", "").strip()
    sec = os.environ.get("TOSS_CLIENT_SECRET", "").strip()
    if not (cid and sec):
        die(
            "TOSS_CLIENT_ID / TOSS_CLIENT_SECRET 이 없습니다.\n"
            "\n"
            "  1) https://developers.tossinvest.com 에서 앱 등록 (토스증권 계좌 필요)\n"
            "  2) 클론 루트의 .env 에 두 줄 추가\n"
            "\n"
            "       TOSS_CLIENT_ID=발급받은_ID\n"
            "       TOSS_CLIENT_SECRET=발급받은_시크릿\n"
            "\n"
            "  3) 실행 전에 환경변수로 읽히게 한다\n"
            "\n"
            "       set -a; . ./.env; set +a\n"
            "\n"
            ".env 는 커밋되지 않습니다 — 키를 레포에 넣지 마세요."
        )
    return cid, sec


def _issue():
    cid, sec = _creds()
    body = urllib.parse.urlencode({
        "grant_type": "client_credentials",
        "client_id": cid,
        "client_secret": sec,
    }).encode()
    req = urllib.request.Request(
        f"{BASE}/oauth2/token", data=body,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            d = json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "replace")[:300]
        die(f"토큰 발급 실패 HTTP {e.code}\n  {detail}\n"
            f"  CLIENT_ID/SECRET 을 확인하세요.")
    except Exception as e:
        die(f"토큰 발급 실패: {type(e).__name__} {e}")

    tok = d.get("access_token")
    if not tok:
        die(f"응답에 access_token 이 없습니다: {json.dumps(d, ensure_ascii=False)[:200]}")

    CACHE.parent.mkdir(parents=True, exist_ok=True)
    rec = {"access_token": tok, "expires_at": time.time() + int(d.get("expires_in", 3600))}
    CACHE.write_text(json.dumps(rec))
    CACHE.chmod(0o600)          # 토큰은 자격증명이다
    return rec


def get_token(force=False):
    if not force and CACHE.exists():
        try:
            rec = json.loads(CACHE.read_text())
            if rec.get("access_token") and rec.get("expires_at", 0) - SKEW > time.time():
                return rec["access_token"]
        except Exception:
            pass                 # 캐시가 깨졌으면 그냥 새로 받는다
    return _issue()["access_token"]


def api_get(path, params=None, _retry=0):
    """GET 호출. 401이면 토큰을 한 번 갱신하고, 429는 백오프 후 재시도한다.

    반환: (본문 dict, 응답 헤더 dict)
    헤더에 Rate Limit 정보가 실려 오므로 호출자가 수집 속도를 조절할 수 있게 함께 돌려준다.
    """
    q = urllib.parse.urlencode({k: v for k, v in (params or {}).items() if v is not None})
    url = f"{BASE}{path}" + (f"?{q}" if q else "")
    req = urllib.request.Request(url, headers={
        "Authorization": f"Bearer {get_token()}",
        "Accept": "application/json",
    })
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode()), dict(r.headers)
    except urllib.error.HTTPError as e:
        # 에러 본문이 gzip으로 오는 경우가 있다. 풀지 않으면 400의 원인을 못 읽어
        # 파라미터 하나 빠진 것을 찾는 데 한참 걸린다.
        raw = e.read()
        if e.headers.get("Content-Encoding") == "gzip":
            try:
                raw = gzip.decompress(raw)
            except OSError:
                pass
        body = raw.decode("utf-8", "replace")[:300]
        if e.code == 401 and _retry == 0:
            get_token(force=True)
            return api_get(path, params, _retry + 1)
        if e.code == 429 and _retry < RETRIES:
            wait = float(e.headers.get("Retry-After") or (2 ** _retry))
            time.sleep(wait)
            return api_get(path, params, _retry + 1)
        raise RuntimeError(f"HTTP {e.code} {path} — {body}")
    except Exception as e:
        if _retry < RETRIES:
            time.sleep(0.6 * (2 ** _retry))
            return api_get(path, params, _retry + 1)
        raise RuntimeError(f"{type(e).__name__} {path} — {e}")


def rate_headers(headers):
    """Rate Limit 관련 헤더만 골라낸다. 이름은 그룹마다 다를 수 있어 넓게 잡는다."""
    return {k: v for k, v in headers.items()
            if "ratelimit" in k.lower().replace("-", "") or k.lower() == "retry-after"}


def main():
    ap = argparse.ArgumentParser(description="토스 API 토큰 확인")
    ap.add_argument("--force", action="store_true", help="강제 재발급")
    args = ap.parse_args()

    tok = get_token(force=args.force)
    rec = json.loads(CACHE.read_text())
    left = int(rec["expires_at"] - time.time())
    print(f"토큰 확보: {tok[:8]}…{tok[-4:]} (길이 {len(tok)})")
    print(f"만료까지: {left}초 · 캐시: {CACHE}")

    # 실제로 통하는지 가벼운 호출로 확인하고, 한도 헤더를 보여준다.
    try:
        body, headers = api_get("/api/v1/market-calendar/KR")
        print("\n호출 테스트: 성공 (market-calendar/KR)")
        rh = rate_headers(headers)
        print("Rate Limit 헤더:", json.dumps(rh, ensure_ascii=False) if rh else "(없음)")
    except Exception as e:
        print(f"\n호출 테스트 실패: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
