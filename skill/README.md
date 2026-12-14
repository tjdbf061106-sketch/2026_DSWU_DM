# skill/ — 보고서 생성 지침

채점 항목 중 20점이 "링크만 받은 에이전트가 비슷한 보고서를 쓰는가"입니다. 이 폴더가 그 답입니다.

## 파일

| 파일 | 역할 |
|---|---|
| [`SKILL.md`](SKILL.md) | 메인 지침 — 읽는 순서, 절대 규칙, 필수 내용 |
| [`report_instructions.md`](report_instructions.md) | 섹션 구성, 쪽 상한, 문체, 금지 표현 |
| [`evidence_map.md`](evidence_map.md) | 주장 → 근거 파일/열 연결 지도 |
| [`evidence-report/SKILL.md`](evidence-report/SKILL.md) | 에이전트 하네스에 설치하는 스킬 패키지 |
| `evidence-report/scripts/` | 반복 실행할 점검 코드 (선택) |

## 설치

```bash
mkdir -p .agents/skills
cp -r skill/evidence-report .agents/skills/evidence-report
# 저장소 루트에서 에이전트를 연다
```

에이전트에서 `$evidence-report`를 입력하면 목록에 `[Skill]`로 나타납니다. `/skills`로 설치 목록을 확인할 수 있습니다.

> 하네스마다 스킬 폴더 이름이 다릅니다 (`.agents/skills/`, `.opencode/skills/` 등). 실제로 사용한 경로를 `report/generation_log.md`에 기록하세요.

## 고치는 방법

보고서가 어색하거나 내용이 빠졌을 때:

| 증상 | 고칠 파일 |
|---|---|
| 근거 없는 문장이 들어감 | `SKILL.md` 절대 규칙 |
| 분량 초과 | `report_instructions.md` §1 쪽 상한, §6 |
| 문체가 장황함 | `report_instructions.md` §2 |
| 상승작용을 단정함 | `report_instructions.md` §3 금지 표현 |
| 어떤 파일을 봐야 할지 몰라 함 | `evidence_map.md` |
| 필수 내용이 빠짐 | `SKILL.md` 필수 내용 표 |

**보고서 본문을 직접 고치지 않습니다.** 스킬을 고치고 재생성한 뒤, 무엇을 고쳤는지 `report/generation_log.md`에 남깁니다.

## 자기 점검

제출 전에 GitHub에서 이 폴더의 파일을 직접 열어 보고, 아래를 확인합니다.

- [ ] 보고서 필수 내용 5가지가 스킬에 모두 적혀 있는가
- [ ] 스킬만 읽고도 어떤 파일을 봐야 할지 알 수 있는가
- [ ] 데이터가 없을 때의 행동(멈추고 보고)이 적혀 있는가
- [ ] 금지 표현과 분량 규칙이 구체적인가
