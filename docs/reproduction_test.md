# 재현 시험 기록

채점자는 깨끗한 폴더에서 **GitHub 링크만** 코딩 에이전트에 전달합니다.
제출 전에 같은 조건으로 직접 시험했습니다.

---

## 1회차 — 2026-12-15

### 조건

| 항목 | 값 |
|---|---|
| 방법 | GitHub 에서 새로 `git clone` (로컬 작업 폴더를 쓰지 않음) |
| 대상 커밋 | `5ebf3fc` → 수정 후 `b5da50a` 로 재시험 |
| 환경 | Python 3.10.11 · Windows 11 · `requirements.txt` 고정 판본 |
| 실행 | `experiment/` 분석 5단계 전부 |

수집 단계(`scripts/01`~`07`)는 외부 DB 를 호출하므로 재실행하지 않았습니다.
수집 결과는 `data/raw/` 에 커밋돼 있어 분석은 **오프라인으로 재현됩니다.**

### 결과: 드러난 문제 3건

#### (1) 생성기가 영문 열을 날린다 — 보고서에 한글이 돌아옴

`build_run_metadata.py` 가 `mapping_audit.csv` 를 다시 만들면서 `stage_en` ·
`reason_en` · `join_key_en` 을 지웠습니다. 영문 열을 CSV 에 직접 써 넣었을 뿐
**생성기를 고치지 않았기** 때문입니다.

채점자가 파이프라인을 재실행한 뒤 보고서를 재생성하면 2·3절에 한글이
돌아옵니다. 생성기가 영문을 함께 내보내도록 고쳤습니다.

#### (2) 그림 2장이 비결정적

같은 데이터로 두 번 그려도 다른 그림이 나왔습니다.

| 그림 | 차이 | 원인 |
|---|---:|---|
| `fig1_target_network.png` | 픽셀 5.8% | `subs` · `genes` 가 **집합**인데 그대로 순회하며 노드를 넣었다. 삽입 순서가 `PYTHONHASHSEED` 에 따라 매번 달라지고, `spring_layout` 은 노드 순서대로 초기 좌표를 뽑으므로 `seed=7` 을 줘도 배치가 바뀐다 |
| `fig3_evidence_counts.png` | 크기까지 변함 | 근거 수가 같은 물질들의 정렬 순서가 집합 순회에 좌우됐다 |

`seed` 를 고정했다고 재현되는 것이 아닙니다. **집합을 순회하는 모든 지점**을
정렬해야 합니다. 고친 뒤 5장 전부 연속 실행 차이 **0.000%** 입니다.

#### (3) fig1 부제가 사실과 달랐다

부제에 "GABA-A 소단위가 한 덩어리, 오피오이드 수용체·SIGMAR1·모노아민
수송체가 다른 덩어리" 라고 **손으로 적혀** 있었습니다. CTD·ClinPGx 를 통합한
뒤 두 덩어리는 **하나로 합쳐졌는데** 문장만 남아 있었습니다.

연결고리는 **CYP 효소**입니다. CYP3A4 가 Midazolam 과 Codeine·Oxycodone
사이에 놓여 있습니다. 이는 보고서의 핵심 주장(표적을 공유하지 않는 두 계열이
대사효소로 이어진다)을 **그림으로 뒷받침**합니다.

부제를 데이터에서 계산하도록 바꿨습니다: *"All substances fall in one connected
component. 15 proteins are shared across drug classes (e.g. CYP2B6, CYP2C19,
CYP2C9, CYP2D6)"*.

### 수정 후 재시험

`b5da50a` 를 새로 클론해 분석 5단계를 재실행했습니다.

```
build_network          OK      evidence_table.csv    바이트 동일
build_evidence_table   OK      pair_scores.csv       바이트 동일
build_s10_analysis     OK      nodes.csv / edges.csv 바이트 동일
make_figures           OK      그림 5장              바이트 동일
build_run_metadata     OK      mapping_audit.csv     바이트 동일
```

**다른 파일: `run_metadata.json` 한 개.** 차이는 `git_commit` 한 줄뿐입니다.
메타데이터가 자기를 만든 커밋 해시를 기록하는데, 그 해시를 담은 커밋이 자기
해시를 미리 알 수는 없습니다. **구조적으로 불가피한 차이**이며 분석 결과와
무관합니다.

### 판정

| 기준 | 확인 | 결과 |
|---|---|---|
| 후보 조합 | 같은 조합·같은 순위인가 | **통과** — `pair_scores.csv` 바이트 동일 |
| 근거 방향 | 지지·반례가 같은가 | **통과** — `evidence_table.csv` 8,836행 바이트 동일 |
| 핵심 결론 | 상호작용 판단이 같은가 | **통과** — 표적 비공유 수렴 쌍 48개 동일 |
| 필수 내용 | 6가지가 빠짐없이 있는가 | **통과** — 아래 대응표 |
| 분량 | 20쪽 이하인가 | **통과** — 약 10.7쪽 |
| 그림 | 다시 그려도 같은가 | **통과** — 5장 모두 0.000% |

### 자동 점검

깨끗한 클론에서 셋 다 통과합니다.

```
python scripts/check_repo.py                                 저장소 일관성
python skill/evidence-report/scripts/check_provenance.py     근거 출처
python skill/evidence-report/scripts/check_report_length.py  제출 조건
```

`check_repo.py` 는 스킬이 가리키는 경로 49개를 전부 대조합니다. 스킬 문서는
실행되지 않아 틀려도 조용하기 때문입니다. 실제로 이 점검이 없던 때
`mapping_audit.csv` · `run_metadata.json` · `configs/project.local.yaml`
세 파일이 **없는데도 스킬이 읽으라고 지시하고** 있었습니다.

---

## 보고서 필수 내용 대응표

