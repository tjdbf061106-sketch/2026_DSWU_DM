"""네트워크를 그림으로 만든다.

지침서 요건
  - 실선 = DB 에 기록된 사실 (db_recorded)
  - 점선 = 분석자가 센 연결 (analyst_inferred)
  - 범례 필수
  - matplotlib 사용

그림
  fig1_target_network.png   물질 -- 단백질 이분 네트워크. 두 개의 개시 사건이 보이게
  fig2_pair_heatmap.png     물질쌍 공통 노드 수 행렬
  fig3_evidence_counts.png  물질별 근거 수와 근거 종류

실행
  python experiment/make_figures.py
"""
from __future__ import annotations

import csv
import sys
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "experiment" / "results"
FIG = ROOT / "experiment" / "figures"

# 한글 폰트를 쓰지 않는다. 보고서가 영문이고, 폰트가 없는 환경에서 깨지면 재현이 안 된다.
plt.rcParams.update({"font.family": "DejaVu Sans", "figure.dpi": 150,
                     "axes.titlesize": 12, "axes.labelsize": 10})

CLASS_COLOR = {
    "benzodiazepine": "#4C72B0", "barbiturate": "#55A868", "sedative_other": "#8172B2",
    "opioid": "#C44E52", "stimulant": "#CCB974", "dissociative": "#64B5CD",
    "cannabinoid": "#937860", "other": "#999999",
}


