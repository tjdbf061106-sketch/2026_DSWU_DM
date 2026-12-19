# 혼합 노출 신경독성 가설 탐색 — 데이터 마이닝 기말 프로젝트

> 덕성여자대학교 / 데이터 마이닝 (2026) 기말 프로젝트 제출 저장소

**물음:** 통제물질 두 가지가 같은 부작용에 함께 관여할 가능성을, 공개 데이터베이스만으로 어디까지 설명할 수 있는가?

**찾은 것:** 가장 위험한 조합은 **공통 표적 세기로는 보이지 않습니다.**

벤조디아제핀과 오피오이드는 표적 단백질을 **하나도** 공유하지 않습니다(벤조 → GABA-A, 오피오이드 → µ/δ/κ). 공통 표적 수로 줄을 세우면 이 조합이 **꼴찌**입니다. 그런데 이 조합에는 FDA 병용 경고가 붙어 있습니다.

> 위험의 크기는 외부 문헌(R5 Domzaridou 2023, 가중 RR 1.45, 95% CI 1.26–1.67)이 보고한 것입니다.
> **이 분석은 조합들의 절대 위험을 비교하지 않았습니다.**

보이게 하려면 층을 더 쌓아야 합니다 — **같은 유해 결과로의 수렴**과 **공통 약동학 유전자**.

> 호흡 유해 결과를 공유하는 사람 물질쌍 **63개 중 48개(76%)** 가
> 표적을 하나도 공유하지 않습니다.

넓은 MeSH 범주(Respiratory Tract Diseases 등 5개)를 전부 빼도 **48쌍 그대로**입니다 ([`s11_sensitivity.csv`](experiment/results/s11_sensitivity.csv)).

```
FENTANYL + MIDAZOLAM    공통 표적 0 · 공통 유해결과 3 · 공통 약동학 유전자 2
```

그래서 이 프로젝트는 **층별 점수를 절대 합치지 않습니다.** 합치면 단위가 다른 것을 섞게 되고, 위험이 서로 상쇄되어 사라집니다.

| | |
|---|---|
| 대상 부작용 | 호흡 억제 (중추신경 억제의 결과) |
| 분석 물질 | INCB 통제물질 373행 → 고유 320개 → **42개** |
| 사용 DB | **직접 조회 7종**: ChEMBL · UniProt · Reactome · CTD · ClinPGx · STRING · ClinicalTrials.gov |
| 그 밖의 자료 | AOP-Wiki(조사만 수행, 호흡억제 AOP 없음) · PubChem(수업 제공 대조표의 CID·InChIKey) · PubMed(참고문헌 검증) |
| 네트워크 | 노드 **860** · 간선 **4722** (물질 40 · 단백질 211 · 경로 255 · 변이 293 · 정신질환 28 · 약동학유전자 20 · 호흡유해결과 13) |
| 근거표 | **8,836행** (관측 8,611 · 추론 225) |
| 최종 보고서 | [`report/final_report.docx`](report/final_report.docx) — 영문 15쪽 (Word 실측), 표 18 · 그림 10, Solar Pro 4 작성 |

> **상승작용이 증명된 것이 아닙니다.** 혼합 노출 실험은 하지 않았습니다. 공통 노드 수는 **상호작용 가능성의 지표**이며 가설입니다.

---

## 대상 부작용을 데이터에서 정한 이유

AOP-Wiki의 598개 AOP 중 호흡 관련 부작용은 1개뿐이고, **아편유사제에서 호흡 억제로 가는 AOP는 없습니다.** `KE 1425 Mu Opioid Receptor Agonism`이 속한 AOP 233/234의 최종 결과는 **Analgesia(진통)** — 치료 효과입니다. AOP 10은 시작 사건이 GABA-A 전도도 **감소**(→경련)라 이 물질군과 방향이 반대입니다.

따라서 AOP-Wiki ID를 쓰지 않고 데이터에서 정했습니다. **두 개의 서로 다른 시작 사건이 같은 결과로 수렴**합니다.