| # | 필수 내용 | 보고서 위치 | 근거 파일 |
|---:|---|---|---|
| 1 | 사용한 DB 에서 추출한 정보 | §2 Databases used | `data/sources_manifest.csv` (13행) |
| 2 | 서로 다른 데이터를 연결한 방법 | §3 Linking method + Figure 1 | `experiment/results/mapping_audit.csv` (9단계) |
| 3 | 최종 조합과 상호작용이 높다고 본 이유 | §4 Results | `experiment/results/pair_scores.csv` |
| 4 | DB 밖 논문·공신력 기관 자료 | §9 References | `data/literature_refs.csv` (12편, 저자·연도·DOI) |
| 5 | 시도·실수·배운 점·개선 결과 | §7 Attempts | `experiment/attempt_log.md` (58항목 중 8개 선별) |
| 6 | 영문 · 20쪽 이하 | 전체 | 한글 0자 · 약 10.7쪽 |

추가 점수 항목도 수행했습니다: 정신질환 연관성 §5, 개인별 차이 §6.

---

## 재현 절차

```bash
git clone https://github.com/tjdbf061106-sketch/2026_DSWU_DM.git
cd 2026_DSWU_DM
python -m venv .venv && .venv\Scripts\pip install -r requirements.txt

python experiment/build_network.py
python experiment/build_evidence_table.py
python experiment/build_s10_analysis.py
python experiment/make_figures.py
python experiment/build_run_metadata.py

python scripts/check_repo.py
python skill/evidence-report/scripts/check_provenance.py
```

보고서를 다시 생성하려면 `BAZE_API_KEY` 를 `.env` 에 넣고
`python report/build_report.py` 를 실행합니다. `.env` 는 커밋하지 않으므로
클론에는 없습니다. 절차는 `report/generation_log.md`.

---

## 남은 한계

- **수집 단계는 재현 시험에 포함하지 않았습니다.** 외부 DB 가 바뀌면 결과도
  바뀝니다. 접근일과 판본을 `data/sources_manifest.csv` 에 기록해 두었습니다.
- **다른 에이전트로는 시험하지 못했습니다.** 스킬이 가리키는 파일이 모두
  존재하고 점검 스크립트가 도는 것까지 확인했지만, 다른 모델이 같은 결론에
  이르는지는 확인하지 못했습니다.
- `ETHINAMATE` (CHEMBL1576) 는 ChEMBL 장애 때 수집하지 못한 그대로입니다.

## 회차 기록

| 회차 | 날짜 | 결과 | 수정 내용 |
|---:|---|---|---|
| 1 | 2026-12-15 | 문제 3건 | 생성기 영문 열 · 그림 비결정성 2건 · 낡은 부제 |
| 1 재시험 | 2026-12-15 | **통과** | `git_commit` 외 전부 바이트 동일 |

---

## 3차 재현 시험 — 2026-12-15 (커밋 `3b23cab`)

감점 요인 6건을 고친 뒤 채점자와 같은 조건으로 다시 확인했다.
GitHub 에서 새로 `git clone` 한 뒤 분석 5개를 순서대로 실행했다.

| 대조한 산출물 | 결과 |
|---|---|
| `evidence_table.csv` · `pair_scores.csv` · `nodes.csv` · `edges.csv` | 바이트 동일 |
| `s10_psychiatric.csv` · `s10_pharmacogenomics.csv` · `s10_summary.md` | 바이트 동일 |
| `mapping_audit.csv` | 바이트 동일 |
| 그림 5장 (fig1~fig5) | 바이트 동일 |
| `run_metadata.json` | `git_commit` 한 줄만 다름 |

**동일 13 · 다름 1.** 다른 한 줄은 파일이 자기 자신이 만들어진 커밋을 적는
자기참조라 구조적으로 피할 수 없다.

그림은 이번에 fig1(이분 배치) 과 fig4(칸 색) 를 다시 만들었으므로, 연속 2회
실행해 픽셀 차이가 0.000% 인 것도 따로 확인했다.

점검 3종 모두 통과: `check_repo.py` (필수 파일 19 · 스킬 경로 49 · 문제 0),
`check_provenance.py` (근거표 8,836행), `check_report_length.py` (약 10.6쪽 · 한글 0자).

---

## 4차 재현 시험 — 2026-12-15 (교수자 파이프라인 17쪽 절차)

정신질환·변이 노드를 네트워크에 통합하고 참고문헌 생성을 코드로 옮긴 뒤,
**추적 파일만** 꺼내 분리된 폴더에서 수행했다 (`git ls-files` → tar).

### A. 분석 재현

| 대조한 산출물 | 결과 |
|---|---|
| `evidence_table.csv` · `pair_scores.csv` · `nodes.csv` · `edges.csv` | 바이트 동일 |
| `s10_*.csv` · `s11_*.csv` · `s10_summary.md` · `network_summary.md` | 바이트 동일 |
| `mapping_audit.csv` | 바이트 동일 |
| 그림 6장 (fig1~fig6) | 바이트 동일 |
| `run_metadata.json` | `git_commit` · `git_remote` 두 줄만 다름 |

**동일 18 · 다름 1.** 다른 한 줄은 비-git 사본이라 git 정보가 비어 있는 것이다.

그림은 연속 2회 실행해 픽셀 차이 **0.000%** 를 따로 확인했다 (6장 전부).

### B. 독립 보고서 재생성

기존 `report/sections/` 와 `final_report.md` 를 **지우고** 스킬·data·experiment
근거만으로 Solar Pro 4 (`solar-pro4`, temperature 0.0) 가 10개 절을 새로 썼다.
기존 보고서 문장을 입력으로 주지 않았다.

