"""artifact_data.json 을 HTML 템플릿에 주입해 아티팩트를 만든다."""
import json
from pathlib import Path

DATA = json.load(open("artifact_data.json"))
OUT = Path("semiconductor-valuechain.html")

HTML = r"""<title>반도체 밸류체인 지도</title>
<style>
  :root {
    --ground:#EDF0F4; --surface:#FFF; --surface-2:#F4F7FA;
    --ink:#161C24; --muted:#58626E; --faint:#838E9B;
    --rule:#D1D8E0; --rule-soft:#E4E9EF;
    --accent:#2C6BA8; --accent-bg:#E4EDF6; --signal:#A9622A; --signal-bg:#F7EADD;
    --shadow:0 1px 2px rgba(22,28,36,.06), 0 10px 28px -14px rgba(22,28,36,.22);
    --s1:#C3D6E8; --s2:#A2C0DC; --s3:#7BA4CD; --s4:#4E82B5; --s5:#2A5C8C; --s6:#1A3F63;
    --mono: ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, monospace;
    --sans: -apple-system, BlinkMacSystemFont, "Segoe UI", "Apple SD Gothic Neo",
            Pretendard, "Noto Sans KR", "Malgun Gothic", sans-serif;
  }
  @media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) {
    --ground:#0C1218; --surface:#141C24; --surface-2:#1A242E;
    --ink:#E1E8EF; --muted:#909CA9; --faint:#6B7783;
    --rule:#253039; --rule-soft:#1E2830;
    --accent:#3D8FDB; --accent-bg:#16283A; --signal:#C4823F; --signal-bg:#2E2317;
    --shadow:0 1px 2px rgba(0,0,0,.5), 0 10px 28px -14px rgba(0,0,0,.7);
    --s1:#1D3143; --s2:#26455E; --s3:#325C7C; --s4:#40769C; --s5:#5290BC; --s6:#68A8D4;
  } }
  :root[data-theme="dark"] {
    --ground:#0C1218; --surface:#141C24; --surface-2:#1A242E;
    --ink:#E1E8EF; --muted:#909CA9; --faint:#6B7783;
    --rule:#253039; --rule-soft:#1E2830;
    --accent:#3D8FDB; --accent-bg:#16283A; --signal:#C4823F; --signal-bg:#2E2317;
    --shadow:0 1px 2px rgba(0,0,0,.5), 0 10px 28px -14px rgba(0,0,0,.7);
    --s1:#1D3143; --s2:#26455E; --s3:#325C7C; --s4:#40769C; --s5:#5290BC; --s6:#68A8D4;
  }
  * { box-sizing:border-box; }
  body { margin:0; background:var(--ground); color:var(--ink); font-family:var(--sans);
         font-size:16px; line-height:1.7; -webkit-font-smoothing:antialiased; }
  .wrap { max-width:1080px; margin:0 auto; padding:48px 22px 88px; }
  .eyebrow { font-family:var(--mono); font-size:11px; letter-spacing:.16em;
             text-transform:uppercase; color:var(--faint); }
  h1 { font-size:clamp(30px,5.5vw,44px); font-weight:700; letter-spacing:-.03em;
       line-height:1.12; margin:12px 0 0; text-wrap:balance; }
  .lede { margin:14px 0 0; max-width:62ch; color:var(--muted); font-size:17px; }
  .meta { display:flex; flex-wrap:wrap; gap:8px; margin-top:20px; }
  .chip { font-family:var(--mono); font-size:11px; letter-spacing:.05em; padding:3px 9px;
          border-radius:3px; border:1px solid var(--rule); background:var(--surface); color:var(--muted); }
  .chip.warn { border-color:var(--signal); color:var(--signal); background:var(--signal-bg); }
  h2 { font-family:var(--mono); font-size:12px; font-weight:600; letter-spacing:.14em;
       text-transform:uppercase; margin:0 0 18px; padding-bottom:11px;
       border-bottom:1px solid var(--rule); display:flex; justify-content:space-between;
       align-items:baseline; gap:14px; }
  h2 .sub { font-weight:400; letter-spacing:.03em; text-transform:none; color:var(--faint); }
  h3 { font-family:var(--mono); font-size:11px; font-weight:600; letter-spacing:.11em;
       text-transform:uppercase; color:var(--faint); margin:0 0 10px; }
  section { margin-top:52px; }
  p { margin:0; max-width:68ch; }
  .note { color:var(--muted); font-size:15px; }

  /* ── 가로 밸류체인 ── */
  .chain-scroll { overflow-x:auto; padding:4px 2px 10px; margin:0 -2px; }
  .chain { display:flex; align-items:stretch; gap:0; min-width:min-content; }
  .col { flex:1 1 0; min-width:152px; background:var(--surface); border:1px solid var(--rule-soft);
         border-radius:8px; padding:0 0 14px; text-align:left; font:inherit; color:inherit;
         cursor:pointer; box-shadow:var(--shadow); display:flex; flex-direction:column;
         transition:transform .14s ease, border-color .14s ease; }
  .col:hover { transform:translateY(-3px); border-color:var(--rule); }
  .col:focus-visible { outline:2px solid var(--accent); outline-offset:3px; }
  .col .top { height:5px; border-radius:8px 8px 0 0; }
  .col .in { padding:13px 14px 0; display:flex; flex-direction:column; gap:2px; flex:1; }
  .col .sid { font-family:var(--mono); font-size:12px; color:var(--muted); }
  .col .snm { font-size:16px; font-weight:700; letter-spacing:-.01em; line-height:1.25; }
  .col .cnt { font-family:var(--mono); font-size:26px; font-weight:600; margin-top:8px; line-height:1; }
  .col .cap { font-family:var(--mono); font-size:11px; color:var(--faint); margin-top:3px; }
  .col .lead { color:var(--muted); font-size:12.5px; line-height:1.55; margin-top:9px; }
  .col .rank { font-family:var(--mono); font-size:9.5px; letter-spacing:.1em; text-transform:uppercase;
               padding:2px 6px; border-radius:3px; background:var(--signal-bg); color:var(--signal);
               border:1px solid var(--signal); align-self:flex-start; margin-top:10px; }
  .col .go { font-family:var(--mono); font-size:10.5px; color:var(--faint); margin-top:10px; }
  .arrow { display:flex; align-items:center; padding:0 5px; color:var(--faint);
           font-size:15px; flex:0 0 auto; }

  /* ── 차트 ── */
  .bars { display:flex; flex-direction:column; gap:3px; }
  .brow { display:grid; grid-template-columns:118px 1fr; gap:12px; align-items:center; padding:3px 0; }
  .brow .bl { font-size:13.5px; text-align:right; color:var(--ink); }
  .btrack { display:flex; align-items:center; min-width:0; }
  .bfill { height:15px; border-radius:0 3px 3px 0; min-width:2px; }
  .bv { font-family:var(--mono); font-size:12.5px; font-variant-numeric:tabular-nums;
        color:var(--muted); margin-left:9px; white-space:nowrap; }
  .stack { display:flex; height:34px; border-radius:5px; overflow:hidden; gap:2px;
           background:var(--rule-soft); }
  .seg { min-width:2px; position:relative; }
  .legend { display:flex; flex-wrap:wrap; gap:6px 16px; margin-top:12px;
            font-size:13px; color:var(--muted); }
  .legend i { display:inline-block; width:11px; height:11px; border-radius:2px;
              margin-right:6px; vertical-align:-1px; }
  .legend b { color:var(--ink); font-weight:600; font-family:var(--mono);
              font-variant-numeric:tabular-nums; }

  /* 미니 3개년 차트 */
  .mini { display:flex; align-items:flex-end; gap:4px; height:46px; margin-top:5px; }
  .mcol { flex:1; display:flex; flex-direction:column; justify-content:flex-end;
          align-items:center; gap:3px; height:100%; }
  .mbar { width:100%; border-radius:2px 2px 0 0; min-height:2px; }
  .mbar.neg { border-radius:0 0 2px 2px; }
  .myr { font-family:var(--mono); font-size:9.5px; color:var(--faint); }
  .mval { font-family:var(--mono); font-size:10px; color:var(--muted);
          font-variant-numeric:tabular-nums; }
  .mzero { border-top:1px dashed var(--rule); margin:0; }

  .scroll { overflow-x:auto; }
  table { width:100%; border-collapse:collapse; font-size:14px; background:var(--surface);
          border:1px solid var(--rule-soft); border-radius:6px; overflow:hidden; }
  th, td { text-align:left; padding:8px 13px; border-bottom:1px solid var(--rule-soft); vertical-align:top; }
  tr:last-child td { border-bottom:none; }
  th { font-family:var(--mono); font-size:10.5px; letter-spacing:.1em; text-transform:uppercase;
       color:var(--faint); background:var(--surface-2); white-space:nowrap; }
  td.n { font-family:var(--mono); font-variant-numeric:tabular-nums; text-align:right; white-space:nowrap; }
  td .mk { font-family:var(--mono); font-size:10px; color:var(--faint); }
  code, .lab { font-family:var(--mono); font-size:12px; background:var(--accent-bg);
               color:var(--accent); padding:1px 6px; border-radius:3px; white-space:nowrap; }
  .lab.est { background:var(--signal-bg); color:var(--signal); }
  a { color:var(--accent); text-decoration:none; border-bottom:1px solid transparent; }
  a:hover { border-bottom-color:var(--accent); }
  a:focus-visible { outline:2px solid var(--accent); outline-offset:2px; }
  .picks { display:flex; flex-direction:column; gap:12px; }
  .pick { background:var(--surface); border:1px solid var(--rule-soft);
          border-left:3px solid var(--signal); border-radius:6px; padding:15px 18px; }
  .pick .h { font-family:var(--mono); font-size:11px; letter-spacing:.1em;
             text-transform:uppercase; color:var(--signal); margin-bottom:5px; }
  .pick .t { font-weight:700; margin-bottom:4px; }
  .pick p { color:var(--muted); font-size:15px; }
  .callout { background:var(--surface); border:1px solid var(--rule-soft);
             border-left:3px solid var(--signal); border-radius:6px; padding:15px 18px; margin-top:16px; }
  .callout .h { font-family:var(--mono); font-size:11px; letter-spacing:.1em;
                text-transform:uppercase; color:var(--signal); margin-bottom:6px; }
  .srcgrid { display:grid; grid-template-columns:repeat(auto-fit,minmax(240px,1fr)); gap:12px; }
  .srcbox { background:var(--surface); border:1px solid var(--rule-soft); border-radius:6px; padding:14px 16px; }
  .srcbox ul { margin:0; padding-left:16px; display:flex; flex-direction:column; gap:5px; }
  .srcbox li { font-size:14px; }
  ul.plain { margin:0; padding-left:19px; display:flex; flex-direction:column; gap:6px; }
  ul.plain li { color:var(--muted); font-size:15px; }
  ul.plain li b { color:var(--ink); }
  .view[hidden] { display:none; }
  .back { font:inherit; font-family:var(--mono); font-size:12px; letter-spacing:.05em;
          color:var(--muted); background:var(--surface); border:1px solid var(--rule);
          border-radius:5px; padding:6px 13px; cursor:pointer; margin-bottom:26px; }
  .back:hover { color:var(--ink); border-color:var(--ink); }
  .back:focus-visible { outline:2px solid var(--accent); outline-offset:2px; }
  .dhead { display:flex; align-items:baseline; gap:12px; flex-wrap:wrap; }
  .dhead h2 { font-family:var(--sans); font-size:clamp(23px,4vw,31px); font-weight:700;
              letter-spacing:-.02em; text-transform:none; border:none; padding:0; margin:0; display:block; }
  .cards { display:grid; grid-template-columns:repeat(auto-fill,minmax(290px,1fr)); gap:12px; }
  .card { background:var(--surface); border:1px solid var(--rule-soft); border-radius:7px;
          padding:14px 16px; box-shadow:var(--shadow); }
  .card .cn { font-weight:700; font-size:16px; }
  .card .cc { font-family:var(--mono); font-size:11px; color:var(--faint); margin-left:5px; }
  .card .cp { color:var(--muted); font-size:12.5px; margin-top:3px; line-height:1.5; }
  .card dl { display:grid; grid-template-columns:auto 1fr; gap:2px 10px; margin:11px 0 0; font-size:13px; }
  .card dt { color:var(--faint); font-family:var(--mono); font-size:11px; }
  .card dd { margin:0; font-family:var(--mono); font-variant-numeric:tabular-nums; text-align:right; }
  .leadbox { background:var(--surface); border:1px solid var(--rule-soft);
             border-left:3px solid var(--accent); border-radius:7px; padding:17px 20px;
             box-shadow:var(--shadow); }
  .leadbox .lh { font-family:var(--mono); font-size:11px; letter-spacing:.1em;
                 text-transform:uppercase; color:var(--accent); margin-bottom:7px; }
  .leadbox .ln { font-size:21px; font-weight:700; letter-spacing:-.02em; margin-bottom:9px; }
  .leadbox p { color:var(--muted); font-size:15px; max-width:70ch; }
  .leadbox b { color:var(--ink); font-weight:600; }
  /* ── 1·2·3위 비교 리포트 ── */
  .cmp { background:var(--surface); border:1px solid var(--rule-soft); border-radius:8px;
         box-shadow:var(--shadow); overflow:hidden; }
  .cmp-scroll { overflow-x:auto; }
  .cmp table { border:none; border-radius:0; min-width:620px; }
  .cmp th.who { background:var(--surface); border-bottom:1px solid var(--rule);
                padding:15px 14px 13px; text-transform:none; letter-spacing:normal;
                font-family:var(--sans); vertical-align:bottom; }
  .cmp th.who .rk { font-family:var(--mono); font-size:10px; letter-spacing:.1em;
                    text-transform:uppercase; color:var(--signal); display:block; margin-bottom:4px; }
  .cmp th.who .nm { font-size:16.5px; font-weight:700; color:var(--ink); letter-spacing:-.01em;
                    display:block; line-height:1.3; }
  .cmp th.who .cd { font-family:var(--mono); font-size:10.5px; color:var(--faint); }
  .cmp th.corner { background:var(--surface); border-bottom:1px solid var(--rule); }
  .cmp td.metric { font-family:var(--mono); font-size:11px; letter-spacing:.06em;
                   text-transform:uppercase; color:var(--faint); white-space:nowrap;
                   background:var(--surface-2); width:132px; }
  .cell { display:flex; flex-direction:column; gap:4px; }
  .cell .v { font-family:var(--mono); font-size:15px; font-variant-numeric:tabular-nums;
             color:var(--ink); }
  .cell .v.dim { color:var(--faint); font-size:13.5px; }
  .cell .g { height:4px; border-radius:2px; background:var(--rule-soft); overflow:hidden; }
  .cell .g i { display:block; height:100%; background:var(--accent); border-radius:2px; }
  .cell .g i.neg { background:var(--signal); opacity:.55; }
  .cmp .charts td { padding:14px; vertical-align:top; }
  .cmp .charts h3 { margin-bottom:6px; }
  .fin { margin-top:13px; padding-top:12px; border-top:1px solid var(--rule-soft); }
  .fingrid { display:grid; grid-template-columns:1fr 1fr; gap:14px; }
  .nofin { margin-top:12px; padding-top:11px; border-top:1px solid var(--rule-soft);
           font-size:12.5px; color:var(--faint); }
  footer { margin-top:60px; padding-top:18px; border-top:1px solid var(--rule);
           font-family:var(--mono); font-size:11.5px; color:var(--faint);
           display:flex; flex-wrap:wrap; gap:6px 18px; }
  @media (max-width:640px) { .brow { grid-template-columns:92px 1fr; } .fingrid { grid-template-columns:1fr; } }
  @media (prefers-reduced-motion:reduce) { * { transition:none !important; } }
</style>

<div class="wrap">
  <div class="view" id="view-map">
    <header>
      <div class="eyebrow">밸류체인 지도 · 상장사 전수</div>
      <h1>반도체</h1>
      <p class="lede">
        KRX 상장법인 <b>2,801곳</b>에서 반도체 밸류체인에 속한 <b id="tot"></b>곳을 남김없이 뽑아
        6단계에 배치했습니다. 단계를 클릭하면 그 단계 <b>전수</b>와 재무 그래프가 나옵니다.
      </p>
      <div class="meta">
        <span class="chip">2026-08-12</span>
        <span class="chip" id="capchip"></span>
        <span class="chip" id="dartchip"></span>
        <span class="chip warn">단계 배정 [추정]</span>
      </div>
    </header>

    <section>
      <h2>밸류체인 흐름 <span class="sub">업스트림 → 다운스트림 · 클릭하면 상세</span></h2>
      <div class="chain-scroll"><div class="chain" id="chain"></div></div>
      <p class="note" style="margin-top:14px">
        칸의 큰 숫자는 <b>상장사 수</b>입니다. 화면이 좁으면 옆으로 밀어서 보세요.
      </p>
    </section>

    <section>
      <h2>단계별 상장사 수 <span class="sub">KRX 전수 <span class="lab">[1차]</span></span></h2>
      <div class="bars" id="cntchart"></div>
      <p class="note" style="margin-top:16px">
        <b>① 설계와 ⑤ 후공정에 기업이 몰려 있습니다.</b> 후공정은 HBM 병목이라 신규 진입이 붙은 결과이고,
        설계는 수가 많아도 규모가 작습니다 — 아래 시총 비중과 함께 보세요.
      </p>
    </section>

    <section>
      <h2>시가총액 비중 <span class="sub">Yahoo <span class="lab">[2차]</span></span></h2>
      <div class="stack" id="capstack"></div>
      <div class="legend" id="caplegend"></div>
      <div class="callout">
        <div class="h">이 막대가 이 지도의 결론입니다</div>
        <p class="note">
          <b>④ 제조가 시총의 93%</b>입니다 (2,751조 / 2,953조). 삼성전자와 SK하이닉스 둘이 그 대부분입니다.
          나머지 다섯 단계를 다 합쳐도 7%라, 이 지도는 사실상 <b>두 회사와 그 협력사들의 지도</b>입니다.
          ②③⑤ 단계 기업을 볼 때 "이 회사가 좋은가"보다 <b>"④가 투자를 늘리는가"</b>가 먼저인 이유입니다.
        </p>
      </div>
    </section>

    <section>
      <h2>다음에 볼 순서 <span class="sub">3개</span></h2>
      <div class="picks">
        <div class="pick">
          <div class="h">1순위</div>
          <div class="t">⑤ 후공정 — 기업이 가장 많고, 기대도 가장 크다</div>
          <p>
            43곳으로 가장 붐빕니다. HBM 병목이 여기라 신규 진입이 몰렸고, 한미반도체 PER 115·EV/EBITDA 99는
            시장이 이 단계에 건 기대를 보여줍니다. <b>기대가 큰 만큼 어긋났을 때 낙폭도 큽니다.</b>
          </p>
        </div>
        <div class="pick">
          <div class="h">2순위</div>
          <div class="t">② 소재·부품 — 국산화 수혜가 먼저 닿는가</div>
          <p>
            37곳, 시총 122조로 ④ 다음입니다. 부품·소재사는 장비사보다 수출 통제 리스크에서 상대적으로
            자유롭다는 분석이 있습니다. 국산화 수혜가 장비보다 소재에서 먼저 나타나는지 확인할 지점입니다.
          </p>
        </div>
        <div class="pick">
          <div class="h">3순위</div>
          <div class="t">① 설계 — 37곳인데 시총은 12조뿐</div>
          <p>
            기업 수는 후공정과 비슷한데 <b>시총 합계가 4분의 1</b>이고 전체의 0.4%입니다.
            국내 팹리스가 얇다는 구조가 숫자로 드러납니다.
          </p>
        </div>
      </div>
    </section>

    <section>
      <h2>데이터가 어디까지 있나 <span class="sub">먼저 알고 보세요</span></h2>
      <ul class="plain">
        <li><b>DART 재무 그래프는 <span id="ndart"></span>곳</b>에만 있습니다 — 단계별 시총 상위 5곳입니다.
            168곳 전수로 조회하면 DART 호출 제한에 걸립니다.</li>
        <li><b>PER은 <span id="nper"></span>곳</b>만 있습니다. 적자 기업은 PER·EV/EBITDA가 음수라
            "싸다"로 뒤집히므로 <b>순위에서 뺐습니다.</b></li>
        <li><b>애널리스트 커버리지 3명 이상은 <span id="ncov"></span>곳</b>뿐입니다.
            나머지는 목표주가 평균에 의미를 두면 안 됩니다.</li>
        <li><b>단계 배정은 <span class="lab est">[추정]</span></b> — 주요제품 텍스트 기반입니다.
            시총 1조 이상 25곳은 눈으로 검증해 4곳을 고쳤습니다.</li>
        <li><b>비상장사는 빠져 있습니다</b> — 세메스·SK실트론.</li>
      </ul>
    </section>

    <section>
      <h2>제외한 곳 <span class="sub" id="exn"></span></h2>
      <div class="scroll"><table>
        <thead><tr><th>회사명</th><th>사유</th><th>주요제품</th></tr></thead>
        <tbody id="extbody"></tbody></table></div>
      <p class="note" style="margin-top:12px">
        「반도체」로 걸렸지만 실제 사업이 다른 곳입니다. <b>겸업은 제외하지 않았습니다</b> —
        디아이는 레저용품도 팔지만 주력이 반도체검사장비라 살렸습니다.
      </p>
    </section>

    <section>
      <h2>출처</h2>
      <div class="srcgrid">
        <div class="srcbox"><h3>모집단 · 재무</h3><ul>
          <li><a href="https://kind.krx.co.kr/corpgeneral/corpList.do?method=download&searchType=13" target="_blank" rel="noopener">KRX 상장법인 목록</a> — 2,801곳</li>
          <li><a href="https://opendart.fss.or.kr" target="_blank" rel="noopener">DART 사업보고서</a> — 매출·영업이익 3개년</li>
        </ul></div>
        <div class="srcbox"><h3>시장 데이터</h3><ul>
          <li><a href="https://finance.yahoo.com" target="_blank" rel="noopener">Yahoo Finance</a> — 시총·PER·컨센서스</li>
        </ul></div>
        <div class="srcbox"><h3>연구·리서치</h3><ul>
          <li><a href="https://www.pwc.com/kr/ko/insights/industry-focus/semiconductor-mna-2025.html" target="_blank" rel="noopener">삼일PwC — 반도체 구조적 성장</a></li>
          <li><a href="https://eiec.kdi.re.kr/policy/domesticView.do?ac=0000186203" target="_blank" rel="noopener">KDI — HBM 시장 전망</a></li>
        </ul></div>
        <div class="srcbox"><h3>뉴스</h3><ul>
          <li><a href="https://ygdata.kr/article/1065620229831259" target="_blank" rel="noopener">2026 소부장 전망</a></li>
          <li><a href="https://www.hankyung.com/article/2026072666351" target="_blank" rel="noopener">한국경제 — 공급망 국산화</a></li>
        </ul></div>
      </div>
      <div class="callout">
        <div class="h">라벨</div>
        <p class="note">
          모집단(KRX)과 재무(DART 사업보고서)는 <span class="lab">[1차]</span>.
          시장 데이터는 재가공 배포처라 <span class="lab">[2차]</span>.
          <b>단계 배정·영업이익률·CAGR은 계산이 들어간</b> <span class="lab est">[추정]</span> 입니다.
        </p>
      </div>
    </section>

    <footer>
      <span>반도체 밸류체인 지도</span><span>2026-08-12</span>
      <span id="footn"></span><span>valuechain · 2조 워크벤치</span>
    </footer>
  </div>

  <div class="view" id="view-stage" hidden>
    <button class="back" id="back">← 지도로 돌아가기</button>
    <div id="detail"></div>
    <footer><span>반도체 밸류체인 지도</span><span>단계 상세</span></footer>
  </div>
</div>

<script>
const D = __DATA__;
const RANK = { "⑤ 후공정":"1순위", "② 소재·부품":"2순위", "① 설계":"3순위" };
const SV = ["--s1","--s2","--s3","--s4","--s5","--s6"];
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const cap = v => v == null ? "unknown" : (v >= 1e12 ? (v/1e12).toFixed(1)+"조" : Math.round(v/1e8).toLocaleString()+"억");
const nn = (v,s="") => v == null ? "—" : v.toLocaleString(undefined,{maximumFractionDigits:2})+s;
const eok = v => v == null ? "—" : (Math.abs(v) >= 10000 ? (v/10000).toFixed(1)+"조" : v.toLocaleString()+"억");

document.getElementById("tot").textContent = D.total;
document.getElementById("capchip").textContent = "시총 " + D.totalCap.toLocaleString() + "조";
document.getElementById("dartchip").textContent = "DART 재무 " + D.withDart + "곳";
document.getElementById("ndart").textContent = D.withDart;
document.getElementById("nper").textContent = D.withPER;
document.getElementById("ncov").textContent = D.withCov3;
document.getElementById("exn").textContent = D.excluded.length + "곳";
document.getElementById("footn").textContent = D.total + "곳 · 6단계";

/* 가로 밸류체인 */
document.getElementById("chain").innerHTML = D.stages.map((s,i) => {
  const r = RANK[s.id];
  const lead = s.companies.slice(0,3).map(c => c.n).join("<br>");
  return `<button class="col" type="button" data-i="${i}" aria-label="${esc(s.id)} 상세">
    <span class="top" style="background:var(${SV[i]})"></span>
    <span class="in">
      <span class="sid">${esc(s.id.slice(0,1))}</span>
      <span class="snm">${esc(s.id.slice(2))}</span>
      <span class="cnt">${s.n}<span style="font-size:13px;font-weight:400">곳</span></span>
      <span class="cap">시총 ${s.cap.toLocaleString()}조 · ${s.share}%</span>
      <span class="lead">${lead}</span>
      ${r ? `<span class="rank">${r}</span>` : ""}
      <span class="go">상세 →</span>
    </span>
  </button>`;
}).join('<div class="arrow" aria-hidden="true">→</div>');

document.querySelectorAll(".col").forEach(b =>
  b.addEventListener("click", () => { location.hash = "stage-" + (+b.dataset.i + 1); }));

/* 단계별 기업 수 — 단일 계열이라 범례 없음 */
const maxN = Math.max(...D.stages.map(s => s.n));
document.getElementById("cntchart").innerHTML = D.stages.map((s,i) => `
  <div class="brow">
    <span class="bl">${esc(s.id)}</span>
    <span class="btrack">
      <span class="bfill" style="width:${(s.n/maxN*100).toFixed(1)}%;background:var(${SV[i]})"></span>
      <span class="bv">${s.n}곳</span></span>
  </div>`).join("");

/* 시총 비중 — 100% 누적 */
document.getElementById("capstack").innerHTML = D.stages.map((s,i) =>
  `<span class="seg" style="flex:${Math.max(s.share,0.4)};background:var(${SV[i]})"
     title="${esc(s.id)} ${s.share}%"></span>`).join("");
document.getElementById("caplegend").innerHTML = D.stages.map((s,i) =>
  `<span><i style="background:var(${SV[i]})"></i>${esc(s.id)} <b>${s.share}%</b></span>`).join("");

document.getElementById("extbody").innerHTML = D.excluded.map(e =>
  `<tr><td>${esc(e.n)}</td><td>${esc(e.why)}</td><td class="note">${esc(e.p)}</td></tr>`).join("");

/* 미니 3개년 차트 — 단일 계열 */
function mini(fin, key, color, fmt) {
  const vals = fin.map(f => f[key]).filter(v => v != null);
  if (!vals.length) return `<div class="note" style="font-size:12px">데이터 없음</div>`;
  const max = Math.max(...vals.map(Math.abs)) || 1;
  const hasNeg = vals.some(v => v < 0);
  return `<div class="mini">` + fin.map(f => {
    const v = f[key];
    const h = v == null ? 0 : Math.max(Math.abs(v)/max*100, 3);
    const neg = v != null && v < 0;
    return `<span class="mcol">
      <span class="mval">${v == null ? "—" : fmt(v)}</span>
      <span class="mbar${neg ? " neg" : ""}" style="height:${h}%;background:${neg ? "var(--signal)" : color};${neg ? "opacity:.55" : ""}"></span>
      <span class="myr">${f.y}</span></span>`;
  }).join("") + `</div>` + (hasNeg ? `<div class="note" style="font-size:11.5px;margin-top:4px">흐린 막대는 적자</div>` : "");
}

function renderStage(i) {
  const s = D.stages[i], r = RANK[s.id];
  const top = s.companies.slice(0,3), rest = s.companies.slice(3);
  const cov3 = s.companies.filter(c => c.cov >= 3).length;
  const withFin = s.companies.filter(c => c.fin);

  /* 지표 행: 같은 지표를 한 줄에 놓아야 비교가 된다. 행 안에서만 막대를 정규화한다. */
  const last = c => (c.fin && c.fin.length) ? c.fin[c.fin.length-1] : null;
  const METRICS = [
    ["시가총액",      c => c.cap,                    v => cap(v),                 false],
    ["PER",          c => c.per,                    v => nn(v),                  false],
    ["EV/EBITDA",    c => c.ev,                     v => nn(v),                  false],
    ["최근 매출",     c => last(c)?.rev ?? null,      v => eok(v),                 false],
    ["영업이익률",    c => last(c)?.opm ?? null,      v => v.toFixed(1)+"%",       true ],
    ["ROE",          c => last(c)?.roe ?? null,      v => v.toFixed(1)+"%",       true ],
    ["매출 3Y CAGR", c => c.revCAGR ?? null,         v => v.toFixed(1)+"%",       true ],
    ["12개월 주가",   c => c.ret,                    v => (v>0?"+":"")+v+"%",     true ],
    ["컨센서스",      c => c.cov ? c.tgt : null,     v => cap(v),                 false],
    ["커버리지",      c => c.cov ?? null,            v => v+"명",                  false],
  ];

  const metricRows = METRICS.map(([label, get, fmt, signed]) => {
    const vals = top.map(get);
    const mx = Math.max(...vals.map(v => v == null ? 0 : Math.abs(v)), 0) || 1;
    const cells = top.map((c, k) => {
      const v = vals[k];
      if (v == null) return `<td><span class="cell"><span class="v dim">—</span></span></td>`;
      const w = (Math.abs(v) / mx * 100).toFixed(1);
      return `<td><span class="cell">
        <span class="v">${fmt(v)}</span>
        <span class="g"><i class="${signed && v < 0 ? "neg" : ""}" style="width:${w}%"></i></span>
      </span></td>`;
    }).join("");
    return `<tr><td class="metric">${label}</td>${cells}</tr>`;
  }).join("");

  const chartRow = (key, title, fmt) => `<tr class="charts">
    <td class="metric">${title}</td>` + top.map(c => `<td>${
      c.fin ? mini(c.fin, key, "var(--accent)", fmt)
            : `<span class="note" style="font-size:12px">DART 미조회</span>`}</td>`).join("") + `</tr>`;

  const heads = top.map((c, k) => `<th class="who">
      <span class="rk">${k+1}위</span>
      <span class="nm">${esc(c.n)}</span>
      <span class="cd">${esc(c.c)} · ${esc(c.m)}</span></th>`).join("");

  const products = `<tr><td class="metric">주요제품</td>` +
    top.map(c => `<td class="note" style="font-size:12.5px;max-width:210px">${esc(c.p)}</td>`).join("") + `</tr>`;

  const cagrNote = top.some(c => c.opCAGR != null && c.opCAGR > 60)
    ? `<p class="note" style="margin-top:14px">⚠️ <b>영업이익 3Y CAGR이 60%를 넘는 곳이 있습니다</b> —
       ${top.filter(c => c.opCAGR != null && c.opCAGR > 60).map(c => esc(c.n)+" "+c.opCAGR+"%").join(", ")}.
       시작연도가 업황 바닥이면 이 값은 성장이 아니라 <b>회복</b>을 잽니다. 연도별 막대를 직접 보세요.</p>`
    : "";

  const rows = rest.map(c => `
    <tr><td>${esc(c.n)} <span class="mk">${esc(c.c)}·${esc(c.m)}</span></td>
        <td class="n">${cap(c.cap)}</td><td class="n">${nn(c.per)}</td>
        <td class="n">${c.ret == null ? "—" : (c.ret>0?"+":"")+c.ret+"%"}</td>
        <td class="n">${c.cov || "—"}</td>
        <td class="note" style="font-size:13px">${esc(c.p)}</td></tr>`).join("");

  /* 단계 내 영업이익률 비교 — DART 있는 곳만 */
  let opmChart = "";
  const latest = withFin.map(c => ({ n: c.n, v: c.fin[c.fin.length-1].opm, y: c.fin[c.fin.length-1].y }))
                        .filter(x => x.v != null).sort((a,b) => b.v - a.v);
  if (latest.length >= 2) {
    const mx = Math.max(...latest.map(x => Math.abs(x.v))) || 1;
    opmChart = `<section><h2>영업이익률 비교 <span class="sub">${latest[0].y}년 · DART 조회분 ${latest.length}곳 <span class="lab est">[추정]</span></span></h2>
      <div class="bars">` + latest.map(x => `
        <div class="brow"><span class="bl">${esc(x.n)}</span>
          <span class="btrack">
            <span class="bfill" style="width:${(Math.abs(x.v)/mx*100).toFixed(1)}%;background:${x.v<0?"var(--signal)":"var(--accent)"};${x.v<0?"opacity:.55":""}"></span>
            <span class="bv">${x.v.toFixed(1)}%</span></span></div>`).join("") + `</div>
      <p class="note" style="margin-top:14px">영업이익률 = 영업이익 ÷ 매출액. 흐린 막대는 적자입니다.</p></section>`;
  }

  document.getElementById("detail").innerHTML = `
    <div class="dhead"><h2>${esc(s.id)}</h2>${r ? `<span class="rank">${r}</span>` : ""}</div>
    <p class="lede" style="margin-top:10px">${esc(s.what)}</p>
    <div class="meta">
      <span class="chip">${s.n}곳 전수</span>
      <span class="chip">시총 ${s.cap.toLocaleString()}조 · ${s.share}%</span>
      <span class="chip">DART 재무 ${withFin.length}곳</span>
      <span class="chip${cov3 ? "" : " warn"}">컨센 3명 이상 ${cov3}곳</span>
    </div>
    ${s.lead ? `<section><h2>이 단계의 1등 <span class="sub">시가총액 기준</span></h2>
      <div class="leadbox">
        <div class="lh">${esc(s.id)} 1위</div>
        <div class="ln">${esc(s.leadName)}</div>
        <p>${s.lead}</p>
      </div></section>` : ""}

    <section><h2>1·2·3위 재무 비교 <span class="sub">같은 지표를 나란히</span></h2>
      <div class="cmp"><div class="cmp-scroll"><table>
        <thead><tr><th class="corner"></th>${heads}</tr></thead>
        <tbody>
          ${products}
          ${chartRow("rev", "매출 3개년", eok)}
          ${chartRow("opm", "영업이익률 3개년", v => v.toFixed(1) + "%")}
          ${metricRows}
        </tbody></table></div></div>
      <p class="note" style="margin-top:14px">
        각 칸의 <b>가는 막대는 그 줄 안에서의 상대 크기</b>입니다 — 지표가 달라도 같은 줄끼리는 비교됩니다.
        <b>어느 쪽이 좋다는 표시는 하지 않았습니다</b>: PER은 낮을수록, 영업이익률은 높을수록 유리해서
        방향이 지표마다 다릅니다. 매출·영업이익률은 DART <span class="lab">[1차]</span>,
        시장 지표는 <span class="lab">[2차]</span>, 비율·CAGR은 <span class="lab est">[추정]</span> 입니다.
      </p>
      ${cagrNote}
    </section>
    ${opmChart}
    ${rest.length ? `<section><h2>4위 이하 전수 <span class="sub">${rest.length}곳 · 시총순</span></h2>
      <div class="scroll"><table>
        <thead><tr><th>회사명</th><th style="text-align:right">시총</th><th style="text-align:right">PER</th>
        <th style="text-align:right">12개월</th><th style="text-align:right">컨센</th><th>주요제품</th></tr></thead>
        <tbody>${rows}</tbody></table></div></section>` : ""}
    <section><h2>이 단계를 볼 때</h2>
      <ul class="plain">
        <li>PER이 <b>—</b> 인 곳은 적자이거나 값이 없습니다. <b>싸서가 아닙니다.</b></li>
        <li>컨센서스가 2명 이하면 목표주가 평균에 의미를 두지 마세요.</li>
        <li>재무 그래프는 <b>시총 상위 5곳</b>에만 있습니다 — DART 호출 제한 때문입니다.</li>
        <li>단계 배정은 <span class="lab est">[추정]</span> 입니다. 공시 「사업의 내용」으로 확인하면
            <span class="lab">[1차]</span> 가 됩니다.</li>
      </ul></section>`;
}

function route() {
  const m = /^#stage-(\d)$/.exec(location.hash);
  const map = document.getElementById("view-map"), st = document.getElementById("view-stage");
  if (m && D.stages[+m[1]-1]) { renderStage(+m[1]-1); map.hidden = true; st.hidden = false; }
  else { map.hidden = false; st.hidden = true; }
  window.scrollTo(0,0);
}
document.getElementById("back").addEventListener("click", () => {
  if (history.length > 1) history.back(); else location.hash = "";
});
window.addEventListener("hashchange", route);
route();
</script>
"""

OUT.write_text(HTML.replace("__DATA__", json.dumps(DATA, ensure_ascii=False, separators=(",", ":"))))
print("작성:", OUT, f"{OUT.stat().st_size/1024:.0f} KB")
