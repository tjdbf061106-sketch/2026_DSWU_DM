# 대상 부작용(AO)·물질군 후보 조사

조사일: 2026-12-15 · 조사자: 사전 스코핑 (분석 아님)

> **이 문서는 결정을 돕기 위한 조사 기록이며 분석 결과가 아닙니다.** 여기 적힌 수치는
> 후보를 비교하려고 센 것이고, 보고서의 근거로 쓰려면 `experiment/`에서 다시 수집·기록해야 합니다.

## 왜 이 조사를 했는가

작업지침서 §8-3은 "물질 리스트 확인"을 먼저 두지만, 파이프라인 PDF는 "부작용 하나를 정하고"로
시작합니다. 작업지침서 자신이 "혼합 독성 및 후속 분석 관련 내용은 이후 진도에서 다룰 예정이며
방법론을 갱신할 수 있다"고 적었고, 파이프라인 PDF가 그 갱신본입니다.

작업지침서 §1도 이미 출발점이 둘이라고 말합니다 — 물질에서 출발하는 쪽과 부작용에서 출발하는
쪽이 중간에서 만납니다. 따라서 **물질군과 AO는 선후 관계가 아니라 한 쌍의 결정**이고, 이 조사는
그 쌍을 고르기 위한 것입니다.

## 조사 방법

| 항목 | 방법 |
|---|---|
| AOP 후보 | AOP-Wiki `/aops` 24페이지 전수 수집 → 598개 중 신경·정신 키워드 분류 |
| AOP 구조 | `scripts/05_fetch_aopwiki.py` 로 사건·KER·근거 수준·작성 상태·공유 사건 수집 |
| INCB 연결 | `INCB_PubChem_대조표.xlsx` 373행에 약물군 이름 매칭 (**이름 매칭일 뿐 표적 근거 아님**) |
| 개인차 근거 | ClinPGx `clinicalAnnotation` 엔드포인트로 약물별 임상주석 수와 근거등급 집계 |

**ClinPGx 접근 주의:** 구 `api.pharmgkb.org` 는 더 이상 연결되지 않습니다(DNS는 뜨지만 접속 실패).
현재 동작하는 엔드포인트는 `https://api.clinpgx.org/v1/data` 입니다. 또한 `chemical` 응답에는
`counts` 필드가 없어, 주석 수는 `clinicalAnnotation?relatedChemicals.accessionId=<PA...>` 로 세야 합니다.

## 후보 비교

| 기준 | A. 파킨슨/도파민 | B. 오피오이드 | C. 발작/GABA-A |
|---|---|---|---|
| 대상 AO | AO 896 Parkinsonian motor deficits | 호흡억제 | AO 613 / 1344 발작 |
| 핵심 AOP | **AOP 3** (+464,587,588,589,593) | **없음** | **AOP 10** (+215,223,230,231) |
| 작성 상태 | AOP 3: Open for citation, **OECD WPHA/WNT Endorsed** | — | AOP 10: Open for citation, **OECD Endorsed** |
| KER 근거 수준 | AOP 3: High 4 / Moderate 4 | — | AOP 10: High 4 / Moderate 1 |
| citable | AOP 3 만 yes, 나머지 5개 **no** | — | AOP 10 yes, 215/223/230/231 yes |
| 다른 AOP 근거 수준 | 464 "Not Specified", 587~593 **공란** | — | 215/223/230/231 **전부 공란** |
| AOP network | **AO 896 에 6개 AOP 수렴**, KE 890 에 5개, KE 177(미토콘드리아 기능장애)에 5개 | — | AOP 10 은 **고립**(사건 6개 모두 AOP 10 전용) |
| INCB 물질 수 | 12건 (metamfetamine, MDMA, cocaine, methylphenidate…) | **55건 최다** (fentanyl 유사체 다수) | 11건 (diazepam, alprazolam, flunitrazepam…) |
| ClinPGx 임상주석 | 95건 (등급 3 위주) | **262건, codeine·tramadol 등급 1A** | 16건 (전부 등급 3) |

### A. 파킨슨/도파민 축

- AOP 3 의 MIE 888(복합체 I 저해) → AO 896. 대표 스트레서 MPP+, rotenone, deguelin 등.
- **수렴 구조가 교과서적입니다.** 복합체 I/II/III/IV 저해와 칼슘 과부하, redox cycling이 모두
  KE 890(흑질선조체 도파민 신경 변성) → AO 896 으로 모입니다. PDF가 요구하는 "공통 노드에
  많이 연결되는 물질" 지표를 그대로 적용할 수 있습니다.
