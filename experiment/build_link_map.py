"""연결 지도와 민감도 분석.

둘 다 '결론이 무엇에 기대고 있는지' 를 보여주기 위한 것이다.

1) 연결 지도 (fig6): 어떤 DB 가 어떤 식별자로 어떤 관계를 기록했는지.
   보고서가 물질 -> 단백질 -> pathway -> 유해결과 를 하나의 연속된 사슬처럼
   설명했지만 실제 edges.csv 에는 pathway -> 유해결과 간선이 하나도 없다.
   pathway 는 막다른 가지이고, 유해결과는 CTD 가 물질에 직접 붙인 것이다.
   그림이 이 사실을 그대로 보여준다.

2) 민감도 분석 (s11): 공유 유해결과에는 Apnea 같은 좁은 항목과
   Respiratory Tract Diseases 같은 MeSH 최상위 항목이 섞여 있다.
   넓은 항목만으로 묶인 쌍이 결론을 지탱한다면 결론이 약한 것이다.
"""
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Rectangle

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "experiment" / "results"
FIG = ROOT / "experiment" / "figures"

# MeSH 계층에서 넓은 항목. 두 물질이 이것만 공유하면 근거가 약하다.
BROAD = {
    "MESH:D012140": "Respiratory Tract Diseases (MeSH C08, top level)",
    "MESH:D012120": "Respiration Disorders (MeSH C08.618)",
    "MESH:D012127": "Respiratory Distress Syndrome, Newborn (different condition)",
    "MESH:D012128": "Respiratory Distress Syndrome (different mechanism)",
    "MESH:D016156": "Respiratory Tract Fistula (structural, unrelated)",
}


