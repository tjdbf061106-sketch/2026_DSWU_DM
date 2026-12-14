# report/ — 최종 보고서

`skill/SKILL.md`를 읽은 **Solar Pro 4**가 생성한 최종 보고서를 이 폴더에 저장합니다.

| 항목 | 기준 |
|---|---|
| 파일명 | `final_report.docx` 또는 `final_report.pdf` |
| 언어 | **영문** |
| 분량 | **20쪽 이하** (동점 시 더 짧은 쪽이 유리) |
| 본문 크기 | 11pt |
| 근거 | 모든 수치·표·그림이 `experiment/`의 실제 산출물과 연결 |

## Solar Pro 4 호출

`scripts/solar_client.py` 가 BAZE API Gateway 경유로 `solar-pro4` 를 호출합니다. 설정과 확인 방법은 [`docs/environment.md`](../docs/environment.md#solar-pro-4-호출) 에 있습니다.

응답의 `model` 필드(`solar-pro4-260806` 형태)를 생성 기록에 남겨 실제 사용 모델의 근거로 삼습니다.

## 생성 스크립트

보고서를 만든 스크립트(`build_report.py`)도 이 폴더에 함께 둡니다. 보고서만 있고 생성 과정이 없으면 재현성 점수에서 깎입니다.

## 생성 기록

보고서를 생성할 때마다 [`generation_log.md`](generation_log.md)에 다음을 남깁니다.

- 생성 날짜
- 사용한 모델과 버전 (**Solar Pro 4**)
- 전달한 프롬프트 / 읽게 한 스킬 파일
- `skill/`의 어떤 규칙을 고쳐서 다시 생성했는지

## 금지

- **보고서 본문을 손으로 고치지 않습니다.** 문체·구성·분량이 마음에 들지 않으면 `skill/`의 프롬프트·코드를 고쳐 **재생성**합니다. 보고서만 고치면 채점자의 재현 시험에서 같은 문제가 그대로 나옵니다.
- 다른 모델이 쓴 보고서를 Solar Pro 4가 썼다고 적지 않습니다.

> 현재는 실행 전이므로 보고서 파일이 없습니다.
