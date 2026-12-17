"""근거표의 출처가 온전한지 점검한다.

스킬의 절대 규칙 1번("원본 레코드 ID가 없으면 그 주장을 쓰지 않는다")을
사람이 눈으로 보지 않고 확인하기 위한 스크립트다.

저장소 루트에서 실행한다:
    python skill/evidence-report/scripts/check_provenance.py

문제가 없으면 종료 코드 0, 하나라도 있으면 1을 돌려준다.
"""
import json
import csv
import re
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


def check_report_citations(lit, problems, notes):
    """보고서의 참고문헌이 CSV 와 글자 그대로 맞는지 본다.

    예전에 이 검사가 없어서, 모델이 10번 항목의 저널을 바로 위 9번의 것
    (Forensic Science International) 으로 바꿔 적은 것을 놓쳤다. 실제로는
    Clinical Toxicology 다. CSV 안에서만 검사하면 보고서의 환각은 보이지 않는다.
    """
    rpt = ROOT / "report" / "final_report.md"
    if not rpt.exists():
        notes.append("보고서가 아직 없어 인용 대조를 건너뛴다.")
        return
    text = rpt.read_text(encoding="utf-8")
    # 절 번호를 박아 두지 않는다. 절을 하나 넣으면 뒤 번호가 밀린다.
    m = re.search(r"^##\s*\d+\.\s*References\s*$", text, re.M)
    if not m:
        problems.append("보고서에 References 절이 없다.")
        return
    body = text[m.end():]
    for r in lit:
        # DOI 는 본문 어디에 있어도 된다. 저널·제목은 그 DOI 줄에 있어야 한다.
        line = next((ln for ln in body.splitlines() if r["doi"] in ln), None)
        if line is None:
            problems.append(f"{r['ref_id']}: DOI {r['doi']} 가 보고서에 없다.")
            continue
        if r["journal"].lower() not in line.lower():
            problems.append(
                f"{r['ref_id']}: 저널이 다르다. CSV='{r['journal']}' / "
                f"보고서 줄='{line.strip()[:120]}'")
        key = r["title"].split(":")[0][:40].lower()
        if key not in line.lower():
            problems.append(
                f"{r['ref_id']}: 제목이 다르다. CSV='{r['title'][:60]}' / "
                f"보고서 줄='{line.strip()[:120]}'")
        if r["pmid"] not in line:
            notes.append(f"{r['ref_id']}: 보고서 인용에 PMID 가 없다.")


def check_overclaim(problems, notes):
    """근거 없는 최상급·인과 단정 표현을 찾는다.

    이 분석은 모든 조합의 절대 위험도를 비교한 적이 없으므로 '가장 위험한'
    같은 최상급을 쓸 수 없다. 문헌에서 온 주장은 인용을 달아야 한다.
    """
    BAN = ["most dangerous", "most lethal", "most hazardous", "highest risk",
           "proven synerg", "confirmed interaction", "demonstrates synerg",
           "proves that", "causes respiratory depression in humans"]
    # 부정문은 괜찮다. "does not claim that sharing a node demonstrates synergy"
    # 는 오히려 써야 할 문장이다. 같은 문장 안에서 앞쪽에 부정어가 있으면 넘긴다.
    NEG = ("not ", "never ", "no ", "cannot", "n't ", "without ",
           "rather than", "instead of", "abandoned", "rejected")
    for name in ["report/final_report.md", "experiment/build_run_metadata.py",
                 "README.md", "skill/SKILL.md", "skill/report_instructions.md",
                 "report/build_context.py", "report/build_report.py"]:
        f = ROOT / name
        if not f.exists():
            continue
        text = f.read_text(encoding="utf-8")
        for raw in re.split(r"(?<=[.!?])\s+|\n", text):
            low = raw.lower()
            for b in BAN:
                if b not in low:
                    continue
                i = low.index(b)
                before = low[:i]
                if any(ng in before for ng in NEG):
                    continue
                # 따옴표 안이면 인용이다. 시행착오 표는 고친 문구를 그대로
                # 인용해서 무엇이 틀렸는지 보여 준다. 그것까지 막으면
                # 실수를 기록할 수 없다.
                quoted = False
                for qc in ('"', "\u201c", "\u201d", "'"):
                    if before.count(qc) % 2 == 1:
                        quoted = True
                if quoted:
                    notes.append(f"{name}: '{b}' 가 인용부호 안에 있다 "
                                 "(고친 문구의 기록). 통과시킨다.")
                    continue
                # 시행착오 표에서 '폐기한 접근' 을 적은 줄은 기록이지 주장이 아니다
                if low.lstrip().startswith("|") and "shared node count alone" in low:
                    notes.append(
                        f"{name}: '{b}' 가 시행착오 표의 폐기한 접근 설명에 있다. "
                        "주장이 아니므로 통과시킨다.")
                    continue
                problems.append(
                    f"{name}: 근거 없는 표현 '{b}'. 해당 문장: "
                    f"{raw.strip()[:110]}")


