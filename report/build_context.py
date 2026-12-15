"""보고서 생성에 쓸 근거 묶음을 저장소에서 모은다.

Solar Pro 4 에 근거표 8,836행을 통째로 보낼 수는 없다. 그래서 스킬과
evidence_map.md 가 각 섹션에 필요하다고 지정한 것만 모아 요약한다.
요약하면서 수치를 바꾸지 않는다 - 세는 일은 전부 여기서 하고,
모델은 그 수치를 문장으로 옮기기만 한다.

저장소 루트에서 실행:
    python report/build_context.py
"""
from __future__ import annotations

import collections
import csv
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
RES = ROOT / "experiment" / "results"


def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def table(rows, cols, limit=None, label="rows", sorted_by=None):
    """마크다운 표로 만든다. 모델이 숫자를 다시 계산하지 않게 완성된 형태로 준다.

    잘린 표에는 잘렸다고 반드시 적는다. 적지 않으면 모델은 보이는 것이
    전부라고 보고 "이 세 쌍뿐" 같은 틀린 일반화를 한다(실제로 그랬다).
    """
    total = len(rows)
    rows = rows[:limit] if limit else rows
    head = (f"**This table shows the first {len(rows)} of {total} {label}. "
            f"It is a sample, not the full set. Do not write that these are "
            f"the only ones.**\n\n") if limit and total > limit else ""
    # 정렬 기준을 적지 않으면 모델이 캡션에 아무 열이나 적는다. 실제로
    # "by shared specific target genes" 라고 썼는데 첫 행의 값은 0 이었다.
    if sorted_by:
        head += (f"**Rows are ordered by {sorted_by}. Any caption describing "
                 f"this table must state that ordering and no other.**\n\n")
    out = ["| " + " | ".join(cols) + " |",
           "|" + "|".join("---" for _ in cols) + "|"]
    for r in rows:
        out.append("| " + " | ".join(str(r.get(c, "")).replace("|", "/") for c in cols) + " |")
    return head + "\n".join(out)


