# 보고서 생성 기록

과제 규칙에 따라 최종 보고서는 **Solar Pro 4** 가 `skill/` 을 읽고 작성했습니다.
사람이 쓴 문장은 보고서에 없습니다.

| 항목 | 값 |
|---|---|
| 모델 | `solar-pro4` (게이트웨이 응답 버전 `solar-pro4-260806`) |
| 경로 | BAZE API Gateway, OpenAI 호환 `/chat/completions` |
| temperature | 0.0 (재생성 변동을 줄이기 위함) |
| max_tokens | 4096 / 섹션 |
| 생성일 | 2026-12-15 |
| 결과 | `report/final_report.md` → `report/final_report.docx` |

## 어떻게 만들었는가

```
skill/SKILL.md + report_instructions.md + evidence_map.md   (지시)
          +
report/build_context.py 가 저장소에서 센 수치와 표          (근거)
          ↓
      Solar Pro 4, 섹션 10개를 따로 호출
          ↓
report/final_report.md → md_to_docx.py → final_report.docx
```

**수치는 모델이 세지 않습니다.** `build_context.py` 가 원본 CSV 에서 직접 세어
완성된 마크다운 표로 넘기고, 모델은 그것을 문장으로 옮기기만 합니다. 모델이
숫자를 다시 계산하면 틀릴 수 있기 때문입니다.

섹션을 따로 호출한 이유는 근거표 8,836행을 한 번에 넘길 수 없고, 섹션마다
필요한 근거가 다르기 때문입니다. 어느 섹션에 무엇을 넘기는지는
`build_report.py` 의 `SECTIONS` 표에 적혀 있습니다.

## 생성 이력

| 회차 | 범위 | 결과 | 왜 다시 했는가 |
|---|---|---|---|
| 1 | 전체 10개 섹션 | 전부 `finish=stop`, 31,331자 | — |
| 2 | 2·3절 | 재생성 | **한글 119군데.** 원본 CSV 의 `question`·`reason` 열이 한국어라 모델이 표를 그대로 옮겨 적었다. 모델에게 번역을 시키면 숫자까지 건드릴 수 있으므로, 매니페스트에 `question_en`, 감사표에 `stage_en`·`reason_en`·`join_key_en` 등 영문 열을 추가해 데이터 층에서 해결했다 |
| 3 | 4절 | 재생성 | **"특이 표적을 공유하는 건 이 세 쌍뿐"이라고 썼으나 실제로는 55쌍.** 표를 15행으로 잘라 주면서 잘렸다고 말하지 않아 모델이 보이는 것을 전부라고 보았다. `table()` 이 잘린 표마다 "이것은 N개 중 처음 몇 개인 표본이다" 를 붙이도록 고치고, 노드 내역과 쌍 통계를 `network_size` 로 따로 넘겼다 |
| 후처리 | 그림 번호 | `fix_figure_numbers.py` | 섹션을 따로 생성하므로 5절이 자기 그림을 "Figure 1" 로 매겼다. 파일명의 번호를 따라 교정. 번호 표기만 바꾸고 캡션 문장은 건드리지 않는다 |

## 점검 결과

```
check_provenance.py       출처 점검 통과 (근거표 8,836행 · 매니페스트 13행 · 문헌 12편)
check_report_length.py    제출 조건 점검 통과
```

| 조건 | 요구 | 결과 |
|---|---|---|
| 언어 | 영문 | 한글 0자 |
| 분량 | 20쪽 이하 | 약 10.7쪽 (`report_instructions.md` 내부 목표 13쪽도 충족) |
| 본문 글꼴 | 11pt | 11pt (표 8.5pt, 캡션 9pt) |
| 표 | 5개 이상 | 7개 |
| 그림 | 5개 이상 | 5개 (`experiment/figures/` 의 전부) |
| 금지 표현 | 없을 것 | 0건. "synerg" 는 *"no pair is reported as synergistic"* 한 번뿐으로, 규칙을 지키는 문장 |

핵심 수치(노드 539 · 간선 3,895 · 근거표 8,836행 · 사람 쌍 351 · 표적 비공유
수렴 쌍 48 · 물질 42 · 교차계열 209 · 특이표적 공유 55)가 모두
`run_metadata.json` 과 일치하는 것을 대조해 확인했습니다.

## 다시 만들려면

```bash
python report/build_report.py            # 전체
python report/build_report.py 4          # 특정 섹션만
python report/fix_figure_numbers.py
python report/md_to_docx.py
python skill/evidence-report/scripts/check_report_length.py
```

`BAZE_API_KEY` 가 저장소 루트의 `.env` 에 있어야 합니다. `.env` 는 커밋하지
않습니다. 문체나 구성을 바꾸려면 보고서를 손으로 고치지 말고
`skill/report_instructions.md` 를 고친 뒤 다시 생성합니다.
