"""근거표의 출처가 온전한지 점검한다.

스킬의 절대 규칙 1번("원본 레코드 ID가 없으면 그 주장을 쓰지 않는다")을
사람이 눈으로 보지 않고 확인하기 위한 스크립트다.

저장소 루트에서 실행한다:
    python skill/evidence-report/scripts/check_provenance.py

문제가 없으면 종료 코드 0, 하나라도 있으면 1을 돌려준다.
"""
import csv
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[3]

EVIDENCE = ROOT / "experiment" / "results" / "evidence_table.csv"
MANIFEST = ROOT / "data" / "sources_manifest.csv"
LITERATURE = ROOT / "data" / "literature_refs.csv"

# 비어 있으면 그 행을 근거로 쓸 수 없는 열
REQUIRED = [
    "claim_id", "source_db", "source_record_id",
    "start_node_type", "start_node_id", "start_node_label",
    "relation", "end_node_type", "end_node_id", "end_node_label",
    "evidence_type",
]

# evidence_type 에 허용되는 값. 관측과 추론을 섞지 않기 위해 고정한다.
EVIDENCE_TYPES = {
    "db_recorded", "db_recorded_quantitative", "analyst_inferred",
}


def read(path):
    """BOM 을 떼고 읽는다. Excel 이 저장한 CSV 는 앞에 BOM 이 붙는다."""
    with open(path, encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def main():
    problems = []
    notes = []

    for path in (EVIDENCE, MANIFEST, LITERATURE):
        if not path.exists():
            problems.append(f"파일 없음: {path.relative_to(ROOT).as_posix()}")
    if problems:
        for p in problems:
            print("  문제:", p)
        return 1

    rows = read(EVIDENCE)
    manifest = read(MANIFEST)
    lit = read(LITERATURE)
    notes.append(f"근거표 {len(rows)}행 · 매니페스트 {len(manifest)}행 · 문헌 {len(lit)}편")

    # 1. 필수 열이 비어 있는 행
    for col in REQUIRED:
        if rows and col not in rows[0]:
            problems.append(f"근거표에 열이 없음: {col}")
            continue
        empty = [r["claim_id"] for r in rows if not (r.get(col) or "").strip()]
        if empty:
            problems.append(
                f"{col} 이(가) 빈 행 {len(empty)}개 (예: {', '.join(empty[:3])})")

    # 2. claim_id 중복
    ids = [r.get("claim_id", "") for r in rows]
    dup = {i for i in ids if ids.count(i) > 1} if len(ids) < 20000 else set()
    if dup:
        problems.append(f"claim_id 중복 {len(dup)}개 (예: {sorted(dup)[:3]})")

    # 3. evidence_type 이 정해 둔 값인가
    bad = sorted({r.get("evidence_type", "") for r in rows} - EVIDENCE_TYPES)
    if bad:
        problems.append(f"모르는 evidence_type: {bad}")

    # 4. 근거표가 쓴 DB 가 매니페스트에 기록돼 있는가
    #    "(this analysis)" 는 DB 가 아니라 이 분석 자신이므로 뺀다.
    used = {r.get("source_db", "") for r in rows} - {"(this analysis)", ""}
    declared = {r.get("db_key", "") for r in manifest}
    undeclared = sorted(used - declared)
    if undeclared:
        problems.append(
            f"매니페스트에 없는 DB 를 근거표가 사용: {undeclared}")

    # 5. 추론 행이 관측 행으로 둔갑하지 않았는가
    inferred = [r for r in rows if r.get("evidence_type") == "analyst_inferred"]
    leaked = [r["claim_id"] for r in inferred
              if (r.get("source_db") or "") not in ("(this analysis)", "")]
    if leaked:
        problems.append(
            f"analyst_inferred 인데 DB 출처가 붙은 행 {len(leaked)}개 "
            f"(예: {', '.join(leaked[:3])})")
    notes.append(f"관측 {len(rows) - len(inferred)}행 · 추론 {len(inferred)}행")

    # 6. 사용 불가 표시가 있는 DB 를 결론 근거로 썼는가
    not_citable = {r["db_key"] for r in manifest
                   if (r.get("citable") or "").strip().lower() == "no"}
    if not_citable:
        used_nc = sorted(used & not_citable)
        if used_nc:
            notes.append(
                f"주의: citable=no 인 DB 가 근거표에 있음 {used_nc}. "
                "네트워크 구조 설명에만 쓰고 결론 근거로 인용하지 말 것.")

    # 7. 문헌 12편에 저자·연도·URL 이 다 있는가 (보고서 필수 내용 4번)
    for r in lit:
        for col in ("authors", "year", "url"):
            if not (r.get(col) or "").strip():
                problems.append(f"문헌 {r.get('ref_id')} 의 {col} 이(가) 비어 있음")

    # 8. 종이 비어 있는 행은 결론에서 빼야 한다 (절대 규칙 6·12번)
    no_species = sum(1 for r in rows
                     if (r.get("species") or "").strip() in ("", "unknown"))
    if no_species:
        notes.append(
            f"참고: 종이 unknown 인 행 {no_species}개. "
            "'조건 미상'으로 표시하고 결론에서 제외할 것.")

    for n in notes:
        print("  ", n)
    if problems:
        print(f"\n  문제 {len(problems)}개:")
        for p in problems:
            print("   -", p)
        return 1
    print("\n  출처 점검 통과.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