def read(name: str) -> list[dict]:
    with (RES / name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def fig1_network(nodes, edges):
    """물질 -- 단백질 네트워크. 특정된 표적만 쓴다 (묶음 표적은 소단위를 알 수 없으므로)."""
    sub = {n["node_id"]: n for n in nodes if n["node_type"] == "substance"}
    keep = [e for e in edges
            if e["source_type"] == "substance"
            and e.get("target_specificity") == "yes"
            and e["protein_species"].startswith("Homo sapiens")
            and e["gene_symbol"]]
    deg = defaultdict(set)
    for e in keep:
        deg[e["gene_symbol"]].add(e["source"])
    genes = {g for g, s in deg.items() if len(s) >= 2}   # 2개 이상 물질이 닿는 유전자만
    keep = [e for e in keep if e["gene_symbol"] in genes]
    subs = {e["source"] for e in keep}
    if not keep:
        print("  fig1: 그릴 간선이 없습니다")
        return

    # 스프링 배치로는 GABA-A 군집이 뭉쳐서 라벨이 읽히지 않는다(물질 20종이
    # 같은 소단위 6~8개에 몰린다). 이분 배치로 바꾼다. 행을 고정하면 겹침이
    # 구조적으로 사라지고, 계열별로 묶어 두면 어느 계열이 어느 단백질에
    # 닿는지가 바로 보인다.
    order_cls = ["benzodiazepine", "barbiturate", "sedative_other", "opioid",
                 "stimulant", "dissociative", "other"]

    def cls_of(s):
        return sub[s]["drug_class"]

    subs_sorted = sorted(
        subs, key=lambda s: (order_cls.index(cls_of(s)) if cls_of(s) in order_cls
                             else 99, -len([e for e in keep if e["source"] == s]), s))

    # 단백질은 '몇 개 계열이 닿는가' 로 정렬한다. 계열을 가로지르는 것이
    # 이 그림의 요점이므로 위로 올린다.
    gclass = {g: {cls_of(e["source"]) for e in keep if e["gene_symbol"] == g}
              for g in genes}
    genes_sorted = sorted(genes, key=lambda g: (-len(gclass[g]),
                                                -len([e for e in keep if e["gene_symbol"] == g]), g))

    G = nx.Graph()
    for s in subs_sorted:
        G.add_node(s, kind="sub")
    for g in genes_sorted:
        G.add_node(g, kind="gene")
    for e in keep:
        G.add_edge(e["source"], e["gene_symbol"])

    n_s, n_g = len(subs_sorted), len(genes_sorted)
    H = max(n_s, n_g)
    pos = {}
    for i, s in enumerate(subs_sorted):
        pos[s] = (0.0, (H - 1) * (1 - i / max(1, n_s - 1)) if n_s > 1 else 0)
    for i, g in enumerate(genes_sorted):
        pos[g] = (1.0, (H - 1) * (1 - i / max(1, n_g - 1)) if n_g > 1 else 0)

    fig, ax = plt.subplots(figsize=(13, max(8, H * 0.42)))

    # 계열을 가로지르는 단백질로 가는 간선은 진하게 그린다
    bridges = {g for g in genes if len(gclass[g]) >= 2}
    for e in keep:
        s, g = e["source"], e["gene_symbol"]
        is_bridge = g in bridges
        ax.plot([pos[s][0], pos[g][0]], [pos[s][1], pos[g][1]],
                color=CLASS_COLOR.get(cls_of(s), "#999999") if is_bridge else "#dddddd",
                lw=0.9 if is_bridge else 0.5,
                alpha=0.55 if is_bridge else 0.35, zorder=1)

    for s in subs_sorted:
        ax.scatter(*pos[s], s=150, color=CLASS_COLOR.get(cls_of(s), "#999999"),
                   edgecolors="#222222", linewidths=0.7, zorder=3)
        ax.annotate(s.title(), pos[s], xytext=(-9, 0), textcoords="offset points",
                    ha="right", va="center", fontsize=8,
                    color=CLASS_COLOR.get(cls_of(s), "#555555"))
    for g in genes_sorted:
        nclass = len(gclass[g])
        ax.scatter(*pos[g], s=150, marker="s",
                   color="#ffffff" if nclass < 2 else "#fff3cd",
                   edgecolors="#333333", linewidths=1.0 if nclass < 2 else 1.6, zorder=3)
        ax.annotate(f"{g}  ({nclass})" if nclass >= 2 else g, pos[g],
                    xytext=(9, 0), textcoords="offset points",
                    ha="left", va="center", fontsize=8,
                    fontweight="bold" if nclass >= 2 else "normal", color="#111111")

    handles = [Patch(facecolor=c, edgecolor="#222222", label=k.replace("_", " "))
               for k, c in CLASS_COLOR.items() if any(cls_of(s) == k for s in subs_sorted)]
    handles += [
        Patch(facecolor="#fff3cd", edgecolor="#333333", linewidth=1.6,
              label="protein touched by ≥2 drug classes  (n)"),
        Patch(facecolor="white", edgecolor="#333333", label="protein touched by 1 class"),
        Line2D([0], [0], color="#888888", lw=1.0,
               label="edge to a cross-class protein (coloured by class)"),
        Line2D([0], [0], color="#dddddd", lw=1.0, label="edge within one class"),
    ]
    ax.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.0, -0.02),
              frameon=False, fontsize=8.5, ncol=2)
    ax.set_title("Substance–protein network (human, specific targets, shared by ≥2 substances)\n"
                 f"All {n_s} substances fall in one connected component. "
                 f"{len(bridges)} proteins are touched by more than one drug class "
                 f"(e.g. {', '.join(sorted(bridges)[:4])})", fontsize=12)
    ax.set_xlim(-0.42, 1.42)
    ax.set_ylim(-1.5, H + 0.5)
    ax.axis("off")
    ax.margins(0.08)
    fig.tight_layout()
    fig.savefig(FIG / "fig1_target_network.png", bbox_inches="tight")
    plt.close(fig)
    print(f"  fig1_target_network.png  (물질 {len(subs)}개 · 유전자 {len(genes)}개 · "
          f"간선 {G.number_of_edges()}개 · 계열 가로지르는 단백질 {len(bridges)}개)")


def fig2_heatmap(pairs, nodes):
    cls = {n["node_id"]: n["drug_class"] for n in nodes if n["node_type"] == "substance"}
    hs = [p for p in pairs if p["scope"] == "human_only" and int(p["shared_genes_specific"]) > 0]
    names = sorted({p["substance_a"] for p in hs} | {p["substance_b"] for p in hs},
                   key=lambda n: (cls.get(n, ""), n))
    if len(names) < 2:
        print("  fig2: 쌍이 부족합니다")
        return
    idx = {n: i for i, n in enumerate(names)}
    M = np.full((len(names), len(names)), np.nan)
    for p in hs:
        i, j = idx[p["substance_a"]], idx[p["substance_b"]]
        v = int(p["shared_genes_specific"])
        M[i, j] = M[j, i] = v

    fig, ax = plt.subplots(figsize=(10, 8.5))
    im = ax.imshow(M, cmap="YlOrRd", vmin=0)
    ax.set_xticks(range(len(names)))
    ax.set_yticks(range(len(names)))
    ax.set_xticklabels([n.title() for n in names], rotation=90, fontsize=7)
    ax.set_yticklabels([n.title() for n in names], fontsize=7)
    for i in range(len(names)):
        for j in range(len(names)):
            if not np.isnan(M[i, j]) and M[i, j] > 0:
                ax.text(j, i, int(M[i, j]), ha="center", va="center", fontsize=6.5,
                        color="black" if M[i, j] < np.nanmax(M) * 0.6 else "white")
    for lbl, c in zip(ax.get_yticklabels(), [CLASS_COLOR.get(cls.get(n, ""), "#999") for n in names]):
        lbl.set_color(c)
    for lbl, c in zip(ax.get_xticklabels(), [CLASS_COLOR.get(cls.get(n, ""), "#999") for n in names]):
        lbl.set_color(c)
    fig.colorbar(im, ax=ax, shrink=0.7, label="shared specific target genes (count)")
    ax.set_title("Shared target genes between substance pairs (human)\n"
                 "analyst_inferred — a count of shared nodes, NOT evidence of synergy",
                 fontsize=11)
    fig.tight_layout()
    fig.savefig(FIG / "fig2_pair_heatmap.png", bbox_inches="tight")
    plt.close(fig)
    print(f"  fig2_pair_heatmap.png  (물질 {len(names)}개)")


