# 분석 설계 결정 (A2·A3 확정)

확정일: 2026-12-15 · 근거: `data/raw/chembl_activities_20261215.csv` (1,811건), `data/raw/chembl_mechanisms_20261215.csv` (37건)

후보를 비교해서 고른 것이 아니라, **수집한 데이터가 무엇을 지지하는지 보고** 정했습니다.
아래 숫자는 모두 재현 가능합니다.

---

## A2 결정 — 대상 AO: **호흡 억제 (Respiratory depression), 중추신경 억제의 결과로서**

### 왜 이것인가

ChEMBL 작용기전 기록(큐레이터가 확정한 것)을 세어 보면 **서로 다른 두 개의 분자 개시 사건이 하나의 결과로 수렴**합니다.

| 개시 사건 (MIE) | 물질 수 | 계열 | 작용 방향 (`action_type`) |
|---|---:|---|---|
| **GABA-A 수용체 양성 알로스테릭 조절** | **20** | 벤조디아제핀 13, 바르비투르 2, 기타 진정제 4, (meprobamate는 agonist) | `POSITIVE ALLOSTERIC MODULATOR` — 전원 같은 방향 |
| **µ-오피오이드 수용체 작용** | **5** | 오피오이드 (fentanyl, oxycodone 확정 / morphine, codeine, dextropropoxyphene 활성자료) | `AGONIST` |

둘 다 뇌간의 호흡 구동을 억제합니다. 경로는 다르지만 결과가 같습니다.
이것이 이 프로젝트가 찾으라는 **공통 노드 구조**이며, 모두가 수용체 하나를 공유하는 것보다 분석할 가치가 큽니다.

### 방향이 일치하는지 확인했다

지침서가 경고하는 함정입니다. 20개 물질이 전부 `POSITIVE ALLOSTERIC MODULATOR` 또는 `AGONIST` 로,
**같은 방향(억제 강화)** 입니다. 서로 상쇄하는 조합이 섞여 있지 않습니다.

> 참고 — 수업 예시 AOP 10 은 쓰지 않습니다. AOP 10 의 MIE 는 GABA-A 전도도 **감소**(→ 발작)인데,
> 우리 물질은 전원 GABA-A 를 **강화**합니다. 방향이 반대라 연결하면 틀린 주장이 됩니다.
> 이 판단 근거는 [`ao_candidate_survey.md`](ao_candidate_survey.md) 와 `experiment/attempt_log.md` 9번에 있습니다.

### AOP-Wiki 를 중심 뼈대로 쓰지 않는 이유 (그리고 그것 자체가 결과다)

AOP-Wiki 598개 AOP 전수 조사 결과, **호흡 관련 AO 는 1개뿐이고 오피오이드→호흡억제 AOP 는 존재하지 않습니다.**
`KE 1425 Mu Opioid Receptor Agonism` 이 있지만 그것이 속한 AOP 233/234 의 AO 는 **Analgesia(진통)** — 치료 목표이지 유해 결과가 아닙니다.

임상적으로 잘 문서화된 (미국 FDA 가 병용 경고를 붙인) 조합인데 AOP 가 없다는 것은
**AOP-Wiki 의 공백**이며, 보고서에 결과로 기록합니다. "없음"도 근거입니다.

따라서 뼈대는 **물질 → 표적 단백질 → UniProt → 유전자 → 경로** 로 두고,
AOP-Wiki 는 들어맞는 구간에서만 보조로 씁니다.

### 대조군을 함께 둔다

자극제 7종(cocaine, amfetamine, dexamfetamine, methylphenidate, mazindol, MDMA, pemoline)은
DAT/NET/SERT 를 공유하지만 **위 AO 로 수렴하지 않습니다.**
"공통 노드가 있다고 해서 같은 결과로 가는 것은 아니다" 를 보이는 **특이성 대조**로 씁니다.

### 간섭 층 — 표적 공유가 아닌 다른 종류의 연결

| 유형 | 내용 | 해당 물질 |
|---|---|---|
| 약동학(PK) | CYP3A4 를 공유 | carisoprodol, midazolam, pentobarbital, zolpidem |
| 약동학(PK) | ABCB1 수송체를 공유 | fentanyl, midazolam |

