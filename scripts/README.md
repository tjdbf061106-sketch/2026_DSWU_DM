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

## 예정 파일

| 파일 | 담당 |
|---|---|
| `01_resolve_identifiers.py` | 물질명 → PubChem CID / InChIKey / ChEMBL ID |
| `02_fetch_chembl_activities.py` | 물질별 표적 활성 |
| `03_fetch_aop_wiki.py` | 대상 AO의 KE·KER·AOP network |
| `04_fetch_ctd.py` | 물질–유전자, 물질–질환 문헌 연결 |
| `05_fetch_pathways.py` | 유전자 → Reactome/KEGG pathway |
| `06_fetch_bonus.py` | ClinicalTrials.gov, ClinPGx (추가 점수 항목) |
