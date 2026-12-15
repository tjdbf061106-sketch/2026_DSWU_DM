# 점검 스크립트

보고서를 사람이 눈으로 검사하지 않고 확인하기 위한 스크립트입니다.
저장소 루트에서 실행하고, 절대 경로를 쓰지 않습니다.

| 파일 | 하는 일 | 종료 코드 |
|---|---|---|
| `check_provenance.py` | 근거표·매니페스트·문헌의 출처 누락 점검 | 통과 0 / 문제 1 |
| `check_report_length.py` | 생성된 보고서의 쪽 수·글꼴·영문 여부 확인 | 통과 0 / 문제 1 |

```bash
python skill/evidence-report/scripts/check_provenance.py
python skill/evidence-report/scripts/check_report_length.py report/final_report.docx
```

## check_provenance.py 가 보는 것

스킬의 절대 규칙을 기계가 확인할 수 있는 형태로 옮긴 것입니다.

1. 필수 열이 빈 행이 있는가 (규칙 1: 레코드 ID 없으면 근거가 아니다)
2. `claim_id` 가 중복되는가
3. `evidence_type` 이 정해 둔 세 값 안에 있는가
4. 근거표가 쓴 DB 가 매니페스트의 `db_key` 에 선언돼 있는가
5. `analyst_inferred` 행에 DB 출처가 잘못 붙지 않았는가 (규칙 2: 관측과 추론을 섞지 않는다)
6. `citable = no` 인 DB 를 쓰고 있는가 (규칙 10)
7. 문헌 12편에 저자·연도·URL 이 다 있는가 (보고서 필수 내용 4번)
8. 종이 `unknown` 인 행이 몇 개인가 (규칙 6·12: 조건 미상은 결론에서 제외)

4번과 5번은 실제로 문제를 잡았습니다. 매니페스트는 DB 를
`CTD (Comparative Toxicogenomics Database)` 로 적고 근거표는 `CTD` 로 적고 있어서
둘이 맞지 않았고, Reactome 은 근거표가 718행을 인용하면서도 매니페스트에
자기 행이 없었습니다. 그래서 매니페스트에 `db_key` 열과 SRC013(Reactome) 을
추가했습니다. 이름을 느슨하게 부분일치시키는 대신 대조용 키를 따로 둔 것은,
부분일치가 `ChEMBL` 과 `ChEMBL + INCB 대조표` 를 같다고 보는 바람에
진짜 누락을 가려 버리기 때문입니다.

## check_report_length.py 가 보는 것

- **쪽 수**: PDF 는 파일에 쪽 수가 들어 있어 정확히 셉니다. DOCX 는 쪽 수가
  파일에 없고 Word 가 열 때 정해지므로, 단어 수와 표·그림 수로 어림잡습니다.
  상한의 90% 를 넘으면 Word 로 직접 확인하라고 알립니다.
- **글꼴**: 본문 11pt 인지 봅니다.
- **영문 여부**: 한글이 한 글자라도 섞여 있으면 문제로 잡습니다.
- 보고서가 아직 없으면 실패가 아니라 "없다"고만 알리고 0 을 돌려줍니다.
