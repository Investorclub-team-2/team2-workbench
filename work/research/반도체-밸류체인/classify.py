"""주요제품 텍스트로 반도체 밸류체인 단계를 분류한다. 결과는 [추정]."""
import pandas as pd
import re

# 반도체 밸류체인이 아닌 곳. 키워드에 '반도체'가 있어도 실제 사업이 다르면 뺀다.
EXCLUDE = [
    (r"태양광|태양전지|PV시스템|ESS", "태양광"),
    (r"^LED|LED 패키지|LED패키지|Visible LED|UV LED|LED개발|Chip LED|레이저다이오드", "LED 전용"),
    (r"블랙박스", "차량용 블랙박스"),
    (r"우레탄수지|PU RESIN", "화학 일반"),
    (r"레저용품|석제품", "비관련 겸업"),
]

# 위에서부터 먼저 걸리는 단계로 확정한다. 순서가 곧 우선순위다.
RULES = [
    ("⑤ 후공정", r"후공정|패키징|패키지|테스트|검사|소켓|프로브|핸들러|본딩|본더|범핑|솔더|"
                 r"신뢰성|계측|Overlay|외관검사|Substrate|기판|모듈$"),
    ("③ 장비",   r"장비|제조용 기계|제조 장비|제조용 장비|제조장비|설비|증착|식각기|건식세정|"
                 r"로봇|진공펌프|스크러버|Scrubber|Grinder|이송|모션|자동화|시공|배관|덕트|크린룸|리퍼비시"),
    ("② 소재·부품", r"소재|재료|케미칼|케미컬|화학|전구체|프리커서|특수가스|가스|웨이퍼|석영|쿼츠|"
                   r"흑연|슬러리|Slurry|박리액|식각액|세정액|포토레지스트|펠리클|링|전극|부품|"
                   r"Target|합성|코팅|세정|유리|리드프레임|세금선|솔더볼|Solderball|캐리어|TRAY|핀"),
    ("① 설계",   r"설계|팹리스|ASIC|ASSP|SoC|IP|IC\b|Driver|컨트롤러|프로세서|칩|Chip|"
                 r"비메모리|시스템 ?반도체|주문형|아날로그 ?반도체|마이크로컨트롤라|"
                 r"보안솔루션|TCON|앰프|보호회로"),
    ("④ 제조",   r"반도체 ?제조|파운드리|메모리|DRAM|SDRAM|SRAM|PSRAM|기억장치|"
                 r"반도체,.*제조|반도체 ?소자|광반도체|특화반도체"),
    ("⑥ 유통",   r"도매|유통|무역|상품"),
]


def stage(product, name):
    t = f"{product} {name}"
    for label, pat in RULES:
        if re.search(pat, t, re.I):
            return label
    return "미분류"


SEMI_CORE = (r"반도체\s*(제조|장비|검사|소재|부품|패키|테스트|공정|웨이퍼|케미|"
             r"프리커서|전구체|배선|기판|유통|도매)|웨이퍼|파운드리|비메모리|시스템\s*반도체|"
             r"포토레지스트|펠리클|CMP|프로브|핸들러|반도체용")


def excluded(product, name):
    """겸업이라도 반도체 고유 제품이 있으면 빼지 않는다.
    디아이는 레저용품도 팔지만 주력이 반도체검사장비다."""
    t = f"{product} {name}"
    if re.search(SEMI_CORE, t, re.I):
        return None
    for pat, why in EXCLUDE:
        if re.search(pat, t, re.I):
            return why
    return None


df = pd.read_csv("semi178.csv", dtype={"종목코드": str})
df["주요제품"] = df["주요제품"].fillna("")
df["제외사유"] = [excluded(p, n) for p, n in zip(df["주요제품"], df["회사명"])]
df["단계"] = [stage(p, n) for p, n in zip(df["주요제품"], df["회사명"])]
df.loc[df["제외사유"].notna(), "단계"] = "제외"

df.to_csv("semi178_staged.csv", index=False)

print("=== 단계 분포 ===")
print(df["단계"].value_counts().to_string())
print()
print("=== 제외된 곳 ===")
for _, r in df[df["제외사유"].notna()].iterrows():
    print(f"  {r['회사명']:16} {r['제외사유']:12} {str(r['주요제품'])[:38]}")
print()
print("=== 미분류 ===")
for _, r in df[df["단계"] == "미분류"].iterrows():
    print(f"  {r['회사명']:16} {str(r['주요제품'])[:50]}")