| 시작 사건 | 물질 수 | ChEMBL action_type |
|---|---:|---|
| GABA-A 양성 알로스테릭 조절 | 20 | 19개가 `POSITIVE ALLOSTERIC MODULATOR`, meprobamate만 `AGONIST` |
| 뮤-오피오이드 수용체 작용 | 5 | `AGONIST` |

방향이 모두 억제 강화 쪽이라 상쇄되는 쌍이 없습니다. 근거는 [`docs/analysis_decisions.md`](docs/analysis_decisions.md) A2.

**AOP-Wiki에 해당 AOP가 없다는 사실 자체가 결과입니다.** 조사 기록은 [`docs/ao_candidate_survey.md`](docs/ao_candidate_survey.md)에 남겼고, 근거 출처로는 인용하지 않았습니다.

---

## 분석 설계

```mermaid
flowchart TB
    accTitle: 혼합독성 가설 탐색 파이프라인
    accDescr: 물질 리스트와 부작용(AO)에서 양방향으로 데이터를 수집해 식별자로 연결하고, 공통 노드 연결 수로 물질 조합을 평가해 Solar Pro 4 보고서로 끝나는 흐름입니다.

    chem_list([📥 화학물질 리스트]) --> chem_collect[⚙️ 물질 중심 수집<br/>동의어·ID·assay·표적]
    ao_pick([📥 부작용 AO 선정]) --> aop_walk[⚙️ AOP 역추적<br/>KE·KER·AOP network]

    chem_collect --> id_map[🔗 식별자 정규화<br/>CID·ChEMBL·UniProt·Gene·Pathway]
    aop_walk --> id_map
    id_map --> evidence[(💾 근거표 1행 = 1주장<br/>data/ · experiment/)]

    evidence --> network[📊 네트워크 구성<br/>공통 노드 연결 수]
    network --> combo{🔍 후보 조합의<br/>지지·반례 검토}
    combo -->|지지됨| rank[📋 후보 조합 순위와 근거]
    combo -->|근거 부족| gap[⚠️ 결측·반례 기록]
    gap --> rank

    rank --> bonus[🧩 추가 분석<br/>정신질환 연관·개인별 차이]
    bonus --> figs[📈 matplotlib 그림·표]
    figs --> solar[🧠 Solar Pro 4 보고서 작성<br/>skill/ 지침 기반]
    solar --> check{🔍 근거 추적 가능?}
    check -->|가능| final([✅ 영문 보고서 20쪽 이하])
    check -->|불가| fixskill[⚠️ 보고서가 아니라<br/>skill/ 을 고쳐 재생성]
    fixskill --> solar

    classDef process fill:#dbeafe,stroke:#2563eb,stroke-width:2px,color:#1e3a5f
    classDef decision fill:#fef9c3,stroke:#ca8a04,stroke-width:2px,color:#713f12
    classDef storage fill:#ede9fe,stroke:#7c3aed,stroke-width:2px,color:#3b0764
    classDef success fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#14532d
    classDef danger fill:#fee2e2,stroke:#dc2626,stroke-width:2px,color:#7f1d1d

    class chem_collect,aop_walk,id_map,network,rank,bonus,figs,solar process
    class combo,check decision
    class evidence storage
    class chem_list,ao_pick,final success
    class gap,fixskill danger
```

모든 단계를 반드시 수행할 필요는 없습니다. 선택하지 않은 단계, 실패한 연결, 고친 실수도 `experiment/attempt_log.md`와 보고서에 남겼습니다.

---

## 제출 구조

| 경로 | 제출 역할 | 내용 |
|---|---|---|
| [`data/`](data/README.md) | DB에서 추출한 자료와 출처 기록 | 원시 파일 18개(CSV 17 + 교차표 1), 매니페스트 18행, 물질 42개, 문헌 12편 |
| [`experiment/`](experiment/README.md) | 연결·네트워크 분석과 시행착오 | 분석 코드 11개, 결과표 21개, 그림 11장, 시도 기록 134항목 |
| [`skill/`](skill/SKILL.md) | Solar Pro 4가 읽는 지침·규칙·점검 코드 | 지침 3개, 근거 지도, 자동 점검 2개 |
| [`report/`](report/README.md) | 최종 영문 보고서 | `final_report.docx` — 15쪽 (Word 실측) + 생성 코드·기록 |
| [`docs/`](docs/project_requirements.md) | 요구사항, 판단 근거, 규격, 재현 시험 | 9개 문서 |
| [`scripts/`](scripts/README.md) | DB 수집 스크립트 (`data/`를 만드는 코드) | 수집 9개(`01`~`09`) + Solar 클라이언트 + 저장소 점검 |
| [`configs/`](configs/README.md) | 확정 설정 | `project.local.yaml` (대상 AO·필터 기준·시드) |