| 검증 항목 | 기존 | 재생성 | 일치 |
|---|---|---|---|
| 연구 질문 (호흡 억제) | 있음 | 있음 | O |
| 분석 대상 42물질 | 있음 | 있음 | O |
| 네트워크 노드 860 | 있음 | 있음 | O |
| 호흡 유해결과 공유 63쌍 | 있음 | 있음 | O |
| 표적 0개 48쌍 | 있음 | 있음 | O |
| 대표 조합 FENTANYL+MIDAZOLAM | 있음 | 있음 | O |
| 층 점수 합산 금지 | 있음 | 있음 | O |
| 경로→유해결과 간선 없음 | 있음 | 있음 | O |
| 개인차 CODEINE×CYP2D6 1A | 있음 | 있음 | O |
| 민감도 분석 | 있음 | 있음 | O |
| 상승작용 미주장 | 있음 | 있음 | O |
| 영문 · 한글 0자 | 있음 | 있음 | O |
| 필수 내용 9개 절 | 있음 | 있음 | O |

**13/13 일치.** 문장은 다르지만 결론·수치·근거 방향·한계가 모두 같다.

### C. 실행하지 못한 검증

- **다른 AI 모델(Codex·Claude 등)로의 재현은 하지 못했다.** Solar Pro 4 만 호출했다.
- Word 로 연 실제 쪽수는 확인하지 못했다. `check_report_length.py` 의 추정값(약 12.2쪽)이다.
- 수집 스크립트(`scripts/01`~`07`)는 외부 DB 를 호출하므로 이번 시험에서 재실행하지 않았다.
  `data/raw/` 의 커밋본을 썼고, 매니페스트의 해시와 일치함을 `check_provenance.py` 로 확인했다.

---

## 5차 — 교안 반영 후 (2026-12-15)

`교안/` 16개 중 W8-2(DB 통합) · W4-2(시각화) · W12-2(ClinPGx) · W4-1(AOP·CTD)
을 읽고 결함 세 가지를 더 고친 뒤 다시 확인했다.

| 항목 | 결과 |
|---|---|
| `check_repo.py` | 통과 (필수 19 · 스킬 경로 49 · 문제 0) |
| `check_provenance.py` | 통과 (근거표 8,836행 · 인용 12편 대조) |
| `check_report_length.py` | 통과 (약 14.0쪽 · 한글 0자) |
| 그림 결정성 | 7장 전부 재실행 시 바이트 동일 |
| 보고서 | 11개 절 · 표 9 · 그림 6 |

보고서가 11개 절로 늘었다(5장 Searching from the outcome 신설).
`check_provenance.py` 가 '## 9. References' 를 하드코딩하고 있어 깨졌고,
절 번호를 정규식으로 찾도록 고쳤다.

### 이번에도 실행하지 못한 검증

- 다른 AI 모델(Codex·Claude 등)로의 재현
- Word 로 연 실제 쪽수
- 외부 DB 수집 스크립트(`scripts/01`~`07`) 재실행
- CTD 에 질환으로 직접 질의하는 완전한 endpoint-first (42물질 밖 탐색)

---

## 6차 — 데이터베이스 2종 추가 후 (2026-12-15)

교안의 DB 소개 자료를 쓴 것과 대조해 STRING(W9-2) 과
ClinicalTrials.gov(W13-1) 를 추가한 뒤 확인했다. 사용 DB 가 7종에서 9종이 됐다.

| 항목 | 결과 |
|---|---|
| `check_repo.py` | 통과 (필수 19 · 스킬 경로 49 · 문제 0) |
| `check_provenance.py` | 통과 (근거표 8,836행 · 매니페스트 18행 · 인용 12편) |
| `check_report_length.py` | 통과 (약 16.0쪽 · 3,256단어 · 한글 0자) |
| 그림 결정성 | 신규 3장 재실행 시 바이트 동일 |
| 보고서 | 13개 절 · 표 16 · 그림 8 |

### 이번에 바뀐 것

절이 11개에서 13개가 됐다. STRING 과 등록부를 각각 독립 절로 뒀다.
한 절에 생각을 둘 넣으면 Solar 가 뒤의 것을 통째로 빠뜨리는 일이
두 번 반복됐기 때문이다.

그림 캡션은 더 이상 모델에 맡기지 않는다. 재생성할 때마다 다른 그림 하나가
캡션을 잃는 일이 네 번 있었고, 프롬프트로는 고쳐지지 않았다.
`FIGURE_PLACEMENT` 에 절-그림 대응을 선언하고 `fix_figure_numbers.py` 가
빠진 캡션을 그림 설명의 첫 문장으로 채운다.

분량은 "about N pages" 대신 단어 상한으로 말한다. 19.1쪽에서 16.0쪽이 됐다.

### 이번에도 실행하지 못한 검증

- 다른 AI 모델(Codex·Claude 등)로의 재현
- Word 로 연 실제 쪽수
- 외부 DB 수집 스크립트(`scripts/01`~`07`) 재실행
- CTD 에 질환으로 직접 질의하는 완전한 endpoint-first
- STRING 의 1st shell 확장 (추가 노드를 넣으면 어떤 단백질이 두 계열을
  잇는지 볼 수 있지만, 질의 집합 밖의 단백질이 들어오므로 하지 않았다)

---

## 7차 — 문서 품질 정리 후 (2026-12-16)

DB 추가 없이 문서 품질과 분량만 손봤다.

| 항목 | 결과 |
|---|---|
| `check_repo.py` | 통과 |
| `check_provenance.py` | 통과 (보고서가 가리킨 경로 29개 모두 존재) |
| `check_report_length.py` | 통과 (**15쪽, Word 실측** · 4,304단어 · 한글 0자) |
| 보고서 | 13개 절 · 표 14 · 그림 8 |
| 참고문헌 | 12편 전부 PubMed 재대조, 제목·학술지·DOI·제1저자 일치 |

### 쪽 수를 어림에서 실측으로 바꿨다

