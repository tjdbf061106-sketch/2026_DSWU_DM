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
FIG_WIDTH = Inches(6.3)
# 폭만 정하면 정사각형에 가까운 그림이 한 장에 5.5인치를 쓴다. 그런
# 그림이 셋이라 그것만으로 1.8쪽이었다. 높이 상한을 함께 둔다.
FIG_MAX_HEIGHT = Inches(4.1)


def strip_md(text: str) -> str:
    """강조 기호를 모두 뗀다. 캡션처럼 서식이 이미 정해진 곳에 쓴다."""
    text = re.sub(r"\*\*([^*]+)\*\*", r"\1", text)
    text = re.sub(r"\*([^*\n]+)\*", r"\1", text)
    return re.sub(r"`([^`]+)`", r"\1", text)


def add_runs(para, text, bold=False, italic=False):
    """**굵게** · *기울임* · `코드` 를 Word 서식으로 바꾼다. 중첩도 받는다.

    캡션은 줄 전체가 **...** 로 감싸여 온다. 바깥 굵게만 벗기고 끝내면
    안쪽 `경로` 의 백틱이 글자로 남는다. 실제로 표 캡션에서 그랬다.
    그래서 조각을 벗길 때마다 그 안을 다시 훑는다.
    """
    pattern = r"(\*\*[^*]+?\*\*|\*[^*\n]+?\*|`[^`]+?`)"
    for part in re.split(pattern, text):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**") and len(part) > 4:
            add_runs(para, part[2:-2], bold=True, italic=italic)
        elif part.startswith("`") and part.endswith("`") and len(part) > 2:
            r = para.add_run(part[1:-1])
            r.bold, r.italic = bold, italic
            r.font.name = "Consolas"
            r.font.size = Pt(BODY_PT - 1.5)
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            add_runs(para, part[1:-1], bold=bold, italic=True)
        else:
            r = para.add_run(part)
            r.bold, r.italic = bold or None, italic or None


def _no_split(row):
    """행이 쪽을 넘어 갈라지지 않게 한다."""
    from docx.oxml import OxmlElement
    trPr = row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:cantSplit"))


def _repeat_header(row):
    """표가 다음 쪽으로 이어질 때 머리글 행을 다시 찍는다."""
    from docx.oxml import OxmlElement
    trPr = row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:tblHeader"))


def flush_table(doc, buf):
    """마크다운 표를 Word 표로 옮긴다. 구분선(---)은 버린다."""
    # 칸을 나눌 때 \| 는 칸 구분자가 아니라 글자 그대로의 세로줄이다.
    # 정규식 ^(CYP[0-9]\|...)$ 가 표에 들어오면서 한 칸이 셋으로 쪼개졌다.
    # 모델은 마크다운 규칙대로 이스케이프했고 분할기가 그것을 몰랐다.
    def split_row(r: str) -> list[str]:
        cells, cur, i = [], [], 0
        body = r.strip().strip("|")
        while i < len(body):
            if body[i] == "\\" and i + 1 < len(body) and body[i + 1] == "|":
                cur.append("|"); i += 2; continue
            if body[i] == "|":
                cells.append("".join(cur).strip()); cur = []; i += 1; continue
            cur.append(body[i]); i += 1
        cells.append("".join(cur).strip())
        return cells

    rows = [split_row(r) for r in buf]
    rows = [r for r in rows if not all(set(c) <= set("-: ") for c in r)]
    if not rows:
        return
    width = max(len(r) for r in rows)
    t = doc.add_table(rows=0, cols=width)
    t.style = "Table Grid"
    # 한 행이 쪽 경계에서 반으로 갈리면 읽기 어렵고 빈자리가 생긴다.
    for i, row in enumerate(rows):
        tr = t.add_row()
        _no_split(tr)
        if i == 0:
            _repeat_header(tr)
        cells = tr.cells
        for j in range(width):
            cell = cells[j]
            cell.text = ""
            p = cell.paragraphs[0]
            add_runs(p, row[j] if j < len(row) else "")
            for run in p.runs:
                run.font.size = Pt(8.5)
                if i == 0:
                    run.bold = True
            # 표 안의 줄 간격을 좁힌다. 129행이 있으면 이것만으로 한 쪽이다.
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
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
        s.left_margin = s.right_margin = Inches(0.75)
        s.top_margin = s.bottom_margin = Inches(0.7)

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
        fig = re.search(r"(fig\d+_\w+\.png)", s)
        if fig and fig.group(1) in used_figs:
            add_runs(doc.add_paragraph(), s)
            continue
        if fig and (FIGS / fig.group(1)).exists():
            # 폭과 높이 중 더 빡빡한 쪽에 맞춘다.
            from PIL import Image as _Im
            _w, _h = _Im.open(str(FIGS / fig.group(1))).size
            if _h / _w * FIG_WIDTH.inches > FIG_MAX_HEIGHT.inches:
                doc.add_picture(str(FIGS / fig.group(1)),
                                height=FIG_MAX_HEIGHT)
            else:
                doc.add_picture(str(FIGS / fig.group(1)), width=FIG_WIDTH)
            doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
            cap = doc.add_paragraph()
            cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
            # 캡션 전체를 기울임으로 두므로 강조 기호는 모두 뗀다.
            # 앞의 ** 만 지우던 때는 "Figure 2.**" 가 인쇄됐다.
            add_runs(cap, strip_md(s))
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
