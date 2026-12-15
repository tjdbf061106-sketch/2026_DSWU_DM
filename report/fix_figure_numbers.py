"""그림과 표 번호를 문서 전체 기준으로, 등장 순서대로 다시 매긴다.

섹션을 따로 생성하므로 모델은 각 섹션에서 번호를 1부터 다시 시작한다.
예전에는 파일명의 숫자(fig6_... -> Figure 6)를 따랐는데, 그러면 3절에
fig6 이 먼저 나오는 지금 구성에서 'Figure 6' 다음에 'Figure 2' 가 오는
이상한 순서가 된다. 번호는 읽는 순서를 따라야 한다.

또 모델이 캡션을 통째로 alt 텍스트에 넣어 `![긴 캡션](경로)` 한 줄로 쓰면
예전 코드는 그 줄을 지웠다. 뒤에 따로 캡션 줄이 있을 것이라고 가정했기
때문인데, 없으면 그림이 보고서에서 통째로 사라진다(fig4 가 그랬다).
이제 지우지 않고 캡션 줄로 바꾼다.

    python report/fix_figure_numbers.py
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "report" / "final_report.md"
FIG_RE = re.compile(r"fig(\d+)_\w+\.png")
# 모델은 '**Figure 1.**', '**Figure 1 —', '**Figure 1:' 를 섞어 쓴다.
# 하나로 고르게 만드는 것이 이 코드의 일이다. 모델에게 맡기면 매번 달라진다.
CAP_FIG = re.compile(r"^\*\*Figure\s*(\d*)\s*[.:\u2014-]*\*{0,2}", re.M)
CAP_TAB = re.compile(r"\*\*Table\s*(\d*)\s*[.:\u2014-]*", re.M)
IMG_RE = re.compile(r"^!\[(.*)\]\(([^)]*fig\d+_\w+\.png)\)\s*$")


def ensure_captions() -> list[str]:
    """빠진 그림 캡션을 절 파일에 채운다.

    모델에게 맡기면 재생성할 때마다 다른 그림 하나가 빠졌다. 네 번 겪었고
    프롬프트를 강하게 쓰는 것으로는 고쳐지지 않았다. 어느 절에 어느 그림이
    들어가는지는 build_report.FIGURE_PLACEMENT 에 선언돼 있고, 그림이
    무엇을 보여주는지는 build_context._FIG_IS 에 있다. 캡션은 그 설명의
    전사이지 창작이 아니므로 코드가 만들어도 된다 - 참고문헌과 같다.
    """
    sys.path.insert(0, str(ROOT))
    from report.build_report import FIGURE_PLACEMENT, SECTIONS_DIR
    from report.build_context import _FIG_IS

    added = []
    for sec, figs in FIGURE_PLACEMENT.items():
        path = SECTIONS_DIR / f"{sec}.md"
        if not path.exists():
            continue
        body = path.read_text(encoding="utf-8")
        for fig in figs:
            # 파일명이 본문 어딘가에 있는 것으로는 부족하다. 모델이
            # 'Figure 1 shows ...' 라고 참조만 하고 캡션 줄을 쓰지 않은
            # 경우가 있었다. 캡션 줄이 실제로 있는지로 판정한다.
            if any(ln.lstrip().startswith("**Figure") and fig in ln
                   for ln in body.splitlines()):
                continue
            desc = _FIG_IS.get(fig, "")
            # 첫 문장만 쓴다. 전체 설명은 모델용 지시이고 길다.
            first = desc.split(". ")[0].strip().rstrip(".")
            body = body.rstrip() + (
                f"\n\n**Figure.** {first}. "
                f"Source: experiment/figures/{fig}\n")
            added.append(f"{sec}.md <- {fig}")
        path.write_text(body, encoding="utf-8")
    return added


def main():
    added = ensure_captions()
    if added:
        from report.build_report import SECTIONS, SECTIONS_DIR
        parts = [(SECTIONS_DIR / f"{n}.md").read_text(encoding="utf-8").strip()
                 for n, *_ in SECTIONS if (SECTIONS_DIR / f"{n}.md").exists()]
        SRC.write_text("\n\n".join(parts) + "\n", encoding="utf-8")
        for a in added:
            print(f"   캡션 보강: {a}")

    text = SRC.read_text(encoding="utf-8")
    changed = []

    # 1) 등장 순서대로 파일 -> 번호를 정한다
    order, num_of = [], {}
    for m in FIG_RE.finditer(text):
        f = m.group(0)
        if f not in num_of:
            num_of[f] = len(order) + 1
            order.append(f)

    # 2) ![캡션](경로) 한 줄짜리를 캡션 줄로 바꾼다. 지우지 않는다.
    out = []
    for line in text.splitlines():
        img = IMG_RE.match(line.strip())
        if not img:
            out.append(line)
            continue
        alt, path = img.group(1).strip(), img.group(2)
        f = FIG_RE.search(path).group(0)
        n = num_of[f]
        # alt 앞에 이미 'Figure 7:' 같은 머리말이 있으면 떼고 다시 붙인다
        alt = re.sub(r"^Figure\s*\d*\s*[:.—-]\s*", "", alt).strip()
        if path not in alt:
            alt = f"{alt} Source: `{path}`."
        out.append(f"**Figure {n}.** {alt}")
        changed.append(f"그림 줄을 캡션으로 전환: {f} -> Figure {n}")
    text = "\n".join(out)

    # 2b) 캡션 표기를 '**Figure N.**' 하나로 고른다. 모델이 대시·콜론을
    #     섞어 쓰고 번호를 빼먹기도 해서, 뒤 단계의 정규식이 놓친다.
    norm = []
    for ln in text.splitlines():
        m = FIG_RE.search(ln)
        if m and ln.lstrip().startswith("**Figure"):
            n = num_of[m.group(0)]
            rest = CAP_FIG.sub("", ln.strip(), count=1).strip()
            rest = rest.rstrip("*").strip()
            ln = f"**Figure {n}.** {rest}"
            changed.append(f"캡션 표기 통일: Figure {n}")
        norm.append(ln)
    text = "\n".join(norm)

    # 2c) 같은 그림에 캡션이 여럿이면 설명이 가장 긴 것만 남긴다.
    #     모델이 제대로 된 캡션을 쓰고 바로 아래에 경로만 한 줄 더 쓰는 일이
    #     있다. 중복 캡션은 docx 에서 같은 그림을 두 번 넣게 만든다.
    lines = text.splitlines()
    best = {}
    for i, ln in enumerate(lines):
        m = FIG_RE.search(ln)
        if m and ln.lstrip().startswith("**Figure"):
            f = m.group(0)
            if f not in best or len(ln) > len(lines[best[f]]):
                best[f] = i
    keep = set(best.values())
    pruned = []
    for i, ln in enumerate(lines):
        m = FIG_RE.search(ln)
        if m and ln.lstrip().startswith("**Figure") and i not in keep:
            changed.append(f"중복 캡션 제거: {m.group(0)}")
            continue
        pruned.append(ln)
    text = "\n".join(pruned)

    # 3) 'Figure N' 을 섹션 단위로 다시 매긴다.
    #    한 섹션이 그림 하나만 쓰면 그 섹션의 모든 Figure 참조를 그 번호로.
    #    여러 개를 쓰면 캡션 줄에서 파일명을 보고 각각 맞춘다.
    chunks = re.split(r"(?m)^(## \d+\..*)$", text)
    rebuilt = [chunks[0]]
    for i in range(1, len(chunks), 2):
        head, body = chunks[i], chunks[i + 1]
        figs = []
        for m in FIG_RE.finditer(body):
            if m.group(0) not in figs:
                figs.append(m.group(0))
        if len(figs) == 1:
            want = num_of[figs[0]]
            new = re.sub(r"\bFigure\s+\d+\b", f"Figure {want}", body)
            if new != body:
                changed.append(f"{head.strip()[:28]} 본문 참조 -> Figure {want}")
            body = new
        elif figs:
            # 캡션 줄마다 그 줄의 파일명이 정답이다
            lines = []
            for ln in body.splitlines():
                m = FIG_RE.search(ln)
                if m and re.search(r"\bFigure\s*\d*\b", ln):
                    want = num_of[m.group(0)]
                    # 번호가 없는 '**Figure.**' 형식도 온다. 검사는 숫자를
                    # 선택으로 보는데 추출은 필수로 봐서 터졌다.
                    mo = re.search(r"\bFigure\s+(\d+)\b", ln)
                    old = mo.group(1) if mo else "(번호 없음)"
                    if old != str(want):
                        changed.append(f"Figure {old} -> Figure {want} ({m.group(0)})")
                    if mo:
                        ln = re.sub(r"\bFigure\s+\d+\b", f"Figure {want}",
                                    ln, count=1)
                    else:
                        ln = re.sub(r"\bFigure\b", f"Figure {want}", ln,
                                    count=1)
                lines.append(ln)
            body = "\n".join(lines)
        rebuilt.append(head + body)
    text = "".join(rebuilt)

    # 4) 표도 등장 순서대로
    seen = []

    def renumber_table(m):
        seen.append(1)
        n = len(seen)
        if m.group(1) != str(n):
            changed.append(f"Table '{m.group(1) or '(번호 없음)'}' -> Table {n}")
        return f"**Table {n}."

    text = CAP_TAB.sub(renumber_table, text)

    SRC.write_text(text.rstrip() + "\n", encoding="utf-8")
    for c in changed:
        print("  ", c)
    if not changed:
        print("   고칠 것 없음")

    # 5) 확인: 그림마다 캡션이 정확히 하나인가
    t = SRC.read_text(encoding="utf-8")
    print()
    problems = 0
    for f in order:
        n = num_of[f]
        caps = len(re.findall(rf"\*\*Figure {n}\.", t))
        refs = len(re.findall(rf"\bFigure {n}\b", t))
        flag = "" if caps == 1 else "   <-- 캡션이 1개가 아니다"
        if caps != 1:
            problems += 1
        print(f"   Figure {n}  {f:28s} 캡션 {caps} · 참조 {refs}{flag}")
    print(f"   표 {len(seen)}개")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
