# 후보 데이터베이스 조사

> **주의:** 아래는 조사·설계용 후보 목록입니다. 접근 방법·라이선스·필드 구성은 **실제로 접속해 확인한 뒤** `data/sources_manifest.csv`에 확정 값을 기록하세요. 이 문서의 내용 자체는 근거가 아닙니다.
>
> 채점 기준은 "어느 DB가 **어떤 질문에** 답했는가"입니다. DB 이름만 나열하면 점수가 되지 않으므로, 아래 **담당 질문** 열을 보고서 표에 그대로 쓸 수 있게 유지하세요.

## 1. 축이 되는 식별자

연결은 이름이 아니라 **식별자**로 합니다. 이름이 비슷하다는 이유만으로 합치지 않습니다.

| 노드 종류 | 기준 식별자 | 보조 식별자 |
|---|---|---|
| 화학물질 | PubChem CID | ChEMBL ID, CAS RN, InChIKey, DrugBank ID |
| 단백질(표적) | UniProt accession | ChEMBL target ID, PDB ID |
| 유전자 | NCBI Gene ID | HGNC symbol, Ensembl ID |
| Pathway | Reactome ID | KEGG ID, WikiPathways ID, GO term |
| 주요 사건 / 부작용 | AOP-Wiki KE / AO ID | — |
| 질환 | MeSH ID | MONDO, DOID, ICD |
| 부작용 용어 | MedDRA PT | — |
| 유전 변이 | rsID | star allele (예: CYP2D6*4) |

**InChIKey**는 구조 기반이라 동의어 충돌을 거를 때 가장 안전합니다. 물질 매핑은 InChIKey로 검증하는 것을 권장합니다.

## 2. 물질 중심 (4.1)

| DB | 담당 질문 | 얻는 필드 | 접근 | 비고 |
|---|---|---|---|---|
| **PubChem** | 이 물질의 표준명·동의어·구조·ID는? 어떤 assay에서 측정됐나? | CID, IUPAC name, synonyms, InChIKey, SMILES, BioAssay AID, activity outcome | PUG-REST API | 공개. 동의어가 매우 많아 필터 필요 |
| **ChEMBL** | 이 물질이 어느 표적에 얼마나 활성인가? | molecule ChEMBL ID, target ChEMBL ID, assay ID, standard_type(IC50/Ki/EC50), value, unit, organism, pChEMBL | REST API / 이 세션의 ChEMBL 커넥터 | 활성값에 confidence score 있음. 종(organism) 반드시 기록 |
| **CTD** (Comparative Toxicogenomics DB) | 이 물질이 어떤 유전자·질환과 문헌에서 연결됐나? | chemical-gene interaction, interaction type, organism, PMID, chemical-disease association | 웹 배치 쿼리 / 다운로드 | **혼합독성 가설의 핵심 DB.** 학술 이용 조건 확인 필요 |
| **Tox21 / ToxCast (ICE, CompTox)** | 이 물질이 어느 in vitro 독성 assay에서 활성이었나? | assay endpoint name, AC50, hit call | EPA CompTox Dashboard / ICE | 신경독성 관련 endpoint 선별 가능 |
| **DrugBank** | 승인 약물의 표적·대사효소·상호작용은? | target, enzyme, transporter, drug interaction | 다운로드 | **라이선스 제한 있음.** 학술 사용 조건 확인 후 사용 여부 결정 |

## 3. 부작용 / 질환 중심 (4.2)