이것은 "같은 표적에 붙는다"가 아니라 **"한쪽이 다른 쪽의 제거를 방해한다"** 는 다른 종류의 간선입니다.
네트워크에서 간선 종류를 구분해 표시합니다 (지침서 4.4 의 "약물대사 관련 유전자와 신경계 표적을 함께 고려").

---

## A3 결정 — 종(species): **사람 우선, 설치류는 보조 근거로 분리 기록**

수집된 1,811건의 종 분포:

| 종 | 건수 | 비율 |
|---|---:|---:|
| Homo sapiens | 796 | 44.0% |
| Rattus norvegicus | 626 | 34.6% |
| (기록 없음) | 163 | 9.0% |
| Cavia porcellus | 110 | 6.1% |
| Mus musculus | 78 | 4.3% |
| 기타 | 38 | 2.1% |

- **주 분석은 `Homo sapiens` 만** 사용합니다 (796건이면 충분).
- 설치류 근거는 버리지 않고 `species` 열에 남겨 **보조 근거**로 표시합니다.
- **종이 다른 근거를 같은 노드로 합치지 않습니다.** 합칠 경우 근거표에 명시하고 사유를 적습니다.
- 종 기록이 없는 163건은 `species=unknown` 으로 두고 주 분석에서 제외합니다.

---

## 활성 자료 필터 — 가짜 연결을 거르는 기준

### 왜 필요한가 (실제로 걸린 사례)

필터 없이 공통 표적을 세면 **벤조디아제핀 9종이 κ-오피오이드 수용체를 "공유"** 한다고 나옵니다.
근거를 열어 보면 전부 한 건의 광범위 스크리닝에서 나온 **AC50 1.2–20 µM** 의 약한 비특이 결합입니다.

```
DIAZEPAM       pchembl=5.65  AC50=2242.9 nM   Binding affinity towards human OPRK1 ...
ALPRAZOLAM     pchembl=5.13  AC50=7485.0 nM   Binding affinity towards human OPRK1 ...
HALAZEPAM      pchembl=4.70  AC50=20000.0 nM  Binding affinity towards human OPRK1 ...
```

이대로 두면 "벤조디아제핀과 오피오이드가 수용체를 공유한다"는 **틀린 결론**이 나옵니다.

### 적용 기준

| 조건 | 값 | 이유 |
|---|---|---|
| `pchembl_value` | **≥ 6** | = 1 µM 이하. 약리학적으로 의미 있는 결합 세기의 통상 기준 |
| `assay_type` | **B(결합) 또는 F(기능)** | A(흡수·분포·대사), T(독성)는 표적 결합이 아님 (혈청 알부민 결합 등) |
| 표적명 | 아래 제외 목록 | 표적이 아닌 값이 표적명 칸에 들어있음 |

제외한 표적명과 그 정체:

| 값 | 건수 | 실제로 무엇인가 |
|---|---:|---|
| `Unchecked` | 162 | ChEMBL 이 표적을 **배정하지 않은** 항목(`CHEMBL612545`). 복구 불가 — 아래 보충 참조 |
| `Rattus norvegicus` | 39 | 종 이름이 표적명 칸에 들어옴. 동물 개체 수준 측정 |
| `Prelamin-A/C` | 10 | PubChem qHTS 대량 스크리닝 산물. 약리 표적 아님 |
| `Albumin` | 4 | 혈청 단백 결합 측정 (PAMPA). 표적 아님 |
| `15-hydroxyprostaglandin dehydrogenase` | 3 | qHTS 스크리닝 산물 |

### 필터의 효과

| 단계 | 활성 | 물질 | 표적 | 3종 이상 공유 표적 |
|---|---:|---:|---:|---:|
| 필터 없음 | 1,574 | 37 | 129 | 29 |
| 결합·기능 assay 만 | 1,536 | 37 | 122 | 28 |
| **+ pchembl ≥ 6 (채택)** | **1,221** | **30** | **59** | **21** |
| + pchembl ≥ 7 | 667 | 22 | 44 | 16 |

7 이상은 너무 엄격해 물질 8개를 더 잃어 채택하지 않았습니다.

### 필터에서 떨어진 물질을 버리지 않는다

