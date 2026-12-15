"""Endpoint-first 탐색과 자료 수록 상태 집계.

W8-2 교안은 두 방향을 모두 탐색하라고 한다.

    Chemical first : 물질 -> 유전자 -> 단백질 -> 사건
    Endpoint first : 결과(endpoint) -> 유전자 -> 물질 후보

이 프로젝트는 INCB 물질 목록에서 출발했으므로 거의 전부 chemical-first 였다.
여기서 방향을 뒤집는다. 호흡 유해 결과에서 출발해 그 결과가 기록된 물질을
모으고, 그 물질들이 닿는 단백질을 '몇 개의 수렴 물질이 닿는가' 로 줄 세운다.
W4-1 의 질문("Which proteins may explain neurotoxicity?")과 같은 형태다.

한계를 분명히 한다. 이것은 **이미 모은 근거 안에서** 방향을 뒤집은 것이다.
CTD 에 질환으로 직접 질의해 물질 목록을 새로 받아오는 완전한 endpoint-first
는 하지 않았다. 그렇게 하면 42개 밖의 물질이 나올 수 있고, 그것은 이 분석의
범위가 아니다. 이 사실을 결과표에 적는다.

W4-2 교안은 '없음' 을 세 가지로 나눈다.

    0    이번 검색에 기록이 없음
    ID?  식별자나 검색이 해결되지 않음
    1*   assay 는 있으나 수치 항목이 없음

빈칸을 모두 '0' 으로 보이면 '연구되지 않은 것' 과 '우리가 못 찾은 것' 이
뒤섞인다. 물질별 수록 상태를 따로 집계해 그 차이를 남긴다.

W12-2 교안은 ClinPGx 기록을 독립 관측처럼 합치지 말라고 한다. 같은
(약물, 유전자) 가 표현형 범주마다 행을 갖는다. CODEINE x CYP2D6 는
Metabolism/PK · Toxicity · Efficacy 세 행이지만 연관은 하나다.
행 수와 고유 연관 수를 나눠 센다.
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


def read(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write(p, rows, cols):
    with open(p, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)


def endpoint_first(nodes, edges):
    """호흡 유해결과에서 출발해 거꾸로 단백질까지 올라간다."""
    # 1단계: 어떤 물질이 이 결과에 기록되었나
    ao_label = {n["node_id"]: n["label"] for n in nodes
                if n["node_type"] == "adverse_outcome"}
    sub_of_ao = defaultdict(set)
    for e in edges:
        if e["target_type"] == "adverse_outcome":
            sub_of_ao[e["target"]].add(e["source"])
    converging = set().union(*sub_of_ao.values()) if sub_of_ao else set()

    # 2단계: 그 물질들이 닿는 사람 특이 단백질
    gene_subs = defaultdict(set)
    for e in edges:
        if (e["source_type"] == "substance" and e["source"] in converging
                and e["target_type"] == "protein"
                and e.get("target_specificity") == "yes"
                and e["protein_species"].startswith("Homo sapiens")
                and e["gene_symbol"]):
            gene_subs[e["gene_symbol"]].add(e["source"])

    cls = {n["node_id"]: n["drug_class"] for n in nodes
           if n["node_type"] == "substance"}
    rows = []
    for g, subs in sorted(gene_subs.items(),
                          key=lambda kv: (-len(kv[1]), kv[0])):
        classes = sorted({cls.get(s, "") for s in subs})
        rows.append({
            "gene_symbol": g,
            "n_converging_substances": len(subs),
            "n_drug_classes": len(classes),
            "drug_classes": ";".join(classes),
            "substances": ";".join(sorted(subs)),
            "direction": "endpoint_first",
            "scope_note": ("Reached by reversing links already collected from "
                           "the 42-substance set. CTD was NOT re-queried by "
                           "disease, so substances outside that set cannot "
                           "appear here."),
        })
    return rows, converging, ao_label, sub_of_ao


def coverage(nodes, edges, subs_selected):
    """물질별 자료 수록 상태. '없음' 을 한 가지로 뭉뚱그리지 않는다."""
    in_net = {n["node_id"] for n in nodes if n["node_type"] == "substance"}
    quant = Counter()
    qual = Counter()
    ao = Counter()
    pgx = Counter()
    for e in edges:
        if e["source_type"] != "substance":
            continue
        s = e["source"]
        if e["evidence_type"] == "db_recorded_quantitative":
            quant[s] += 1
        else:
            qual[s] += 1
        if e["target_type"] == "adverse_outcome":
            ao[s] += 1
        if e["target_type"] == "variant":
            pgx[s] += 1

    rows = []
    for s in sorted(subs_selected):
        if s not in in_net:
            status, note = "ID?", ("Selected for analysis but no edge survived "
                                   "the filters; identity or records "
                                   "unresolved at collection time.")
        elif quant[s] == 0 and qual[s] > 0:
            status, note = "1*", ("Records exist but none carry a numeric "
                                  "activity value above the pChEMBL cut.")
        elif quant[s] + qual[s] == 0:
            status, note = "0", "No record retrieved in this search."
        else:
            status, note = "ok", ""
        rows.append({
            "substance": s, "data_status": status,
            "quantitative_edges": quant[s], "qualitative_edges": qual[s],
            "adverse_outcome_edges": ao[s], "variant_edges": pgx[s],
            "note": note,
        })
    return rows


def pgx_associations():
    """ClinPGx 행 수와 고유 연관 수를 나눠 센다."""
    raw = read_required(raw_path("clinpgx_annotations"))
    rows = [r for r in raw if r.get("gene_symbol")]
    pairs = defaultdict(list)
    for r in rows:
        pairs[(r["input_name"], r["gene_symbol"])].append(r)

    def best(levels):
        order = ["1A", "1B", "2A", "2B", "3", "4"]
        found = [l for l in order if l in levels]
        return found[0] if found else ""

    out = []
    for (drug, gene), rs in sorted(pairs.items(),
                                   key=lambda kv: (kv[0][0], kv[0][1])):
        out.append({
            "input_name": drug, "gene_symbol": gene,
            "n_annotation_rows": len(rs),
            "best_level_of_evidence": best({r["level_of_evidence"] for r in rs}),
            "annotation_types": ";".join(sorted({r["annotation_types"]
                                                 for r in rs})),
            "is_pk": "yes" if any(r["is_pk"] == "yes" for r in rs) else "no",
            "alleles": ";".join(sorted({a for r in rs
                                        for a in r["alleles"].split(";") if a})),
            "record_type": "clinical annotation",
            "note": ("One drug-gene association. Annotation rows split the "
                     "same association across phenotype categories and are "
                     "not independent observations."),
        })
    return rows, out


def fig7_two_directions(ep, cov, cls_of):
    """두 방향의 결과를 나란히 둔다.

    왼쪽: endpoint-first 로 도달한 단백질을 계열별로.
    오른쪽: 물질별 자료 수록 상태.
    두 그림이 같은 한 가지를 말한다 - 결론이 어디에 기대고 어디가 비었는지.
    """
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Patch

    CLASS_COLOR = {
        "benzodiazepine": "#4C72B0", "barbiturate": "#55A868",
        "sedative_other": "#8172B2", "opioid": "#C44E52",
        "stimulant": "#CCB974", "dissociative": "#64B5CD", "other": "#999999"}
    STATUS_COLOR = {"ok": "#55A868", "1*": "#CCB974", "ID?": "#C44E52",
                    "0": "#999999"}

    fig, (axL, axR) = plt.subplots(
        1, 2, figsize=(15, 7.6), gridspec_kw={"width_ratios": [1.05, 1]})

    # --- 왼쪽: endpoint-first
    rows = ep[:18]
    y = range(len(rows))
    cols = [CLASS_COLOR.get(r["drug_classes"].split(";")[0], "#999999")
            if r["n_drug_classes"] == 1 else "#222222" for r in rows]
    axL.barh(list(y), [int(r["n_converging_substances"]) for r in rows],
             color=cols, edgecolor="#222222", linewidth=0.6)
    axL.set_yticks(list(y))
    axL.set_yticklabels([r["gene_symbol"] for r in rows], fontsize=9)
    axL.invert_yaxis()
    axL.set_xlabel("number of converging substances that bind this protein "
                   "(human, specific targets)", fontsize=9)
    axL.set_title("Endpoint first: start from the respiratory outcome\n"
                  "Every protein is reached by ONE drug class only. No protein "
                  "bridges\nbenzodiazepines and opioids among the converging "
                  "substances.", fontsize=10.5)
    axL.grid(axis="x", color="#eeeeee", zorder=0)
    axL.set_axisbelow(True)
    axL.legend(handles=[Patch(facecolor=c, edgecolor="#222222",
                              label=k.replace("_", " "))
                        for k, c in CLASS_COLOR.items()
                        if any(r["drug_classes"].startswith(k) for r in rows)],
               loc="lower right", frameon=False, fontsize=8.5)

    # --- 오른쪽: 자료 수록 상태
    order = {"ok": 0, "1*": 1, "ID?": 2, "0": 3}
    cv = sorted(cov, key=lambda r: (order.get(r["data_status"], 9),
                                    -int(r["quantitative_edges"]),
                                    r["substance"]))
    y2 = range(len(cv))
    axR.barh(list(y2), [int(r["quantitative_edges"]) for r in cv],
             color=[STATUS_COLOR[r["data_status"]] for r in cv],
             edgecolor="#222222", linewidth=0.5)
    axR.set_yticks(list(y2))
    axR.set_yticklabels(
        [f"{r['substance'].title()}  [{r['data_status']}]"
         if r["data_status"] != "ok" else r["substance"].title() for r in cv],
        fontsize=7)
    # 막대 길이가 0 인 물질은 색이 보이지 않는다. 상태를 눈금 글자에 칠한다.
    for lbl, r in zip(axR.get_yticklabels(), cv):
        lbl.set_color(STATUS_COLOR[r["data_status"]])
        if r["data_status"] != "ok":
            lbl.set_fontweight("bold")
    axR.invert_yaxis()
    axR.set_xscale("symlog")
    axR.set_xlabel("edges carrying a numeric activity value (symlog scale)",
                   fontsize=9)
    axR.set_title("Where the quantitative layer is empty, and why\n"
                  "'1*' = records exist but none carry a numeric value above "
                  "the cut.\n'ID?' = identity unresolved. Neither means the "
                  "substance is inactive.", fontsize=10.5)
    axR.grid(axis="x", color="#eeeeee", zorder=0)
    axR.set_axisbelow(True)
    axR.legend(handles=[
        Patch(facecolor=STATUS_COLOR["ok"], edgecolor="#222222",
              label="ok - numeric activity recorded"),
        Patch(facecolor=STATUS_COLOR["1*"], edgecolor="#222222",
              label="1* - records but no numeric value"),
        Patch(facecolor=STATUS_COLOR["ID?"], edgecolor="#222222",
              label="ID? - identity unresolved")],
        loc="lower right", frameon=False, fontsize=8.5)

    fig.tight_layout()
    fig.savefig(ROOT / "experiment" / "figures" / "fig7_two_directions.png",
                dpi=150, bbox_inches="tight")
    plt.close(fig)


def main():
    nodes = read(RES / "nodes.csv")
    edges = read(RES / "edges.csv")
    sel = {r["input_name"] for r in read_required(raw_path("ctd_chemical_map"))}

    ep, converging, ao_label, sub_of_ao = endpoint_first(nodes, edges)
    write(RES / "s12_endpoint_first_genes.csv", ep, list(ep[0]))

    cov = coverage(nodes, edges, sel)
    write(RES / "s12_data_coverage.csv", cov, list(cov[0]))

    pgx_rows, pgx_pairs = pgx_associations()
    write(RES / "s12_pgx_associations.csv", pgx_pairs, list(pgx_pairs[0]))

    print(f"  endpoint-first: 호흡 결과에 기록된 물질 {len(converging)}개")
    print(f"                  그 물질들이 닿는 사람 특이 단백질 {len(ep)}개")
    top = [r for r in ep if r["n_drug_classes"] >= 2][:6]
    for r in top:
        print(f"    {r['gene_symbol']:9s} 물질 {r['n_converging_substances']:2d} "
              f"· 계열 {r['n_drug_classes']} ({r['drug_classes']})")
    st = Counter(r["data_status"] for r in cov)
    print(f"  수록 상태: " + " · ".join(f"{k} {v}" for k, v in sorted(st.items())))
    print(f"  ClinPGx: 행 {len(pgx_rows)} -> 고유 약물-유전자 연관 {len(pgx_pairs)}")
    cls = {n["node_id"]: n["drug_class"] for n in nodes
           if n["node_type"] == "substance"}
    fig7_two_directions(ep, cov, cls)
    print("  fig7_two_directions.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
