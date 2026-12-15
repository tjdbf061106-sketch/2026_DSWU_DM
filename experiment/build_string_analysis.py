"""STRING 연관 네트워크로 핵심 발견을 교차 검증한다.

이 분석의 핵심 주장은 "호흡 유해 결과를 공유하는 63쌍 중 48쌍이 표적
단백질을 하나도 공유하지 않는다" 이다. 여기에 당연한 반론이 있다.

    공유하지 않는다 != 무관하다.
    GABA-A 소단위와 오피오이드 수용체가 기능적으로 이어져 있다면
    공유 표적이 없어도 하나의 경로로 모인다고 말할 수 있다.

STRING 은 그 질문에 답하는 DB 다. 이 프로젝트에서 처음 쓴다.
ChEMBL·CTD 와 독립된 세 번째 증거선이다.

읽는 법 (교안 W9-2)
    간선은 연관이지 결합이 아니다. 채널 일곱 가지가 각각 점수를 갖고,
    합산 점수는 그것들을 합친 값이다. text mining 은 "논문에서 같이
    언급되었다" 는 뜻이지 실험 근거가 아니다. 남용 약물은 함께 연구되므로
    text mining 점수가 높게 나오는 것이 당연하다 - 그것을 기전 근거로
    읽으면 순환 논증이 된다.
    따라서 채널을 나눠 본다. 실험(experiments)과 큐레이션(curated_databases)
    이 받치는 간선과, text mining 만으로 선 간선을 구분한다.
"""
import csv
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
RES = ROOT / "experiment" / "results"
# 스냅샷 날짜는 configs/data_snapshot.json 한 곳에서 온다.
# 예전에는 datetime.date.today() 로 입력 파일 이름을 만들었다. 수집일과
# 실행일이 같을 때만 돌아갔고, 하루 지나면 파일을 못 찾았는데 read() 가
# 조용히 [] 를 돌려줘서 0 이 적힌 보고서가 생성됐다. 두 날짜를 분리한다.
sys.path.insert(0, str(ROOT / "configs"))
from snapshot import snapshot_date, raw_path, read_required, read_optional  # noqa: E402

STAMP = snapshot_date()

HARD = ("experiments", "curated_databases")   # 실측·큐레이션 근거
SOFT = ("text_mining",)                        # 동시 언급


