"""생성된 보고서가 제출 조건을 지켰는지 점검한다.

조건: 영문, 20쪽 이하, 본문 11pt.

저장소 루트에서 실행한다:
    python skill/evidence-report/scripts/check_report_length.py report/final_report.docx

인자를 주지 않으면 report/ 안의 .docx 와 .pdf 를 모두 본다.
조건을 다 지켰으면 종료 코드 0, 아니면 1.
"""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
MAX_PAGES = 20
BODY_PT = 11


def word_page_count(path):
    """Word 가 설치돼 있으면 실제 쪽 수를 센다.

    어림식(단어/450 + 표*0.35 + 그림*0.4)은 16쪽이라고 했는데 Word 로
    연 실제 쪽 수는 19쪽이었다. 그림 높이는 가로세로비에 따라 다르고
    표는 쪽 경계에서 잘리며 여백이 생긴다. 어림으로는 맞출 수 없다.
    제출 조건이 쪽 수이므로 셀 수 있으면 세어야 한다.
    Word 가 없는 환경에서는 None 을 돌려주고 어림값을 쓴다.
    """
    import subprocess
    ps = (
        "$ErrorActionPreference='Stop';"
        "try{$w=New-Object -ComObject Word.Application;"
        "$w.Visible=$false;$w.DisplayAlerts=0;"
        f"$d=$w.Documents.Open('{path}',$false,$true);"
        "Write-Output $d.ComputeStatistics(2);"
        "Write-Output $d.ComputeStatistics(0);"
        "$d.Close($false);$w.Quit()}catch{Write-Output 'NA'}"
    )
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-NonInteractive",
                              "-Command", ps], capture_output=True, text=True,
                             timeout=180).stdout.split()
        return (int(out[0]), int(out[1])) if out and out[0].isdigit() else None
    except Exception:
        return None


def check_docx(path):
    """docx 는 쪽 수가 파일에 없다. 쪽 수는 Word 가 열 때 정해진다.
    그래서 단어 수로 어림잡고, 글꼴 크기는 직접 읽는다."""
    from docx import Document
    from docx.shared import Pt

    doc = Document(path)
    paras = [p for p in doc.paragraphs if p.text.strip()]
    words = sum(len(p.text.split()) for p in paras)
    tables = len(doc.tables)
    images = sum(1 for r in doc.part.rels.values() if "image" in r.reltype)

    # 11pt 본문 기준으로 한 쪽에 대략 450단어가 들어간다. 표와 그림은 자리를 더 쓴다.
    est_pages = words / 450 + tables * 0.35 + images * 0.4

    sizes = set()
    for p in paras:
        for run in p.runs:
            if run.font.size is not None:
                sizes.add(run.font.size.pt)
    try:
        default = doc.styles["Normal"].font.size
        if default is not None:
            sizes.add(default.pt)
    except KeyError:
        pass

    exact = word_page_count(str(pathlib.Path(path).resolve()))
    return {
        "words": exact[1] if exact else words,
        "paragraphs": len(paras), "tables": tables,
        "images": images,
        "est_pages": exact[0] if exact else est_pages,
        "font_sizes": sorted(sizes),
        "pages_exact": exact[0] if exact else None,
    }


def check_pdf(path):
    """pdf 는 쪽 수가 파일에 들어 있으므로 정확히 셀 수 있다."""
    try:
        from pypdf import PdfReader
    except ImportError:
        from PyPDF2 import PdfReader  # 구버전 이름

    reader = PdfReader(str(path))
    text = "\n".join((pg.extract_text() or "") for pg in reader.pages)
    return {
        "words": len(text.split()), "paragraphs": None, "tables": None,
        "images": None, "est_pages": len(reader.pages),
        "font_sizes": [], "pages_exact": len(reader.pages),
    }


def english_ratio(path, info):
    """영문인지 본다. 한글이 섞여 있으면 바로 드러난다."""
    if path.suffix == ".docx":
        from docx import Document
        text = "\n".join(p.text for p in Document(path).paragraphs)
    else:
        try:
            from pypdf import PdfReader
        except ImportError:
            from PyPDF2 import PdfReader
        text = "\n".join((p.extract_text() or "") for p in PdfReader(str(path)).pages)
    hangul = sum(1 for ch in text if "가" <= ch <= "힣")
    letters = sum(1 for ch in text if ch.isalpha())
    return hangul, letters


def main(argv):
    targets = [pathlib.Path(a) for a in argv[1:]]
    if not targets:
        rep = ROOT / "report"
        targets = sorted(rep.glob("*.docx")) + sorted(rep.glob("*.pdf")) if rep.exists() else []
    if not targets:
        print("  점검할 보고서가 없다. report/ 가 비어 있다.")
        print("  보고서를 아직 만들지 않았다면 이것은 실패가 아니다.")
        return 0

    problems = []
    for path in targets:
        if not path.exists():
            problems.append(f"파일 없음: {path}")
            continue
        print(f"\n  {path.as_posix()}")
        info = check_docx(path) if path.suffix == ".docx" else check_pdf(path)

        if info["pages_exact"] is not None:
            print(f"    쪽 수       {info['pages_exact']} (정확)")
            if info["pages_exact"] > MAX_PAGES:
                problems.append(
                    f"{path.name}: {info['pages_exact']}쪽 > {MAX_PAGES}쪽 상한")
        else:
            print(f"    쪽 수       약 {info['est_pages']:.1f} (추정, Word 로 확인 필요)")
            if info["est_pages"] > MAX_PAGES:
                problems.append(
                    f"{path.name}: 추정 {info['est_pages']:.1f}쪽 > {MAX_PAGES}쪽 상한")
            elif info["est_pages"] > MAX_PAGES * 0.9:
                print(f"    주의        상한에 가깝다. Word 로 실제 쪽 수를 볼 것.")

        print(f"    단어        {info['words']}")
        if info["tables"] is not None:
            print(f"    표/그림     {info['tables']} / {info['images']}")

        if info["font_sizes"]:
            print(f"    글꼴 크기   {info['font_sizes']}")
            body = [s for s in info["font_sizes"] if s < 14]
            if body and BODY_PT not in body:
                problems.append(
                    f"{path.name}: 본문 글꼴이 {BODY_PT}pt 가 아니다 ({body})")

        hangul, letters = english_ratio(path, info)
        print(f"    한글 글자   {hangul}")
        if hangul > 0:
            problems.append(f"{path.name}: 한글이 {hangul}자 섞여 있다. 영문이어야 한다.")
        if letters < 500:
            problems.append(f"{path.name}: 본문 글자가 {letters}자뿐이다. 내용이 비었을 수 있다.")

    if problems:
        print(f"\n  문제 {len(problems)}개:")
        for p in problems:
            print("   -", p)
        return 1
    print("\n  제출 조건 점검 통과.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