def check_generation_settings(problems, notes):
    """보고서를 만든 설정이 기록돼 있고 코드와 같은지 본다.

    교수자가 지적한 문제다. 설정을 적어 두지 않으면 게이트웨이 기본값이
    바뀔 때 같은 코드가 다른 보고서를 만들고, 아무도 이유를 모른다.
    """
    run = ROOT / "report" / "generation_run.json"
    if not run.exists():
        problems.append(f"생성 기록이 없다: {run}")
        return
    rec = json.loads(run.read_text(encoding="utf-8"))
    got = rec.get("request_settings")
    if not got:
        problems.append(
            "generation_run.json 에 request_settings 가 없다. 어떤 설정으로 "
            "만든 보고서인지 알 수 없으므로 재현할 수 없다. "
            "python report/build_report.py 로 다시 생성하세요")
        return

    sys.path.insert(0, str(ROOT / "report"))
    try:
        import build_report as BR
        want = {"temperature": BR.TEMPERATURE,
                "reasoning_effort": BR.REASONING_EFFORT,
                "max_tokens": BR.MAX_TOKENS}
    except Exception as e:                                   # noqa: BLE001
        problems.append(f"build_report 의 설정을 읽지 못했다: {e}")
        return

    for k, v in want.items():
        if got.get(k) != v:
            problems.append(
                f"보고서를 만든 설정이 지금 코드와 다르다: {k} 가 기록에는 "
                f"{got.get(k)!r}, 코드에는 {v!r}. 설정을 바꿨다면 보고서를 "
                f"다시 생성하세요")

    # reasoning 을 올렸는데 예산을 안 올리면 본문이 빈다. 미리 막는다.
    if want["reasoning_effort"] not in (None, "minimal") and want["max_tokens"] < 16384:
        problems.append(
            f"reasoning_effort={want['reasoning_effort']!r} 인데 "
            f"MAX_TOKENS={want['max_tokens']} 이다. reasoning 토큰은 이 예산에서 "
            "빠지므로 본문이 0자로 돌아올 수 있다 (docs/reproduction_test.md 10차). "
            "16384 이상으로 올리세요")

    bad = [s for s in rec.get("sections", [])
           if s.get("finish_reason") not in (None, "stop")]
    if bad:
        problems.append(
            "정상 종료되지 않은 절이 있다: "
            + ", ".join(f"{s['section']}({s.get('finish_reason')})" for s in bad))

    gw = rec.get("gateway_model_info") or {}
    if gw.get("lifecycle") == "legacy":
        problems.append(
            f"쓰고 있는 모델 {gw.get('id')} 가 legacy 다 "
            f"(대체: {gw.get('replacement')}). 최신 모델로 바꾸세요")
    if not any("설정" in p for p in problems):
        notes.append(
            f"생성 설정이 코드와 일치한다 (reasoning_effort="
            f"{got.get('reasoning_effort')!r} · max_tokens={got.get('max_tokens')} · "
            f"temperature={got.get('temperature')} · "
            f"context_limit={gw.get('context_limit')}).")