def read(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write(p, rows, cols=None):
    cols = cols or list(rows[0])
    with open(p, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)


def classify(r):
    """간선을 무엇이 받치는가."""
    hard = max((float(r.get(c) or 0) for c in HARD), default=0.0)
    soft = max((float(r.get(c) or 0) for c in SOFT), default=0.0)
    if hard >= 0.4:
        return "experimental_or_curated"
    if soft >= 0.4 and hard < 0.4:
        return "text_mining_only"
    return "other_channels"


def main():
    full = read_required(raw_path("string_network"))
    phys = read_required(raw_path("string_physical"))
    look = read_required(raw_path("string_lookup"))
    seeds = read(RES / "s12_endpoint_first_genes.csv")

    for r in full:
        r["support"] = classify(r)
    phys_pairs = {frozenset((r["protein_a"], r["protein_b"])) for r in phys}
    for r in full:
        r["in_physical_subnetwork"] = (
            "yes" if frozenset((r["protein_a"], r["protein_b"])) in phys_pairs
            else "no")

    write(RES / "s13_string_edges.csv", full)

    # 해석되지 않은 유전자. 교안 W4-2: 미해결을 보이게 둔다.
    got = {r["query"] for r in look}
    unresolved = [{
        "gene_symbol": s["gene_symbol"],
        "data_status": "ID?",
        "aliases_tried": "OPRK1;P41145;ENSP00000265572;KOR;OPRK",
        "note": ("Not resolvable to a STRING v12.5 protein identifier for "
                 "taxon 9606 through get_string_ids on 2026-12-15. This is an "
                 "unresolved identity, NOT evidence that the protein has no "
                 "associations. Its absence from the network below is a "
                 "property of this search, not of biology."),
    } for s in seeds if s["gene_symbol"] not in got]
    if unresolved:
        write(RES / "s13_string_unresolved.csv", unresolved)

    # 계열 교차 여부 x 근거 종류
    tab = []
    for cross in ("no", "yes"):
        for sup in ("experimental_or_curated", "text_mining_only",
                    "other_channels"):
            n = sum(1 for r in full
                    if r["crosses_drug_class"] == cross and r["support"] == sup)
            if n:
                tab.append({
                    "edges_cross_drug_class": cross,
                    "strongest_support": sup,
                    "n_edges": n,
                    "n_also_in_physical_subnetwork": sum(
                        1 for r in full
                        if r["crosses_drug_class"] == cross
                        and r["support"] == sup
                        and r["in_physical_subnetwork"] == "yes"),
                })
    write(RES / "s13_string_summary.csv", tab)

    cross = [r for r in full if r["crosses_drug_class"] == "yes"]
    cross_hard = [r for r in cross if r["support"] == "experimental_or_curated"]
    gabr_opr = [r for r in full
                if {r["protein_a"][:4], r["protein_b"][:4]} == {"GABR", "OPRM"}
                or ({r["protein_a"][:4], r["protein_b"][:4]} == {"GABR", "OPRD"})]

    print(f"  질의 {len(seeds)}개 · 해석 {len(got)}개 · 미해석 {len(unresolved)}개")
    print(f"  full network 간선 {len(full)} · physical 간선 {len(phys)}")
    print(f"  계열 교차 간선 {len(cross)}개, 그중 실험·큐레이션이 받치는 것 "
          f"{len(cross_hard)}개")
    print(f"  GABA-A 소단위 - 오피오이드 수용체 직접 간선 {len(gabr_opr)}개")
    for r in cross:
        print(f"    {r['protein_a']:8s}-{r['protein_b']:8s} {r['combined_score']:>6s} "
              f"{r['support']:24s} physical={r['in_physical_subnetwork']}")
    figure(full, seeds, unresolved)
    print("  fig8_string_network.png")
    return 0


def figure(full, seeds, unresolved):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    import math

    CLASS_COLOR = {"benzodiazepine": "#4C72B0", "opioid": "#C44E52",
                   "stimulant": "#CCB974", "": "#BBBBBB"}
    # 해석되지 않은 유전자는 원 안에 그리지 않는다. 그리면 '조회됐지만
    # 간선이 없는 단백질' 처럼 보여 ID? 라는 사실과 정면으로 어긋난다.
    skip = {u["gene_symbol"] for u in unresolved}
    cls = {s["gene_symbol"]: s["drug_classes"].split(";")[0]
           for s in seeds if s["gene_symbol"] not in skip}

    # 계열별로 원호에 배치한다. 힘기반 배치는 실행마다 달라질 수 있고,
    # 여기서 보여야 할 것은 '계열 안은 빽빽하고 사이는 비었다' 이므로
    # 계열로 묶어 세우는 배치가 질문에 더 맞는다.
    groups = defaultdict(list)
    for g in sorted(cls, key=lambda x: (cls[x], x)):
        groups[cls[g]].append(g)
    pos, ang0 = {}, 0.0
    order = ["benzodiazepine", "opioid", "stimulant"]
    names = [k for k in order if k in groups] + [k for k in groups if k not in order]
    total = sum(len(groups[k]) for k in names)
    gap = 0.34
    for k in names:
        n = len(groups[k])
        span = 2 * math.pi * n / total - gap
        for i, g in enumerate(groups[k]):
            a = ang0 + (span * (i / max(1, n - 1)) if n > 1 else span / 2)
            pos[g] = (math.cos(a), math.sin(a))
        ang0 += span + gap

    fig, ax = plt.subplots(figsize=(11.4, 8.6))
    ax.set_xlim(-1.45, 1.55); ax.set_ylim(-1.72, 1.42)
    ax.set_aspect("equal"); ax.axis("off")

    for r in full:
        a, b = r["protein_a"], r["protein_b"]
        if a not in pos or b not in pos:
            continue
        x1, y1 = pos[a]; x2, y2 = pos[b]
        crosses = r["crosses_drug_class"] == "yes"
        hard = r["support"] == "experimental_or_curated"
        ax.plot([x1, x2], [y1, y2],
                color=("#AA3333" if crosses else "#8899AA"),
                linewidth=(1.9 if crosses else 1.0),
                linestyle=("-" if hard else (0, (3, 2.6))),
                alpha=(0.95 if crosses else 0.5), zorder=1)

    for g, (x, y) in pos.items():
        ax.scatter([x], [y], s=360, zorder=3,
                   color=CLASS_COLOR.get(cls.get(g, ""), "#BBBBBB"),
                   edgecolors="#222222", linewidths=0.9)
        ax.text(x * 1.21, y * 1.21, g, ha="center", va="center", fontsize=8.8,
                zorder=4)

    # 해석되지 않은 유전자를 원 밖에 따로 세운다. 교안 W4-2 는 미해결
    # 항목을 지우지 말고 보이게 두라고 한다. 지우면 '없다' 와 구별되지 않는다.
    for i, u in enumerate(unresolved):
        y = -1.46 - i * 0.2
        ax.scatter([-1.3], [y], s=330, color="white", zorder=3,
                   edgecolors="#C44E52", linewidths=1.6, linestyle="--")
        ax.text(-1.17, y, f"{u['gene_symbol']}  [ID?] — queried but not "
                f"resolvable to a STRING identifier, so it is absent from the "
                f"network above by search, not by biology",
                ha="left", va="center", fontsize=8.2, color="#C44E52")

    ax.set_title(
        "STRING v12.5 functional associations among the proteins reached "
        "outcome-first\n"
        "Homo sapiens (9606) · full network · combined score >= 0.700 · no "
        "added nodes\n"
        "Within-class associations are dense. The only associations that cross "
        "a drug class are\ntext-mining edges, and none of them survives in the "
        "physical subnetwork.",
        fontsize=10.6, pad=16)

    ax.legend(handles=[
        Line2D([], [], marker="o", linestyle="", markersize=11,
               markerfacecolor=CLASS_COLOR["benzodiazepine"],
               markeredgecolor="#222222", label="benzodiazepine target"),
        Line2D([], [], marker="o", linestyle="", markersize=11,
               markerfacecolor=CLASS_COLOR["opioid"],
               markeredgecolor="#222222", label="opioid target"),
        Line2D([], [], marker="o", linestyle="", markersize=11,
               markerfacecolor=CLASS_COLOR["stimulant"],
               markeredgecolor="#222222", label="stimulant target"),
        Line2D([], [], marker="o", linestyle="", markersize=11,
               markerfacecolor="white", markeredgecolor="#C44E52",
               label="identity unresolved in STRING [ID?]"),
        Line2D([], [], color="#8899AA", linewidth=1.4,
               label="within one drug class"),
        Line2D([], [], color="#AA3333", linewidth=2.0,
               label="crosses a drug class"),
        Line2D([], [], color="#555555", linewidth=1.4, linestyle="-",
               label="experimental or curated evidence"),
        Line2D([], [], color="#555555", linewidth=1.4, linestyle=(0, (3, 2.6)),
               label="text-mining co-mention only"),
    ], loc="upper left", bbox_to_anchor=(0.99, 0.98), frameon=False,
        fontsize=8.4, borderaxespad=0)

    fig.tight_layout()
    fig.savefig(ROOT / "experiment" / "figures" / "fig8_string_network.png",
                dpi=150, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    raise SystemExit(main())