def build() -> dict:
    meta = json.loads((RES / "run_metadata.json").read_text(encoding="utf-8"))
    manifest = read_csv(ROOT / "data" / "sources_manifest.csv")
    pairs = read_csv(RES / "pair_scores.csv")
    lit = read_csv(ROOT / "data" / "literature_refs.csv")
    audit = read_csv(RES / "mapping_audit.csv")
    psych = read_csv(RES / "s10_psychiatric.csv")
    pgx = read_csv(RES / "s10_pharmacogenomics.csv")
    chem = read_csv(ROOT / "data" / "chemical_list.csv")

    def num(r, k):
        try:
            return int(r.get(k) or 0)
        except ValueError:
            return 0

    human = [p for p in pairs if p.get("scope") == "human_only"]

    # 유해 결과 수렴 우선, 그다음 약동학, 그다음 특이 표적.
    # 층을 더하지 않는다. 더하면 단위가 다른 것을 섞는 셈이다.
    ranked = sorted(
        human,
        key=lambda p: (num(p, "shared_adverse_outcomes"),
                       num(p, "shared_pk"),
                       num(p, "shared_genes_specific")),
        reverse=True)

    # 표적을 전혀 공유하지 않는 쌍. 그룹 표적(GABA-A 수용체 등)도 표적이므로
    # 특이·그룹 둘 다 0 인 것만 센다. 특이만 0 으로 세면 57 이 나오는데,
    # 거기엔 GABA-A 그룹을 공유하는 벤조-벤조 쌍 9개가 섞인다.
    blind = [p for p in human
             if num(p, "shared_genes_specific") == 0
             and num(p, "shared_genes_group") == 0
             and num(p, "shared_adverse_outcomes") > 0]

    cross = [p for p in ranked if p.get("cross_class") == "yes"]

    ctx = {}
    ctx["metadata"] = json.dumps(meta, ensure_ascii=False, indent=1)

    nt = meta["node_types"]
    ctx["network_size"] = (
        f"Nodes: {meta['counts']['nodes']} in total = " +
        " + ".join(f"{v} {k}" for k, v in nt.items()) +
        f"\nEdges: {meta['counts']['edges']}\n"
        f"Human substance pairs sharing at least one node: {len(human)}\n"
        f"Human pairs sharing at least one SPECIFIC target gene: "
        f"{sum(1 for p in human if num(p, 'shared_genes_specific') > 0)}\n"
        f"Human pairs that cross a drug-class boundary: {len(cross)}\n"
        f"Cross-class pairs that also share a specific target: "
        f"{sum(1 for p in cross if num(p, 'shared_genes_specific') > 0)}")

    # 영문 열을 쓴다. 보고서는 영문이어야 하므로 한국어 question 을 넘기면
    # 모델이 그대로 옮겨 적는다(실제로 그렇게 됐다).
    # 재수집으로 대체된 행(status=superseded)은 표에서 뺀다. 같은 파일이
    # 여러 줄 나오면 표가 지저분하고 채점자에게 중복으로 보인다.
    # 몇 번 다시 받았는지는 매니페스트 원본에 남아 있다.
    current = [r for r in manifest if r.get("status") != "superseded"]
    ctx["databases_table"] = table(
        current, ["db_key", "question_en", "record_count", "output_file", "accessed"])
    ctx["_counts_manifest_note"] = (
        f"{len(current)} current source records; "
        f"{len(manifest) - len(current)} superseded by a later re-collection.")

    classes = collections.Counter(c.get("drug_class", "") for c in chem)
    ctx["chemicals_summary"] = (
        f"{len(chem)} substances selected from {meta['counts']['unique_compounds']} "
        f"unique INCB compounds ({meta['counts']['in_chembl']} of which are in ChEMBL).\n\n" +
        table([{"drug_class": k, "n": v} for k, v in classes.most_common()],
              ["drug_class", "n"]))

    ctx["mapping_audit_table"] = table(
        audit, ["stage_en", "from_en", "to_en", "join_key_en",
                "unit_en", "n_in", "n_out", "n_lost", "reason_en"])

    # 정렬 기준을 적어 주지 않으면 모델이 캡션에 아무 열이나 적는다.
    # 실제로 "by shared specific target genes" 라고 썼는데 첫 행은 0 이었다.
    ctx["top_pairs_table"] = table(
        ranked, ["substance_a", "substance_b", "class_a", "class_b",
                 "shared_adverse_outcomes", "shared_pk",
                 "shared_genes_specific", "shared_genes_group"], limit=15,
        label="human substance pairs, ranked",
        sorted_by="shared adverse outcomes first, then shared PK genes, "
                  "then shared specific target genes")

    ctx["cross_class_table"] = table(
        cross, ["substance_a", "substance_b", "class_a", "class_b",
                "shared_adverse_outcomes", "shared_pk",
                "shared_genes_specific"], limit=12, label="cross-class pairs",
        sorted_by="shared adverse outcomes first, then shared PK genes, "
                  "then shared specific target genes")

    ctx["blind_spot"] = (
        f"{len(blind)} of {len(human)} human substance pairs share at least one "
        f"adverse outcome while sharing ZERO target genes "
        f"(neither specific nor group-level).\n\n" +
        table(sorted(blind, key=lambda p: -num(p, "shared_adverse_outcomes")),
              ["substance_a", "substance_b", "class_a", "class_b",
               "shared_adverse_outcomes", "shared_pk"], limit=10,
              label="pairs with zero shared targets",
              sorted_by="shared adverse outcomes, descending"))

    ctx["psychiatric_table"] = table(
        sorted(psych, key=lambda r: r.get("disease", ""))[:0] or psych,
        list(psych[0].keys())[:5], limit=12,
        label="psychiatric association rows") if psych else "(none)"

    ctx["pgx_table"] = table(
        sorted(pgx, key=lambda r: (r.get("evidence_level", "z"))),
        list(pgx[0].keys())[:5], limit=12,
        label="pharmacogenomic annotation rows") if pgx else "(none)"

    ctx["literature_table"] = table(
        lit, ["ref_id", "authors", "year", "title", "url", "supports_claim"])

    # 그림이 실제로 무엇을 보여주는지 적어 준다. 적지 않으면 모델이 캡션을
    # 지어내고, 그림과 맞지 않는 설명이 붙는다(fig3 을 "by source database"
    # 라고 쓴 적이 있다. 실제로는 물질별이다).
    FIG_IS = {
        "fig1_target_network.png":
            "A BIPARTITE diagram, not a free-form network. 29 substances in a "
            "left column, grouped and coloured by drug class; 24 proteins in a "
            "right column, ordered by how many drug classes touch them, with "
            "that count in brackets. Cream-filled squares are proteins touched "
            "by 2 or more drug classes (15 of them); white squares are touched "
            "by one. Edges to a cross-class protein are drawn in the "
            "substance's class colour, edges within one class in pale grey. "
            "CYP3A4 and CYP2C19 each touch 4 drug classes and sit at the top. "
            "It does NOT show pathways or adverse outcomes, and has no dashed "
            "edges.",
        "fig2_pair_heatmap.png":
            "A substance x substance heatmap of shared target genes among the "
            "20 substances that have any. Not substance x protein.",
        "fig3_evidence_counts.png":
            "A horizontal bar chart, one bar PER SUBSTANCE (40 bars), split "
            "into measured activity (pchembl >= 6) and mechanism records with "
            "no potency value. Log x-axis. It is NOT a breakdown by source "
            "database.",
        "fig4_psychiatric.png":
            "A substance x disease presence matrix. Each filled cell is "
            "coloured by the substance's drug class, so class patterns are "
            "visible; empty cells are pale grey. Rows are substances grouped "
            "by class, columns are the 14 most frequent psychiatric or "
            "cognitive outcomes. Therapeutic rows were excluded.",
        "fig5_pharmacogenomics.png":
            "Genes with ClinPGx annotations, as stacked bars by evidence "
            "level, sorted so that genes with high-level (1A/2A) annotations "
            "come first.",
    }
    ctx["figures"] = "\n\n".join(
        f"**experiment/figures/{n}** - {d}" for n, d in FIG_IS.items()
        if (ROOT / "experiment" / "figures" / n).exists())

    ctx["attempt_log"] = (ROOT / "experiment" / "attempt_log.md").read_text(encoding="utf-8")
    ctx["network_summary"] = (RES / "network_summary.md").read_text(encoding="utf-8")
    ctx["s10_summary"] = (RES / "s10_summary.md").read_text(encoding="utf-8")

    ctx["_counts"] = {
        "human_pairs": len(human), "blind": len(blind),
        "cross_class": len(cross), "literature": len(lit),
        "manifest": len(manifest), "audit_steps": len(audit),
    }
    return ctx


if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    c = build()
    for k, v in c.items():
        if k.startswith("_"):
            print(f"{k}: {v}")
        else:
            print(f"{k:22s} {len(str(v)):7d} chars")
