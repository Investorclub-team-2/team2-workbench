<!-- investor-data-contract 스킬의 전체 JSON 규격. 스킬 본문에서 참조한다. -->

# 시장 데이터 JSON 스키마

```json
{
  "as_of": "2026-08-12T16:00:00+09:00",
  "source": { "provider": "KRX API", "endpoint": "/stock/quote", "tier": "1차" },
  "fx": { "USDKRW": 1415.0, "as_of": "2026-08-12T15:30:00+09:00" },
  "securities": [
    {
      "ticker": "005930",
      "name": "삼성전자",
      "market": "KRX",
      "currency": "KRW",
      "sector": "반도체",
      "market_cap": 420000000000000,

      "price": {
        "current": 256500,
        "prev_close": 254000,
        "w52_high": 310000,
        "w52_low": 189000,
        "chg_1m_pct": -4.2,
        "chg_3m_pct": 8.1,
        "chg_1y_pct": 22.5
      },

      "valuation": {
        "per_ttm": 14.2,
        "per_fwd": 11.8,
        "pbr": 1.32,
        "pbr_band_5y": { "low": 0.88, "mid": 1.25, "high": 1.90 },
        "psr": 1.8,
        "ev_ebitda": 5.4,
        "ev_sales": 1.9,
        "div_yield_pct": 2.1
      },

      "peer_valuation": {
        "peers": ["000660", "TSM", "MU"],
        "per_fwd_median": 15.3,
        "pbr_median": 1.65,
        "ev_sales_median": 2.4
      },

      "financials": {
        "actual": [
          { "year": 2024, "revenue": 300870000000000, "op_income": 32730000000000,
            "net_income": 34450000000000, "eps": 5062, "bps": 194000 }
        ],
        "estimates": [
          { "year": 2026, "revenue": 0, "op_income": 0, "eps": 0, "bps": 0,
            "n_analysts": 0, "source": "컨센서스" }
        ]
      },

      "growth": {
        "revenue_yoy_pct": 12.4,
        "op_income_yoy_pct": 38.2,
        "revenue_cagr_3y_pct": 6.8,
        "quarterly_op_income": [
          { "q": "2025Q3", "value": 0 },
          { "q": "2025Q4", "value": 0 }
        ]
      },

      "risk": {
        "beta": 1.15,
        "vol_1y_pct": 28.4,
        "mdd_3y_pct": -38.2,
        "corr": { "SPY": 0.42, "KODEX반도체": 0.91 }
      },

      "consensus": {
        "target_price": 310000,
        "n_analysts": 24,
        "rating_dist": { "buy": 18, "hold": 5, "sell": 1 }
      },

      "flows": {
        "foreign_net_5d": 128000000000,
        "inst_net_5d": -34000000000,

        "intensity_5d": 0.0604,
        "intensity_20d": 0.0112,
        "surge_pct": 438.0,
        "surge_capped": false,
        "z_foreign": 0.69,
        "z_inst": -1.15,
        "market_regime": "buy",
        "avg_value_traded_20d": 8700000000
      },

      "etf": {
        "is_etf": false,
        "ter_pct": null,
        "aum": null,
        "top_holdings": [],
        "overlap_pct": {}
      },

      "events": [
        { "date": "2026-09-15", "type": "락업해제", "note": "…" }
      ]
    }
  ]
}
```

**필드 채우기 규칙**
- 값을 못 구하면 `null`로 둔다. 0이나 추측값으로 채우면 안 된다. `null`은 에이전트에게 "이건 `unknown`"이라는 신호다.
- 금액은 원화 기준 정수. 외화 종목은 `currency`를 표시하고 원화 환산은 에이전트가 `fx`로 직접 한다.
- ETF는 `etf.is_etf: true`로 두고 `ter_pct`(보수율), `top_holdings`, `overlap_pct`(다른 ETF와 편입 중복률)를 채운다. 태훈 에이전트가 이 세 개를 반드시 본다.

---

## 에이전트별 필수 필드

각 에이전트의 목표가 계산식이 어떤 필드를 쓰는지다. **필수 필드가 `null`이면 그 에이전트는 목표가를 내지 않는다.**

| 에이전트 | 목표가 산출식 | 필수 필드 | 있으면 좋은 필드 |
| :--- | :--- | :--- | :--- |
| **성원** (상대가치·수급) | 선행 EPS × 타깃 PER | `estimates[].eps`, `peer_valuation.per_fwd_median` | `growth.quarterly_op_income`, `flows`, `events` |
| **태훈** (자산군·비용·환율) | 지수 허들법 (지수 기대수익 + 프리미엄) | `price.chg_1y_pct`, `risk.corr.SPY`, ETF면 `etf.ter_pct` | `valuation.div_yield_pct`, `fx`, `etf.overlap_pct` |
| **지훈** (성장·비대칭) | 미래 매출 × 타깃 EV/Sales | `estimates[].revenue`, `peer_valuation.ev_sales_median`, `market_cap` | `growth.revenue_cagr_3y_pct`, `risk.mdd_3y_pct` |
| **민서** (하방·집중도) | PBR 밴드 하단 × BPS | `valuation.pbr_band_5y`, `estimates[].bps` | `risk.mdd_3y_pct`, `risk.vol_1y_pct`, `risk.corr` |

---

## flows — 수급 필드

`flow-alpha` 스킬이 채웁니다. **기존 `foreign_net_5d`·`inst_net_5d` 는 그대로 두고 아래를 더했습니다.**

| 필드 | 뜻 | 라벨 |
|---|---|---|
| `intensity_5d` | (외국인+기관 순매수량) ÷ 거래량, 최근 5거래일 평균 | `[추정]` |
| `intensity_20d` | 같은 값의 직전 20거래일(6~25일 전) 평균 | `[추정]` |
| `surge_pct` | (`intensity_5d` ÷ `intensity_20d` − 1) × 100 | `[추정]` |
| `surge_capped` | 서지율이 상한(1000%)에 걸렸는지 | — |
| `z_foreign` / `z_inst` | 25일 롤링 z-score | `[추정]` |
| `market_regime` | 종목이 속한 시장의 국면 — `"buy"` 또는 `"sell"` | `[추정]` |
| `avg_value_traded_20d` | 20일 평균 거래대금(원). 유동성 판단용 | `[추정]` |

**읽을 때 지킬 것**

- **`surge_capped` 가 `true` 면 `surge_pct` 를 "몇 % 급증"으로 옮기지 마세요.** 월간강도가 0에 가까워 나눗셈이 폭발한 경우이고, 뜻은 **"직전 한 달엔 거의 없었다"** 입니다.
- **`market_regime` 이 `"sell"` 이면 `surge_pct` 가 순위 기준이 아닙니다.** 파는 장에서는 `intensity_5d` 가 +인지가 신호입니다.
- **수급은 오른다는 뜻이 아닙니다.** 최근 자금이 평소보다 몰렸다는 사실까지만 말합니다.
- 이 블록이 통째로 `null` 이면 계약 3항대로 **"수급 데이터 없음(unknown). 밸류에이션만 보고 판단함"** 으로 처리하고 지어내지 않습니다.
