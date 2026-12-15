"""그림과 표 번호를 문서 전체 기준으로 맞춘다.

섹션을 따로 생성하므로 모델이 각 섹션에서 그림 번호를 1부터 다시 매긴다.
파일명(fig4_psychiatric.png)에 올바른 번호가 들어 있으므로 그것을 따른다.
번호와 표기 형식만 바꾸고 캡션 문장은 건드리지 않는다.

    python report/fix_figure_numbers.py
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "report" / "final_report.md"


def main():
    lines = SRC.read_text(encoding="utf-8").splitlines()
    out, changed = [], []

    for line in lines:
        m = re.search(r"fig(\d)_\w+\.png", line)
        if not m:
            out.append(line)
            continue
        want = int(m.group(1))

        # ![alt](path) 형태를 캡션 형태로 통일한다
        img = re.match(r"^!\[([^\]]*)\]\(([^)]*fig\d_\w+\.png)\)\s*$", line.strip())
        if img:
            changed.append(f"그림 문법 제거: {img.group(2)}")
            continue  # 바로 다음 줄의 캡션이 그림을 가리키므로 이 줄은 뺀다

        new = re.sub(r"\bFigure\s+\d+\b", f"Figure {want}", line)
        if new != line:
            old = re.search(r"\bFigure\s+(\d+)\b", line).group(1)
            if old != str(want):
                changed.append(f"Figure {old} -> Figure {want}  ({m.group(0)})")
        out.append(new)

    # 섹션이 그림을 딱 하나만 쓰면, 파일명 없는 본문 상호참조("Figure 1 lists…")도
    # 그 번호로 맞춘다. 그림을 둘 이상 쓰는 섹션(4절)은 건드리지 않는다.
    text = "\n".join(out)
    chunks = re.split(r"(?m)^(## \d+\.)", text)
    rebuilt = [chunks[0]]
    for i in range(1, len(chunks), 2):
        head, body = chunks[i], chunks[i + 1]
        figs = {int(m) for m in re.findall(r"fig(\d)_\w+\.png", body)}
        if len(figs) == 1:
            want = figs.pop()
            fixed = re.sub(r"\bFigure\s+(\d+)\b",
                           lambda m: f"Figure {want}", body)
            if fixed != body:
                for old in set(re.findall(r"\bFigure\s+(\d+)\b", body)):
                    if old != str(want):
                        changed.append(
                            f"{head.strip()} 본문 상호참조 Figure {old} -> Figure {want}")
            body = fixed
        rebuilt.append(head + body)
    text = "".join(rebuilt)

    # 표 번호는 섹션마다 1부터 다시 시작한다(3절과 4절에 Table 1 이 둘 있었다).
    # 문서에 나오는 순서대로 다시 매긴다.
    seen_tables = []

    def renumber_table(m):
        seen_tables.append(1)
        n = len(seen_tables)
        if m.group(1) != str(n):
            changed.append(f"Table {m.group(1)} -> Table {n}")
        return f"**Table {n}."

    text = re.sub(r"\*\*Table (\d+)\.", renumber_table, text)

    SRC.write_text(text.rstrip() + "\n", encoding="utf-8")
    if changed:
        for c in changed:
            print("  ", c)
    else:
        print("   고칠 것 없음")

    # 확인: 각 그림이 자기 번호로 한 번씩 불리는가
    t = SRC.read_text(encoding="utf-8")
    print()
    for n in range(1, 6):
        f = re.search(rf"fig{n}_(\w+)\.png", t)
        if not f:
            print(f"   Figure {n}: 참조 없음")
            continue
        labels = re.findall(rf"Figure {n}\b", t)
        print(f"   Figure {n} ({f.group(0)}): 라벨 {len(labels)}회")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
