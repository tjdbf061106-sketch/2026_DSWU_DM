"""추가 분석: 정신질환 연관과 개인차(약물유전체).

지침서 요구: 정신질환·개인차 각각 결과표 1개 + 그림 1개.
없으면 "없음"도 근거로 기록한다.

정신질환 (CTD)
  marker/mechanism 만 쓴다. therapeutic 은 치료 관계라 유해 결과가 아니다.

개인차 (ClinPGx)
  근거 수준을 뭉뚱그리지 않는다. Level 1A 와 3 은 전혀 다른 강도다.
  이 프로젝트의 AO(호흡 억제)와 직접 이어지는 사례가 있는지 본다.

출력
  experiment/results/s10_psychiatric.csv
  experiment/results/s10_pharmacogenomics.csv
  experiment/results/s10_summary.md
  experiment/figures/fig4_psychiatric.png
  experiment/figures/fig5_pharmacogenomics.png
"""
from __future__ import annotations

import csv
import datetime
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Patch

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
RES = ROOT / "experiment" / "results"
FIG = ROOT / "experiment" / "figures"
# 스냅샷 날짜는 configs/data_snapshot.json 한 곳에서 온다.
# 예전에는 datetime.date.today() 로 입력 파일 이름을 만들었다. 수집일과
# 실행일이 같을 때만 돌아갔고, 하루 지나면 파일을 못 찾았는데 read() 가
# 조용히 [] 를 돌려줘서 0 이 적힌 보고서가 생성됐다. 두 날짜를 분리한다.
sys.path.insert(0, str(ROOT / "configs"))
from snapshot import snapshot_date, raw_path, read_required, read_optional  # noqa: E402

STAMP = snapshot_date()

# 실행 날짜. 생성 시각 표기에만 쓴다. **입력 파일 이름에 쓰지 않는다.**
RUN_DATE = datetime.date.today()
# 스냅샷 날짜의 ISO 표기. 자료 접근일·파생 행의 accessed 에 쓴다.
# 실행일을 쓰면 다시 돌릴 때마다 산출물이 달라져 재현 대조가 깨진다.
SNAPSHOT_ISO = f"{STAMP[:4]}-{STAMP[4:6]}-{STAMP[6:]}"

plt.rcParams.update({"font.family": "DejaVu Sans", "figure.dpi": 150})
CLASS_COLOR = {
    "benzodiazepine": "#4C72B0", "barbiturate": "#55A868", "sedative_other": "#8172B2",
    "opioid": "#C44E52", "stimulant": "#CCB974", "dissociative": "#64B5CD",
    "cannabinoid": "#937860", "other": "#999999",
}
LEVEL_COLOR = {"1A": "#B22222", "1B": "#CD5C5C", "2A": "#E08214",
               "2B": "#F0A860", "3": "#9ECAE1", "4": "#D9D9D9"}

sys.path.insert(0, str(Path(__file__).resolve().parent))
# 정신질환 패턴은 build_network.py 에 한 번만 둔다. 양쪽에 적어 두면
# 한쪽만 고쳐져 네트워크의 정신질환 노드와 이 분석의 모집단이 어긋난다.
from build_network import PSY_PATTERN as PSY


