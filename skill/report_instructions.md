# 보고서 구성·문체·분량 규칙

이 파일은 보고서의 **모양**을 정합니다. 보고서가 마음에 들지 않으면 보고서가 아니라 **이 파일을 고치고 다시 생성**합니다.

## 1. 섹션 구성과 쪽 상한

수업 예시의 쪽 예산(DB 1 · 연결 방법 2 · 결과 4 · 시도·실수 1 · 한계 1 · 참고문헌 1)을 기준으로 추가 점수 항목을 더한 배분입니다. **동점이면 더 짧은 보고서가 유리하므로 상한을 채우려 하지 않습니다.**

| # | 섹션 (영문 제목) | 쪽 상한 | 반드시 들어갈 것 |
|---:|---|---:|---|
| 0 | Title & one-line summary | 0.5 | 무엇을 물었고 무엇을 찾았는지 한 문장 |
| 1 | Scope & target adverse outcome | 0.5 | 선택한 AO와 그 이유, 범위를 좁힌 이유 |
| 2 | Databases used | 1 | **표 한 장**: DB · 답한 질문 · 레코드 수 · 파일 · 접근일 |
| 3 | Linking method | 2 | 연결 지도 그림 + 식별자·종·조건, 제외 기준 |
| 4 | Results: network & candidate combinations | 4 | 공통 노드 수 표, 지지·반례, 약한 연결 제거 시 변화 |
| 5 | Psychiatric association | 1 | 그림 1 + 표 1 (수행했을 때만) |
| 6 | Inter-individual variability | 1 | 그림 1 + 표 1 (수행했을 때만) |
| 7 | Attempts, mistakes, improvements | 1 | **표 한 장**, 완료/예정 구분 |
| 8 | Limitations & what is not shown | 1 | 결측, 종 불일치, 보고 편향, 가설 수준 명시 |
| 9 | References | 1 | 저자·연도·DOI/URL |
| | **합계** | **≤ 13** | 20쪽 상한보다 짧게 유지 |

쪽 상한을 넘으면 본문을 줄이고 표·그림을 남깁니다. 섹션을 통째로 빼야 하면 이 표를 먼저 고칩니다.

## 2. 문체

- 표와 그림을 먼저 두고, **본문은 해석 한두 문장**만 씁니다.
- **한 문단 3문장 이하.** 불릿 3개 이하.
- 확정 어조는 자료로 확인된 내용에만 씁니다. 과장하는 형용사를 쓰지 않습니다.
- 능동태, 현재형. "It can be observed that…" 같은 군더더기를 쓰지 않습니다.
- 방법을 길게 설명하는 대신 **기준과 수치 변화**를 보여줍니다. (예: 필터 전후 후보 수)
- 모든 그림에 캡션: *무엇을 비교하는가* + *원본 파일 경로*.

## 3. 금지 표현

| 쓰지 말 것 | 대신 |
|---|---|
| "synergy was demonstrated / proven" | "shared-target evidence is consistent with a hypothesized interaction" |
| "A and B are toxic together" | "A and B converge on N shared nodes (see Table X); mixture toxicity was not measured" |
| "significantly" (통계 검정 없이) | 수치 그대로 제시 |
| "widely known", "it is well established" | 인용 없는 주장 금지 |
| "inhibits" (결합만 측정된 경우) | "binds" |
| "in humans" (동물 데이터인 경우) | "in rat cortical neurons (species recorded in evidence table)" |
| "approximately N studies suggest" (출처 없이) | 레코드 ID 또는 PMID 명시 |

## 4. 근거 수준의 표기

본문에서 주장을 쓸 때 괄호로 근거를 붙입니다.

```
GABRA1 is shared by compounds A and B (db_recorded; ChEMBL CHEMBL123456, CHEMBL987654; human; binding only).
The link from GABRA1 to KE 64 is proposed in this analysis, not recorded in a database (analyst_inferred).
```

근거 수준은 **ClinPGx 주석에만** 붙어 있습니다(high 3행 · moderate 3행 ·
low 203행). 나머지 8,627행은 `not_reported` 입니다. AOP-Wiki 는 이 근거표에
없으므로 AOP-Wiki 를 근거 수준의 출처로 적지 마십시오.

| `evidence_level` | 영문 표기 |
|---|---|
| `high` | evidence level 1A/1B (as recorded in ClinPGx) |
| `moderate` | evidence level 2A/2B (as recorded in ClinPGx) |
| `low` | evidence level 3/4 (ClinPGx) — conclusion does not rely on this link |
| `not_reported` | the source database does not grade this record |

## 5. 표와 그림의 최소 개수

| 종류 | 최소 | 비고 |
|---|---:|---|
| 표 | 5 | DB 요약 / 연결 기준 / 후보 조합 / 추가 분석 2개 / 시행착오 |
| matplotlib 그림 | 5 | 연결 지도 / 네트워크 / 공통 노드 수 / 추가 분석 2개 |

그림은 `experiment/figures/`에 있는 것만 씁니다. 보고서 생성 중에 새 그림을 만들지 않습니다.

## 6. 분량이 넘칠 때의 순서

1. 방법 설명 문단을 표로 바꾼다.
2. 섹션 8(한계)을 불릿으로 압축한다. **지우지는 않는다.**
3. 섹션 4의 네트워크 그림을 하나로 합친다.
4. 그래도 넘치면 §1의 쪽 상한 표를 고치고 재생성한다.

보고서 본문을 손으로 잘라내지 않습니다.