- KE 188(Neuroinflammation)이 AOP 3 과 AOP 12(NMDAR)를 잇습니다. network 확장 지점.
- 정신질환 가산점: AOP 611 "도파민 수송체·수용체 유전자 발현 증가에 의한 행동 이상"이 같은 축에
  있어 연결 후보입니다. 자극제 유발 정신병은 문헌도 풍부합니다.
- 약점: AOP 3 외 5개가 `Do not cite`. 구조 설명에만 쓰고 결론 근거로 인용하지 않아야 합니다.

### B. 오피오이드 축

- 개인차 가산점에서 압도적입니다. codeine 12건 중 **1A 3건**, tramadol 38건 중 **1A 3건**
  (CPIC 가이드라인 수준). CYP2D6 대사 다형성이 명확한 "개인별 부작용 차이" 사례입니다.
- INCB 대조표에서 가장 많은 물질군(55건)이고, 오피오이드+벤조디아제핀 병용은 인체 혼합독성
  문헌이 가장 많은 조합입니다.
- **그러나 AOP 가 없습니다.** AOP-Wiki 전체 598개 중 호흡억제 AO 는 없고, KE 1425
  "Mu Opioid Receptor Agonism"은 AOP 233·234 에 있으나 두 AOP 의 AO 는 **진통(Analgesia)**,
  즉 치료 효과입니다. AOP 35 "Narcosis leading to respiratory failure"는 막 교란 기반의
  별개 경로입니다.
- 선택한다면 AOP 뼈대 없이 CTD·FAERS·문헌 중심으로 가거나, KE 1425 를 기점으로 삼고
  호흡억제로 가는 연결을 **분석자 추론(점선)** 으로 명시해야 합니다. 추론 비중이 커집니다.

### C. 발작/GABA-A 축 — 방향 함정 주의

- AOP 10 은 품질이 가장 좋지만 **고립**되어 있어 AOP network 가 만들어지지 않습니다.
  (교수자 예시가 바로 이 벽에 부딪혀 "21쌍 모두 동점"으로 끝났습니다.)
- 215/223/230/231 은 공유 사건이 21개로 많지만 **KER 근거 수준이 전부 공란**이고 작성 상태가
  `Open for adoption`(방치)입니다. PDF 의 근거 수준 구분을 적용할 수 없습니다.
- ⚠ **방향이 반대입니다.** AOP 10 의 MIE 667 은 picrotoxin 부위 결합 → GABA-A 염화물 통로
  **전도 감소**입니다. 반면 INCB 대조표의 GABA-A 물질 대부분(벤조디아제핀·바르비투르산염)은
  GABA-A 를 **강화**합니다. 작용 방향이 반대이므로 그대로 올리면 틀린 연결이 됩니다.
  금단 시 발작은 별개 기전이며 이 AOP 가 다루지 않습니다.
- 개인차 근거도 16건으로 가장 약합니다.

## 조사자 권고

**A(파킨슨/도파민 축)를 1순위로 제안합니다.**

채점 배점과 맞춰 보면, AOP network 가 실제로 만들어지는 축은 A 뿐이고 이것이
"DB 간 연결 20점"과 "시각화 20점"의 핵심 산출물(네트워크 그림, 공통 노드 수)을 직접 만들어 냅니다.
B 는 가산점 20점에서 가장 유리하지만 AOP 뼈대가 없어 연결·시각화에서 불리하고,
C 는 작용 방향 문제로 재작업 위험이 큽니다.

A 를 고르더라도 개인차 분석은 자극제 95건(metamfetamine 17, cocaine 24, methylphenidate 50)으로
수행할 수 있습니다. 등급이 3 위주라는 한계를 명시하면 오히려 근거 수준을 구분한 좋은 서술이 됩니다.

## 확정 시 기록할 것

- `configs/project.local.yaml` 의 `target.adverse_outcome_id`, `aop_ids`, `accepted_species`
- `data/chemical_list.csv` (대조표에서 선정, IDS 코드·Schedule·원문 페이지·CID·조회일 포함)
- 선정하지 않은 후보와 그 이유 → `docs/project_plan.md` D절