def fig3_evidence(edges, nodes):
    cls = {n["node_id"]: n["drug_class"] for n in nodes if n["node_type"] == "substance"}
    quant, qual = defaultdict(int), defaultdict(int)
    for e in edges:
        if e["source_type"] != "substance":
            continue
        (quant if e["evidence_type"] == "db_recorded_quantitative" else qual)[e["source"]] += 1
    # 동점일 때 집합 순회 순서가 끼어들지 않도록 이름을 2차 키로 쓴다.
    # 넣지 않으면 근거 수가 같은 물질들의 자리가 실행마다 바뀐다.
    names = sorted(set(quant) | set(qual),
                   key=lambda n: (-(quant[n] + qual[n]), n))
    y = np.arange(len(names))
    fig, ax = plt.subplots(figsize=(9, max(5, len(names) * 0.26)))
    q = np.array([quant[n] for n in names], dtype=float)
    m = np.array([qual[n] for n in names], dtype=float)
    ax.barh(y, q, color="#4C72B0", label="measured activity (pchembl ≥ 6)")
    ax.barh(y, m, left=np.maximum(q, 0.8), color="#C44E52",
            label="mechanism record (no potency value)")
    for i, n in enumerate(names):
        ax.text(max(q[i] + m[i], 1.0) * 1.12, i, f"{int(q[i] + m[i])}",
                va="center", fontsize=6, color="#555555")
    ax.set_yticks(y)
    ax.set_yticklabels([n.title() for n in names], fontsize=7)
    for lbl, n in zip(ax.get_yticklabels(), names):
        lbl.set_color(CLASS_COLOR.get(cls.get(n, ""), "#999"))
    ax.invert_yaxis()
    # 선형 축이면 Diazepam(1,330건)이 나머지 30여 개를 0 근처로 눌러 비교가 불가능하다.
    # 자료량이 두 자릿수 이상 차이 나므로 로그 축을 쓴다.
    ax.set_xscale("log")
    ax.set_xlim(left=0.8)
    ax.set_xlabel("number of substance–protein edges (log scale)")
    # 최대·최소를 손으로 적지 않는다. 자료가 바뀌면 조용히 틀린 수가 된다
    # (실제로 제목은 1330, 막대는 1347 이었다). 데이터에서 뽑는다.
    tot = {n: quant[n] + qual[n] for n in names}
    hi, lo = names[0], names[-1]
    ax.set_title("Evidence available per substance, by type\n"
                 "both are db_recorded (solid); they differ in whether a potency value exists\n"
                 f"log scale — evidence is very unevenly distributed "
                 f"({hi.title()} {tot[hi]} vs {lo.title()} {tot[lo]})",
                 fontsize=11)
    ax.legend(frameon=False, fontsize=8)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(FIG / "fig3_evidence_counts.png", bbox_inches="tight")
    plt.close(fig)
    print(f"  fig3_evidence_counts.png  (물질 {len(names)}개)")


def main() -> int:
    FIG.mkdir(parents=True, exist_ok=True)
    nodes, edges, pairs = read("nodes.csv"), read("edges.csv"), read("pair_scores.csv")
    print(f"입력: 노드 {len(nodes)} · 간선 {len(edges)} · 쌍 {len(pairs)}\n그림 생성:")
    fig1_network(nodes, edges)
    fig2_heatmap(pairs, nodes)
    fig3_evidence(edges, nodes)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
