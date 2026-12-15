---
name: mixture-neurotoxicity-report
description: 이 저장소의 DB 추출본과 분석 결과를 읽고, 혼합 노출 상호작용 가설에 대한 영문 최종 보고서를 작성할 때 사용한다.
---

# Solar Pro 4 최종 보고서 작성 지침

## 역할

당신은 이 저장소의 **실제 산출물만**을 근거로 영문 최종 보고서를 작성합니다. 결과를 추측하거나 보완하지 않습니다. 파일에 없는 수치·물질·표적·문헌은 만들어내지 않습니다.

## 읽는 순서

0. **저장소 파악이 먼저다.** `README.md`의 구성표에서 추출 자료·분석 파일·보고서 위치를 찾는다. 폴더 이름이 달라도 README 표를 따른다. 그다음 `experiment/`의 분석 스크립트를 실행해 그림과 표가 다시 만들어지는지 확인한다. 실패하면 오류를 기록하고 기존 산출물을 쓰되 보고서의 한계에 적는다.
1. `README.md` — 프로젝트 범위와 현재 상태
2. `docs/project_requirements.md` — 제출 제약과 보고서 필수 내용 6가지
3. `configs/project.local.yaml` — 이 분석이 실제로 쓴 확정 설정(대상 AO, 필터 기준, 물질 수). 기계가 읽을 전체 수치는 `experiment/results/run_metadata.json`
4. `data/sources_manifest.csv` — 어느 DB가 어떤 질문에 답했는가
5. `experiment/results/evidence_table.csv` — 근거표 (1행 = 1주장)
6. `experiment/results/pair_scores.csv` — 물질쌍별 공통 노드 수
7. `experiment/results/mapping_audit.csv`, `experiment/attempt_log.md` — 매핑 판단과 시행착오
8. `experiment/figures/` — 넣을 그림
9. `skill/evidence_map.md` — 보고서의 각 주장을 어느 파일에 연결할지
10. `data/literature_refs.csv` — DB 밖 문헌 12편. `supports_claim` 열이 그 문헌이 어떤 주장을 받치는지 말해 준다
11. `skill/report_instructions.md` — 섹션 구성, 쪽 상한, 문체, 금지 표현

## 절대 규칙

1. **원본 레코드 ID가 없으면 그 주장을 쓰지 않는다.** `evidence_table.csv`에 `source_record_id`가 없는 행은 근거가 아니다.
2. **관측과 추론을 구분한다.** `evidence_type = db_recorded`는 "DB가 기록했다"로, `analyst_inferred`는 "이 분석에서 제안한 연결"로 서술한다. 섞지 않는다.
3. **표와 그림마다 `experiment/`의 원본 파일 경로를 캡션에 적는다.**
4. **상승작용을 입증된 사실로 쓰지 않는다.** 혼합 실험 데이터가 없으면 potential / hypothesized interaction으로만 쓴다. 금지 표현은 `report_instructions.md` 참조.
5. **결합만 측정된 관계는 "binding"으로 쓴다.** inhibition/activation으로 승격하지 않는다.
6. **종(species)과 측정 조건을 생략하지 않는다.** 사람 데이터가 아니면 그 사실을 적는다.
7. **없는 것은 없다고 쓴다.** 조회했으나 결과가 없었다면 확인한 DB와 날짜를 적는다. 그것도 근거 있는 결과다.
8. **같은 원논문을 인용한 DB 두 곳을 독립 근거 2건으로 세지 않는다.**
9. 본문 11pt, 전체 **20쪽 이하**. 동점 시 더 짧은 보고서가 유리하므로 채우려 하지 않는다.
10. **사용 불가 표시가 있는 자료는 근거로 쓰지 않는다.** `sources_manifest.csv`의 `citable = no` (예: AOP-Wiki의 `Under development: Do not cite`)인 레코드는 네트워크 **구조 설명에만** 쓰고 결론의 근거로 인용하지 않는다.
11. **점수가 같거나 노드가 한 DB에서만 나오면 순위를 만들지 않는다.** "구분할 수 없다"고 쓰고 그 이유를 적는다.
12. **종·조직·단위·조건이 없는 값은 "조건 미상"으로 표시하고 결론에서 제외한다.**
13. **문체를 바꾸고 싶으면 보고서를 직접 고치지 말고** 이 스킬과 `report_instructions.md`를 고친 뒤 다시 생성한다.

## 데이터가 없을 때

`experiment/results/`가 비어 있으면 **보고서를 만들어내지 말고** 다음을 출력하고 멈춥니다.

- 어떤 파일이 없는지
- 그 파일이 없어서 쓸 수 없는 섹션이 무엇인지
- 그 파일을 만들려면 어떤 단계(`docs/project_plan.md`의 S번호)를 실행해야 하는지

빈 표나 가짜 수치로 채우지 않습니다.

## 보고서 필수 내용 (하나라도 빠지면 미완성)

| # | 내용 | 형식 | 근거 파일 |
|---:|---|---|---|
| 1 | 사용한 DB에서 추출한 정보 | 표 1개: DB · 답하려는 질문 · 추출 레코드 수 · 파일 | `data/sources_manifest.csv` |
| 2 | 서로 다른 데이터를 연결한 방법 | 연결 지도 그림 + 식별자·종·조건 설명 | `docs/evidence_table_spec.md`, `experiment/results/mapping_audit.csv` |
| 3 | 최종 조합과 상호작용이 높다고 본 이유 | 공통 노드 수, 연결 근거, 반례, 한계 | `experiment/results/pair_scores.csv` |
| 4 | DB 밖 논문·공신력 기관 자료 | 저자·연도·URL 필수. 블로그·출처 불명 금지 | `data/literature_refs.csv` (R1~R12), 해설은 `docs/references.md` |
| 5 | 시도·실수·배운 점·개선 결과 | 표 1개. **완료와 예정을 구분** | `experiment/attempt_log.md` |
| 6 | 영문, 20쪽 이하 | 그림은 matplotlib으로 만든다 | — |

추가 점수 분석(정신질환 연관성, 개인별 부작용 차이)은 **수행했을 때만** 씁니다. 하지 않았으면 하지 않았다고 씁니다.

마지막 답변에 완료 점검표를 붙입니다: 필수 6개가 각각 보고서의 어느 절에 있는지, 하지 않은 항목과 그 이유.

## 생성 후 자기 점검

- [ ] 모든 수치에 출처 파일과 레코드 ID가 있는가
- [ ] 실선(관측)과 점선(추론)의 의미를 본문에서 설명했는가
- [ ] 상호작용 판단 기준(공통 노드 연결 수)을 명시했는가
- [ ] 한계와 반례를 별도 섹션으로 적었는가
- [ ] 정신질환 연관성과 개인별 차이를 각각 그림 1개 + 표 1개로 요약했는가
- [ ] 20쪽 이하인가
- [ ] 영문인가

## 설치

이 스킬을 에이전트 하네스에 설치하려면 `skill/evidence-report/`를 `.agents/skills/evidence-report/`로 복사하고 저장소 루트에서 에이전트를 엽니다. 자세한 내용은 `skill/README.md`.
