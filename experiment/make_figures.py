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

    # subs 와 genes 는 집합이다. 집합을 그대로 순회하면 노드 삽입 순서가
    # 실행마다 달라지고, spring_layout 은 노드 순서대로 초기 좌표를 뽑으므로
    # seed 를 고정해도 배치가 달라진다. 정렬해서 넣어야 그림이 재현된다.
    G = nx.Graph()
    for s in sorted(subs):
        G.add_node(s, kind="sub")
    for g in sorted(genes):
        G.add_node(g, kind="gene")
    for e in keep:
        G.add_edge(e["source"], e["gene_symbol"])

    # 연결 덩어리별로 따로 배치한 뒤 격자에 담는다.
    # 전체에 spring_layout 을 한 번 걸면 떨어진 덩어리끼리 서로 밀어내 화면 구석으로
    # 날아가고 가운데가 비어 버린다. 덩어리별로 배치해야 라벨이 읽힌다.
    # connected_components 는 set 을 돌려준다. set 의 순회 순서는 PYTHONHASHSEED
    # 에 따라 실행마다 달라지고, networkx 의 subgraph 는 노드 수가 그래프보다
    # 작으면 넘겨준 컬렉션의 순서를 그대로 쓴다. 그래서 작은 덩어리의 배치가
    # 실행마다 바뀌어 그림이 재현되지 않았다(연속 실행 간 픽셀 5.8% 차이).
    # 정렬한 리스트로 넘겨 순서를 고정한다. 크기가 같은 덩어리끼리의 순서도
    # 첫 노드 이름으로 고정한다.
    comps = sorted((sorted(c) for c in nx.connected_components(G)),
                   key=lambda c: (-len(c), c[0]))
    pos: dict = {}
    cols = 2 if len(comps) > 1 else 1
    for i, comp in enumerate(comps):
        sg = G.subgraph(comp)
        sub_pos = nx.spring_layout(sg, k=1.5 / max(1, len(comp) ** 0.5),
                                   iterations=600, seed=7)
        xs = [p[0] for p in sub_pos.values()] or [0]
        ys = [p[1] for p in sub_pos.values()] or [0]
        w = (max(xs) - min(xs)) or 1.0
        h = (max(ys) - min(ys)) or 1.0
        cx, cy = (i % cols) * 2.6, -(i // cols) * 2.2
        for n, (x, y) in sub_pos.items():
            pos[n] = (cx + (x - min(xs)) / w * 2.0, cy + (y - min(ys)) / h * 1.6)

    fig, ax = plt.subplots(figsize=(14, 10))
    nx.draw_networkx_edges(G, pos, ax=ax, edge_color="#aaaaaa", width=1.0, alpha=0.7)
    gl = [n for n in G if G.nodes[n]["kind"] == "gene"]
    nx.draw_networkx_nodes(G, pos, nodelist=gl, ax=ax, node_color="white",
                           edgecolors="#333333", linewidths=1.2,
                           node_shape="s", node_size=330)
    for cname, color in CLASS_COLOR.items():
        sl = [n for n in G if G.nodes[n]["kind"] == "sub" and sub[n]["drug_class"] == cname]
        if sl:
            nx.draw_networkx_nodes(G, pos, nodelist=sl, ax=ax, node_color=color,
                                   edgecolors="#222222", linewidths=0.7, node_size=190)
    # 라벨은 노드에서 조금 띄워 그린다. 겹치면 아무것도 읽히지 않는다.
    for n, (x, y) in pos.items():
        is_gene = G.nodes[n]["kind"] == "gene"
        ax.annotate(n if is_gene else n.title(), (x, y),
                    xytext=(0, 11 if is_gene else -12), textcoords="offset points",
                    ha="center", va="center", fontsize=7.5 if is_gene else 7,
                    fontweight="bold" if is_gene else "normal",
                    color="#111111" if is_gene else "#333333",
                    bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.75))
    handles = [Patch(facecolor=c, edgecolor="#222222", label=k.replace("_", " "))
               for k, c in CLASS_COLOR.items()
               if any(G.nodes[n]["kind"] == "sub" and sub[n]["drug_class"] == k for n in G)]
    handles += [Patch(facecolor="white", edgecolor="#333333", label="protein (gene symbol)"),
                Line2D([0], [0], color="#aaaaaa", lw=1.2,
                       label="solid = recorded in ChEMBL (db_recorded)")]
    handles += [Line2D([0], [0], color="none",
                       label="inferred substance–substance links: see Fig. 2")]
    # 범례를 그림 안에 두면 노드를 가린다. 축 바깥 왼쪽 위의 빈 공간에 놓는다.
    ax.legend(handles=handles, loc="upper left", bbox_to_anchor=(-0.02, 1.0),
              frameon=True, framealpha=0.95, edgecolor="#cccccc", fontsize=8.5)
    # 부제를 손으로 적지 않는다. 자료가 늘면서 덩어리가 합쳐졌는데도 예전 문장이
    # 남아 "두 덩어리로 나뉜다" 고 거짓말을 하고 있었다. 실제 구조에서 만든다.
    bridges = sorted(
        n for n in G
        if G.nodes[n]["kind"] == "gene"
        and len({sub[s]["drug_class"] for s in G.neighbors(n)
                 if G.nodes[s]["kind"] == "sub"}) >= 2)
    if len(comps) == 1:
        sub2 = ("All substances fall in one connected component. "
                f"{len(bridges)} proteins are shared across drug classes"
                + (f" (e.g. {', '.join(bridges[:4])})" if bridges else ""))
    else:
        sub2 = (f"{len(comps)} separate components; "
                f"{len(bridges)} proteins are shared across drug classes")
    ax.set_title("Substance–protein network (human, specific targets, shared by ≥2 substances)\n"
                 + sub2, fontsize=12)
    ax.axis("off")
    ax.margins(0.08)
    fig.tight_layout()
    fig.savefig(FIG / "fig1_target_network.png", bbox_inches="tight")
    plt.close(fig)
    print(f"  fig1_target_network.png  (물질 {len(subs)}개 · 유전자 {len(genes)}개 · "
          f"간선 {G.number_of_edges()}개 · 덩어리 {len(comps)}개)")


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
