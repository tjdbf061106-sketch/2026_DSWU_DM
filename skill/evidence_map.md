# 근거 연결 지도

보고서의 각 주장 → 어느 파일의 어느 열을 보는가. Solar Pro 4는 이 표를 따라 근거를 확인합니다.

> 파일이 아직 없으면 해당 섹션은 "결과 파일 없음"으로 표기하고 넘어갑니다. 추정해서 채우지 않습니다.

| 보고서 섹션 | 주장의 종류 | 근거 파일 | 핵심 열 |
|---|---|---|---|
| 1 Scope | 선택한 AO와 범위 | `configs/project.local.yaml` | `target.adverse_outcome_id`, `aop_ids` |
| 2 Databases | "DB X가 질문 Q에 답했다" | `data/sources_manifest.csv` | `db_name`, `question`, `record_count`, `accessed` |
| 2 Databases | "레코드 N건을 추출했다" | `data/sources_manifest.csv` | `record_count`, `output_file` |
| 3 Linking | "두 DB를 식별자 I로 이었다" | `docs/evidence_table_spec.md` §3 | — |
| 3 Linking | "이 매핑은 제외했다" | `experiment/results/mapping_audit.csv` | 채택/제외 사유 |
| 4 Results | "물질 A가 표적 X에 결합한다" | `experiment/results/evidence_table.csv` | `relation`, `measure`, `value`, `unit`, `species`, `source_record_id` |
| 4 Results | "KE a → KE b" | `evidence_table.csv` (`source_db = AOP-Wiki`) | `relation = KER`, `evidence_level` |
| 4 Results | "이 연결은 분석자가 제안했다" | `evidence_table.csv` | `evidence_type = analyst_inferred` |
| 4 Results | "A와 B는 공통 노드 N개를 공유한다" | `experiment/results/pair_scores.csv` | `shared_node_count`, `shared_node_ids` |
| 4 Results | "독립 근거가 같은 방향을 지지한다" | `pair_scores.csv` | `support_count`, `conflict_count` |
| 4 Results | "약한 연결을 지워도 후보가 유지된다" | `pair_scores.csv` | `robust_after_pruning`, `min_evidence_level` |
| 5 Psychiatric | "표적이 정신질환과 연관된다" | `evidence_table.csv` | `relation = associated_with_disease`, `end_node_type = disease` |
| 5 Psychiatric | "임상 연구 조건이 정신질환이 아니었다" | `evidence_table.csv` | `relation = studied_in_condition` + `note` |
| 6 Variability | "이 변이에 약물 반응 주석이 있다/없다" | `evidence_table.csv` | `relation = annotated_variant`, `source_db = ClinPGx` |
| 7 Attempts | "이런 실수를 고쳤다" | `experiment/attempt_log.md` | 전 열 |
| 8 Limitations | "이 종의 데이터만 있다" | `evidence_table.csv` | `species` 분포 |
| 8 Limitations | "이 DB는 보고 편향이 있다" | `data/sources_manifest.csv` | `notes` |
| 9 References | 문헌 | `evidence_table.csv` | `pmid_or_doi`, `source_url` |
| 전 섹션 | 그림 | `experiment/figures/` | 파일명 + 생성 코드 |

## 추적할 수 없는 주장의 처리

근거 파일에서 찾을 수 없는 내용은 **쓰지 않습니다.** 꼭 필요한 맥락이면 다음 형식으로만 씁니다.

> Not retrievable from the repository's evidence files (checked: `<파일명>`, `<날짜>`).
