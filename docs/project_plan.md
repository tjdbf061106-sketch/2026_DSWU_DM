# 실행 계획과 미확정 항목

마지막 갱신: 2026-12-15 (골격 준비 단계)

## A. 지금 막혀 있는 결정 (확정 전 데이터 수집 금지)

| # | 결정할 것 | 왜 필요한가 | 상태 |
|---:|---|---|---|
| A1+A2 | **물질군 + 대상 AO (한 쌍의 결정)** | 선후 관계가 아니다. 리스트를 좁히는 기준이 AO 이고, AO 가 쓸 만한지는 물질이 거기 닿는지로 정해진다. 후보 비교는 [`ao_candidate_survey.md`](ao_candidate_survey.md) | ⛔ 미정 |
| A1a | 출처 리스트 | `INCB_PubChem_대조표.xlsx` (Green 176 + Yellow 197 = 373행). 수업안내가 "교육용 출발 자료"로 지정 | ✅ 확인됨 |
| A3 | 종(species) 기준 | human 한정인지, rat/mouse 근거도 포함할지 | ⛔ 미정 |
| A4 | Solar Pro 4 호출 환경 | 보고서 생성 모델. API 키·엔드포인트·호출 방법 | ✅ 해결 (2026-12-15) |
| A5 | 사용할 DB 확정 | [`database_survey.md`](database_survey.md)에서 선택 | 🔶 후보만 정리됨 |

> **ClinPGx 주의:** 구 `api.pharmgkb.org` 는 연결되지 않습니다. `https://api.clinpgx.org/v1/data` 를 쓰고, 주석 수는 `clinicalAnnotation?relatedChemicals.accessionId=` 로 셉니다 (`chemical` 응답에 `counts` 필드 없음).

> A1·A2가 정해지기 전까지는 수집 스크립트를 "실행"하지 않고 **구조와 템플릿만** 준비합니다.

### A1 보충 — 물질 리스트에 필요한 정보

`data/chemical_list.template.csv`의 열을 채우면 됩니다. 이름만 있어도 시작할 수 있고, 나머지 식별자는 PubChem/ChEMBL 조회로 채웁니다.

### A2 보충 — AO 선정 기준

- AOP-Wiki에 **KE/KER가 실제로 기록된** AO를 고릅니다(근거 수준 표기가 있는 것).
- 리스트의 물질 중 최소 2종이 그 AOP의 상류 사건과 연결될 가능성이 있어야 합니다.
- 수업 예시는 AOP 10 (MIE 667 피크로톡신 부위 결합 → … → AO 613 발작 발생)이며, 대표 스트레서는 picrotoxin, lindane, dieldrin, heptachlor, endosulfan, RDX, fipronil 입니다. **예시일 뿐이며 그대로 쓸 필요는 없습니다.**

## B. 단계별 계획

| 단계 | 산출물 | 입력 | 완료 조건 |
|---|---|---|---|
| S1 구조 정비 | 폴더·문서·스킬 초안 | 과제 공지 | ✅ 완료 |
| S1b 환경·모델 연결 | `.venv`, `requirements.lock.txt`, `scripts/solar_client.py` | — | ✅ 완료. Solar Pro 4 호출 확인 |
| S2 대상 확정 | `data/chemical_list.csv`, `configs/project.local.yaml` | A1·A2 결정 | 물질·AO·종 확정 |
| S3 AOP 역추적 | `data/raw/aopwiki_*.csv` | AOP-Wiki | 🔶 스크립트 완성·검증됨(`scripts/03_fetch_aopwiki.py`). **A2 확정 후 실행** |
| S4 물질 중심 수집 | `data/chem/*.csv` | PubChem, ChEMBL, CTD 등 | 물질별 ID·assay·표적 확보 |
| S5 질환 중심 수집 | `data/disease/*.csv` | CTD, Open Targets, ClinicalTrials.gov 등 | 신경·정신질환 관련 유전자·단백질 확보 |
| S6 식별자 정규화 | `experiment/results/nodes.csv`, `edges.csv` | S3–S5 | 동의어 충돌·종 불일치·중복 처리 규칙 기록 |
| S7 근거표 작성 | `experiment/results/evidence_table.csv` | S6 | 1행 = 1주장. [`evidence_table_spec.md`](evidence_table_spec.md) 준수 |
| S8 네트워크 분석 | `experiment/results/pair_scores.csv` | S7 | 물질쌍별 공통 노드 수·지지·반례 |
| S9 시각화 | `experiment/figures/*.png` | S7–S8 | matplotlib, 실선/점선 구분, 범례 포함 |
| S10 추가 분석 | 정신질환·개인차 결과표 1개 + 그림 1개씩 | CTD, ClinicalTrials.gov, ClinPGx | 없으면 "없음"도 근거로 기록 |
| S11 스킬 완성 | `skill/` 전체 | S7–S10 | 필수 내용 5가지가 스킬만으로 나오는가 |
| S12 보고서 생성 | `report/final_report.docx` | Solar Pro 4 + `skill/` | 영문 20쪽 이하 |
| S13 재현 시험 | `docs/reproduction_test.md` 기록 | GitHub 링크 | 결론이 비슷하게 재현 |

## C. 실수와 개선 기록

보고서에 **시도·실수·배운 점·개선 결과**를 표 한 장으로 넣어야 하므로, 진행하면서 아래 표에 계속 추가합니다.

| 날짜 | 시도한 것 | 무엇이 잘못됐나 | 어떻게 고쳤나 | 배운 점 |
|---|---|---|---|---|
| 2026-12-15 | 저장소 골격 구성 | — | — | 물질 리스트와 AO가 정해지기 전에는 수집을 시작하지 않는 편이 재작업을 줄인다 |

## D. 하지 않기로 한 것 (이유 기록)

| 제외 항목 | 이유 |
|---|---|
| (예시) DB 전체 덤프 다운로드 | 과제는 "필요한 만큼"만 요구. 재현성과 용량 모두 불리 |
| (추가 예정) | |
