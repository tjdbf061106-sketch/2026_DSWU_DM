# -*- coding: utf-8 -*-
"""마이닝 결과 그림 두 장.

  fig10_link_prediction.png  링크 예측의 검증과 48쌍 검사
  fig11_aop_skeleton.png     AOP 후보 뼈대와 비어 있는 칸

색과 글꼴은 make_figures.py 와 맞춘다.
"""
from __future__ import annotations

import csv
import pathlib
import subprocess
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
RES = ROOT / "experiment" / "results"
FIGS = ROOT / "experiment" / "figures"

plt.rcParams.update({"font.family": "DejaVu Sans", "figure.dpi": 150,
                     "axes.titlesize": 12, "axes.labelsize": 10})

CLASS_COLOR = {"benzodiazepine": "#4C72B0", "barbiturate": "#55A868",
               "sedative_other": "#8172B2", "opioid": "#C44E52",
               "stimulant": "#CCB974", "other": "#999999"}


def read(name: str) -> list[dict]:
    with (RES / name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def fig_link_prediction(auc: dict[str, float]) -> None:
    rows = read("s17_latent_shared_targets.csv")
    fig, (axl, axr) = plt.subplots(1, 2, figsize=(12, 4.6))

    # 왼쪽: 검증 AUC
    names = ["Adamic-Adar", "Common\nneighbours", "Preferential\nattachment"]
    vals = [auc["AA"], auc["CN"], auc["PA"]]
    cols = ["#4C72B0", "#4C72B0", "#999999"]
    bars = axl.bar(names, vals, color=cols, width=0.55)
    axl.axhline(0.5, color="#C44E52", ls="--", lw=1.2)
    axl.text(2.48, 0.515, "random (0.50)", color="#C44E52", fontsize=8.5,
             ha="right")
    for b, v in zip(bars, vals):
        axl.text(b.get_x() + b.get_width() / 2, v + 0.012, f"{v:.3f}",
                 ha="center", fontsize=10, fontweight="bold")
    axl.set_ylim(0, 1.0)
    axl.set_ylabel("AUC (leave-one-out)")
    axl.set_title("A. The method recovers held-out edges\n"
                  "21 substances x 26 specific targets, 76 observed",
                  fontsize=10.5)
    axl.spines[["top", "right"]].set_visible(False)

    # 오른쪽: 관측 vs 귀무
    ks = [r["top_k"] for r in rows]
    obs = [int(r["observed_pairs_with_shared_prediction"]) for r in rows]
    nul = [float(r["null_mean"]) for r in rows]
    x = range(len(ks))
    w = 0.36
    axr.bar([i - w / 2 for i in x], obs, w, label="observed",
            color="#4C72B0")
    axr.bar([i + w / 2 for i in x], nul, w, label="random expectation",
            color="#dddddd", edgecolor="#999999")
    for i, r in enumerate(rows):
        axr.text(i, max(obs[i], nul[i]) + 0.35, f"p = {r['p_value']}",
                 ha="center", fontsize=9)
    axr.set_xticks(list(x))
    axr.set_xticklabels([f"top {k}" for k in ks])
    axr.set_ylabel("pairs with a predicted shared target")
    axr.set_ylim(0, max(obs + nul) * 1.30)
    axr.set_title("B. But not for the zero-shared-target pairs\n"
                  f"{rows[0]['pairs_testable']} of the 48 pairs are testable",
                  fontsize=10.5)
    axr.legend(frameon=False, fontsize=9, loc="upper left")
    axr.spines[["top", "right"]].set_visible(False)

    fig.tight_layout()
    out = FIGS / "fig10_link_prediction.png"
    fig.savefig(out, bbox_inches="tight")
    plt.close(fig)
    print(f"  {out.name}")


def fig_aop_skeleton() -> None:
    steps = read("s18_aop_skeleton.csv")
    chain = [s for s in steps if s["step"] != "MODULATOR"]
    mod = next((s for s in steps if s["step"] == "MODULATOR"), None)

    fig, ax = plt.subplots(figsize=(12, 5.4))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 5.2)
    ax.axis("off")

    # 두 MIE 는 위아래로, 나머지는 한 줄로 흐르게 둔다
    pos = {"MIE-1": (1.25, 3.75), "MIE-2": (1.25, 2.15),
           "KE-1": (3.9, 2.95), "KE-2": (6.2, 2.95), "AO": (8.5, 2.95)}
    for s in chain:
        x, y = pos[s["step"]]
        has = int(s["n_records"]) > 0
        face = "#eef2f8" if has else "#ffffff"
        edge = "#4C72B0" if has else "#C44E52"
        ls = "solid" if has else "dashed"
        box = FancyBboxPatch((x - 1.05, y - 0.62), 2.1, 1.24,
                             boxstyle="round,pad=0.06",
                             facecolor=face, edgecolor=edge, lw=1.8,
                             linestyle=ls)
        ax.add_patch(box)
        ax.text(x, y + 0.40, s["step"], ha="center", fontsize=9.5,
                fontweight="bold", color=edge)
        words = s["event"].split()
        lines, cur = [], ""
        for wd in words:
            if len(cur + " " + wd) > 24:
                lines.append(cur); cur = wd
            else:
                cur = (cur + " " + wd).strip()
        lines.append(cur)
        ax.text(x, y + 0.02, "\n".join(lines[:3]), ha="center", va="center",
                fontsize=7.6)
        tag = (f"{s['source_db']} · {s['n_records']} records" if has
               else "no record in any database used")
        ax.text(x, y - 0.46, tag, ha="center", fontsize=7.4,
                color="#333333" if has else "#C44E52",
                style="italic" if not has else "normal")

    def arrow(a, b, dashed=False):
        x1, y1 = pos[a]; x2, y2 = pos[b]
        ax.add_patch(FancyArrowPatch(
            (x1 + 1.07, y1), (x2 - 1.07, y2),
            arrowstyle="-|>", mutation_scale=16, lw=1.6,
            color="#C44E52" if dashed else "#4C72B0",
            linestyle="dashed" if dashed else "solid",
            connectionstyle="arc3,rad=0.0" if a.startswith("KE") else
            "arc3,rad=0.12"))

    arrow("MIE-1", "KE-1", True)
    arrow("MIE-2", "KE-1", True)
    arrow("KE-1", "KE-2", True)
    arrow("KE-2", "AO", True)

    if mod:
        ax.add_patch(FancyBboxPatch((7.45, 0.45), 2.1, 1.0,
                                    boxstyle="round,pad=0.06",
                                    facecolor="#fdf4f4", edgecolor="#C44E52",
                                    lw=1.5))
        ax.text(8.5, 1.22, "MODULATOR", ha="center", fontsize=9,
                fontweight="bold", color="#C44E52")
        ax.text(8.5, 0.88, "CYP2D6 ultrarapid\nmetaboliser genotype",
                ha="center", va="center", fontsize=7.4)
        ax.text(8.5, 0.56, f"ClinPGx · level 1A", ha="center", fontsize=7.2)
        ax.add_patch(FancyArrowPatch((8.5, 1.49), (8.5, 2.30),
                                     arrowstyle="-|>", mutation_scale=14,
                                     lw=1.4, color="#C44E52"))

    ax.text(5.0, 4.86,
            "Candidate AOP skeleton for respiratory depression — "
            "a proposal, not an established AOP",
            ha="center", fontsize=12)
    ax.text(5.0, 4.52,
            "AOP-Wiki holds no AOP for this outcome (598 surveyed). "
            "Dashed arrows are key event relationships this project did "
            "not evidence.",
            ha="center", fontsize=8.6, color="#555555")
    ax.text(0.15, 0.28,
            "Solid box = evidenced here.   Dashed red box = no record in any "
            "database used.   509 protein-pathway edges exist, but no "
            "pathway-to-outcome edge does.",
            fontsize=7.8, color="#555555")

    fig.tight_layout()
    out = FIGS / "fig11_aop_skeleton.png"
    fig.savefig(out, bbox_inches="tight")
    plt.close(fig)
    print(f"  {out.name}")


def main() -> int:
    # AUC 는 예측 스크립트를 실제로 돌려 받은 값만 쓴다. 손으로 적지 않는다.
    r = subprocess.run([sys.executable,
                        str(ROOT / "experiment" / "build_link_prediction.py")],
                       capture_output=True, text=True, encoding="utf-8")
    auc = {}
    for line in r.stdout.splitlines():
        p = line.split()
        if len(p) >= 3 and p[0] in ("AA", "CN", "PA") and p[1] == "AUC":
            auc[p[0]] = float(p[2])
    if len(auc) != 3:
        print("  링크 예측 AUC 를 읽지 못했다. 그림을 그리지 않는다.")
        print(r.stdout[-500:])
        return 1
    fig_link_prediction(auc)
    fig_aop_skeleton()
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
