"""저장소가 스스로 일관적인지 점검한다.

스킬 문서는 실행되지 않으므로 존재하지 않는 파일을 가리켜도 조용하다.
실제로 그런 일이 있었다(mapping_audit.csv · run_metadata.json ·
configs/project.local.yaml 셋 다 없는데 스킬이 읽으라고 지시했다).
그래서 기계로 대조한다.

저장소 루트에서 실행:
    python scripts/check_repo.py

문제가 없으면 종료 코드 0, 하나라도 있으면 1.
"""
from __future__ import annotations

import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent

# 스킬이 반드시 읽을 수 있어야 하는 파일
REQUIRED = [
    "README.md",
    "configs/project.local.yaml",
    "data/sources_manifest.csv",
    "data/literature_refs.csv",
    "data/chemical_list.csv",
    "docs/evidence_table_spec.md",
    "docs/references.md",
    "experiment/attempt_log.md",
    "experiment/results/evidence_table.csv",
    "experiment/results/pair_scores.csv",
    "experiment/results/nodes.csv",
    "experiment/results/edges.csv",
    "experiment/results/mapping_audit.csv",
    "experiment/results/run_metadata.json",
    "experiment/results/s10_psychiatric.csv",
    "experiment/results/s10_pharmacogenomics.csv",
    "skill/SKILL.md",
    "skill/evidence_map.md",
    "skill/report_instructions.md",
]

FILE_RE = re.compile(r"`([A-Za-z0-9_./-]+\.(?:csv|json|md|py|yaml|png|txt|docx))`")


def resolve(path: str, near: pathlib.Path) -> bool:
    """경로를 해석한다.

    스킬 문서는 `evidence_table.csv` 처럼 폴더를 뺀 짧은 이름을 쓴다.
    evidence_map.md 의 '경로 약속' 표가 그 이름을 정의하므로, 저장소 안에
    같은 이름의 파일이 하나만 있으면 해석된 것으로 본다. 둘 이상이면
    모호하므로 문제로 잡는다.
    """
    if (ROOT / path).exists() or (near / path).exists():
        return True
    if "/" in path:
        return False
    hits = [p for p in ROOT.rglob(path)
            if ".git" not in p.parts and ".venv" not in p.parts]
    return len(hits) == 1