검사기가 `단어/450 + 표*0.35 + 그림*0.4` 로 16쪽이라고 했지만 Word 로 연
실제는 19쪽이었다. 제출 조건이 쪽 수이므로 Word COM 으로 직접 센다.
Word 가 없는 환경에서는 기존 어림값으로 돌아간다.

19쪽 -> 15쪽. 내용을 지우지 않은 조정(여백·그림 높이 상한·표 분할 방지)이
먼저였고, 그 다음이 중복 제거(`mapping_audit_table` 이 3장과 11장에 둘 다
있었다)였다.

### 독립 재생성 시험

기존 절 파일을 모두 지우고 skill·데이터·실험 결과만으로 다시 생성했다.
핵심 결론 15가지를 기계로 대조해 **15/15 일치**.
42물질 · 860노드 · 63쌍 · 48쌍 · FENTANYL+MIDAZOLAM · 경로→유해결과 간선
없음 · CODEINE×CYP2D6 1A · 민감도 27 · STRING 계열교차 4간선 text mining
단독 · 등록부 68% 결과 미게시 · 고유 연관 117 · 합산 금지 · 상승작용 주장
없음.

### 이번에도 실행하지 못한 검증

- 다른 AI 모델(Codex·Claude 등)로의 재현
- 외부 DB 수집 스크립트(`scripts/01`~`09`) 재실행
- CTD 에 질환으로 직접 질의하는 완전한 endpoint-first
- STRING 의 1st shell 확장

---

## 8차 — 외부 AI(Codex)의 독립 재현 시험 · 2026-12-16

이 저장소 바깥에서, 이 대화에 관여하지 않은 AI 가 GitHub 공개 커밋
`82c2d6f` 를 받아 **새 파이썬 가상환경**에서 재현을 시도했다.
우리가 돌린 것이 아니라 결과를 받아 기록한다.

### 판정

| 항목 | 결과 |
|---|---|
| Solar Pro 4 실제 보고서 재생성 | 성공 |
| 핵심 연구 결론 재현 | 성공 |
| 20페이지 제한 | 충족 (15쪽) |
| **GitHub 원본 무수정 재현** | **실패** |

### 무엇이 실패했는가

**날짜 의존성.** 분석 스크립트들이 입력 파일 이름을
`datetime.date.today()` 로 만들고 있었다. 원시 자료는 `20261215` 로
저장돼 있는데 `20261216` 에 실행하면 `chembl_activities_20261216.csv`
를 찾다가 없어서 실패해야 했다.

그런데 **실패하지 않았다.** `read()` 가 이렇게 돼 있었기 때문이다.

```python
def read(p):
    if not p.exists():
        return []          # <- 조용히 빈 목록
```

없는 파일이 빈 목록이 되고, 분석은 끝까지 돌고, **0 이 적힌 보고서가
생성됐다.** 조용한 실패가 틀린 산출물을 만든 것이다.

영향 범위는 `experiment/results/mapping_audit.csv` 전체였다. 아래는
제출본에 실제로 들어 있던 값과 바로잡은 값이다.

| 단계 | 제출본 | 수정본 |
|---|---|---|
| 4. ChEMBL 표적 -> 단백질 | 0 -> 0 | 179 -> 164 |
| 5. 활성 자료 필터 | 0 -> 1189 | 1811 -> 1189 |
| 6. 화합물 -> CTD | 42 -> 0 | 42 -> 42 |
| 7. 화합물 -> ClinPGx | 42 -> 0 | 42 -> 39 |
| 8. CTD 질환 -> 유해 결과 | 0 -> 0 | 3506 -> 2778 |

Codex 는 네 개를 지목했고, 저장소 전체를 훑는 과정에서 5번(활성 자료
필터)이 하나 더 깨져 있는 것을 확인했다.

### 어떻게 고쳤는가

두 날짜를 분리했다.

| 날짜 | 어디서 오는가 | 어디에 쓰는가 |
|---|---|---|
| 스냅샷 날짜 | `configs/data_snapshot.json` | 입력 파일 이름, 자료 접근일 |
| 실행 날짜 | `datetime.date.today()` | 생성 시각 표기 **뿐** |

- `configs/snapshot.py` 가 둘을 관리한다. 분석 스크립트는
  `snapshot_date()` 만 쓰고 `RUN_DATE` 는 생성 시각에만 쓴다.
- `read()` 를 `read_required()` 로 바꿨다. 없거나 비면 **멈추고**,
  현재 스냅샷과 `data/raw` 에 실제로 있는 같은 접두사 파일을 보여 준다.
  원시 입력 31곳에 적용했다.
- 수집 스크립트는 `--new-snapshot` 을 줄 때만 새 날짜를 연다. 그 플래그
  없이 다시 돌리면 기존 스냅샷을 채운다. 3단계를 어제, 4단계를 오늘
  돌려도 같은 스냅샷을 읽고 쓴다.
- 매니페스트의 `accessed` 도 스냅샷에서 파생시켰다. 파일 이름이
  `20261215` 인데 접근일이 오늘로 적히면 두 기록이 어긋난다.
- `glob` 으로 "가장 최근 파일"을 집던 3곳을 스냅샷 명시로 바꿨다.
  날짜가 다른 파일이 하나 섞이면 조용히 그쪽을 읽는다.

### 재발 방지

`scripts/check_repo.py` 에 날짜 의존성 점검을 넣었다. 다음을 잡는다.

- 분석 스크립트가 `date.today()` 를 쓰는 줄 (`RUN_DATE` 줄은 제외)
- `STAMP` 가 중앙 설정에서 오지 않는 파일
- 원시 입력에 조용한 `read()` 를 쓰는 파일
- `snapshot_date` 형식 오류, 그 날짜의 원시 파일 부재

일부러 `STAMP = datetime.date.today().strftime(...)` 로 되돌려
**점검이 실제로 잡는지 확인했다.** 두 가지 문제를 모두 보고했다.

