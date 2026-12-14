# scripts/ — 데이터 수집 코드

`data/`를 **만드는** 코드입니다. (`data/`를 **쓰는** 분석 코드는 `experiment/`에 있습니다.)

> 현재는 비어 있습니다. `data/chemical_list.csv`와 대상 AO가 확정된 뒤 작성합니다.

## 작성 규칙

- 스크립트 하나가 DB 하나를 담당하고, 결과를 `data/raw/`에 그대로 저장합니다.
- 실행할 때마다 `data/sources_manifest.csv`에 한 행을 **자동으로** 추가하게 만듭니다. 손으로 적으면 빠집니다.
- 질의 조건은 코드에 상수로 박지 말고 `configs/project.local.yaml`에서 읽습니다.
- API 호출 간격(`sleep_between_calls_sec`)과 재시도를 지킵니다. DB 이용 약관을 위반하지 않습니다.
- 절대 경로·개인 폴더를 쓰지 않습니다. 저장소 루트 기준 상대 경로만 씁니다.
- 실패한 호출은 조용히 넘기지 말고 로그에 남깁니다. 결측과 실패는 서로 다른 결과입니다.

## 현재 파일

| 파일 | 담당 |
|---|---|
| `solar_client.py` | Solar Pro 4 호출 (BAZE Gateway, OpenAI 호환). 키는 `BAZE_API_KEY` 환경변수 |
| `03_fetch_aopwiki.py` | AOP-Wiki 수집. 사건·KER·스트레서·AOP network·작성 상태 |

### `03_fetch_aopwiki.py`

물질 리스트와 무관하게 실행할 수 있습니다. 부작용(AO)에서 거슬러 오르는 쪽의 뼈대를 만듭니다.

```bash
python scripts/03_fetch_aopwiki.py                # configs 의 target.aop_ids 사용
python scripts/03_fetch_aopwiki.py 10 57 646      # AOP ID 직접 지정
python scripts/03_fetch_aopwiki.py --dry-run 10   # 받을 목록만 확인
```

출력 (`data/raw/aopwiki_*_<날짜>.csv`):

| 파일 | 답하는 질문 |
|---|---|
| `aops` | 대상 AOP의 제목과 작성 상태는? 인용해도 되는가? |
| `events` | 이 AOP는 어떤 사건(MIE/KE/AO)으로 이루어져 있는가? |
| `kers` | 사건 사이의 방향성 관계와 근거 수준은? |
| `stressors` | 대표 스트레서로 기록된 물질은? |
| `event_membership` | 이 사건을 공유하는 다른 AOP는? (**AOP network 근거**) |

- 모든 행에 `source_url` 과 `retrieved`(조회일)를 남깁니다.
- 실행할 때마다 `data/sources_manifest.csv` 에 5행을 **자동 기록**합니다 (파일 해시 포함).
- 작성 상태에 `do not cite` 가 있으면 `citable=no` 로 판정합니다. 해당 AOP는 근거로 인용하지 않고 구조 설명에만 씁니다.
- 호출 간격과 재시도는 `configs/` 의 `collection.request` 를 따릅니다.

**검증 완료 (2026-12-15):** AOP 10·57·646 으로 실행해 수업 예시 데이터와 사건·KER·근거 수준·스트레서·작성 상태가 모두 일치함을 확인했습니다. 검증용 산출물은 대상 AO가 확정되지 않아 `data/` 에서 지웠습니다.

## 예정 파일

| 파일 | 담당 |
|---|---|
| `01_resolve_identifiers.py` | 물질명 → PubChem CID / InChIKey / ChEMBL ID |
| `02_fetch_chembl_activities.py` | 물질별 표적 활성 |
| `03_fetch_aop_wiki.py` | 대상 AO의 KE·KER·AOP network |
| `04_fetch_ctd.py` | 물질–유전자, 물질–질환 문헌 연결 |
| `05_fetch_pathways.py` | 유전자 → Reactome/KEGG pathway |
| `06_fetch_bonus.py` | ClinicalTrials.gov, ClinPGx (추가 점수 항목) |