## 채점 기준과 확인 위치

| 항목 | 배점 | 어디서 확인하나 | 이 저장소의 답 |
|---|---:|---|---|
| DB 활용 다양성 | 20 | [`data/sources_manifest.csv`](data/sources_manifest.csv) | DB 7종. 각 행에 **어떤 질문에 답했는지**(`question_en`)와 레코드 수·해시 기록 |
| DB 간 연결 | 20 | [`experiment/results/evidence_table.csv`](experiment/results/evidence_table.csv) | 1행 = 1주장, 22열. 단계별 손실은 [`mapping_audit.csv`](experiment/results/mapping_audit.csv) 9단계 |
| 시각화 | 20 | [`experiment/figures/`](experiment/figures/) | matplotlib 11장(보고서 수록 10장). 전부 **재실행 시 바이트 동일** |
| 스킬 재현성 | 20 | [`skill/`](skill/), [`docs/reproduction_test.md`](docs/reproduction_test.md) | 깨끗한 클론에서 재실행해 대조한 기록. 보고서 문장은 사람이 고치지 않음 |
| 추가 점수 | 20 | 보고서 §7·§8·§9 | 정신질환 338간선·28질환, 개인차 주석 234행·유전자 79개 |

동점이면 **더 짧은 보고서**가 유리하므로 20쪽을 채우지 않았습니다 — 15쪽(Word 실측).

## 보고서 필수 내용이 있는 곳

| # | 필수 내용 | 보고서 | 근거 파일 |
|---:|---|---|---|
| 1 | 추출한 정보 설명 | §2 | `data/sources_manifest.csv` |
| 2 | 데이터 연결 방법 | §3 + Figure 1 (`fig6_link_map.png`) | `experiment/results/mapping_audit.csv` |
| 3 | 최종 조합과 그 이유 | §4 | `experiment/results/pair_scores.csv` |
| 4 | DB 밖 논문·기관 자료 | §12 (본문 전반에서 인용) | `data/literature_refs.csv` (12편, 저자·연도·DOI) |
| 5 | 시도·실수·개선 | §10 | `experiment/attempt_log.md` |

---

## 그림

| 그림 | 무엇을 보여주나 |
|---|---|
| `fig1_target_network.png` | 물질–단백질 연결. **전체가 하나로 이어지며 다리는 CYP 효소.** CYP3A4가 Midazolam과 Codeine·Oxycodone 사이에 놓임 |
| `fig2_pair_heatmap.png` | 물질쌍 공통 표적 수. 계열 블록이 뚜렷하고, 비벤조인 **Zolpidem이 벤조 블록과 같은 패턴** |
| `fig3_evidence_counts.png` | 물질별 근거량(로그 축). Diazepam 1,347 vs Phentermine 1 — **자료가 매우 치우쳐 있음** |
| `fig4_psychiatric.png` | 물질 × 정신질환 행렬. 칸을 계열 색으로 칠해 계열별 양상이 보인다. `therapeutic` 117행 제외 |
| `fig5_pharmacogenomics.png` | 약물유전체 주석을 근거 수준별로 쌓은 막대 |
| `fig6_link_map.png` | **연결 지도.** 어떤 DB가 어떤 식별자로 무엇을 이었는지. 경로→유해결과 간선이 **없다**는 사실을 붉은 점선으로 표시 |
| `fig8_string_network.png` | **STRING 연관 네트워크.** 계열 안은 빽빽하고 사이는 비었다. 계열을 가로지르는 선은 전부 점선(text mining 단독) |
| `fig9_two_sources.png` | **CTD vs 등록부.** 같은 정신질환을 서로 다른 질문으로 기록하는 두 자료를 나란히 |
| `fig7_two_directions.png` | **왼쪽**: 유해 결과에서 거슬러 올라간 결과 — 단백질 19개가 전부 한 계열에만 닿는다. **오른쪽**: 정량 자료가 비어 있는 곳과 그 이유(`1*`·`ID?`) |