### 결론이 바뀌었는가

바뀌지 않았다. 고친 뒤 전체 분석을 다시 돌린 결과
`evidence_table.csv` · `pair_scores.csv` · `nodes.csv` · `edges.csv` ·
`s12_*` · `s13_*` · `s14_*` 와 그림 9개가 **모두 바이트 동일**했다.
바뀐 것은 `mapping_audit.csv`(위 5단계), 그리고 생성 시각이 적히는
`run_metadata.json` · `network_summary.md` · `s10_summary.md` 뿐이다.

### 아직 수행하지 못한 검증

- 다른 운영체제(Linux·macOS)에서의 재현
- 원시 자료를 새로 수집한 새 스냅샷에서의 재현
  (`--new-snapshot` 경로는 코드만 있고 실제로 돌려 보지 않았다)

---

## 9차 — 깨끗한 환경에서 직접 재현 · 2026-12-16

8차(외부 AI)가 찾은 날짜 버그를 고친 뒤, 그 수정이 실제로 통하는지
**이 저장소 바깥의 새 폴더**에서 확인했다.

### 시험 대상과 환경

| 항목 | 내용 |
|---|---|
| 시험한 버전 | **원격 HEAD `5fe2816`** (GitHub 에서 `git clone`). 미푸시 작업본이 아니다 |
| 폴더 | 임시 폴더에 새로 클론. 기존 작업 폴더와 분리 |
| 가상환경 | 새로 만든 `.venv` (Python 3.10.11), `requirements.txt` 로 설치 |
| 기존 산출물 | `experiment/results`·`figures`·`report/sections`·`final_report.*` 를
`_original/` 로 **옮겨 재사용이 불가능하게** 한 뒤 처음부터 생성 |

### 1단계 — 분석 재실행 (수정 없이)

README 의 명령을 순서대로, **한 글자도 고치지 않고** 실행했다.

| 스크립트 | 종료코드 |
|---|---|
| build_network · build_evidence_table · build_s10_analysis | 0 · 0 · 0 |
| build_link_map · build_endpoint_first · build_string_analysis | 0 · 0 · 0 |
| build_ctgov_analysis · make_figures · build_run_metadata | 0 · 0 · 0 |

산출물을 격리해 둔 원본과 바이트 대조한 결과:

- **동일 29개 · 다른 것 1개** (`run_metadata.json`)
- 그 1개의 차이도 두 항목뿐이다 — `git_commit`(82c2d6f → 5fe2816)과
  `attempt_log_entries`(95 → 98). 둘 다 기록 시점 차이이고 분석값이 아니다.
- **그림 9장 전부 바이트 동일.**

### 2단계 — Solar Pro 4 독립 생성

이전 보고서·절 파일·생성 응답을 모두 `_original/` 로 격리해 모델 입력에서
제외한 상태에서, 저장소의 스킬과 자료만으로 보고서를 새로 생성했다.
API 키는 환경변수로만 전달했고 디스크에 쓰지 않았다.

**여기서 두 번째 조용한 실패를 발견했다.**

0장(제목) 호출이 게이트웨이 **504 Gateway Time-out** 으로 실패했는데,
`build_report.py` 가 그 절에 `*(not generated)*` 를 써 넣고 **종료코드 0 으로
정상 종료**했다. 결과물은 **제목이 없는 보고서**였고, 아무 경고도 없었다.

날짜 버그와 같은 부류다 — 실패가 산출물을 망가뜨리면서 조용히 지나갔다.

**고친 것**

- 일시적 오류(502·503·504·429·timeout)는 5초·10초 간격으로 **3회까지 재시도**한다.
- 끝내 생성되지 않은 절이 있으면 **종료코드 1** 로 끝나고, 어느 절인지와
  다시 만드는 명령을 출력한다.
- `check_provenance.py` 에 `check_sections_generated()` 를 넣어
  보고서에 `(not generated)` 가 남아 있으면 점검이 실패하게 했다.

수정본으로 0장만 다시 생성하자 정상 작동했고, 제목도 핵심 결과와 맞았다.

### 3단계 — 원본과 재현본 대조

| 항목 | 원본 | 재현본 | 판정 |
|---|---|---|---|
| 핵심 수치 18개 (42·589·351·63·48·76%·860·4722·8836·33·117·5709·2499·27·164·2778 등) | — | — | **18/18 일치** |
| 절 수 | 13 | 13 | 일치 |
| 쪽 수 (Word 실측) | 15 | 15 | 일치 |
| 표 / 그림 | 15 / 8 | 15 / 8 | 일치 |
| 한글 글자 | 0 | 0 | 일치 |
| 필수 내용 5가지 | 전부 있음 | 전부 있음 | 일치 |
| 상승작용 단정 표현 | 없음 | 없음 | 일치 |
| 제목 | Convergence on Respiratory Depression Without Shared Target Proteins: A Network Hypothesis from 42 CNS-Active Substances | Convergence on Respiratory Depression Without Shared Target Proteins | **표현 차이** |
| 단어 수 | 5,218 | 4,966 | **표현 차이** |

**결론 차이는 없다. 표현 차이만 있다.** 제목은 재현본 쪽이 짧지만 핵심
주장(공통 표적 없이 호흡 억제로 수렴)은 동일하다.

### 이번에 확인하지 못한 것

- **수집 단계(`scripts/01`~`09`) 재실행.** 원시 자료가 커밋돼 있고
  재수집은 외부 DB 를 다시 때리는 일이라 하지 않았다. 따라서
  "원시 자료까지 처음부터 다시 만드는 재현"은 **미검증**이다.
- `--new-snapshot` 경로는 코드만 있고 실제로 돌려 보지 않았다.
- 다른 운영체제(Linux·macOS)에서의 재현.

---

## 10차 — 모델 호출 설정을 재서 고정 · 2026-12-17

