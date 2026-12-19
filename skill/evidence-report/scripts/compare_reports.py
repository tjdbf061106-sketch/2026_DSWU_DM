# -*- coding: utf-8 -*-
"""제출본과 재현본의 **구성**을 대조한다. 문장이 같은지는 보지 않는다.

이 게이트웨이는 temperature=0 에서도 결정적이지 않다. 같은 프롬프트가
다른 글을 낸다. 그러므로 문장 단위 대조는 성립하지 않고, 재현되었는지는
보고서의 구성과 수치로 판단해야 한다.

사용:
    python skill/evidence-report/scripts/compare_reports.py 제출본.md 재현본.md
"""
from __future__ import annotations

import pathlib
import re
import sys

# 보고서가 반드시 담아야 하는 핵심 수치. 표기(쉼표 유무)는 다를 수 있으므로
# 숫자만 비교한다. 이 값들이 전부 살아 있으면 결론이 보존된 것이다.
KEY_NUMBERS = [
    "42", "320", "373", "589", "63", "48", "860", "4722", "8836",
    "33", "117", "5709", "2499", "27", "164", "2778", "234", "19", "598",
]

REQUIRED = {
    "DB 추출 정보 표": r"\|\s*db_key\s*\|",
    "매핑 감사 표": r"(mapping|audit|step)[^|\n]*\|",
    "쌍 점수 표": r"substance_a\s*\|",
    "민감도 표": r"^\|\s*(baseline|condition|Apnea)",
    "상호작용 세 유형": r"antagonistic",
    "혼합 실험 부인": r"no mixture experiment|mixture (toxicity|experiment) was never",
}


def digits(text: str) -> str:
    """쉼표를 뺀 숫자 문자열. 2,499 와 2499 를 같게 본다."""
    return re.sub(r"(?<=\d),(?=\d)", "", text)


def profile(path: pathlib.Path) -> dict:
    t = digits(path.read_text(encoding="utf-8"))
    return {
        "path": path,
        "절": len(re.findall(r"^## \d+\.", t, re.M)),
        "표": len(re.findall(r"^\|[ -]*-{2,}", t, re.M)),
        "그림": len(re.findall(r"\*\*Figure", t)),
        "한글": len(re.findall(r"[가-힣]", t)),
        "글자": len(t),
        "수치": {n: t.count(n) > 0 for n in KEY_NUMBERS},
        "필수": {k: bool(re.search(v, t, re.M | re.I)) for k, v in REQUIRED.items()},
        "유형단정": len(re.findall(
            r"(pair|combination)[^.]{0,40}\b(is|are)\s+(additive|synergistic|antagonistic)",
            t, re.I)),
    }


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__)
        return 2
    a, b = (profile(pathlib.Path(x)) for x in argv)
    print(f"  제출본 {a['path']}\n  재현본 {b['path']}\n")

    problems = []
    print("  구성")
    for k in ("절", "표", "그림"):
        same = a[k] == b[k]
        print(f"    {k:4s} 제출 {a[k]:3d} · 재현 {b[k]:3d}   {'일치' if same else '다름'}")
        if not same:
            problems.append(f"{k} 수가 다르다 ({a[k]} vs {b[k]})")

    miss = [n for n in KEY_NUMBERS if a["수치"][n] and not b["수치"][n]]
    print(f"\n  핵심 수치 {len(KEY_NUMBERS)}개 중 재현본에 없는 것: "
          f"{len(miss)}개 {miss if miss else ''}")
    if miss:
        problems.append(f"핵심 수치 {len(miss)}개가 재현본에 없다: {', '.join(miss)}")

    print("\n  필수 요소")
    for k in REQUIRED:
        ok = b["필수"][k]
        print(f"    {'O' if ok else 'X'}  {k}")
        if a["필수"][k] and not ok:
            problems.append(f"필수 요소가 재현본에 없다: {k}")

    print(f"\n  한글    제출 {a['한글']} · 재현 {b['한글']}")
    if b["한글"]:
        problems.append(f"재현본에 한글이 {b['한글']}자 있다 (영문 보고서여야 한다)")
    print(f"  유형단정 제출 {a['유형단정']} · 재현 {b['유형단정']}  "
          "(둘 다 0이어야 한다)")
    if b["유형단정"]:
        problems.append("재현본이 특정 쌍을 상가·상승·길항으로 단정했다")

    d = b["글자"] - a["글자"]
    print(f"  글자    제출 {a['글자']:,} · 재현 {b['글자']:,} "
          f"({d:+,}) — 분량 차이는 문제가 아니다")

    if problems:
        print(f"\n  구성이 다릅니다. 문제 {len(problems)}개:")
        for p in problems:
            print("   -", p)
        return 1
    print("\n  구성이 재현되었습니다. 문장 표현은 달라도 됩니다.")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main(sys.argv[1:]))