---

## 보고서를 다시 만들려는 분께 — 모델과 설정

**추측하지 마세요. 명시해 두었습니다.** 값은 한 파일에만 있고
`report/build_report.py` 가 그 파일을 읽습니다.

**[`configs/model_settings.json`](configs/model_settings.json)**

| 항목 | 값 |
|---|---|
| 모델 | **`solar-pro4`** |
| `reasoning_effort` | **`minimal`** (측정해서 정함 — 아래) |
| `max_tokens` | **8192** |
| `temperature` | **0.0** |

게이트웨이가 보고하는 `solar-pro4` 의 한계는 context **512,000** ·
최대 출력 **131,072** 입니다. 이 값도 생성할 때마다 받아서
`report/generation_run.json` 의 `gateway_model_info` 에 기록합니다.

> **추론 토큰은 `max_tokens` 예산에서 빠집니다.** 수준만 올리고 예산을
> 그대로 두면 본문이 **0자**로 돌아옵니다. 이 저장소는 수준을 올리면
> 예산을 자동으로 올립니다.
>
> ```bash
> SOLAR_REASONING_EFFORT=max python report/build_report.py
> #   -> max_tokens 8192 -> 65536 자동 상향
> ```

`minimal` 로 정한 근거는 추측이 아니라 측정입니다. 가장 긴 프롬프트
(4장, 22,651자)로 수준별 4회씩 돌려 필수 요소 충족률을 셌습니다.

| 설정 | 필수 요소 충족 | 시간 | 본문 |
|---|---|---|---|
| `minimal` · 4096 | **3/4** | 5~8초 | 5,491~6,043자 |
| `low`·`high`·`max` · 4096 | **0/4** | 15~17초 | **0자** |
| `high` · 16384 | 2/4 | 32~40초 | 0~5,410자 |
| `max` · 32768 | 통과 | 29초 | 4,638자 |

전체 재생성으로도 확인했습니다. 두 모델을 세 수준으로 돌려 제출본과
구성을 대조했습니다.

| | 제출본 | Mini4.5·minimal | Pro4·medium | Pro4·max |
|---|---|---|---|---|
| 절 / 표 / 그림 | 12 / 15 / 8 | 12 / 15 / 8 | 12 / 15 / 8 | 12 / 15 / 8 |
| 핵심 수치 19개 | — | 19/19 | 19/19 | 19/19 |
| 필수 요소 6종 | 전부 | 전부 | 전부 | 전부 |
| 글자 수 | 34,091 | 32,274 | 31,384 | 33,533 |
| 합계 토큰 | 약 30,000 | — | 217,548 | 222,046 |

**어떤 설정으로 돌려도 구성은 같습니다.** 다만 추론을 켜면 토큰이 7배
들고, `max` 는 예산이 모자라면 실패합니다. 실패 방식은 모델마다 다릅니다
— Mini 4.5 는 본문이 **0자**로 오고(finish=`stop`), Pro 4 는 **잘립니다**
(finish=`length`). Pro 4 가 `max`·32768 에서 11장을 잘아먹었을 때
40,895 토큰이 결과 없이 사라졌습니다. 그래서 `max` 의 최소 예산을
65,536 으로 잡습니다.

대조는 한 줄로 돌릴 수 있습니다.

```bash
python skill/evidence-report/scripts/compare_reports.py 제출본.md 재현본.md
```

### 문장이 같은지로 재현을 판단하지 마세요