필터를 통과 못 한 12개 중 **8개는 작용기전 기록이 있어 표적 노드가 생깁니다**:
AMOBARBITAL, BUTALBITAL, GLUTETHIMIDE, MEPROBAMATE, METHAQUALONE, METHYPRYLON, PENTOBARBITAL, PHENTERMINE.

- **결합 세기 비교**에는 쓰지 않습니다 (측정값이 없으므로).
- **"어디에 작용하는가"** 에는 씁니다.
- 근거표에서 `evidence_type` 으로 구분합니다: `db_recorded_quantitative` vs `db_recorded_qualitative`.

---

## 남은 작업

| 할 일 | 이유 |
|---|---|
| ~~`Unchecked` 162건 복구~~ | **불가로 판명.** 아래 보충 참조 |
| ~~ChEMBL 표적 → UniProt 매핑~~ | ✅ **완료.** API 우회 경로로 해결 (아래 보충) |
| ETHINAMATE (CHEMBL1576) 재시도 | ChEMBL API 장애로 수집 실패. 42개 중 1개 |
| AO 쪽 근거 수집 | AOP-Wiki 공백이므로 CTD·SIDER·ClinicalTrials.gov 로 호흡 억제 근거 확보 |

---

## 보충 (2026-12-15 추가) — 앞의 판단 두 가지를 데이터로 수정했다

### 1. `Unchecked` 162건은 복구할 수 없다

처음에 "표적명만 비어 있고 실제로는 GABA-A 측정이므로 `target_chembl_id` 로 복구하겠다"고 적었으나 **틀렸습니다.**
162건 전부의 `target_chembl_id` 가 `CHEMBL612545` 이고, 이것은 ChEMBL 이 **표적을 배정하지 않은 상태 자체**를 가리키는 ID입니다.
복구할 대상이 없습니다.

`assay_description` 에는 "rat GABA-A receptor alpha-5/beta-2/gamma-2 ... HEK293" 이라고 쓰여 있지만,
그 문장을 읽고 GABA-A 라고 판단하는 것은 **분석자의 해석**이지 DB 기록이 아닙니다.
지침서의 `관측 vs 추론` 구분에 따라 `db_recorded` 로 쓸 수 없으므로 주 분석에서 제외합니다.

### 2. 표적 제외 기준을 이름 목록에서 UniProt 매핑 유무로 바꿨다

처음에는 `Unchecked`, `Albumin`, `Rattus norvegicus` 같은 **이름을 손으로 나열해** 걸렀습니다.
UniProt 매핑을 붙여 보니 매핑되지 않는 표적 15개가 정확히 그 부류였습니다:

```
DG-75 · Saccharomyces cerevisiae · Cavia porcellus · Oryctolagus cuniculus
Mus musculus · Rattus norvegicus · Monoclonal antibody (mAb) 2E2 · Unchecked
ADMET · Xenopus laevis · Bos taurus · Aorta · Lymphoblastoid cell · HEK293 · Monkey
```

전부 종·세포주·조직·미배정 항목이며 **단백질이 아닙니다.**
따라서 기준을 **"UniProt 매핑이 없으면 단백질 노드로 쓰지 않는다"** 로 바꿨습니다.
손으로 만든 목록보다 낫습니다. 관리할 필요가 없고, 제외 사유가 데이터에 있으며, 새 물질을 추가해도 그대로 작동합니다.
제외된 항목은 버리지 않고 `chembl_targets_*.csv` 에 `is_protein=no` 와 사유를 적어 남깁니다.

### 3. ChEMBL `/target` API 장애를 FTP 매핑 파일로 우회했다

2026-12-15 현재 `https://www.ebi.ac.uk/chembl/api/data/target/...` 이 70초 지연 후 HTTP 500 을 반환합니다
(같은 시각 `molecule` 과 `status` 는 200). 복구를 기다리는 대신 EBI 가 제공하는
`chembl_uniprot_mapping.txt` (chembl_37, 2026-05-01) 를 썼습니다.

- 같은 기관의 같은 데이터이고 **3.8초에 179개 중 164개(92%)** 를 해결
- 단백질 복합체가 소단위로 풀려 있어 오히려 유리함:
  `GABA-A receptor; alpha-1/beta-2/gamma-2` → `GABRA1` + `GABRB2` + `GABRG2`
  복합체를 노드 하나로 두면 **어느 소단위를 공유하는지** 알 수 없다
