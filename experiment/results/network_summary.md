# 네트워크 요약

생성: 2026-12-15 · `experiment/build_network.py`

## 규모

| 항목 | 수 |
|---|---:|
| 물질 노드 | 36 |
| 단백질 노드 | 211 |
| 경로 노드 (Reactome) | 255 |
| 간선 합계 | 3703 |
| └ 측정값 있는 활성 (`db_recorded_quantitative`) | 2887 |
| └ 작용기전·경로 (`db_recorded_qualitative`) | 816 |
| 노드를 공유하는 물질쌍 (사람 기준) | 240 |
| └ 계열 교차 + 특정 표적 공유 | 8 |

## 걸러낸 자료와 사유

| 건수 | 사유 |
|---:|---|
| 351 | pchembl < 6.0 (약한 비특이 결합) |
| 218 | 표적이 단백질이 아님 (UniProt 매핑 없음) |
| 42 | assay_type 가 결합·기능이 아님 |
| 11 | 대량 스크리닝(qHTS) 유래 — 약리 표적 관계가 아님 |
| 3 | 기전 표적이 단백질이 아님 |

## 공통 노드를 두 가지로 나눠 센 이유

`shared_genes_specific` 과 `shared_genes_group` 을 따로 센다.

기전 기록의 `GABA-A receptor; anion channel` 은 ChEMBL 에서 `PROTEIN COMPLEX GROUP` 이라
소단위 16개로 한꺼번에 풀린다. 이것을 그대로 세면 GABA-A 에 작용하는 물질은 전부
16~17개 유전자를 공유하는 것으로 나와 **순위가 전부 동점이 되고**, 실제로 어느 소단위를
공유하는지 알 수 없다.

"GABA-A 에 작용한다"는 기록에서 "GABRA1 을 공유한다"를 끌어내는 것은 DB 기록이 아니라
분석자의 추론이다. 따라서 `SINGLE PROTEIN`·`PROTEIN COMPLEX`(특정됨)와
`PROTEIN COMPLEX GROUP`·`PROTEIN FAMILY`·`SELECTIVITY GROUP`(묶음)을 분리해 세고,
순위는 **특정된 근거**를 기준으로 매긴다.

## 약동학(PK) 층은 ChEMBL 로 만들 수 없다

ChEMBL 기준 PK 공유 쌍: **0쌍**

- PK 단백질 대상 활성이 전체 1,811건 중 **31건**뿐이고, 그중 24건이 `assay_type=A`(약동학)이라
  결합·기능 필터에 걸린다. 세기도 대부분 pchembl < 6 이다.
- 더 근본적으로 **ChEMBL 활성 자료는 "X가 Y에 작용한다"를 기록하지 "Y가 X를 대사한다"를
  기록하지 않는다.** MIDAZOLAM 의 CYP3A4 "억제" pchembl 7.1~7.3 은 미다졸람이 CYP3A4 의
  표준 기질이라 생긴 측정이다. 이를 공유 표적으로 세면 방향을 뒤집은 주장이 된다.
- 따라서 PK 층은 기질/억제제/유도제 관계를 직접 기록하는 DB 에서 가져온다.

## 주의

`pair_scores.csv` 의 모든 행은 `evidence_type=analyst_inferred`, `line_style=dashed` 이다.
공통 노드 수는 상호작용 **가능성**의 지표이며, 상승독성이 입증됐다는 뜻이 아니다.

## 상위 쌍 (사람 기준, 특정된 표적 공유 순)

| 특정 | 묶음 | 경로 | 계열 | 물질 A | 물질 B | 공유 유전자 |
|---:|---:|---:|---|---|---|---|
| 7 | 16 | 2 | 동일 | DIAZEPAM | FLUNITRAZEPAM | GABRA1;GABRA2;GABRA3;GABRA5;GABRB2;GABRB3;GABRG2 |
| 7 | 0 | 2 | 교차 | DIAZEPAM | ZOLPIDEM | GABRA1;GABRA2;GABRA3;GABRB1;GABRB2;GABRB3;GABRG2 |
| 6 | 16 | 2 | 동일 | ALPRAZOLAM | DIAZEPAM | GABRA1;GABRA2;GABRA3;GABRA5;GABRB2;GABRG2 |
| 6 | 16 | 2 | 동일 | ALPRAZOLAM | FLUNITRAZEPAM | GABRA1;GABRA2;GABRA3;GABRA5;GABRB2;GABRG2 |
| 6 | 16 | 2 | 동일 | DIAZEPAM | TRIAZOLAM | GABRA1;GABRA2;GABRA3;GABRA5;GABRB3;GABRG2 |
| 6 | 16 | 2 | 동일 | FLUNITRAZEPAM | TRIAZOLAM | GABRA1;GABRA2;GABRA3;GABRA5;GABRB3;GABRG2 |
| 6 | 0 | 2 | 교차 | FLUNITRAZEPAM | ZOLPIDEM | GABRA1;GABRA2;GABRA3;GABRB2;GABRB3;GABRG2 |
| 5 | 16 | 2 | 동일 | ALPRAZOLAM | TRIAZOLAM | GABRA1;GABRA2;GABRA3;GABRA5;GABRG2 |
| 5 | 0 | 2 | 교차 | ALPRAZOLAM | ZOLPIDEM | GABRA1;GABRA2;GABRA3;GABRB2;GABRG2 |
| 5 | 0 | 2 | 교차 | TRIAZOLAM | ZOLPIDEM | GABRA1;GABRA2;GABRA3;GABRB3;GABRG2 |
| 3 | 0 | 6 | 동일 | COCAINE | MAZINDOL | SLC6A2;SLC6A3;SLC6A4 |
| 3 | 0 | 6 | 동일 | COCAINE | MDMA | SLC6A2;SLC6A3;SLC6A4 |
| 3 | 0 | 6 | 동일 | FENTANYL | MORPHINE | OPRD1;OPRK1;OPRM1 |
| 3 | 0 | 6 | 동일 | MAZINDOL | MDMA | SLC6A2;SLC6A3;SLC6A4 |
| 2 | 0 | 6 | 동일 | DEXTROPROPOXYPHENE | FENTANYL | OPRK1;OPRM1 |