**이 게이트웨이는 `temperature=0` 에서도 결정적이지 않습니다.** 같은
프롬프트를 두 번 보내면 다른 글이 옵니다(5,447자 vs 5,629자, 82자째부터
분기). **보고서 구성으로 대조하세요** — 절 13개, 표 15개, 그림 8개,
필수 내용 5가지, 핵심 수치. 점검 코드가 그 기준을 자동으로 봅니다.

근거표·네트워크·그림은 **코드가** 만들므로 바이트 단위로 동일하게
재현됩니다. 모델이 쓰는 것은 보고서 문장뿐입니다.

측정 과정과 수치는 [`docs/reproduction_test.md`](docs/reproduction_test.md) 10차.

---

## 재현 실행

```bash
git clone https://github.com/tjdbf061106-sketch/2026_DSWU_DM.git
cd 2026_DSWU_DM
python -m venv .venv && .venv\Scripts\pip install -r requirements.txt

# 분석 (오프라인. data/raw/ 가 커밋돼 있어 외부 DB 를 호출하지 않는다)
python experiment/build_network.py        # 노드·간선·물질쌍 점수
python experiment/build_evidence_table.py # 근거표
python experiment/build_s10_analysis.py   # 정신질환 · 개인차
python experiment/build_link_map.py       # 연결 지도 · 민감도 분석
python experiment/build_endpoint_first.py # endpoint-first · 수록 상태
python experiment/build_string_analysis.py # STRING 교차 검증
python experiment/build_ctgov_analysis.py  # 등록부 x CTD 대조
python experiment/make_figures.py         # 그림 3장 (fig1·2·3)
python experiment/build_run_metadata.py   # 실행 기록

# 점검
python scripts/check_repo.py
python skill/evidence-report/scripts/check_provenance.py
python skill/evidence-report/scripts/check_report_length.py
```

**보고서 재생성**은 `BAZE_API_KEY`를 `.env`에 넣고 `python report/build_report.py`. 절차와 생성 이력은 [`report/generation_log.md`](report/generation_log.md).

### 재현 범위 — 검증된 것과 아닌 것

**수집 단계**(`scripts/01`~`09`)는 외부 DB를 호출하므로 위 재현 절차에 **들어 있지 않습니다.** 수집 결과 17개 파일이 `data/raw/`에 `_20261215` 스냅샷으로 커밋돼 있고, 분석은 그 파일만 읽습니다. 수집 날짜와 실행 날짜는 [`configs/data_snapshot.json`](configs/data_snapshot.json)에서 분리돼 있어 아무 날에 돌려도 같은 입력을 씁니다.

| 범위 | 상태 | 근거 |
|---|---|---|
| 커밋된 스냅샷으로 분석 9개 재실행 | **검증됨** — 깨끗한 클론·새 가상환경에서 수정 없이 실행, 산출물 30개 중 29개 바이트 동일 | [`docs/reproduction_test.md`](docs/reproduction_test.md) 9차 |
| 그림 9장 재생성 | **검증됨** — 전부 바이트 동일 | 같은 기록 |
| Solar Pro 4 보고서 재생성 | **검증됨** — 핵심 수치 18개 일치, 15쪽 유지. 표현만 다름 | 같은 기록 |
| 외부 AI의 독립 재현 | **검증됨** — 관여하지 않은 모델이 GitHub 링크만으로 수행 | 같은 기록 8차 |
| `scripts/01`~`09` 재실행(원시 자료 재수집) | **미검증** — 외부 DB를 다시 호출하는 일이라 수행하지 않음 | — |
| `--new-snapshot`으로 새 스냅샷 생성 | **미검증** — 코드 경로만 있고 실행하지 않음 | — |
| Windows 외 운영체제 | **미검증** — Windows 11에서만 확인 | — |

바이트가 달랐던 1개는 `run_metadata.json`이고, 80개 필드 중 두 개(`git_commit`, `attempt_log_entries`)만 다릅니다. 둘 다 기록 시점 값이고 분석 결과가 아닙니다.

---

## 표적을 공유하지 않는다 ≠ 무관하다

핵심 발견에 대한 가장 자연스러운 반론을 **STRING**으로 직접 시험했습니다
(교안 W9-2 조건 그대로: Homo sapiens 고정 · full network · 최소 점수 0.700 ·
추가 노드 없음 · 채널 점수 전부 저장 · physical 별도).

