# 혼합 노출 신경독성 가설 탐색 — 데이터 마이닝 기말 프로젝트

> 덕성여자대학교 / 데이터 마이닝 (2026) 기말 프로젝트 제출 저장소
>
> **두 물질이 같은 부작용에 관여할 가능성을 어디까지 설명할 수 있을까?**

여러 공개 데이터베이스에서 화학물질 → 표적 → 유전자 → pathway → 주요 사건(KE) → 부작용(AO) 으로 이어지는 연결을 식별자 기준으로 수집하고, **공통 노드에 많이 연결되는 물질 조합**을 혼합 노출 시 상호작용 가능성이 높은 후보로 제시하는 프로젝트입니다. 최종 영문 보고서는 `skill/`의 지침을 읽은 **Solar Pro 4**가 생성합니다.

> ⚠️ **현재 상태: 실행 전 골격 단계.**
> 폴더 구조, 문서, 스킬 초안, 설정 템플릿만 준비되어 있습니다. 아직 DB에서 추출한 레코드나 분석 결과가 없으므로 `data/`·`experiment/`에는 실제 수치가 없습니다. 임의의 값으로 채우지 않습니다.
>
> ⛔ **미확정 필수 입력: 물질군 + 대상 부작용(AO).** 출처 리스트는 INCB 통제물질 대조표(373행)로 확인됐고, 그중 어느 묶음을 어느 AO로 설명할지가 남았습니다. 후보 비교는 [`docs/ao_candidate_survey.md`](docs/ao_candidate_survey.md). 확정 전에는 데이터 수집을 시작하지 않습니다.

---

## 분석 설계

부작용 하나(AO)를 정해 범위를 좁히고, 그 앞 사건을 거슬러 오르는 **AOP 방향**과 물질에서 출발하는 **DB 방향**을 중간 노드에서 만나게 합니다.

```text
물질 A ──▶ 표적 단백질 X ──▶ 유전자 G ──▶ pathway P ──▶ KE ──▶ AO
물질 B ──▶ 표적 단백질 Y ──▶ 유전자 G / pathway P ──┘
                                  ↓
                   공통 노드 연결 수 = 상호작용 후보 지표
```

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

모든 단계를 반드시 수행할 필요는 없습니다. 선택하지 않은 단계, 실패한 연결, 고친 실수도 `experiment/`와 보고서에 남깁니다.

## 제출 구조

| 경로 | 제출 역할 | 현재 상태 |
|---|---|---|
| [`data/`](data/README.md) | 분석에 필요한 만큼만 추출한 DB 자료와 출처 기록 | 템플릿만 있음 |
| [`experiment/`](experiment/README.md) | 연결·네트워크 분석 코드, 결과표, matplotlib 그림, 시행착오 기록 | 비어 있음 |
| [`skill/`](skill/SKILL.md) | Solar Pro 4가 보고서를 쓸 때 읽는 지침·규칙·코드 | 초안 완료 |
| [`report/`](report/README.md) | Solar Pro 4가 생성한 최종 영문 보고서 | 최종 실행 후 추가 |
| [`docs/`](docs/project_requirements.md) | 과제 요구사항, 계획, DB 조사, 근거표 규격 | 초안 완료 |
| [`scripts/`](scripts/README.md) | DB 수집 스크립트(`data/`를 만드는 코드) | 비어 있음 |
| [`configs/`](configs/README.md) | 대상 AO·물질 리스트·경로·시드 설정 | 템플릿만 있음 |

`data/`, `experiment/`, `skill/`, `report/` 는 과제 공지의 필수 폴더입니다.

## 채점 기준과 확인 위치

| 항목 | 배점 | 확인 위치 | 점검 질문 |
|---|---:|---|---|
| DB 활용 다양성 | 20 | `data/sources_manifest.csv`, 보고서 | 어느 DB가 **어떤 질문에** 답했는가 (이름 나열 금지) |
| DB 간 연결 | 20 | `experiment/` 연결표, 보고서 | 식별자·조건·방법을 설명했는가 |
| 시각화 | 20 | `experiment/figures/`, 보고서 | matplotlib 그림·표가 어떤 비교를 보여주는가 |
| 스킬 재현성 | 20 | `skill/`, 재현 보고서 | GitHub 링크만으로 에이전트가 비슷한 보고서를 쓰는가 |
| 추가 점수 | 20 | 분석 파일, 보고서 | 정신질환 연관성, 개인별 부작용 차이 |

동점이면 **더 짧은 보고서**가 유리합니다. 20쪽을 채우려 하지 않습니다.

## 시작 순서