교수자가 "Solar Pro 4 와 Solar Mini 4.5 의 context 크기와 reasoning 이
무엇으로 되어 있는지 확인하고, 재현할 때 reasoning 수준을 지정해야
한다"고 지적했다. 확인해 보니 **우리는 둘 다 보내지 않고 있었다.**

### 게이트웨이가 알려 주는 모델 설정

| 모델 | 상태 | context_limit | max_output_tokens |
|---|---|---:|---:|
| `solar-pro4` | current | **512,000** | **131,072** |
| `solar-pro3` | legacy (2026-08-18 폐기 예정, 대체 `solar-pro4`) | 128,000 | 8,192 |

**`solar-mini-4.5` 는 이 게이트웨이 목록에 없다.** 모델 148개 중 solar
계열은 위 두 개뿐이라 비교 시험을 할 수 없었다. 이것은 조회 결과이지
모델이 존재하지 않는다는 뜻이 아니다.

### reasoning 을 재 봤다

`reasoning_effort` 를 받는다 (`minimal`/`low`/`medium`/`high`/`max`).
`reasoning={"effort": ...}` 형식은 400 으로 거부된다.
**아무것도 보내지 않으면 추론 토큰이 0 이다.** 즉 지금까지의 보고서는
전부 추론 없이 생성됐고, 그 사실이 어디에도 적혀 있지 않았다.

가장 긴 프롬프트인 4장(22,651자)으로 수준별로 쟀다.

| 설정 | 필수 요소 전부 충족 | 시간 | 추론 토큰 | 본문 |
|---|---|---|---:|---|
| 추론 없음 · max_tokens 4096 | **3/4** | 5~8초 | 0 | 5,491~6,043자 |
| low·high·max · max_tokens 4096 | **0/4** | 15~17초 | 4,096 (예산 전부) | **0자** |
| high · max_tokens 16384 | **2/4** | 32~40초 | 7,617~11,434 | 0~5,410자 |
| max · max_tokens 32768 | 통과 | 29초 | 8,640 | 4,638자 |
| max · max_tokens 65536 | 통과 | 49초 | 11,375 | 5,084자 |

**가장 중요한 발견 — reasoning 토큰은 `max_tokens` 예산에서 빠진다.**
`max_tokens` 를 그대로 두고 reasoning 만 올리면 모델이 예산을 전부
생각하는 데 쓰고 **본문 0자**를 돌려준다(`finish_reason='length'`).
reasoning 을 지정하라는 말만 듣고 예산을 안 늘리면 보고서가 통째로 빈다.

`high` 를 16,384 로 넉넉히 줬을 때도 4회 중 1회는 **`finish_reason` 이
`stop` 인데 본문이 0자**였다. 예산 문제가 아니라 응답 자체가 비었다.

`max` 는 추론량이 8,640 → 11,375 → 16,384 로 호출마다 달랐다.

### 그래서 이렇게 정했다

이 과제의 생성은 '코드가 만든 표와 수치를 지시대로 배치하는 일'이라
추론의 이득이 측정되지 않았다. 켜면 느려지고(5초 → 40초) 변동이
커지며 빈 응답 위험이 생겼다. 그래서 **끄되, 끈 상태를 명시해서 보낸다.**

```python
REASONING_EFFORT = "minimal"   # 명시한다. 게이트웨이 기본값은 바뀔 수 있다
MAX_TOKENS       = 8192        # 가장 긴 절이 약 2,400토큰이라 4096 은 빠듯했다
TEMPERATURE      = 0.0
```

아무것도 안 보내는 것과 `minimal` 은 둘 다 추론 0 이지만, **명시가
재현성이다.** 기본값이 바뀌면 같은 코드가 다른 보고서를 만든다.

### temperature 0 인데도 글자 단위 재현은 안 된다

같은 프롬프트를 연속 두 번 보냈더니 **5,447자와 5,629자, 82자째부터
다른 글**이 나왔다. 이 게이트웨이는 결정적이지 않다. 그러므로 바이트
동일 대조를 재현 기준으로 쓸 수 없고, **수치와 필수 요소로 대조한다.**
이 사실을 `report/generation_run.json` 의 `determinism_note` 에 적는다.

### 확정 설정으로 전체 재생성

기존 절 13개를 모두 지우고 처음부터 생성했다.

| 항목 | 원본 | 재현본 | 판정 |
|---|---|---|---|
| 핵심 수치 21개 | — | — | **21/21 일치** (`2,499` 가 `2499 of 3694 (68%)` 로 표기만 다름) |
| 절 / 표 / 그림 | 12 / 15 / 8 | 12 / 15 / 8 | 일치 |
| 쪽 수 (Word 실측) | 15 | 15 | 일치 |
| 한글 글자 | 0 | 0 | 일치 |
| 상호작용 유형 단정 | 0건 | 0건 | 일치 |
| 세 유형 서술 | 있음 | 있음 | 일치 |
| 글자 수 | 34,796 | 33,993 | **표현 차이** |

12개 절 전부 `finish_reason='stop'`, 추론 토큰 합계 0, 종료코드 0.

### 세 번째 조용한 실패를 막았다

reasoning 시험에서 본문 0자가 돌아왔을 때 `build_report.py` 가 그
빈 문자열을 그대로 파일에 썼다. 파일이 **존재**하므로 "생성되지 않은
절" 검사도, 필수 표 검사도 지나갔다. 빈 절이 그대로 제출될 수 있었다.

날짜 버그(`read()` 가 `[]` 반환), 504(`(not generated)` 기록)에 이어
세 번째다. 이제 `finish_reason == 'length'` 이거나 본문이 200자 미만이면
**쓰지 않고** 해당 절을 미생성으로 처리해 종료코드 1 로 끝난다.

### 아직 확인하지 못한 것