| 간선 | 수 | 무엇이 받치는가 |
|---|---:|---|
| 벤조 표적끼리 | 28 | — |
| 오피오이드끼리 | 1 | 실험 0.806 · 큐레이션 0.900 |
| **계열을 가로지름** | **4** | **전부 text mining 단독. 실험 0 · 큐레이션 0** |
| GABA-A ↔ 오피오이드 수용체 | **0** | 0.700에서 간선 없음 |

계열을 잇는 4개는 **physical subnetwork에서 전부 사라집니다.**
text mining은 "논문에서 같이 언급되었다"는 뜻입니다. 남용 약물은 함께
연구되므로 동시 언급은 당연하고, 그걸 기전 근거로 읽으면 순환 논증이 됩니다.

> 한계: 0.700에서 간선이 없다는 것은 '무관하다'가 아니라 '고신뢰 연관이
> 기록되지 않았다'입니다. STRING 간선은 연관이지 결합이 아닙니다.
> OPRK1은 STRING ID로 해석되지 않아(별칭 4종 시도) 네트워크에서 빠졌습니다 —
> 검색의 결과이지 생물학의 결과가 아닙니다.

## 정신질환은 두 자료로 본다

파이프라인 12쪽이 요구한 조합입니다.

| 자료 | 무엇을 기록하는가 |
|---|---|
| CTD | 논문에 보고된 화학물질–질환 연관 (marker/mechanism만 사용) |
| **ClinicalTrials.gov** | 스폰서가 사람 대상으로 **무엇을 연구하기로 등록했는가** |

**등록 조건은 유해 근거가 아닙니다.** 조건이 '조현병'이라고 해서 약이
조현병을 일으킨다는 뜻이 아닙니다 — 그 약이 시험 대상 치료제이거나, 그
환자군을 모집한 연구일 수 있습니다. 암페타민의 ADHD가 정확히 그 경우입니다.

CTD 정신질환 용어가 등록 연구에서도 다뤄지는 물질은 **17개**입니다.

> 교안 W13-1이 경고한 것을 숫자로: 받은 완료 연구 3,694건 중
> **2,499건(68%)이 결과를 게시하지 않았습니다.** 완료와 결과 게시는 다른
> 항목이고, 완료만으로는 어느 방향으로도 효과를 말할 수 없습니다.

## 두 방향으로 찾았다

W8-2 교안은 한 방향만 보지 말라고 합니다.

| 방향 | 출발점 | 결과 |
|---|---|---|
| Chemical-first | INCB 물질 42개 | 물질 → 표적 → 경로, 물질 → 질환·약동학 유전자 |
| **Endpoint-first** | 호흡 유해 결과 | 그 결과가 기록된 물질 13개 → 그들이 닿는 단백질 19개 |

**두 방향이 같은 결론에 도달합니다.** 유해 결과에서 거슬러 올라가면 단백질
19개가 **전부 한 계열에만** 닿습니다 — OPRM1은 오피오이드 4개, GABA-A 소단위는
벤조 2개씩. 계열을 가로지르는 단백질이 하나도 없습니다
([`s12_endpoint_first_genes.csv`](experiment/results/s12_endpoint_first_genes.csv)).

> 한계: 이미 모은 42물질 안에서 방향을 뒤집은 것입니다. CTD에 질환으로 새로
> 질의하지 않았으므로 42물질 밖은 나올 수 없습니다.

## '없음'은 한 가지가 아니다

W4-2 교안의 구분을 따릅니다 ([`s12_data_coverage.csv`](experiment/results/s12_data_coverage.csv)).

| 표시 | 뜻 | 물질 수 |
|---|---|---:|
| `ok` | 수치 활성값이 기록됨 | 29 |
| `1*` | 기록은 있으나 기준을 넘는 수치가 없음 | **11** |
| `ID?` | 식별자·검색이 해결되지 않음 | 2 |

