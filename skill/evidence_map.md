# 근거 연결 지도

보고서의 각 주장 → 어느 파일의 어느 열을 보는가. Solar Pro 4 는 이 표를 따라
근거를 확인합니다.

> 파일이 아직 없으면 해당 섹션은 "결과 파일 없음"으로 표기하고 넘어갑니다.
> 추정해서 채우지 않습니다.

**이 지도의 열 이름은 2026-12-15 의 실제 파일에서 확인한 것입니다.**
표에 적힌 열이 파일에 없으면 그것은 데이터가 아니라 이 지도가 틀린 것이므로,
보고서를 쓰지 말고 먼저 알리십시오.

## 경로 약속

표에서 파일 이름만 적힌 경우 아래 경로를 뜻합니다.

| 짧은 이름 | 실제 경로 |
|---|---|
| `evidence_table.csv` | `experiment/results/evidence_table.csv` |
| `pair_scores.csv` | `experiment/results/pair_scores.csv` |
| `nodes.csv` / `edges.csv` | `experiment/results/` |
| `mapping_audit.csv` / `run_metadata.json` | `experiment/results/` |
| `sources_manifest.csv` | `data/sources_manifest.csv` |
| `literature_refs.csv` | `data/literature_refs.csv` |

## 주장 → 근거

| 보고서 섹션 | 주장의 종류 | 근거 파일 | 핵심 열 |
|---|---|---|---|
| 1 Scope | 선택한 AO 와 범위 | `configs/project.local.yaml` | `target.adverse_outcome_label`, `target.note`, `target.rationale` |
| 1 Scope | "AOP-Wiki 에 이 AO 가 없다" | `configs/project.local.yaml`, `docs/ao_candidate_survey.md` | `target.note` |
| 2 Databases | "DB X 가 질문 Q 에 답했다" | `sources_manifest.csv` | `db_key`, `db_name`, `question`, `record_count`, `accessed` |
| 2 Databases | "레코드 N 건을 추출했다" | `sources_manifest.csv` | `record_count`, `output_file`, `sha256` |
| 3 Linking | "두 DB 를 식별자 I 로 이었다" | `docs/evidence_table_spec.md` | — |
| 3 Linking | "각 단계에서 몇 개를 잃었다" | `mapping_audit.csv` | `stage`, `unit`, `n_in`, `n_out`, `lost`, `reason` |
| 4 Results | "물질 A 가 표적 X 에 결합한다" | `evidence_table.csv` | `relation` (`binds`/`inhibits`/`activates`), `measure`, `value`, `unit`, `species`, `source_record_id` |
| 4 Results | "이 연결은 분석자가 제안했다" | `evidence_table.csv` | `evidence_type = analyst_inferred`, `relation = proposed_link` |
| 4 Results | "A 와 B 는 특이 표적 N 개를 공유한다" | `pair_scores.csv` | `shared_genes_specific`, `shared_specific_list` |
| 4 Results | "공유 표적이 그룹 표적뿐이다" | `pair_scores.csv` | `shared_genes_group`, `shared_group_list` |
| 4 Results | "A 와 B 는 같은 유해 결과로 수렴한다" | `pair_scores.csv` | `shared_adverse_outcomes`, `shared_ao_list` |
| 4 Results | "A 와 B 는 대사 경로가 겹친다" | `pair_scores.csv` | `shared_pk`, `shared_pk_list` |
| 4 Results | "표적을 공유하지 않는데 결과가 겹친다" | `pair_scores.csv` | `shared_genes_specific = 0` 이면서 `shared_adverse_outcomes > 0` |
| 4 Results | 실선/점선의 의미 | `pair_scores.csv` | `line_style`, `evidence_type` |
| 5 Psychiatric | "표적이 정신질환과 연관된다" | `experiment/results/s10_psychiatric.csv`, `evidence_table.csv` | `relation = associated_with_disease`, `end_node_type`, `evidence_level` |
| 6 Variability | "이 유전자에 약물 반응 주석이 있다" | `experiment/results/s10_pharmacogenomics.csv`, `evidence_table.csv` | `relation = annotated_variant`, `source_db = ClinPGx`, `evidence_level` |
| 6 Variability | "CYP2D6 변이가 같은 AO 로 이어진다" | `s10_pharmacogenomics.csv` + `literature_refs.csv` | `evidence_level = 1A`, 문헌 `R8`·`R9` |
| 7 Attempts | "이런 실수를 고쳤다" | `experiment/attempt_log.md` | 전 열 |
| 8 Limitations | "이 종의 데이터만 있다" | `evidence_table.csv` | `species` 분포 |
| 8 Limitations | "이 DB 는 보고 편향이 있다" | `sources_manifest.csv`, `run_metadata.json` | `notes`, `known_gaps` |
| 8 Limitations | "수집하지 못한 것이 있다" | `run_metadata.json` | `known_gaps` |
| 9 References | DB 밖 문헌 | `literature_refs.csv`, `docs/references.md` | `ref_id`, `authors`, `year`, `url`, `supports_claim` |
| 9 References | DB 자체의 인용 | `literature_refs.csv` | `layer = database` (R11 ChEMBL, R12 CTD) |
| 전 섹션 | 그림 | `experiment/figures/` | 파일명 + `experiment/make_figures.py` |
| 전 섹션 | 실행 환경·판본 | `run_metadata.json` | `git_commit`, `python`, `platform`, `filters` |

## `relation` 에 실제로 쓰이는 값

이 11 가지뿐입니다. 다른 값을 쓰지 마십시오.

`activates` · `annotated_variant` · `associated_with_disease` · `binds` ·
`decreases_expression` · `gene_encodes_protein` · `increases_expression` ·
`inhibits` · `metabolized_by` · `participates_in` · `proposed_link`

`proposed_link` 만 `analyst_inferred` 이고 나머지는 전부 DB 기록입니다.

## `source_db` 에 실제로 쓰이는 값

`ChEMBL` · `CTD` · `ClinPGx` · `Reactome` · `UniProt` · `(this analysis)`

**AOP-Wiki 는 근거표에 없습니다.** 조사는 했지만(`docs/ao_candidate_survey.md`,
`scripts/05_fetch_aopwiki.py`) 이 AO 에 해당하는 AOP 가 없어 근거로 쓰지
않았습니다. 그 사실 자체가 결과이므로 Limitations 에 적되, AOP-Wiki 를
근거 출처로 인용하지는 마십시오.

## 추적할 수 없는 주장의 처리

근거 파일에서 찾을 수 없는 내용은 **쓰지 않습니다.** 꼭 필요한 맥락이면
다음 형식으로만 씁니다.

> Not retrievable from the repository's evidence files (checked: `<파일명>`, `<날짜>`).