def read(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write(p, rows, cols):
    with open(p, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)


def relation_summary(edges):
    """실제로 존재하는 (출발 종류, 도착 종류) 쌍과 그 식별자·DB."""
    DB = {("substance", "protein"): "ChEMBL",
          ("protein", "pathway"): "Reactome (via UniProt xrefs)",
          ("substance", "adverse_outcome"): "CTD",
          ("substance", "pk_gene"): "CTD + ClinPGx"}
    KEY = {("substance", "protein"): "InChIKey -> ChEMBL ID -> UniProt acc.",
           ("protein", "pathway"): "UniProt acc. -> Reactome stable ID",
           ("substance", "adverse_outcome"): "CAS -> MeSH ChemicalID -> MeSH disease",
           ("substance", "pk_gene"): "CAS / name -> gene symbol"}
    out = []
    c = Counter((e["source_type"], e["target_type"]) for e in edges)
    for (s, t), n in sorted(c.items(), key=lambda kv: -kv[1]):
        rels = sorted({e["relation"] for e in edges
                       if e["source_type"] == s and e["target_type"] == t})
        out.append({"from_type": s, "to_type": t, "n_edges": n,
                    "source_db": DB.get((s, t), "(this analysis)"),
                    "join_key": KEY.get((s, t), ""),
                    "n_relation_values": len(rels),
                    "example_relations": "; ".join(rels[:3])})
    return out


def fig6_link_map(edges, nodes):
    """DB 연결 지도. 실제 간선이 있는 곳에만 화살표를 그린다.

    라벨 자리를 손으로 정한다. 자동으로 중점에 놓으면 상자를 덮는다.
    """
    counts = Counter((e["source_type"], e["target_type"]) for e in edges)
    ntype = Counter(n["node_type"] for n in nodes)

    #        x     y    제목                         색        n
    BOX = {
        "substance":       (0.10, 0.50, "Substance", "InChIKey · CAS", "#4C72B0"),
        "protein":         (0.42, 0.78, "Protein", "UniProt accession", "#55A868"),
        "pathway":         (0.76, 0.78, "Pathway", "Reactome stable ID", "#8172B2"),
        "adverse_outcome": (0.76, 0.46, "Adverse outcome", "MeSH disease", "#C44E52"),
        "pk_gene":         (0.42, 0.16, "PK gene", "gene symbol", "#CCB974"),
    }
    fig, ax = plt.subplots(figsize=(14.5, 7.4))
    w, h = 0.175, 0.145
    for k, (x, y, lab, sub, col) in BOX.items():
        ax.add_patch(Rectangle((x - w / 2, y - h / 2), w, h, facecolor=col,
                               edgecolor="#222222", linewidth=1.3, zorder=3))
        ax.text(x, y + 0.034, lab, ha="center", va="center", fontsize=11,
                color="white", fontweight="bold", zorder=4)
        ax.text(x, y + 0.002, sub, ha="center", va="center", fontsize=8,
                color="#f0f0f0", style="italic", zorder=4)
        ax.text(x, y - 0.040, f"n = {ntype.get(k, 0)}", ha="center",
                va="center", fontsize=9, color="white",
                fontweight="bold", zorder=4)

    # (출발, 도착, 라벨 x, 라벨 y, 곡률, DB, 관계, 식별자)
    ARROWS = [
        ("substance", "protein", 0.265, 0.685, 0.0,
         "ChEMBL", "binds · modulates · agonist",
         "InChIKey -> ChEMBL ID -> UniProt"),
        ("protein", "pathway", 0.590, 0.845, 0.0,
         "Reactome", "participates_in", "UniProt xref"),
        ("substance", "adverse_outcome", 0.430, 0.520, -0.18,
         "CTD", "marker_or_mechanism", "CAS -> MeSH ChemicalID -> MeSH disease"),
        ("substance", "pk_gene", 0.250, 0.265, 0.0,
         "CTD + ClinPGx", "metabolism · PK annotation", "CAS · substance name"),
    ]
    for s_, t_, lx, ly, rad, db, rel, key in ARROWS:
        n = counts.get((s_, t_), 0)
        x1, y1 = BOX[s_][0], BOX[s_][1]
        x2, y2 = BOX[t_][0], BOX[t_][1]
        ax.add_patch(FancyArrowPatch(
            (x1, y1), (x2, y2), connectionstyle=f"arc3,rad={rad}",
            arrowstyle="-|>", mutation_scale=18, linewidth=2.0,
            color="#333333", zorder=2,
            shrinkA=48, shrinkB=48))
        # 수식 표기(mathtext)로 굵게 쓰지 않는다. DB 이름에 '+' 와 공백이
        # 있어 파싱이 깨진다. 줄을 나눠 첫 줄만 따로 굵게 그린다.
        # 한 번에 그린다. 두 번에 나눠 그리고 빈 문자열로 배경 상자를 만들면
        # 상자가 글 너비를 따라가지 않아 얇은 띠가 된다.
        ax.text(lx, ly, f"{db.upper()}\n{rel}\n{key}\n{n:,} edges",
                ha="center", va="center", fontsize=8.6, color="#222222",
                linespacing=1.6, zorder=6,
                bbox=dict(boxstyle="round,pad=0.45", fc="white",
                          ec="#999999", linewidth=0.9))

    # 없는 연결. '없다' 는 사실 자체가 결과이므로 그려서 보여준다.
    ax.add_patch(FancyArrowPatch(
        (BOX["pathway"][0], BOX["pathway"][1] - h / 2),
        (BOX["adverse_outcome"][0], BOX["adverse_outcome"][1] + h / 2),
        arrowstyle="-|>", mutation_scale=16, linewidth=1.8,
        linestyle=(0, (4, 3)), color="#AA3333", zorder=2))
    ax.text(0.885, 0.62,
            "0 edges.\nNo pathway is linked to an\nadverse outcome in this\n"
            "dataset. The outcome layer\ncomes from CTD annotations\n"
            "on the substance, not from\nthe pathway branch.",
            ha="left", va="center", fontsize=8.6, color="#AA3333",
            linespacing=1.5,
            bbox=dict(boxstyle="round,pad=0.38", fc="#fff5f5", ec="#AA3333",
                      linewidth=1.1), zorder=5)

    ax.plot([], [], color="#333333", lw=2.0,
            label="solid: a relation the database recorded")
    ax.plot([], [], color="#AA3333", lw=1.8, ls=(0, (4, 3)),
            label="dashed red: a link this project does NOT have")
    ax.legend(loc="lower right", bbox_to_anchor=(1.0, -0.02), frameon=False,
              fontsize=9)

    ax.set_title(
        "Figure 6. What is linked to what, and by which identifier\n"
        f"{len(edges):,} edges over {len(nodes):,} nodes. The substance node is the "
        "only point all four branches meet;\nthe pathway branch does not reach the "
        "adverse outcome.", fontsize=12)
    ax.set_xlim(0.0, 1.17)
    ax.set_ylim(0.02, 0.95)
    ax.axis("off")
    fig.tight_layout()
    fig.savefig(FIG / "fig6_link_map.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


def sensitivity(pairs):
    """넓은 MeSH 항목을 빼도 48쌍 결론이 유지되는지 본다."""
    H = [p for p in pairs if p["scope"] == "human_only"]

    def aos(p):
        return [a for a in (p["shared_ao_list"] or "").split(";") if a]

    def zero_target(p):
        return (int(p["shared_genes_specific"] or 0) == 0
                and int(p["shared_genes_group"] or 0) == 0)

    narrow = {a for p in H for a in aos(p)} - set(BROAD)
    tests = [
        ("baseline: any shared adverse outcome",
         lambda p: len(aos(p)) > 0),
        ("exclude the 5 broad MeSH categories",
         lambda p: any(a in narrow for a in aos(p))),
        ("Apnea or Respiratory Insufficiency only",
         lambda p: any(a in {"MESH:D001049", "MESH:D012131"} for a in aos(p))),
        ("Apnea only (narrowest single term)",
         lambda p: "MESH:D001049" in aos(p)),
    ]
    rows = []
    for name, f in tests:
        keep = [p for p in H if zero_target(p) and f(p)]
        cross = sum(1 for p in keep if p["cross_class"] == "yes")
        rows.append({"condition": name, "pairs_zero_target": len(keep),
                     "of_which_cross_class": cross,
                     "conclusion_holds": "yes" if len(keep) >= 20 else "no"})
    return rows, H


def main():
    edges = read(RES / "edges.csv")
    nodes = read(RES / "nodes.csv")
    pairs = read(RES / "pair_scores.csv")

    rel = relation_summary(edges)
    write(RES / "s11_relation_types.csv", rel, list(rel[0]))

    sens, H = sensitivity(pairs)
    write(RES / "s11_sensitivity.csv", sens, list(sens[0]))

    def aos(p):
        return [a for a in (p["shared_ao_list"] or "").split(";") if a]
    freq = Counter(a for p in H for a in aos(p))
    ao_rows = [{"mesh_id": a, "n_human_pairs_sharing": n,
                "breadth": "broad" if a in BROAD else "narrow",
                "note": BROAD.get(a, "")} for a, n in freq.most_common()]
    write(RES / "s11_shared_outcome_breadth.csv", ao_rows, list(ao_rows[0]))

    fig6_link_map(edges, nodes)

    print(f"  s11_relation_types.csv        관계 유형 {len(rel)}종")
    print(f"  s11_sensitivity.csv           민감도 조건 {len(sens)}개")
    print(f"  s11_shared_outcome_breadth.csv 공유 유해결과 {len(ao_rows)}종")
    print(f"  fig6_link_map.png")
    for r in sens:
        print(f"    {r['condition']:42s} {r['pairs_zero_target']:3d}쌍 "
              f"(계열 교차 {r['of_which_cross_class']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