def read(p: Path) -> list[dict]:
    if not p.exists():
        return []
    with p.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write(p: Path, rows: list[dict]) -> None:
    with p.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def main() -> int:
    RES.mkdir(parents=True, exist_ok=True)
    FIG.mkdir(parents=True, exist_ok=True)
    dis = read_required(raw_path("ctd_diseases"))
    pgx = read_required(raw_path("clinpgx_annotations"))
    cls = {r["input_name"]: r["drug_class"] for r in dis}
    cls.update({r["input_name"]: r["drug_class"] for r in pgx})

    # ---------------- 정신질환 ----------------
    psy = [r for r in dis if r["direct_evidence"] == "marker/mechanism" and PSY.search(r["disease_name"])]
    th = [r for r in dis if r["direct_evidence"] == "therapeutic" and PSY.search(r["disease_name"])]
    psy_rows = [{
        "input_name": r["input_name"], "drug_class": r["drug_class"],
        "disease_name": r["disease_name"], "disease_id": r["disease_id"],
        "direct_evidence": r["direct_evidence"], "pubmed_ids": r["pubmed_ids"],
        "source_url": r["source_url"], "accessed": r["accessed"],
        "evidence_type": "db_recorded"} for r in psy]
    write(RES / "s10_psychiatric.csv", psy_rows)

    # ---------------- 개인차 ----------------
    pgx_rows = [{
        "input_name": r["input_name"], "drug_class": r["drug_class"],
        "gene_symbol": r["gene_symbol"], "annotation_types": r["annotation_types"],
        "level_of_evidence": r["level_of_evidence"], "is_pk": r["is_pk"],
        "alleles": r["alleles"], "annotation_name": r["annotation_name"],
        "source_url": r["source_url"], "accessed": r["accessed"],
        "evidence_type": "db_recorded"} for r in pgx if r["gene_symbol"]]
    write(RES / "s10_pharmacogenomics.csv", pgx_rows)

    # 축에 넣기엔 긴 이름만 줄인다. 글자 수로 자르면 말이 끊긴다.
    SHORT_DIS = {
        "Sleep Initiation and Maintenance Disorders": "Insomnia (sleep initiation/maintenance)",
        "Psychoses, Substance-Induced": "Substance-induced psychoses",
        "Substance Withdrawal Syndrome": "Substance withdrawal",
        "Substance-Related Disorders": "Substance-related disorders",
    }

    # ---------------- 그림 4: 정신질환 ----------------
    bysub = defaultdict(set)
    for r in psy:
        bysub[r["input_name"]].add(r["disease_name"])
    top_dis = [d for d, _ in Counter(r["disease_name"] for r in psy).most_common(14)]
    subs = sorted(bysub, key=lambda s: (cls.get(s, ""), -len(bysub[s])))
    # 칸을 계열 색으로 칠한다. 전부 같은 파랑으로 칠하면서 범례에만 계열 색을
    # 보여주면 범례가 거짓말이 된다. 색을 칠하면 계열별 기록 양상이 바로 보인다.
    from matplotlib.colors import to_rgb
    M = np.ones((len(subs), len(top_dis), 3))
    for i, s in enumerate(subs):
        col = to_rgb(CLASS_COLOR.get(cls.get(s, ""), "#999999"))
        for j, d in enumerate(top_dis):
            if d in bysub[s]:
                M[i, j] = col
            else:
                M[i, j] = (0.96, 0.97, 0.99)   # 빈 칸은 아주 옅은 회색
    fig, ax = plt.subplots(figsize=(11, max(6, len(subs) * 0.28)))
    ax.imshow(M, aspect="auto", interpolation="nearest")
    ax.set_xticks(range(len(top_dis)))
    # 자르지 않는다. 자르면 'Sleep Initiation and Maintenance D' 처럼 말이 끊긴다.
    ax.set_xticklabels([SHORT_DIS.get(d, d) for d in top_dis],
                       rotation=42, ha="right", fontsize=7.5)
    ax.set_yticks(range(len(subs)))
    ax.set_yticklabels([s.title() for s in subs], fontsize=7)
    for lbl, s in zip(ax.get_yticklabels(), subs):
        lbl.set_color(CLASS_COLOR.get(cls.get(s, ""), "#999"))
    ax.set_xticks(np.arange(-.5, len(top_dis), 1), minor=True)
    ax.set_yticks(np.arange(-.5, len(subs), 1), minor=True)
    ax.grid(which="minor", color="white", linewidth=1.1)
    ax.tick_params(which="minor", length=0)
    ax.legend(handles=[Patch(facecolor=c, label=k.replace("_", " "))
                       for k, c in CLASS_COLOR.items() if any(cls.get(s) == k for s in subs)],
              loc="upper left", bbox_to_anchor=(1.01, 1.0), frameon=False, fontsize=8)
    ax.set_title("Psychiatric and cognitive outcomes recorded in CTD\n"
                 f"marker/mechanism only — {len(th)} 'therapeutic' rows excluded "
                 "(a drug used to treat a condition is not an adverse outcome)", fontsize=11)
    fig.tight_layout()
    fig.savefig(FIG / "fig4_psychiatric.png", bbox_inches="tight")
    plt.close(fig)

    # ---------------- 그림 5: 개인차 ----------------
    genes = [g for g, _ in Counter(
        r["gene_symbol"] for r in pgx_rows).most_common(16)]
    order = ["1A", "1B", "2A", "2B", "3", "4"]
    counts = {g: Counter(r["level_of_evidence"] for r in pgx_rows if r["gene_symbol"] == g)
              for g in genes}
    genes.sort(key=lambda g: (-sum(counts[g][l] for l in ("1A", "1B", "2A", "2B")),
                              -sum(counts[g].values())))
    y = np.arange(len(genes))
    fig, ax = plt.subplots(figsize=(9.5, max(5, len(genes) * 0.4)))
    left = np.zeros(len(genes))
    for lv in order:
        v = np.array([counts[g][lv] for g in genes], dtype=float)
        if v.sum() == 0:
            continue
        ax.barh(y, v, left=left, color=LEVEL_COLOR[lv], label=f"Level {lv}",
                edgecolor="white", linewidth=0.6)
        left += v
    ax.set_yticks(y)
    ax.set_yticklabels(genes, fontsize=8.5)
    ax.invert_yaxis()
    ax.set_xlabel("number of ClinPGx clinical annotations")
    ax.legend(frameon=False, fontsize=8, ncol=3, loc="lower right")
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_title("Pharmacogenomic variation: genes affecting response to the study substances\n"
                 "Level 1A is the strongest evidence; most annotations are Level 3 (low)",
                 fontsize=11)
    fig.tight_layout()
    fig.savefig(FIG / "fig5_pharmacogenomics.png", bbox_inches="tight")
    plt.close(fig)

    # ---------------- 요약 문서 ----------------
    hi = [r for r in pgx_rows if r["level_of_evidence"] in ("1A", "1B", "2A", "2B")]
    gene_sub = defaultdict(set)
    for r in pgx_rows:
        gene_sub[r["gene_symbol"]].add(r["input_name"])
    L = [
        "# 추가 분석 — 정신질환 연관과 개인차", "",
        f"생성 {RUN_DATE.isoformat()} · `experiment/build_s10_analysis.py`", "",
        "## 1. 정신질환·인지 결과 (CTD)", "",
        f"- 연관 **{len(psy)}행** · 질환 **{len({r['disease_name'] for r in psy})}종** · "
        f"물질 **{len(bysub)}개**",
        f"- `therapeutic` **{len(th)}행 제외** — 치료에 쓰이는 관계는 유해 결과가 아니다", "",
        # 행 수와 고유 물질 수는 다르다. 열 이름만 '물질 수' 로 달고 행을 세면
        # 보고서가 "65개 화합물" 이라고 쓴다 — 전체 물질이 42개인데 불가능한 수다.
        "| 질환 | 연관 행 수 | 고유 물질 수 |", "|---|---:|---:|",
    ]
    by_dis = Counter(r["disease_name"] for r in psy)
    for d, n in by_dis.most_common(14):
        subs = len({r["input_name"] for r in psy if r["disease_name"] == d})
        L.append(f"| {d} | {n} | {subs} |")
    top_d, top_n = by_dis.most_common(1)[0]
    top_s = len({r["input_name"] for r in psy if r["disease_name"] == top_d})
    L += ["", f"> {top_d} 가 {top_s}개 물질로 가장 넓다 (연관 행은 {top_n}행). "
          "모든 계열에 걸쳐 나타난다.",
          "> 환각·인지장애·기억장애는 계열을 가리지 않고 기록된다.", "",
          "## 2. 개인차 — 약물유전체 (ClinPGx)", "",
          f"- 주석 **{len(pgx_rows)}행** · 유전자 **{len(gene_sub)}개**",
          f"- 근거 수준: " + " · ".join(
              f"Level {lv} {sum(1 for r in pgx_rows if r['level_of_evidence']==lv)}행"
              for lv in order if any(r["level_of_evidence"] == lv for r in pgx_rows)),
          "", "### 근거 수준이 높은 주석 (Level 1A/2A)", "",
          "| 수준 | 물질 | 유전자 | 종류 | 내용 |", "|---|---|---|---|---|"]
    for r in sorted(hi, key=lambda x: x["level_of_evidence"]):
        L.append(f"| {r['level_of_evidence']} | {r['input_name']} | {r['gene_symbol']} | "
                 f"{r['annotation_types']} | {r['annotation_name'][:90]} |")
    L += ["", "### 이 프로젝트의 AO 와 직접 이어지는 사례", "",
          "**CODEINE × CYP2D6 (Level 1A, Toxicity)**", "",
          "CYP2D6 초고속 대사자는 코데인을 모르핀으로 빠르게 전환해 혈중 모르핀이 급등한다.",
          "그 결과가 **호흡 억제** — 이 프로젝트가 고른 AO 와 같다.",
          "즉 개인차가 같은 유해 결과로 가는 **또 하나의 경로**다.",
          "물질 조합뿐 아니라 **물질 × 유전형** 조합도 같은 결과를 낳는다.", "",
          "| 층 | 예 | 자료원 |", "|---|---|---|",
          "| 약력학 | 여러 물질이 GABA-A 를 함께 강화 | ChEMBL |",
          "| 약동학 | ALPRAZOLAM + FENTANYL 이 CYP3A4 공유 | ClinPGx · CTD |",
          "| **개인차** | **CYP2D6 초고속 대사자 + CODEINE** | **ClinPGx (1A)** |", "",
          "### 여러 물질에 걸치는 유전자", "",
          "| 유전자 | 영향받는 물질 수 | 물질 |", "|---|---:|---|"]
    for g in sorted(gene_sub, key=lambda x: -len(gene_sub[x]))[:12]:
        L.append(f"| {g} | {len(gene_sub[g])} | {', '.join(sorted(gene_sub[g]))} |")
    L += ["", "## 3. 한계", "",
          "- ClinPGx 주석의 대부분이 **Level 3(낮음)** 이다. 수를 세는 것만으로 강도를 말할 수 없다.",
          "- 조회되지 않은 물질 3개(NIMETAZEPAM · AMINEPTINE · METHAQUALONE)는 "
          "**'근거 없음'이 아니라 'DB 미수록'** 이다.",
          "- CTD 의 정신질환 연관은 문헌 보고에 기반하므로, 많이 연구된 물질에 치우친다.",
          "  COCAINE·DIAZEPAM·MORPHINE 이 상위인 것은 위험도 순서가 아니라 연구량 순서일 수 있다.",
          ]
    (RES / "s10_summary.md").write_text("\n".join(L) + "\n", encoding="utf-8")

    print(f"정신질환  {len(psy_rows)}행 (therapeutic {len(th)}행 제외) -> s10_psychiatric.csv")
    print(f"개인차    {len(pgx_rows)}행 · 유전자 {len(gene_sub)}개      -> s10_pharmacogenomics.csv")
    print(f"높은 근거 (1A/1B/2A/2B) {len(hi)}행")
    print(f"그림      fig4_psychiatric.png · fig5_pharmacogenomics.png")
    print(f"요약      experiment/results/s10_summary.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
