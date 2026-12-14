# 근거표 규격

> **한 행은 하나의 주장이다.** 같은 두 노드라도 관계가 다르면 행을 나눈다.

파일: `experiment/results/evidence_table.csv`

## 1. 열 정의

| 열 | 필수 | 설명 | 예 |
|---|:--:|---|---|
| `claim_id` | ✅ | 행 고유 ID | `EV0001` |
| `source_db` | ✅ | 출처 DB 이름 | `AOP-Wiki`, `ChEMBL`, `CTD` |
| `source_record_id` | ✅ | 원본 레코드 ID. **없으면 행을 쓰지 않는다** | `AOP:10/KER:667`, `CHEMBL1234567` |
| `source_url` | ✅ | 원본으로 돌아갈 수 있는 링크 | `https://aopwiki.org/relationships/667` |
| `accessed` | ✅ | 접근일 (YYYY-MM-DD) | `2026-12-20` |
| `start_node_type` | ✅ | `chemical`/`protein`/`gene`/`pathway`/`KE`/`MIE`/`AO`/`disease`/`variant` | `chemical` |
| `start_node_id` | ✅ | 기준 식별자 | `CID:4830` |
| `start_node_label` | ✅ | 사람이 읽는 이름 | `picrotoxin` |
| `relation` | ✅ | 관계 유형 (아래 2절) | `binds`, `increases_expression` |
| `direction` | ✅ | `up` / `down` / `none` / `unknown` | `down` |
| `end_node_type` | ✅ | 위와 동일 범주 | `protein` |
| `end_node_id` | ✅ | | `UniProt:P14867` |
| `end_node_label` | ✅ | | `GABRA1` |
| `species` | ✅ | 측정 종. 불명이면 `unknown` | `human`, `rat` |
| `measure` | | 측정 항목 | `IC50`, `Ki`, `AC50` |
| `value` | | 수치 | `120` |
| `unit` | | 단위 | `nM` |
| `assay_id` | | assay 식별자 | `AID:1234`, `CHEMBL_ASSAY:...` |
| `evidence_type` | ✅ | `db_recorded` (관측) / `analyst_inferred` (추론) | `db_recorded` |
| `evidence_level` | ✅ | 원본이 제공하면 그 값, 아니면 `not_reported` | `high`/`moderate`/`low`/`not_reported` |
| `pmid_or_doi` | | 뒷받침 문헌 | `PMID:12345678` |
| `note` | | 제외 사유, 매핑 근거, 의심되는 점 | `동의어 2건 중 InChIKey 일치하는 1건만 채택` |

## 2. `relation` 어휘 (확정 후 변경 금지)

| 값 | 의미 | 쓰는 곳 |
|---|---|---|
| `binds` | 결합만 측정됨 (기능 방향 모름) | ChEMBL/PubChem 결합 assay |
| `inhibits` / `activates` | 기능 방향이 측정됨 | 기능 assay |
| `increases_expression` / `decreases_expression` | 발현 변화 | CTD, LINCS |
| `metabolized_by` | 대사 효소 관계 | DrugBank, ClinPGx |
| `gene_encodes_protein` | 유전자–단백질 | UniProt |
| `participates_in` | 유전자/단백질–pathway | Reactome, KEGG |
| `KER` | AOP 내 두 사건의 방향성 관계 | AOP-Wiki |
| `associated_with_disease` | 문헌·통계적 연관 | CTD, Open Targets |
| `studied_in_condition` | 임상 연구 조건 | ClinicalTrials.gov |
| `annotated_variant` | 변이–약물 반응 주석 | ClinPGx |
| `proposed_link` | **분석자가 제안한 연결 (추론)** | 그림에서 점선 |

> **결합만 측정했다면 `binds`로 적는다.** 억제/활성으로 올려 적지 않는다.

## 3. 합칠 때의 규칙

1. 물질은 **InChIKey**로, 단백질은 **UniProt accession**으로, 유전자는 **NCBI Gene ID**로 맞춘다.
2. 종(species)이 다르면 같은 노드로 합치지 않는다. 별도 행으로 남기고 `species`에 기록한다.
3. 기능·방향이 일치하는지 확인한다. 불일치하면 합치지 않고 **반례 행**으로 남긴다.
4. 후보 매핑, 제외 사유, 고친 실수를 `note`에 기록한다.
5. 중복 레코드는 `source_db` + `source_record_id`로 판정한다. 같은 원논문을 인용한 서로 다른 DB 두 행은 **독립 근거 2건이 아니므로** `note`에 표시한다.

## 4. 그림에서의 표현

| 표현 | 의미 |
|---|---|
| **실선 + 화살표** | DB가 기록한 관계 (`evidence_type = db_recorded`, 방향 있음) |
| **실선 + 화살표 없음** | DB가 기록했으나 방향 미상 (`direction = unknown/none`) |
| **점선** | 분석자가 제안한 해석 연결 (`evidence_type = analyst_inferred`) |
| 주황/흐린 선 | 상대적으로 약한 근거 (`evidence_level = low`) |

범례를 모든 네트워크 그림에 반드시 붙입니다.

## 5. 물질쌍 점수표

파일: `experiment/results/pair_scores.csv`

| 열 | 설명 |
|---|---|
| `chem_a_id`, `chem_b_id` | 물질 식별자 (CID) |
| `shared_node_count` | 두 물질이 함께 연결되는 노드 수 — **기본 상호작용 지표** |
| `shared_node_ids` | 공통 노드 목록 |
| `shared_ke_count` | 공통 노드 중 AOP KE/AO의 수 |
| `support_count` | 같은 방향을 지지하는 **독립** 근거 수 |
| `conflict_count` | 반대 방향 또는 다른 조직에서만 관측된 근거 수 |
| `min_evidence_level` | 결론을 지탱하는 가장 약한 연결의 근거 수준 |
| `robust_after_pruning` | 약한 연결(`low`)을 지우면 후보로 남는가 (`yes`/`no`) |
| `interaction_note` | 상가/상승/길항 분류 시도 결과와 그 한계 |

> 상승·상가·길항 분류는 **선택 심화**입니다. 현재 DB만으로는 구분이 어려우므로 기본 지표는 `shared_node_count` 이며, 분류를 시도하면 기준(예: Bliss 독립 기대값)과 그 한계를 함께 적습니다.
