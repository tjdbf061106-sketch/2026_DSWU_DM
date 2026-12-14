# data/ — DB 추출본

원천 DB 전체가 아니라 **분석에 필요한 만큼만** 추출해 보관합니다. 추출할 때마다 `sources_manifest.csv`에 한 행을 기록합니다.

> 현재는 실행 전이므로 템플릿만 있습니다. 임의의 값으로 채우지 않습니다.

## 구성

| 경로 | 내용 |
|---|---|
| `chemical_list.csv` | **분석 대상 물질 42개.** `scripts/02_select_substances.py` 가 규칙으로 생성 (손으로 고치지 않는다) |
| `raw/INCB_PubChem_crossref.xlsx` | 원본 리스트 (INCB Yellow/Green List ↔ PubChem 대조표, 수업 제공) |
| `raw/incb_db_coverage_*.csv` | 320개 고유 화합물의 DB 수록 현황 |
| `raw/incb_excluded_rows_*.csv` | 구조가 없어 제외한 33행과 사유 |
| `chemical_list.template.csv` | (참고용 빈 템플릿) |
| `sources_manifest.csv` | **모든 추출의 출처 기록.** 비어 있으면 DB 활용 점수를 받을 수 없다 |
| `raw/` | DB에서 받은 그대로의 응답(JSON/CSV). 가공하지 않는다 |
| `processed/` | 분석에 바로 쓰는 정리본. 생성 코드는 `scripts/`에 있다 |

## 규칙

- `raw/`의 파일은 **수작업으로 고치지 않습니다.** 고쳐야 하면 `scripts/`의 코드에서 고치고 `processed/`에 저장합니다.
- 파일명은 `<db>_<내용>_<YYYYMMDD>.csv` 형식으로 추출일을 넣습니다. 예: `chembl_activities_20261220.csv`
- 용량이 큰 벌크 다운로드는 커밋하지 않습니다. 대신 다운로드 URL·버전·파일 해시를 `sources_manifest.csv`에 적습니다.
- **사용 불가 표시가 있는 레코드**(예: AOP-Wiki의 `Under development: Do not cite`)는 `citable=no`로 기록하고, 근거가 아니라 **구조 설명에만** 사용합니다.
- 라이선스상 재배포가 불가능한 DB는 **추출본을 커밋하지 않고** 질의 조건과 재현 스크립트만 남깁니다. 그 사실을 `license`·`redistributable` 열에 기록합니다.

## sources_manifest.csv 열

| 열 | 설명 |
|---|---|
| `entry_id` | 기록 고유 ID (`SRC001`) |
| `db_name` | DB 이름 |
| `question` | **이 추출이 답하는 질문** (채점 항목) |
| `access_method` | `REST API` / `웹 다운로드` / `배치 쿼리` |
| `endpoint_or_url` | 실제 호출한 URL 또는 페이지 |
| `query_or_filter` | 질의 조건·필터 전문 |
| `accessed` | 접근일 YYYY-MM-DD |
| `db_version` | DB 릴리스 버전 (알 수 있으면) |
| `output_file` | 저장한 파일 경로 |
| `record_count` | 레코드 수 |
| `id_type` | 이 파일이 들고 있는 기준 식별자 |
| `script` | 생성한 스크립트 경로 |
| `sha256` | 파일 해시 |
| `license` | 라이선스 |
| `citable` | `yes`/`no` — 근거로 인용 가능한가. 예: AOP-Wiki의 "Do not cite" 상태 AOP는 `no` |
| `redistributable` | `yes`/`no` — 저장소에 올려도 되는가 |
| `notes` | 제한 사항, 주의점 |