1. [`docs/project_plan.md`](docs/project_plan.md)의 미확정 항목(화학물질 리스트, 대상 AO, 사용할 DB)을 결정합니다.
2. `data/chemical_list.template.csv`를 `data/chemical_list.csv`로 복사해 실제 물질과 식별자를 채웁니다.
3. `configs/project.template.yaml`을 `configs/project.local.yaml`로 복사해 로컬 경로·시드·임계값을 넣습니다. `project.local.yaml`은 커밋하지 않습니다.
4. [`docs/database_survey.md`](docs/database_survey.md)에서 쓸 DB를 고르고, `scripts/`에 수집 스크립트를 작성해 결과를 `data/`에 저장합니다. 추출할 때마다 `data/sources_manifest.csv`에 한 행을 기록합니다.
5. `experiment/`에서 식별자 정규화 → 근거표 작성 → 네트워크 구성 → 후보 조합 평가 → 그림 생성을 수행합니다.
6. `skill/evidence-report/`를 `.agents/skills/evidence-report/`로 복사하고, 저장소 루트에서 에이전트를 열어 스킬을 설치합니다.
7. Solar Pro 4에 [`skill/SKILL.md`](skill/SKILL.md)를 제공해 `report/final_report.docx` 또는 `.pdf`를 생성합니다.
8. 깨끗한 폴더에서 **GitHub 링크만** 에이전트에 전달해 결론이 비슷하게 재현되는지 확인합니다([`docs/reproduction_test.md`](docs/reproduction_test.md)).

## 결과 해석의 전제

- 공통 유전자·pathway·KE를 공유한다는 사실은 **상호작용 가능성의 근거**이지 상승작용의 증명이 아닙니다.
- 혼합 실험 데이터가 없으면 "검증된 상승작용"이 아니라 **잠재적 혼합독성 가설**로 표기합니다.
- 상승·상가·길항 분류는 선택 심화 과제입니다. 기본 지표는 **상호작용의 정도(공통 노드 연결 수)** 입니다.
- 같은 논문을 인용한 DB 두 곳은 독립 실험 두 건이 아닙니다.
- 관측(DB가 기록한 방향성 관계)과 추론(분석자가 제안한 연결)을 그림과 표에서 구분합니다.

## 제출 전 확인

- [ ] 스킬만으로 보고서 필수 내용 5가지가 빠짐없이 나오는가
- [ ] GitHub 링크만으로 비슷한 결론의 보고서가 재현되는가
- [ ] 시도·실수·개선이 보고서에 표 한 장으로 정리되어 있는가
- [ ] 그림·표를 `experiment/`의 코드로 다시 만들 수 있는가
- [ ] 연결마다 식별자·종(species)·측정 조건이 적혀 있는가
- [ ] 관측(실선)과 추론(점선)이 구분되는가
- [ ] 출처 불명 자료·블로그를 쓰지 않았는가
- [ ] 보고서가 영문이고 20쪽 이하인가
- [ ] 상호작용 판단 기준(공통 노드)을 설명했는가
- [ ] 정신질환·개인차 분석을 시도했는가

## 보안 및 대용량 파일

API 키, 토큰, DB 원본 벌크 파일은 커밋하지 않습니다. 재현에 필요한 **출처 URL·추출일·질의 조건·파일 해시**만 문서와 매니페스트에 기록합니다.

## 재현 실행

```bash
python -m venv .venv && .venv\Scripts\activate
pip install -r requirements.txt          # 고정 버전: requirements.lock.txt
python scripts/03_fetch_aopwiki.py         # AOP 사건·KER·network 수집
python scripts/01_resolve_identifiers.py   # 물질 식별자 해석 (작성 예정)
python experiment/build_network.py         # 표와 그림을 만든다
python report/build_report.py              # 보고서를 만든다
```

각 스크립트는 저장소 루트에서 실행합니다. 절대 경로를 쓰지 않습니다.
환경과 버전은 [`docs/environment.md`](docs/environment.md)에 있습니다.
`03_fetch_aopwiki.py` 는 작성·검증을 마쳤고 대상 AOP ID만 정해지면 바로 실행됩니다.
나머지 수집 스크립트는 물질 리스트 확정 후 추가합니다.

## 참고 문서

과제 공지(`기말프로젝트_작업지침서.md`), 수업 리뷰 슬라이드(`기말프로젝트_파이프라인.pdf`), 제출 예시(`final_project_example.zip`)는 수업 제공 자료이므로 **저장소에 올리지 않고 로컬에만** 둡니다. 필요한 내용은 아래 문서에 정리했습니다.

- [`docs/project_requirements.md`](docs/project_requirements.md) — 제출물, 채점 기준, 필수 내용, 재현성 체크리스트
- [`docs/project_plan.md`](docs/project_plan.md) — 미확정 항목과 단계별 계획
- [`docs/database_survey.md`](docs/database_survey.md) — 후보 DB와 각 DB가 답하는 질문
- [`docs/ao_candidate_survey.md`](docs/ao_candidate_survey.md) — 대상 AO·물질군 후보 조사와 권고
- [`docs/evidence_table_spec.md`](docs/evidence_table_spec.md) — 근거표 열 정의와 합치기 규칙
- [`docs/reproduction_test.md`](docs/reproduction_test.md) — 채점자 재현 시험 절차
- [`docs/environment.md`](docs/environment.md) — 실행 환경, 패키지 버전, DB 접근 확인 결과
