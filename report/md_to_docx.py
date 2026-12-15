"""final_report.md 를 제출용 .docx 로 바꾼다.

본문 11pt, 그림은 experiment/figures/ 의 실제 파일을 끼워 넣는다.
보고서 내용을 고치지 않는다 - 모양만 바꾼다.

저장소 루트에서 실행:
    python report/md_to_docx.py
"""
from __future__ import annotations

import pathlib
import re
import sys

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "report" / "final_report.md"
DST = ROOT / "report" / "final_report.docx"
FIGS = ROOT / "experiment" / "figures"

BODY_PT = 11
FIG_WIDTH = Inches(5.9)


def add_runs(para, text):
    """**굵게** 와 `코드` 만 처리한다. 보고서에 쓰인 서식은 이 둘뿐이다."""
    for part in re.split(r"(\*\*[^*]+\*\*|`[^`]+`)", text):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            para.add_run(part[2:-2]).bold = True
        elif part.startswith("`") and part.endswith("`"):
            r = para.add_run(part[1:-1])
            r.font.name = "Consolas"
            r.font.size = Pt(BODY_PT - 1.5)
        else:
            para.add_run(part)


def flush_table(doc, buf):
    """마크다운 표를 Word 표로 옮긴다. 구분선(---)은 버린다."""
    rows = [[c.strip() for c in r.strip().strip("|").split("|")] for r in buf]
    rows = [r for r in rows if not all(set(c) <= set("-: ") for c in r)]
    if not rows:
        return
    width = max(len(r) for r in rows)
    t = doc.add_table(rows=0, cols=width)
    t.style = "Table Grid"
    for i, row in enumerate(rows):
        cells = t.add_row().cells
        for j in range(width):
            cell = cells[j]
            cell.text = ""
            p = cell.paragraphs[0]
            add_runs(p, row[j] if j < len(row) else "")
            for run in p.runs:
                run.font.size = Pt(8.5)
                if i == 0:
                    run.bold = True
    doc.add_paragraph()


def main():
    if not SRC.exists():
        print(f"  {SRC} 가 없다. 먼저 build_report.py 를 실행하라.")
        return 1

    doc = Document()
    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(BODY_PT)
    for s in doc.sections:
        s.left_margin = s.right_margin = Inches(0.9)
        s.top_margin = s.bottom_margin = Inches(0.8)

    lines = SRC.read_text(encoding="utf-8").splitlines()
    tbuf, used_figs = [], []

    for line in lines:
        if line.lstrip().startswith("|"):
            tbuf.append(line)
            continue
        if tbuf:
            flush_table(doc, tbuf)
            tbuf = []

        s = line.strip()
        if not s:
            continue

        m = re.match(r"^(#{1,4})\s+(.*)$", s)
        if m:
            level = len(m.group(1))
            h = doc.add_heading(level=min(level, 4))
            add_runs(h, m.group(2))
            continue

        # 그림 참조가 있는 줄이면 실제 그림을 넣고 그 줄을 캡션으로 쓴다
        # 같은 그림을 두 번 끼워 넣지 않는다. 본문이 뒤에서 다시 가리키는 것은
        # 상호참조이므로 글로만 둔다.
        fig = re.search(r"(fig\d_\w+\.png)", s)
        if fig and fig.group(1) in used_figs:
            add_runs(doc.add_paragraph(), s)
            continue
        if fig and (FIGS / fig.group(1)).exists():
            doc.add_picture(str(FIGS / fig.group(1)), width=FIG_WIDTH)
            doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
            cap = doc.add_paragraph()
            cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
            add_runs(cap, re.sub(r"^\*\*|\*\*$", "", s))
            for r in cap.runs:
                r.font.size = Pt(BODY_PT - 2)
                r.italic = True
            used_figs.append(fig.group(1))
            continue

        if s.startswith(("- ", "* ")):
            p = doc.add_paragraph(style="List Bullet")
            add_runs(p, s[2:])
            continue
        if re.match(r"^\d+\.\s", s):
            p = doc.add_paragraph(style="List Number")
            add_runs(p, re.sub(r"^\d+\.\s", "", s))
            continue
        if s.startswith("> "):
            p = doc.add_paragraph(style="Intense Quote")
            add_runs(p, s[2:])
            continue

        add_runs(doc.add_paragraph(), s)

    if tbuf:
        flush_table(doc, tbuf)

    doc.save(DST)
    missing = sorted({f.name for f in FIGS.glob("*.png")} - set(used_figs))
    print(f"  {DST.relative_to(ROOT).as_posix()}")
    print(f"  그림 삽입 {len(used_figs)}장 · 표 {len(doc.tables)}개 · 문단 {len(doc.paragraphs)}개")
    if missing:
        print(f"  보고서에 들어가지 않은 그림: {missing}")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