**`1*` 11개가 거의 전부 바르비투르산염과 구형 진정제입니다.** 이들이 GABA-A에
작용하지 않아서가 아니라 ChEMBL에 역가 자료가 없어서입니다. 즉 **정량
네트워크의 GABA-A 쪽은 사실상 벤조디아제핀만 대표합니다.** 결론을 읽을 때
반드시 감안해야 합니다.

## 결과 해석의 전제

- 공통 노드를 공유한다는 사실은 **상호작용 가능성의 근거**이지 상승작용의 증명이 아닙니다.
- 혼합 실험 데이터가 없으므로 **잠재적 혼합독성 가설**로만 표기합니다.
- 층별 점수(표적·유해결과·약동학)를 **합치지 않습니다.** 합치면 서로 다른 종류의 위험이 상쇄되어 사라집니다.
- 같은 논문을 인용한 DB 두 곳은 독립 근거 두 건이 아닙니다.
- 관측(DB 기록)과 추론(분석자 제안)을 표와 그림에서 구분합니다. `relation = proposed_link` 225행만 추론입니다.
- **경로(pathway)는 유해 결과에 닿지 않습니다.** 물질 노드에서 네 갈래가 갈라질 뿐 하나의 연속된 인과 사슬이 아닙니다([`fig6`](experiment/figures/fig6_link_map.png)).
- 약동학 유전자를 공유한다는 것은 **주석을 공유**한다는 뜻이지 약동학적 간섭을 관측한 것이 아닙니다.
- 정신질환·변이는 네트워크 노드이지만 호흡 유해 결과와 **다른 열에 따로** 셉니다.
- ClinPGx 주석 **234행은 고유 약물–유전자 연관 117개**입니다. 같은 연관이 표현형
  범주마다 행을 가집니다(CODEINE × CYP2D6는 3행이지만 연관은 하나). 근거를 셀 때는
  연관 수를 씁니다.
- 결합만 측정된 관계는 `binds`로 두고 `inhibits`로 승격하지 않습니다.
- CTD의 연관 수는 **얼마나 연구되었는지**를 반영하지 얼마나 위험한지를 반영하지 않습니다.

## 알려진 한계

- AOP-Wiki에 이 부작용에 해당하는 AOP가 없어 근거로 쓰지 못했습니다.
- ChEMBL은 약동학 층을 지탱하지 못합니다 — "X가 Y에 작용한다"를 기록할 뿐 "Y가 X를 대사한다"를 기록하지 않습니다. ClinPGx·CTD로 대체했습니다.
- ClinPGx 주석 대부분이 Level 3(낮음)입니다. 결론은 여기에 기대지 않습니다.
- `ETHINAMATE` (CHEMBL1576)는 ChEMBL 장애 때 수집하지 못했습니다.
- 원시 자료를 처음부터 다시 수집하는 경로(`scripts/01`~`09` 재실행, `--new-snapshot`)는 외부 DB를 다시 호출하는 일이라 수행하지 않았습니다. Windows 외 운영체제에서도 확인하지 않았습니다.

## 보안

API 키·토큰은 커밋하지 않습니다. `.env`만 사용하며 `.gitignore`에 있습니다. `scripts/check_repo.py`가 매 실행 시 비밀값 유출을 점검합니다.

수업 제공 자료(작업지침서, 파이프라인 PDF, 제출 예시)는 재배포하지 않기 위해 저장소에 올리지 않았습니다.

## 참고 문서

- [`docs/analysis_decisions.md`](docs/analysis_decisions.md) — 대상 AO·종 선택의 근거
- [`docs/evidence_table_spec.md`](docs/evidence_table_spec.md) — 근거표 22열 정의
- [`docs/reproduction_test.md`](docs/reproduction_test.md) — 재현 시험 절차와 결과
- [`docs/references.md`](docs/references.md) — 외부 문헌 12편
- [`docs/ao_candidate_survey.md`](docs/ao_candidate_survey.md) — AO 후보 조사
- [`docs/project_requirements.md`](docs/project_requirements.md) — 과제 요구사항
- [`experiment/attempt_log.md`](experiment/attempt_log.md) — 시도·실수·개선 61항목
