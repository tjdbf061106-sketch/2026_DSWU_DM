# 실행 계획과 미확정 항목

마지막 갱신: 2026-12-15 (골격 준비 단계)

## A. 지금 막혀 있는 결정 (확정 전 데이터 수집 금지)

| # | 결정할 것 | 왜 필요한가 | 상태 |
|---:|---|---|---|
| A2 | **대상 AO** | **호흡 억제(중추신경 억제의 결과)** 로 확정. GABA-A 양성조절 20종 + µ-오피오이드 작용 5종이 수렴. 근거와 계산은 [`analysis_decisions.md`](analysis_decisions.md) | ✅ 완료 (2026-12-15) |
| A1 | **분석 대상 물질** | 42개 확정. `data/chemical_list.csv` (규칙: 활성≥50 AND (기전≥1 OR 활성≥200)) | ✅ 완료 (2026-12-15) |
| A3 | 종(species) 기준 | **사람 우선(796건), 설치류는 분리 기록**. [`analysis_decisions.md`](analysis_decisions.md) | ✅ 완료 (2026-12-15) |
| A4 | Solar Pro 4 호출 환경 | 보고서 생성 모델. API 키·엔드포인트·호출 방법 | ✅ 해결 (2026-12-15) |
| A5 | 사용할 DB 확정 | ChEMBL(수집 완료) · UniProt · Reactome · CTD · SIDER · ClinicalTrials.gov · AOP-Wiki(보조) | 🔶 ChEMBL 완료, 나머지 예정 |

> **ClinPGx 주의:** 구 `api.pharmgkb.org` 는 연결되지 않습니다. `https://api.clinpgx.org/v1/data` 를 쓰고, 주석 수는 `clinicalAnnotation?relatedChemicals.accessionId=` 로 셉니다 (`chemical` 응답에 `counts` 필드 없음).

> A1·A2·A3 모두 확정됐습니다 (2026-12-15). 수집을 진행합니다.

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
| S2 대상 확정 | `data/chemical_list.csv` | 대조표 + DB 수록 조사 | ✅ 물질 42개 확정. AO·종은 미정 |
| S3 AOP 역추적 | `data/raw/aopwiki_*.csv` | AOP-Wiki | 🔶 **보조 역할로 축소.** 호흡 억제 AOP 가 존재하지 않음을 확인했고 그 공백 자체를 결과로 기록 (`05_fetch_aopwiki.py`) |
| S4 물질 중심 수집 | `data/raw/chembl_*.csv` | PubChem, ChEMBL, CTD | 🔶 ChEMBL 활성 1,811건·기전 37건 완료. 표적→UniProt 매핑은 ChEMBL 장애로 대기 |
| S5 질환 중심 수집 | `data/raw/ctd_diseases_*.csv` | CTD | ✅ 3,506행. 호흡 관련 16종·17물질. therapeutic 728행 분리 |
| S6 식별자 정규화 | `experiment/results/nodes.csv`, `edges.csv` | S4 | ✅ 노드 502 / 간선 3,703. UniProt 매핑 유무로 단백질 판정 |
| S7 근거표 작성 | `experiment/results/evidence_table.csv` | S6 | ✅ **8,836행.** 관측 8,611 / 추론 225. 필수 열 누락 0행 |
| S8 네트워크 분석 | `experiment/results/pair_scores.csv` | S6 | ✅ 사람 기준 240쌍. 특정/묶음 표적 분리해 계수 |
| S9 시각화 | `experiment/figures/*.png` | S8 | ✅ 그림 3장 (네트워크·히트맵·근거량). 범례 포함 |
| S10 추가 분석 | `s10_psychiatric.csv`(338행) · `s10_pharmacogenomics.csv`(209행) · fig4 · fig5 | CTD, ClinPGx | ✅ 완료. therapeutic 117행 분리 기록 |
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
| ~~DB 전체 덤프 다운로드~~ | **CTD 에 한해 철회.** 배치 쿼리(`batchQuery.go`)가 302 로 막혀 프로그램 접근 경로가 없다. 공개 대량 파일은 curated 질환 2.3MB · 유전자 상호작용 41.7MB 로 크기가 합리적이고, 압축 해제 없이 스트리밍하며 대상 물질만 걸러낸다. 버전이 고정돼 오히려 재현에 유리하다 |
| (추가 예정) | |
