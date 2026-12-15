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
| `Unchecked` | 162 | 표적명이 비어 있음. **실제로는 GABA-A 수용체 측정** → `target_chembl_id` 로 복구 예정 (아래) |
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
| `Unchecked` 162건을 `target_chembl_id` 로 복구 | 표적명만 비어 있고 실제로는 GABA-A 측정. 버리면 핵심 근거를 잃는다 |
| ChEMBL 표적 → UniProt → 유전자 매핑 | 2026-12-15 현재 ChEMBL 서버 장애(`status.json` 도 HTTP 500). 복구 후 재실행 |
| ETHINAMATE (CHEMBL1576) 재시도 | 같은 장애로 수집 실패 |
| AO 쪽 근거 수집 | AOP-Wiki 공백이므로 CTD·SIDER·ClinicalTrials.gov 로 호흡 억제 근거 확보 |