def main() -> int:
    problems = []

    missing = [f for f in REQUIRED if not (ROOT / f).exists()]
    print(f"  필수 파일 {len(REQUIRED)}개 중 없는 것 {len(missing)}개")
    problems += [f"필수 파일 없음: {f}" for f in missing]

    seen, unresolved, ambiguous = set(), [], []
    for f in sorted(ROOT.glob("skill/**/*.md")):
        for m in FILE_RE.finditer(f.read_text(encoding="utf-8")):
            p = m.group(1)
            if p.startswith(("http", "~")) or (f.name, p) in seen:
                continue
            seen.add((f.name, p))
            if not resolve(p, f.parent):
                hits = [] if "/" in p else [
                    h for h in ROOT.rglob(p)
                    if ".git" not in h.parts and ".venv" not in h.parts]
                (ambiguous if len(hits) > 1 else unresolved).append(
                    f"{f.relative_to(ROOT).as_posix()} -> {p}"
                    + (f"  ({len(hits)}곳에 있음)" if len(hits) > 1 else ""))
    print(f"  스킬이 가리키는 경로 {len(seen)}개 중 해석 실패 "
          f"{len(unresolved)}개 · 모호 {len(ambiguous)}개")
    problems += [f"해석 불가: {x}" for x in unresolved]
    problems += [f"이름이 모호: {x}" for x in ambiguous]

    # .env 나 키가 커밋되지 않았는가
    for pat in ("baze_", "BAZE_API_KEY="):
        for f in ROOT.rglob("*"):
            if not f.is_file() or ".git" in f.parts or ".venv" in f.parts:
                continue
            if f.name == ".env" or f.suffix not in (".py", ".md", ".csv", ".yaml", ".json"):
                continue
            try:
                txt = f.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            if pat in txt and "ENV_KEY" not in txt and ".env" not in txt:
                problems.append(f"비밀값으로 보이는 문자열: {f.relative_to(ROOT)} ({pat})")
    print("  비밀값 점검 완료")

    # ---- 날짜 의존성 점검 -------------------------------------------------
    # 분석 스크립트가 입력 파일 이름을 실행 당일 날짜로 만들면, 수집일과
    # 실행일이 다른 날 입력을 못 찾는다. 예전 read() 가 없는 파일에 빈
    # 목록을 돌려줬기 때문에 터지지도 않고 0 이 적힌 보고서가 나왔다.
    # 외부 재현 시험에서 실제로 그렇게 됐다. 다시 들어오지 못하게 막는다.
    date_calls = ("date.today()", "datetime.now()", "date.today().strftime")
    for f in sorted((ROOT / "experiment").glob("build_*.py")):
        txt = f.read_text(encoding="utf-8")
        for ln_no, ln in enumerate(txt.splitlines(), 1):
            if ln.lstrip().startswith("#"):
                continue
            if any(c in ln for c in date_calls) and "RUN_DATE" not in ln:
                problems.append(
                    f"분석 스크립트가 실행 날짜를 씁니다: "
                    f"{f.relative_to(ROOT)}:{ln_no} - {ln.strip()}")
        # STAMP 는 반드시 중앙 설정에서 와야 한다.
        if "STAMP" in txt and "snapshot_date()" not in txt:
            problems.append(f"STAMP 가 중앙 설정에서 오지 않습니다: {f.relative_to(ROOT)}")
        # 없는 입력을 조용히 넘기는 read() 가 원시 자료에 쓰이면 안 된다.
        if 'read(RAW /' in txt:
            problems.append(f"원시 입력에 read() 사용 (없으면 조용히 0): {f.relative_to(ROOT)}")
    snap = ROOT / "configs" / "data_snapshot.json"
    if not snap.exists():
        problems.append("configs/data_snapshot.json 이 없습니다.")
    else:
        stamp = json.loads(snap.read_text(encoding="utf-8")).get("snapshot_date", "")
        if not re.fullmatch(r"\d{8}", str(stamp)):
            problems.append(f"snapshot_date 형식 오류: {stamp!r}")
        elif not list((ROOT / "data" / "raw").glob(f"*_{stamp}.csv")):
            problems.append(f"스냅샷 {stamp} 에 해당하는 원시 파일이 없습니다.")
        else:
            n = len(list((ROOT / "data" / "raw").glob(f"*_{stamp}.csv")))
            print(f"  날짜 의존성 점검 완료 (스냅샷 {stamp} · 원시 파일 {n}개)")

    # README 가 손으로 적어 둔 개수가 저장소 실제와 맞는지 본다.
    # 저장소가 자라면 이 숫자들은 반드시 어긋난다. 실제로 그림 5장·결과표
    # 10개·시도 61항목으로 적힌 채 9장·18개·102항목이 되어 있었다.
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    _log = (ROOT / "experiment" / "attempt_log.md").read_text(encoding="utf-8")
    actual = {
        "분석 코드": len(list((ROOT / "experiment").glob("build_*.py")))
                   + len(list((ROOT / "experiment").glob("make_figures.py"))),
        "결과표": len(list((ROOT / "experiment" / "results").glob("*.csv"))),
        "그림": len(list((ROOT / "experiment" / "figures").glob("*.png"))),
        # build_run_metadata.count_attempts 와 같은 기준이어야 한다.
        # 기록은 앞부분이 표(| N |), 뒷부분이 제목(## N.) 두 형식이다.
        "시도 기록": len(set(re.findall(r"^\|\s*(\d+)\s*\|", _log, re.M))
                      | set(re.findall(r"^##\s*(\d+)\.", _log, re.M))),
    }
    # README 의 'experiment/' 행에서만 찾는다. '표 15 · 그림 8' 처럼
    # 보고서를 가리키는 다른 줄의 숫자를 집으면 엉뚱한 것을 비교하게 된다.
    row = next((l for l in readme.splitlines()
                if "`experiment/`" in l and "분석 코드" in l), "")
    if not row:
        problems.append("README 에서 experiment/ 요약 행을 찾지 못했다")
    for label, real in actual.items():
        m = re.search(rf"{label} (\d+)", row)
        if not m:
            problems.append(f"README 에 '{label} N' 표기가 없다")
        elif int(m.group(1)) != real:
            problems.append(
                f"README 가 {label} {m.group(1)}개라고 적었는데 실제는 {real}개다 "
                f"(README.md 를 고치세요)")
    if not any("README 가" in p or "README 에" in p for p in problems):
        print(f"  README 개수 표기 일치 (코드 {actual['분석 코드']} · "
              f"표 {actual['결과표']} · 그림 {actual['그림']} · "
              f"기록 {actual['시도 기록']})")

    if problems:
        print(f"\n  문제 {len(problems)}개:")
        for p in problems:
            print("   -", p)
        return 1
    print("\n  저장소 일관성 점검 통과.")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
