# 실행 환경

재현성 체크리스트의 "필요한 패키지·버전과 실행 순서가 문서화되어 있는가" 항목에 해당합니다.

## 기준 환경

| 항목 | 값 |
|---|---|
| OS | Windows 11 Home (10.0.26100) |
| Python | 3.10.11 |
| 가상환경 | 저장소 루트의 `.venv/` (커밋하지 않음) |
| 설치 확인일 | 2026-12-15 |

## 설치

```bash
cd <저장소 루트>
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS / Linux
pip install -r requirements.txt
```

정확히 같은 버전으로 재현하려면 `requirements.lock.txt`를 씁니다.

```bash
pip install -r requirements.lock.txt
```

| 파일 | 용도 |
|---|---|
| `requirements.txt` | 사람이 읽는 목록. 용도별로 묶어 둠 |
| `requirements.lock.txt` | `pip freeze` 결과. 전이 의존성까지 고정 |

## 설치 확인된 주요 버전

| 패키지 | 버전 | 용도 |
|---|---|---|
| pandas | 2.3.3 | CSV·근거표 처리 |
| numpy | 2.2.6 | 수치 계산 |
| matplotlib | 3.10.9 | **보고서 그림 (과제 필수)** |
| networkx | 3.4.2 | 노드 네트워크, 공통 노드 수 계산 |
| requests | 2.34.2 | DB REST API 호출 |
| beautifulsoup4 | 4.15.0 | HTML 파싱 (AOP-Wiki 등) |
| lxml | 6.2.1 | XML/HTML 파서 |
| python-docx | 1.2.0 | 보고서 DOCX 생성 |
| PyYAML | 6.0.4 | `configs/` 설정 읽기 |

## 동작 확인 (2026-12-15)

- matplotlib `Agg` 백엔드로 PNG 생성 ✅
- networkx 공통 노드 계산 ✅
- python-docx 로 DOCX 생성 ✅
- `requests` 로 PubChem PUG-REST 실호출 ✅ (picrotoxin → CID 31304, InChIKey `VJKUPQSHOVKBCO-ZTYBEOBUSA-N`)

## DB 접근 확인 (2026-12-15, 별도 키 없이 200 응답)

| DB | 상태 |
|---|---|
| PubChem PUG-REST | ✅ |
| ChEMBL REST API | ✅ |
| AOP-Wiki | ✅ |
| UniProt REST | ✅ |
| Reactome ContentService | ✅ |
| STRING API | ✅ |
| ClinicalTrials.gov API v2 | ✅ |
| Open Targets GraphQL | ✅ (POST, API v26.9.0) |
| CTD | ⚠️ 302 리다이렉트 — 배치 쿼리 방식 확인 필요 |
| ClinPGx (구 PharmGKB) | ⚠️ 다운로드에 계정이 필요할 수 있음 |

## 외부 의존 (저장소 밖)

| 항목 | 상태 | 비고 |
|---|---|---|
| **Solar Pro 4 API 키** | ❌ 미발급 | `https://api.upstage.ai` 연결은 되나 401. 최종 보고서 생성에 필수이며 다른 모델로 대체 불가 |
| 에이전트 하네스 | 미설치 | 재현 시험(`docs/reproduction_test.md`)에 필요 |
| MS Word | ✅ 설치됨 | DOCX→PDF 변환 시 `docx2pdf`가 사용 가능 |

## 선택 패키지 (필요해지면 설치)

| 패키지 | 언제 |
|---|---|
| `openpyxl` | DB 결과가 Excel일 때 |
| `scipy` | 상가·상승·길항 분류(Bliss 기대값)를 시도할 때 |
| `rdkit` | SMILES → InChIKey 직접 생성, 구조 기반 매핑 검증 |
| `docx2pdf` | 보고서를 PDF로 변환할 때 |

## 주의

- API 키는 파일이 아니라 **환경변수**로 전달합니다. `configs/project.local.yaml`에 적지 않습니다.
- 스크립트는 저장소 루트에서 실행하고 절대 경로를 쓰지 않습니다.