| DB | 담당 질문 | 얻는 필드 | 접근 | 비고 |
|---|---|---|---|---|
| **AOP-Wiki** | 이 부작용(AO) 앞에 어떤 사건이 있나? | AOP ID, MIE/KE/AO ID, KER ID, KER 근거 수준(높음/보통/낮음), 대표 stressor | 웹 / AOP-Wiki 다운로드 | **이 프로젝트의 뼈대.** CC BY-SA. 공유 KE로 AOP network 구성 |
| **Open Targets Platform** | 이 유전자가 신경·정신질환과 얼마나 연관됐나? | target ID, disease ID(EFO), association score, 근거 유형별 점수 | GraphQL API | 근거 유형(유전학/문헌/약물)이 분리돼 있어 지지·반례 비교에 유리 |
| **CTD (질환 쪽)** | 이 질환에 어떤 유전자가 문헌으로 연결됐나? | disease(MeSH), gene, evidence(marker/therapeutic), PMID | 웹 배치 쿼리 | 물질 쪽과 같은 DB라 교차 연결이 쉬움 |
| **ClinicalTrials.gov** | 이 물질이 어떤 조건으로 임상 연구됐나? | NCT ID, condition, intervention, phase, status | REST API v2 | **정신질환 연관성(추가 점수)** 근거. 조건이 신경 종점이 아니면 "아님"으로 기록 |
| **SIDER** | 이 약물의 보고된 부작용은? | drug(STITCH ID), side effect(MedDRA PT), frequency | 다운로드 | 승인 약물에 한정. 업데이트가 오래됨 — 한계로 명시 |
| **FAERS (openFDA)** | 실제 부작용 보고에서 두 물질이 함께 등장하나? | report ID, drug, reaction PT | openFDA API | 보고 편향 큼. **보고 수 ≠ 인과** 를 반드시 명시 |
| **HPO / MONDO / DO** | 신경·정신질환 용어를 어떻게 통일하나? | 용어 ID, 계층 | OLS / 다운로드 | 질환 용어 정규화용 |

## 4. 유전자 · 단백질 · pathway (4.3 연결용)

| DB | 담당 질문 | 얻는 필드 | 접근 |
|---|---|---|---|
| **UniProt** | 표적 단백질의 기준 ID와 기능은? | accession, gene name, organism, function, GO | REST API |
| **NCBI Gene / HGNC** | 유전자 기호를 어떻게 통일하나? | Gene ID, 공식 symbol, alias | E-utilities |
| **Reactome** | 이 유전자가 어떤 pathway에 속하나? | pathway ID, name, hierarchy | ContentService API |
| **KEGG** | 신경전달·약물대사 경로에 포함되나? | pathway ID(hsa*), 구성 유전자 | KEGG REST | 상업적 이용 제한 확인 |
| **STRING** | 두 물질의 표적이 서로 상호작용하나? | protein pair, combined score, evidence channel | API | 점수의 의미(예측 포함)를 보고서에 명시 |
| **Human Protein Atlas** | 이 유전자가 뇌에서 발현되나? | tissue/brain region expression | 다운로드 | 신경 관련성 보강 |

## 5. 추가 점수 항목

| 주제 | DB | 담당 질문 |
|---|---|---|
| 정신질환 연관성 | CTD(질환 문헌) + ClinicalTrials.gov + Open Targets | 물질/표적이 정신질환 노드와 연결되는가. 연결되면 공통 노드 수에 반영 |
| 개인별 부작용 차이 | **ClinPGx** (구 PharmGKB) | 대사 효소 변이(CYP2D6, CYP3A4, CYP2C19 등)에 약물 반응 주석이 있는가. 변이 노드로 추가 |
| 개인별 부작용 차이 (보조) | PharmVar, FDA Table of Pharmacogenomic Biomarkers | star allele 정의, 라벨에 기재된 바이오마커 |

> 수업 확인 사례: prallethrin과 PBO에는 ClinPGx 주석이 없었고, CYP3A4\*22는 다른 약물 맥락이었습니다. **"주석 없음"도 확인한 DB와 날짜를 적으면 근거 있는 결과입니다.**

## 6. 선택적 — 발현 변화 관점

| DB | 담당 질문 | 비고 |
|---|---|---|
| **LINCS (L1000)** | 이 물질을 처리한 세포에서 어떤 유전자 발현이 변했나? | AOP와 반대 방향의 출발점. 발현 변화가 **환자의 부작용을 설명하는지는 알려주지 않음** — 한계로 명시 |

## 7. DB 선택 시 점검

- [ ] 이 DB가 답하는 질문을 한 문장으로 쓸 수 있는가
- [ ] 다른 DB와 공유하는 식별자가 무엇인가
- [ ] 종(species)과 측정 조건이 레코드에 들어 있는가
- [ ] 라이선스·이용 제한이 재배포(= `data/`에 커밋)를 허용하는가
- [ ] 필요한 만큼만 받을 수 있는가 (전체 덤프가 아닌 질의)
- [ ] 접근일과 질의 조건을 `data/sources_manifest.csv`에 남겼는가
- [ ] 두 DB가 **같은 원논문**을 인용하고 있지는 않은가 (독립 근거가 아님)