def check_required_tables(problems, notes):
    """절마다 반드시 찍혀야 하는 표가 실제로 있는지 본다.

    프롬프트가 길어지면 모델이 끝쪽 지시를 조용히 버린다. 4장에 설명을
    더했더니 민감도 표가 사라졌는데 생성은 종료코드 0 으로 끝났다.
    눈으로 보지 않으면 모르는 종류의 실패라서 검사로 만든다.
    """
    sys.path.insert(0, str(ROOT / "report"))
    try:
        from build_report import REQUIRED_TABLES
    except Exception as e:                                   # noqa: BLE001
        problems.append(f"REQUIRED_TABLES 를 읽지 못했다: {e}")
        return
    short = 0
    for num, keys in REQUIRED_TABLES.items():
        md = ROOT / "report" / "sections" / f"{num}.md"
        if not md.exists():
            problems.append(f"{num}장 파일이 없다: {md}")
            continue
        found = len(re.findall(r"^\|[ -]*-{2,}", md.read_text(encoding="utf-8"),
                               re.M))
        if found < len(keys):
            short += 1
            problems.append(
                f"{num}장에 표가 {found}개뿐이다. {len(keys)}개가 있어야 한다 "
                f"({', '.join(keys)}). 모델이 지시를 빠뜨렸을 수 있으니 "
                f"python report/build_report.py {num} 로 다시 만드세요")
    if not short:
        n = sum(len(v) for v in REQUIRED_TABLES.values())
        notes.append(f"필수 표 {n}개가 모두 들어갔다 "
                     f"({len(REQUIRED_TABLES)}개 절).")


def check_sections_generated(problems, notes):
    """생성되지 않은 절이 보고서에 남아 있는지 본다.

    모델 호출이 게이트웨이 504 로 실패했을 때 build_report.py 가 그 절에
    '*(not generated)*' 를 써 넣고 종료코드 0 으로 끝난 적이 있다. 제목
    절이 그렇게 날아가 제목 없는 보고서가 조용히 만들어졌다. 눈으로
    넘기기 쉬운 자리라 검사로 막는다.
    """
    md = ROOT / "report" / "final_report.md"
    if not md.exists():
        problems.append("report/final_report.md 이 없습니다.")
        return
    text = md.read_text(encoding="utf-8")
    bad = [ln.strip() for ln in text.splitlines() if "(not generated)" in ln]
    if bad:
        problems.append(
            f"생성되지 않은 절이 {len(bad)}개 남아 있습니다. "
            "해당 절을 다시 생성하세요: python report/build_report.py <번호>")
    else:
        notes.append(f"모든 절이 생성됐다 ({text.count(chr(10) + '## ') + 1}개 절).")


def check_report_paths(problems, notes):
    """보고서가 적은 저장소 경로가 실제로 있는가.

    모델이 experiment/results/coverage_table.csv 라고 적은 적이 있다.
    실제 파일은 s12_data_coverage.csv 다. 없는 파일을 근거로 가리키면
    재현하려는 사람이 막힌다. 조용히 틀리는 종류라 검사로 막는다.
    """
    md = ROOT / "report" / "final_report.md"
    if not md.exists():
        return
    text = md.read_text(encoding="utf-8")
    pat = re.compile(r"(?:experiment|data|docs|scripts|skill)/"
                     r"[A-Za-z0-9_./-]+\.(?:csv|json|png|md|py)")
    seen, missing = set(), []
    for m in pat.finditer(text):
        q = m.group(0)
        if q in seen:
            continue
        seen.add(q)
        if not (ROOT / q).exists():
            missing.append(q)
    for q in missing:
        problems.append(f"보고서가 없는 파일을 가리킨다: {q}")
    if seen and not missing:
        notes.append(f"보고서가 가리킨 저장소 경로 {len(seen)}개 모두 존재한다.")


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

    # 9. 보고서 인용이 CSV 와 글자 그대로 맞는가
    check_report_citations(lit, problems, notes)

    # 10. 근거 없는 최상급·인과 단정 표현
    check_overclaim(problems, notes)
    check_sections_generated(problems, notes)
    check_required_tables(problems, notes)
    check_generation_settings(problems, notes)
    check_report_paths(problems, notes)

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
