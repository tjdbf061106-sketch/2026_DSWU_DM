# 추가 분석 — 정신질환 연관과 개인차

생성 2026-12-16 · `experiment/build_s10_analysis.py`

## 1. 정신질환·인지 결과 (CTD)

- 연관 **338행** · 질환 **28종** · 물질 **33개**
- `therapeutic` **117행 제외** — 치료에 쓰이는 관계는 유해 결과가 아니다

| 질환 | 연관 행 수 | 고유 물질 수 |
|---|---:|---:|
| Substance Withdrawal Syndrome | 65 | 29 |
| Substance-Related Disorders | 28 | 17 |
| Cognition Disorders | 27 | 17 |
| Memory Disorders | 24 | 14 |
| Psychoses, Substance-Induced | 23 | 15 |
| Amnesia | 22 | 14 |
| Anxiety Disorders | 20 | 12 |
| Hallucinations | 20 | 18 |
| Depressive Disorder | 17 | 14 |
| Delirium | 15 | 14 |
| Bipolar Disorder | 12 | 11 |
| Sleep Wake Disorders | 12 | 12 |
| Sleep Initiation and Maintenance Disorders | 10 | 10 |
| Schizophrenia | 8 | 4 |

> Substance Withdrawal Syndrome 가 29개 물질로 가장 넓다 (연관 행은 65행). 모든 계열에 걸쳐 나타난다.
> 환각·인지장애·기억장애는 계열을 가리지 않고 기록된다.

## 2. 개인차 — 약물유전체 (ClinPGx)

- 주석 **209행** · 유전자 **79개**
- 근거 수준: Level 1A 3행 · Level 2A 3행 · Level 3 184행 · Level 4 19행

### 근거 수준이 높은 주석 (Level 1A/2A)

| 수준 | 물질 | 유전자 | 종류 | 내용 |
|---|---|---|---|---|
| 1A | CODEINE | CYP2D6 | Metabolism/PK | CYP2D6*1, CYP2D6*1xN, CYP2D6*2, CYP2D6*2xN, CYP2D6*3, CYP2D6*4, CYP2D6*5, CYP2D6*6, CYP2D6 |
| 1A | CODEINE | CYP2D6 | Toxicity | CYP2D6*1, CYP2D6*1xN, CYP2D6*2, CYP2D6*2xN; codeine; Pain (level 1A Toxicity) |
| 1A | CODEINE | CYP2D6 | Efficacy | CYP2D6*1, CYP2D6*4, CYP2D6*5, CYP2D6*6, CYP2D6*17, CYP2D6*40; codeine; Pain (level 1A Effi |
| 2A | FENTANYL | CYP3A4 | Dosage | rs2242480 (CYP3A4); fentanyl; Pain, Postoperative (level 2A Dosage) |
| 2A | OXYCODONE | CYP2D6 | Metabolism/PK | CYP2D6*1, CYP2D6*1xN, CYP2D6*2, CYP2D6*2xN, CYP2D6*3, CYP2D6*4, CYP2D6*5, CYP2D6*6, CYP2D6 |
| 2A | CLOBAZAM | CYP2C19 | Metabolism/PK | CYP2C19*1, CYP2C19*2, CYP2C19*3; clobazam or norclobazam; Epilepsy (level 2A Metabolism/PK |

### 이 프로젝트의 AO 와 직접 이어지는 사례

**CODEINE × CYP2D6 (Level 1A, Toxicity)**

CYP2D6 초고속 대사자는 코데인을 모르핀으로 빠르게 전환해 혈중 모르핀이 급등한다.
그 결과가 **호흡 억제** — 이 프로젝트가 고른 AO 와 같다.
즉 개인차가 같은 유해 결과로 가는 **또 하나의 경로**다.
물질 조합뿐 아니라 **물질 × 유전형** 조합도 같은 결과를 낳는다.

| 층 | 예 | 자료원 |
|---|---|---|
| 약력학 | 여러 물질이 GABA-A 를 함께 강화 | ChEMBL |
| 약동학 | ALPRAZOLAM + FENTANYL 이 CYP3A4 공유 | ClinPGx · CTD |
| **개인차** | **CYP2D6 초고속 대사자 + CODEINE** | **ClinPGx (1A)** |

### 여러 물질에 걸치는 유전자

| 유전자 | 영향받는 물질 수 | 물질 |
|---|---:|---|
| ABCB1 | 6 | CODEINE, FENTANYL, METHYLPHENIDATE, MORPHINE, OXYCODONE, PHENOBARBITAL |
| OPRM1 | 6 | AMFETAMINE, COCAINE, CODEINE, FENTANYL, MORPHINE, OXYCODONE |
| CYP2C19 | 4 | CARISOPRODOL, CLOBAZAM, DIAZEPAM, MDMA |
| COMT | 4 | FENTANYL, METHYLPHENIDATE, MORPHINE, OXYCODONE |
| UGT2B7 | 4 | CODEINE, FENTANYL, MORPHINE, OXYCODONE |
| CYP3A4 | 4 | ALPRAZOLAM, FENTANYL, MIDAZOLAM, OXYCODONE |
| CYP3A5 | 4 | DEXTROPROPOXYPHENE, FENTANYL, MIDAZOLAM, OXYCODONE |
| CYP2D6 | 4 | CODEINE, FENTANYL, METHYLPHENIDATE, OXYCODONE |
| OPRD1 | 3 | COCAINE, FENTANYL, OXYCODONE |
| OPRK1 | 2 | COCAINE, MORPHINE |
| UGT2B15 | 2 | LORAZEPAM, OXAZEPAM |
| DRD2 | 2 | COCAINE, METHYLPHENIDATE |

## 3. 한계

- ClinPGx 주석의 대부분이 **Level 3(낮음)** 이다. 수를 세는 것만으로 강도를 말할 수 없다.
- 조회되지 않은 물질 3개(NIMETAZEPAM · AMINEPTINE · METHAQUALONE)는 **'근거 없음'이 아니라 'DB 미수록'** 이다.
- CTD 의 정신질환 연관은 문헌 보고에 기반하므로, 많이 연구된 물질에 치우친다.
  COCAINE·DIAZEPAM·MORPHINE 이 상위인 것은 위험도 순서가 아니라 연구량 순서일 수 있다.