- `solar-mini-4.5` 는 게이트웨이에 없어 비교하지 못했다.
- 수준별 표본이 4회씩이라 비율은 경향이지 통계적 결론이 아니다.
- `medium` 은 4장 전체 시험을 돌리지 않았다.

---

## 11차 — 외부 재현자(Omx)를 염두에 둔 설정 공개 · 2026-12-19

교수자가 재현 계획을 알려 왔다.

> 모델명과 reasoning 레벨이 명시되어 있으면 그 모델로 GitHub 스킬을
> 사용해 보고서를 작성하게 하고, 언급이 없으면 solar-pro4 와
> solar-mini-4.5 에서 **max** 로 돌린다. context 는 기본적으로 최대로
> 잡는다. 재현성 시험은 문장이 같은지가 아니라 **보고서 구성**을
> 재현하는 것이고, 재현본의 분량으로는 감점하지 않는다.

### 명시가 재현자에게 보이지 않았다

10차에서 설정을 정하고 `skill/SKILL.md` 와 `report/build_report.py` 에
적었다. 그런데 외부 재현자가 실제로 읽는 파일은
`skill/evidence-report/SKILL.md` 다. 거기에는 "Solar Pro 4" 라는 말만
있고 **reasoning 과 max_tokens 는 한 글자도 없었다.** README 도
마찬가지였다. 교수자 기준으로는 "언급 없음" 이고, 그러면 max 로 돌아간다.

적어 두는 것과 **읽히는 자리에** 적어 두는 것은 다르다.

### 설정을 기계가 읽는 한 파일로 모았다

`configs/model_settings.json` 을 만들고 `build_report.py` 가 거기서
읽게 했다. 코드에 숫자를 적어 두지 않으므로 설정과 코드가 어긋날 수 없다.
같은 내용을 `README.md` 와 `skill/evidence-report/SKILL.md` 앞쪽에
표로 넣었다.

```json
{"model": "solar-pro4", "reasoning_effort": "minimal",
 "max_tokens": 8192, "temperature": 0.0}
```

### max 로 돌려도 비지 않게 했다

교수자가 max 를 쓸 수 있으므로, 수준을 올리면 **예산을 자동으로 올린다.**

| reasoning_effort | 자동 상향되는 max_tokens |
|---|---:|
| `minimal` | 4096 |
| `low` | 16384 |
| `medium` · `high` | 24576 |
| `max` | 32768 |

환경변수로 덮어쓸 수 있다.

```bash
SOLAR_REASONING_EFFORT=max python report/build_report.py
#   [설정] reasoning_effort='max' 이므로 max_tokens 를 8192 -> 32768 로 올립니다
SOLAR_MODEL=solar-mini-4.5 python report/build_report.py
```

세 수준 모두 상향이 적용되는 것과 `SOLAR_MODEL` 이 반영되는 것을 확인했다.

### 크레딧이 소진됐다 — 이것이 재현의 실제 제약이다

max 로 전체 재생성을 시험하려다 **HTTP 402 `insufficient_quota`
(You have exceeded your credit quota for this month)** 를 만났다.
16토큰짜리 호출도 거부된다. 이 키로는 더 이상 본문을 생성할 수 없다.

따라서 **제출본은 현재 저장소에 있는 것이 최종이다.** 10차에서 확정
설정(`minimal` · 8192)으로 13개 절을 전부 재생성해 둔 상태이고,
핵심 수치 21개가 모두 일치했다.

재현하는 분은 **자신의 키와 크레딧**으로 돌려야 한다. 분석·그림·점검은
외부 호출이 없으므로 크레딧과 무관하게 그대로 재현된다.

### 이 사고에서 다섯 번째 보호 장치가 나왔다

402 로 12개 절이 전부 실패했을 때, `build_report.py` 가
`(not generated)` 로 채운 3,895자짜리 파일로 **멀쩡한 제출본을
덮어썼다.** 재현하려던 사람이 제출본을 잃는 구조였다.

이제 절이 하나라도 비면 `final_report.md` 를 **건드리지 않고**
`final_report.INCOMPLETE.md` 에 따로 적는다. 5장을 일부러 지우고
돌려서 제출본 해시가 그대로인 것을 확인했다.

402·401·404 에는 무엇을 해야 하는지 안내를 붙였다. 402 는 재시도해도
소용없으므로 그렇게 적는다.

### 교수자 기준으로 본 재현 가능성

| 교수자의 기준 | 이 저장소의 상태 |
|---|---|
| 모델명 명시 | `configs/model_settings.json` · README · 스킬 세 곳에 `solar-pro4` |
| reasoning 레벨 명시 | 같은 세 곳에 `minimal`, 근거 측정표 포함 |
| context 최대로 잡아도 되는가 | 된다. 코드는 예산을 **올리기만** 하므로 더 크게 줘도 그대로 쓴다 |
| 구성 재현 (문장 아님) | 절 13 · 표 15 · 그림 8 · 필수 내용 5 · 핵심 수치 — 점검 코드가 본다 |
| 분량 감점 없음 | 재현본이 길어도 무방. 제출본은 15쪽 |

### 아직 확인하지 못한 것

- **`max` 로 전체 재생성을 끝까지 돌려 보지 못했다.** 크레딧이 소진돼
  시작하자마자 402 가 났다. 4장 단건으로는 `max` · 32768 에서 정상
  생성(4,638자, 필수 요소 전부 충족)을 확인했다.
- `solar-mini-4.5` 는 이 게이트웨이 목록에 없어 한 번도 호출하지 못했다.
  `SOLAR_MODEL` 로 이름을 넘기는 경로만 확인했다.

---

## 12차 — Solar Mini 4.5 로 재현 · reasoning max 가 절을 비운다 · 2026-12-19