- API 가 복구돼도 이 경로를 계속 쓴다 (빠르고 버전이 고정돼 재현에 유리)

**버전 불일치 기록:** 활성·기전 자료는 live API(ChEMBL 35)에서, 매핑은 FTP(chembl_37)에서 받았습니다.
표적 ID 는 버전 간 안정적이지만, 재현 시 차이가 날 수 있으므로 매니페스트에 양쪽 버전을 적었습니다.

### 결과

| 산출 | 수 |
|---|---:|
| 표적–단백질 연결 | 320행 |
| 고유 단백질 (UniProt) | 211개 |
| **고유 유전자** | **174개 (사람 99개)** |
| Reactome 경로 ID | 255개 |

Reactome ID 를 UniProt 조회에서 함께 받아, **경로 층 연결에 별도 수집이 필요 없게** 됐습니다.

---

## 보충 2 (2026-12-15) — 가장 중요한 발견: 위험한 조합이 표적 공유로는 보이지 않는다

ClinPGx 수집(39/42 수록, 주석 234행) 후 층을 합치니 다음이 드러났습니다.

### 두 층이 서로 다른 쌍을 가리킨다

| 층 | 자료원 | 상위 쌍 |
|---|---|---|
| 약력학(PD) — 같은 표적에 붙는다 | ChEMBL | DIAZEPAM + ZOLPIDEM (GABA-A 소단위 7개) |
| 약동학(PK) — 제거를 서로 방해한다 | ClinPGx | **ALPRAZOLAM + FENTANYL (CYP3A4)** |

### 핵심

**벤조디아제핀과 오피오이드는 표적을 하나도 공유하지 않습니다.**
벤조는 GABA-A 에, 오피오이드는 µ/δ/κ 수용체에 붙습니다. 겹치는 단백질이 없습니다.
따라서 "공통 노드 수"만 세면 이 쌍의 점수는 **0** 이고 순위 맨 아래에 놓입니다.

그런데 이것이 임상적으로 가장 잘 문서화된 치명적 병용 조합입니다 (미국 FDA 병용 경고 대상).

이 쌍이 보이려면 **두 가지를 더 봐야 합니다**:

1. **결과 수렴** — 경로는 달라도 둘 다 뇌간 호흡 구동을 억제한다 (GABA-A 양성조절 20종 + µ-오피오이드 작용 5종)
2. **약동학 간섭** — ALPRAZOLAM 과 FENTANYL 이 **CYP3A4** 를 공유한다. 한쪽이 다른 쪽의 제거를 늦춘다.
   FENTANYL + MIDAZOLAM, DEXTROPROPOXYPHENE + MIDAZOLAM 은 **CYP3A5** 를 공유한다.

### 보고서에 쓸 내용

> 공통 노드 수를 단일 점수로 합산하면 가장 위험한 조합을 놓친다.
> 공유 표적이 0 이어도 (a) 같은 유해 결과로 수렴하고 (b) 제거 경로를 공유하면 상호작용 가능성이 높다.
> 따라서 `shared_targets` · `shared_genes` · `shared_pathways` · `shared_pk` 를
> **합산하지 않고 따로 보고**한다. 가중치를 정당화할 근거가 없을 뿐 아니라,
> 합산하면 서로 다른 종류의 위험이 상쇄되어 사라진다.

이것이 `pair_scores.csv` 에서 점수를 합치지 않은 이유이고, 단일 순위표를 만들지 않는 이유입니다.

### ClinPGx 수집 결과

| 항목 | 값 |
|---|---|
| 수록 | 39 / 42 (NIMETAZEPAM · AMINEPTINE · METHAQUALONE 미수록) |
| 주석 | 234행 (Efficacy 83 · Toxicity 70 · **Metabolism/PK 37** · Dosage 33 · Other 16) |
| 근거 수준 | Level 1A 3행 · 2A 3행 · 3 208행 · 4 20행 |
| PK 유전자 보유 물질 | 14개 |
| **PK 공유 쌍** | **18쌍 (계열 교차 12쌍)** — ChEMBL 로는 0쌍 |

> 근거 수준이 대부분 Level 3(낮음)입니다. 보고서에 그대로 명시하고,
> Level 1A/2A 인 3+3행을 따로 표시합니다. 수준을 뭉뚱그리면 안 됩니다.