11차에서 두 가지를 미검증으로 남겼다. `solar-mini-4.5` 를 한 번도 부르지
못한 것과, `max` 로 전체 재생성을 끝까지 돌리지 못한 것이다. Upstage 직접
엔드포인트(`https://api.upstage.ai/v1`)를 쓸 수 있게 되어 둘 다 끝냈다.

### 두 공급자를 모두 지원하게 했다

| 이름 | 엔드포인트 | 키 환경변수 | 비고 |
|---|---|---|---|
| `baze` (기본) | `factchat-cloud.mindlogic.ai/v1/gateway` | `BAZE_API_KEY` | 수업 제공. **크레딧 소진됨** |
| `upstage` | `api.upstage.ai/v1` | `UPSTAGE_API_KEY` | `solar-mini-4-5` 가 여기에만 있다 |

`SOLAR_PROVIDER` 로 고른다. 키는 `.env` 에만 두고 커밋하지 않는다.
한쪽 크레딧이 떨어져도 다른 쪽으로 재현할 수 있다.

Upstage 쪽 모델 목록에서 `solar-pro4` 와 `solar-mini-4-5` 를 모두 확인했다.
`solar-mini4` 는 `solar-mini-4-5-261203` 으로 해석된다.

### 교수자 계획 그대로 — Mini 4.5 · reasoning max

깨끗하게 클론한 사본에서 13개 절을 전부 지우고 돌렸다.

```
SOLAR_MODEL=solar-mini-4-5 SOLAR_REASONING_EFFORT=max python report/build_report.py
  [설정] reasoning_effort='max' 이므로 max_tokens 를 8192 -> 32768 로 올립니다
```

**12개 절 중 4개가 본문 0자로 돌아왔다.**

| 절 | 결과 |
|---|---|
| 1. Scope and target adverse outcome | **0자** |
| 4. Results: network and candidate combinations | **0자** ← 핵심 결과 절 |
| 6. An independent check in a protein association network | **0자** |
| 7. Psychiatric association | **0자** |
| 나머지 8개 | 정상 (695~3,580자, 31~124초) |

`finish_reason` 은 `length` 가 아니라 **`stop`** 이었다. 예산이 모자란
게 아니라 응답 자체가 비었다. 예산은 32,768 로 자동 상향된 상태였다.

**같은 4개 절을 `minimal` 로 다시 돌리니 전부 정상이었다.**

| 절 | max | minimal |
|---|---|---|
| 1 | 0자 | 785자 · 2.9초 |
| 4 | 0자 | **5,538자** · 24.3초 |
| 6 | 0자 | 2,016자 · 6.4초 |
| 7 | 0자 | 2,068자 · 3.4초 |

모델을 바꿔도 결론이 같다. **이 과제에서 reasoning 을 올리면 손해다.**
10차에서 `solar-pro4` 로 재서 정한 `minimal` 이 `solar-mini-4.5` 에서도 옳다.

### 제출본 보호 장치가 실제로 작동했다

11차에서 넣은 장치가 이번에 진짜로 쓰였다. 4개 절이 비었을 때

- 빈 응답을 **파일에 쓰지 않았다** (각 절마다 이유를 출력)
- `final_report.md` 를 **건드리지 않았다** (사본의 원본과 바이트 동일)
- 결과를 `final_report.INCOMPLETE.md` 로 분리했다
- 어느 절이 비었는지와 복구 명령을 알려 주고 종료코드 1 로 끝났다

이 장치가 없었다면 4개 절이 빈 채로 15쪽짜리 보고서가 조용히 나왔다.

### 구성 재현 결과 — 교수자 기준으로 대조

교수자는 "문장이 동일한지 보는 게 아니라 보고서 구성을 재현하는 것"
이라고 했다. 그 기준을 `skill/evidence-report/scripts/compare_reports.py`
로 자동화했다.

```
python skill/evidence-report/scripts/compare_reports.py 제출본.md 재현본.md
```

| 항목 | 제출본 (Pro 4 · minimal) | 재현본 (**Mini 4.5** · minimal) | 판정 |
|---|---|---|---|
| 절 | 12 | 12 | 일치 |
| 표 | 15 | 15 | 일치 |
| 그림 | 8 | 8 | 일치 |
| 핵심 수치 19개 | — | — | **19/19 일치** |
| 필수 요소 6종 | 전부 | 전부 | 일치 |
| 한글 | 0 | 0 | 일치 |
| 상호작용 유형 단정 | 0 | 0 | 일치 |
| 쪽 수 (Word 실측) | 15 | **15** | 일치 |
| 글자 수 | 34,091 | 32,274 | **표현 차이** |

**모델을 바꿔도 보고서 구성이 그대로 재현된다.** 문장은 다르고 분량도
1,817자 적지만, 교수자가 보겠다고 한 것은 전부 같다.

### 이번에 함께 고친 것

- **셸 환경변수가 `.env` 를 조용히 가리고 있었다.** 오래된
  `UPSTAGE_API_KEY` 가 환경에 남아 있어 `.env` 의 새 키가 무시되고 401 이
  났다. 값이 다르면 경고하도록 했다.
- 진행 출력이 버퍼에 쌓여 몇 분간 아무것도 안 보였다. 추론을 켜면 한 절에
  2분이 걸리는데 멈춘 것처럼 보인다. 절 단위 출력에 `flush` 를 줬다.
- 402 안내가 `BAZE_API_KEY` 를 하드코딩하고 있었다. 쓰고 있는 공급자의
  키 이름을 말하도록 고쳤다.

### 아직 확인하지 못한 것

- `solar-pro4` 로 `max` 전체 재생성은 돌리지 못했다. BAZE 크레딧이
  소진됐고, Upstage 크레딧은 Mini 4.5 시험에 썼다. 4장 단건으로는
  `max` · 32768 에서 정상 생성을 확인했다(10차).
- `medium` 은 전체 재생성으로 시험하지 않았다.
