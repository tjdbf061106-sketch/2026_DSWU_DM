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
import re
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
RES = ROOT / "experiment" / "results"


def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


_FIG_IS = {
    "fig8_string_network.png":
        "A network drawn from STRING v12.5. One circle per protein, "
        "coloured by the drug class that reaches it. Proteins are placed "
        "in class groups around a ring, not by a force layout, because "
        "the question is whether the classes connect to each other. A "
        "line is a STRING association with combined score at least 0.700. "
        "Grey thin lines stay inside one drug class; red thick lines "
        "cross a class. A solid line has experimental or curated-database "
        "support; a dashed line is carried by text-mining co-mention "
        "alone. Every red line in this figure is dashed. OPRK1 is drawn "
        "outside the ring with a dashed outline because it could not be "
        "resolved to a STRING identifier.",
    "fig9_two_sources.png":
        "Paired horizontal bars, one pair per substance. The blue bar "
        "counts distinct psychiatric terms CTD records for that substance "
        "in the adverse direction; the gold bar counts distinct "
        "psychiatric conditions listed by registered studies of it. The "
        "red label on the right gives how many CTD terms a registered "
        "study also lists. The two bars answer different questions and "
        "are not two measurements of one quantity.",
    "fig7_two_directions.png":
        "Two panels. LEFT: the result of searching outcome-first. A "
        "horizontal bar per protein, bar length = how many of the 13 "
        "substances CTD records for a respiratory outcome bind it, bars "
        "coloured by drug class. Every bar is a single colour, which is "
        "the point: no protein is reached by more than one drug class. "
        "RIGHT: one bar per selected substance, length = edges carrying a "
        "numeric activity value, on a symlog scale, coloured by data "
        "status. Substance labels are coloured by status too, because "
        "bars of length zero show no colour. '1*' means records exist but "
        "none carry a numeric value above the cut; 'ID?' means identity "
        "unresolved. Neither means the substance is inactive.",
    "fig6_link_map.png":
        "A link map, not a network of individual nodes. Five boxes, one per "
        "node type, each with its identifier and node count. Four solid "
        "black arrows are the four kinds of link that exist, each labelled "
        "with the database, the relation and the join key. One DASHED RED "
        "arrow runs from Pathway to Adverse outcome and is labelled '0 "
        "edges': it marks a link the project does NOT have. The substance "
        "box is the only point where all four branches meet.",
    "fig1_target_network.png":
        "A BIPARTITE diagram, not a free-form network. 29 substances in a "
        "left column, grouped and coloured by drug class; 24 proteins in a "
        "right column, ordered by how many drug classes touch them, with "
        "that count in brackets. Cream-filled squares are proteins touched "
        "by 2 or more drug classes (15 of them); white squares are touched "
        "by one. Edges to a cross-class protein are drawn in the "
        "substance's class colour, edges within one class in pale grey. "
        "CYP3A4 and CYP2C19 each touch 4 drug classes and sit at the top. Those CYP proteins are metabolising enzymes: the pair scores count them in the pharmacokinetic layer, not as shared target proteins, so a pair joined here only through a CYP still has zero shared targets. "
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


GROUP_TITLE = {
    "database": "Database citations",
    "method": "Methodological references",
    "adverse_outcome": "Mechanism of the adverse outcome",
    "combination": "Clinical and forensic evidence on co-exposure",
    "individual_variation": "Pharmacogenomics",
    "shared_target": "Shared-target pharmacology",
}


def bibliography(refs):
    """참고문헌 목록을 코드가 만든다. 모델에게 맡기지 않는다.

    맡겼더니 10번 항목의 저널을 바로 위 9번의 것(Forensic Science
    International)으로 바꿔 적었다. 실제로는 Clinical Toxicology 다.
    서지정보는 생성이 아니라 전사(轉寫)이므로 코드가 한다.
    """
    order = ["database", "method", "adverse_outcome", "shared_target",
             "combination", "individual_variation"]
    seen, out, n = set(), [], 0
    for layer in order + sorted({r["layer"] for r in refs}):
        if layer in seen:
            continue
        seen.add(layer)
        group = [r for r in refs if r["layer"] == layer]
        if not group:
            continue
        out.append(f"### {GROUP_TITLE.get(layer, layer)}\n")
        for r in sorted(group, key=lambda r: r["ref_id"]):
            n += 1
            out.append(
                f"{n}. {r['authors']} ({r['year']}). {r['title']}. "
                f"*{r['journal']}*. PMID {r['pmid']}. "
                f"doi:{r['doi']}\n")
    # 닫는 말은 한 문장으로 둔다. 네 문장이면 그것만으로 한 단락이다.
    out.append(
        f"\nAll {len(refs)} references were checked against PubMed on "
        f"{refs[0]['verified_on']}: title, journal, DOI and PMID each match. "
        f"This list is generated from the verified table, not written from "
        f"memory.\n")
    return "\n".join(out)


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
                 "shared_genes_specific", "shared_genes_group"], limit=5,
        label="human substance pairs, ranked",
        sorted_by="shared adverse outcomes first, then shared PK genes, "
                  "then shared specific target genes")

    ctx["cross_class_table"] = table(
        cross, ["substance_a", "substance_b", "class_a", "class_b",
                "shared_adverse_outcomes", "shared_pk",
                "shared_genes_specific"], limit=5, label="cross-class pairs",
        sorted_by="shared adverse outcomes first, then shared PK genes, "
                  "then shared specific target genes")

    ctx["blind_spot"] = (
        f"{len(blind)} of {len(human)} human substance pairs share at least one "
        f"adverse outcome while sharing ZERO target genes "
        f"(neither specific nor group-level).\n\n" +
        table(sorted(blind, key=lambda p: -num(p, "shared_adverse_outcomes")),
              ["substance_a", "substance_b", "class_a", "class_b",
               "shared_adverse_outcomes", "shared_pk"], limit=5,
              label="pairs with zero shared targets",
              sorted_by="shared adverse outcomes, descending"))

    # 원시 행을 그대로 넘기면 같은 물질-질환이 여러 번 나와 표에
    # 중복 행이 생긴다. 보고서 표에 중복이 보이면 오류로 읽힌다.
    # 결과 단위(질환별 물질 수)로 묶어서 넘긴다.
    agg = {}
    for r in psych:
        d = r.get("disease_name") or r.get("disease") or ""
        if not d:
            continue
        a = agg.setdefault(d, {"psychiatric_outcome": d, "n_rows": 0,
                               "subs": set(), "cls": set()})
        a["n_rows"] += 1
        a["subs"].add(r.get("input_name", ""))
        a["cls"].add(r.get("drug_class", ""))
    pr = sorted(agg.values(), key=lambda a: (-len(a["subs"]), -a["n_rows"],
                                             a["psychiatric_outcome"]))
    ctx["psychiatric_table"] = table(
        [{"psychiatric_outcome": a["psychiatric_outcome"],
          "n_substances": len(a["subs"]),
          "n_drug_classes": len({c for c in a["cls"] if c}),
          "n_association_rows": a["n_rows"]} for a in pr],
        ["psychiatric_outcome", "n_substances", "n_drug_classes",
         "n_association_rows"], limit=5,
        label="psychiatric outcomes by how many substances CTD records them for",
        sorted_by="the number of distinct substances, descending"
    ) if psych else "(none)"

    # 약물유전체도 같다. 행이 아니라 고유 약물-유전자 연관이 근거 단위다.
    pa_rows = read_csv(RES / "s12_pgx_associations.csv")
    order = {"1A": 0, "1B": 1, "2A": 2, "2B": 3, "3": 4, "4": 5, "": 9}
    ctx["pgx_table"] = table(
        sorted(pa_rows, key=lambda r: (order.get(r["best_level_of_evidence"], 9),
                                       r["input_name"], r["gene_symbol"])),
        ["input_name", "gene_symbol", "best_level_of_evidence",
         "n_annotation_rows", "annotation_types"], limit=5,
        label="unique drug-gene associations, strongest evidence level first",
        sorted_by="evidence level, strongest first"
    ) if pa_rows else "(none)"

    rel = read_csv(RES / "s11_relation_types.csv")
    ctx["relation_types_table"] = table(
        rel, ["from_type", "to_type", "n_edges", "source_db", "join_key",
              "example_relations"])
    ctx["relation_types_note"] = (
        "These four rows are every kind of link in the dataset. There is NO "
        "edge from a pathway to an adverse outcome: the pathway branch stops "
        "at the protein layer, and the adverse-outcome layer is attached "
        "directly to the substance by CTD. Do NOT describe the identifier "
        "chain as one continuous path running substance -> protein -> gene -> "
        "pathway -> adverse outcome. Describe it as a substance node with four "
        "separate branches, and say which database recorded each branch.")

    sens = read_csv(RES / "s11_sensitivity.csv")
    ctx["sensitivity_table"] = table(
        sens, ["condition", "pairs_zero_target", "of_which_cross_class",
               "conclusion_holds"])
    ctx["sensitivity_note"] = (
        "Reproduce the sensitivity table with all four rows and the exact "
        "counts. The point of the table is that the number barely moves: "
        "removing every broad MeSH category leaves the count unchanged, and "
        "only the narrowest single term (Apnea alone) reduces it. Source file: "
        "experiment/results/s11_sensitivity.csv, produced by "
        "experiment/build_link_map.py.")
    ctx["breadth_table"] = table(
        read_csv(RES / "s11_shared_outcome_breadth.csv"),
        ["mesh_id", "n_human_pairs_sharing", "breadth", "note"])

    # 정신질환과 변이를 네트워크 노드로 올린 사실. 교수자 파이프라인 12쪽이
    # '노드로 추가해 공통 노드 수에 반영' 하라고 한다. 두 분석이 부록이 아니라
    # 같은 네트워크 안에 있다는 것을 보고서가 말해야 한다.
    ctx["integration_note"] = (
        "Psychiatric outcomes and pharmacogenomic variants are not a separate "
        "study. They are node types in the same network: "
        f"{meta['node_types'].get('psychiatric_outcome', 0)} psychiatric "
        f"outcome nodes and {meta['node_types'].get('variant', 0)} variant "
        "nodes, joined to substances by the same evidence-table rules as every "
        "other edge. Because they are nodes, they enter the shared-node count: "
        f"{meta['counts'].get('pairs_sharing_psychiatric_outcome', 0)} human "
        "pairs share at least one psychiatric outcome and "
        f"{meta['counts'].get('pairs_sharing_a_variant', 0)} share at least one "
        "variant allele. These counts are kept in their own columns and are "
        "never added to the respiratory-outcome count: a shared psychiatric "
        "annotation is a different claim from a shared respiratory outcome. "
        "Adding these two node types raised the number of human pairs sharing "
        f"any node from "
        f"{meta['counts'].get('substance_pairs_human_excluding_psych_and_variant', 0)} "
        f"to {meta['counts'].get('substance_pairs_human', 0)}.")

    # W8-2: 두 방향 탐색. endpoint-first 결과를 보고서가 말해야 한다.
    ef = read_csv(RES / "s12_endpoint_first_genes.csv")
    ctx["endpoint_first_table"] = table(
        ef, ["gene_symbol", "n_converging_substances", "n_drug_classes",
             "drug_classes"], limit=5, label="proteins reached outcome-first",
        sorted_by="number of converging substances, descending")
    ctx["endpoint_first_note"] = (
        meta["search_directions"]["endpoint_first"] + " " +
        meta["search_directions"]["endpoint_first_result"] + " LIMIT: " +
        meta["search_directions"]["endpoint_first_limit"])

    # STRING: 핵심 주장에 대한 독립 검증.
    se = read_csv(RES / "s13_string_summary.csv")
    ctx["string_table"] = table(
        se, ["edges_cross_drug_class", "strongest_support", "n_edges",
             "n_also_in_physical_subnetwork"],
        label="STRING associations by whether they cross a drug class")
    sc = meta["independent_check_string"]
    ctx["string_note"] = (f"QUESTION: {sc['question']} SETTINGS: "
                          f"{sc['settings']} RESULT: {sc['result']} "
                          f"HOW TO READ IT: {sc['reading']} "
                          f"NOT CLAIMED: {sc['not_claimed']}")
    unres = read_csv(RES / "s13_string_unresolved.csv")
    ctx["string_unresolved"] = "; ".join(
        f"{r['gene_symbol']} ({r['data_status']}) - tried {r['aliases_tried']}"
        for r in unres) or "none"

    # 파이프라인 12쪽: 정신질환은 두 자료로 본다.
    pw = read_csv(RES / "s14_psychiatric_two_sources.csv")
    ctx["psychiatric_sources_table"] = table(
        [r for r in pw if int(r["ctd_terms_corroborated_by_a_study"]) > 0],
        ["input_name", "ctd_psychiatric_terms",
         "registry_psychiatric_conditions",
         "ctd_terms_corroborated_by_a_study", "example_corroborated_term"],
        limit=5, label="substances whose CTD psychiatric terms are also "
                        "studied in a registered trial",
        sorted_by="the number of CTD terms a registered study also lists, "
                  "descending")
    ctx["registry_caveat_table"] = table(
        read_csv(RES / "s14_registry_caveats.csv"),
        ["statement", "value", "reading"],
        label="what the registry layer does and does not support")
    ps = meta["psychiatric_two_sources"]
    ctx["psychiatric_sources_note"] = (
        f"CTD: {ps['ctd']} REGISTRY: {ps['registry']} WHY BOTH: "
        f"{ps['why_both']} RESULT: {ps['result']} CAVEAT: "
        f"{ps['registry_caveat']}")

    # W4-2: '없음' 의 세 종류를 구분한다.
    cov = read_csv(RES / "s12_data_coverage.csv")
    # 13행을 다 싣지 않는다. 1* 는 거의 전부 바르비투르산염이고 그 사실은
    # coverage_note 가 한 문장으로 말한다. 표에는 ID? 와 1* 몇 개만 둔다.
    bad = ([r for r in cov if r["data_status"] == "ID?"]
           + [r for r in cov if r["data_status"] == "1*"][:4])
    ctx["coverage_table"] = table(
        bad, ["substance", "data_status", "quantitative_edges",
              "qualitative_edges"],
        label="substances without a numeric activity value")
    ctx["coverage_note"] = (
        f"{len(cov)} substances were selected. "
        f"{sum(1 for r in cov if r['data_status'] == 'ok')} carry a numeric "
        f"activity value. {sum(1 for r in cov if r['data_status'] == '1*')} are "
        "marked 1*: records exist but none carry a numeric value above the "
        f"pChEMBL cut. {sum(1 for r in cov if r['data_status'] == 'ID?')} are "
        "marked ID?: identity unresolved at collection time. Neither 1* nor "
        "ID? means the substance does not act on these targets; both are "
        "statements about database coverage and about this search. Almost "
        "every 1* substance is a barbiturate or an older sedative, so the "
        "quantitative network represents the GABA-A side mainly through "
        "benzodiazepines. The full status table for all 42 substances is "
        "experiment/results/s12_data_coverage.csv; cite that path and no "
        "other for this layer.")

    # W12-2: 주석 행을 독립 관측처럼 세지 않는다.
    pa = read_csv(RES / "s12_pgx_associations.csv")
    ctx["pgx_association_note"] = (
        f"The pharmacogenomic layer has {len(read_csv(RES / 's10_pharmacogenomics.csv'))} "
        f"annotation rows but only {len(pa)} unique drug-gene associations. "
        "The same association is split across phenotype categories: CODEINE "
        "and CYP2D6 appear as Metabolism/PK, Toxicity and Efficacy rows at "
        "level 1A, which is one association recorded three ways, not three "
        "independent observations. Every record is a ClinPGx clinical "
        "annotation; no guideline or single-study variant annotations are "
        "pooled with them. Report the association count when counting "
        "evidence, and the row count only when describing the table.")

    ctx["literature_table"] = table(
        lit, ["ref_id", "authors", "year", "title", "url", "supports_claim"])
    # 완성된 참고문헌 목록. 모델은 이것을 그대로 옮겨 적기만 한다.
    ctx["bibliography"] = bibliography(lit)

    # 그림이 실제로 무엇을 보여주는지 적어 준다. 적지 않으면 모델이 캡션을
    # 지어내고, 그림과 맞지 않는 설명이 붙는다(fig3 을 "by source database"
    # 라고 쓴 적이 있다. 실제로는 물질별이다).
    FIG_IS = _FIG_IS
    ctx["figures"] = "\n\n".join(
        f"**experiment/figures/{n}** - {d}" for n, d in FIG_IS.items()
        if (ROOT / "experiment" / "figures" / n).exists())

    # 시행착오 기록은 한국어다. 번역을 맡기면 수량 표현이 새는 일이
    # 반복됐다. "9종" 이 그대로 남아 제출 조건(영문)에 걸렸고, 모델에게
    # 다시 시켜도 같은 조각이 남았다. 모델이 보기 전에 치환한다.
    # 번역이지 창작이 아니므로 코드가 해도 된다.
    _log = (ROOT / "experiment" / "attempt_log.md").read_text(
        encoding="utf-8")
    for _pat, _rep in (
            (r"(\d+)\s*종", r"\1 kinds"),
            (r"(\d+)\s*쌍", r"\1 pairs"),
            (r"(\d+)\s*개", r"\1"),
            (r"(\d+)\s*편", r"\1"),
            (r"(\d+)\s*건", r"\1"),
            (r"(\d+)\s*행", r"\1 rows"),
            (r"이하", "or less"),
            (r"이상", "or more"),
            (r"미만", "below")):
        _log = re.sub(_pat, _rep, _log)
    # --- 링크 예측 (experiment/build_link_prediction.py) ---
    lp = read_csv(RES / "s17_latent_shared_targets.csv")
    ctx["link_prediction_table"] = table(
        lp, ["top_k", "pairs_testable",
             "observed_pairs_with_shared_prediction", "null_mean", "p_value"],
        sorted_by="top-k cut-off, ascending")
    top = read_csv(RES / "s17_link_prediction.csv")[:5]
    ctx["link_prediction_top"] = table(
        top, ["substance", "gene_symbol", "score_AA"],
        sorted_by="Adamic-Adar score, descending")
    ctx["link_prediction_note"] = (
        "METHOD: a bipartite link-prediction model was fitted to the human "
        "substance-protein matrix of specific targets only (21 substances x "
        "26 proteins, 76 observed edges, 86% of cells empty). Group targets "
        "were excluded because one GABA-A complex-group target expands into "
        "16 subunits, which makes all 18 GABA-A-acting substances identical. "
        "Candidate edges were scored by Adamic-Adar over length-3 paths. "
        "VALIDATION: leave-one-out, AUC 0.839 for Adamic-Adar and 0.837 for "
        "common neighbours, against 0.624 for a preferential-attachment "
        "baseline that uses popularity alone and 0.500 for random. The model "
        "therefore recovers held-out edges well. "
        "QUESTION IT WAS BUILT TO ANSWER: if the 48 pairs share zero targets "
        "only because ChEMBL has not recorded them yet, the model should "
        "predict a latent shared target for those pairs. "
        "RESULT: it does not. Of the 48 pairs, "
        f"{lp[0]['pairs_testable']} are testable because both "
        "substances must carry at least one specific target. Among those "
        f"{lp[0]['pairs_testable']}, "
        "the number of pairs given a shared prediction never exceeds what "
        "the same count gives when each substance is handed randomly chosen "
        "proteins instead ("
        # 숫자를 글에 박아 두면 스크립트를 다시 돌렸을 때 본문과 표가
        # 어긋난다. 실제로 어긋났다. 표와 같은 파일에서 읽는다.
        + ", ".join(f"p = {r['p_value']} at the top {r['top_k']} cut-off"
                    for r in lp)
        + "). The apparent "
        f"{lp[-1]['observed_pairs_with_shared_prediction']} of "
        f"{lp[-1]['pairs_testable']} at the top {lp[-1]['top_k']} cut-off is "
        "an artefact of there being only 26 proteins to choose from, which "
        "the random comparison makes visible. "
        "READING: database incompleteness does not explain the zero-shared-"
        "target finding. This strengthens the separate-route reading rather "
        "than weakening it. A prediction is a hypothesis, never a binding "
        "record. Source files: experiment/results/s17_link_prediction.csv and "
        "s17_latent_shared_targets.csv, produced by "
        "experiment/build_link_prediction.py.")

    # --- AOP 후보 뼈대 (experiment/build_aop_skeleton.py) ---
    aop = read_csv(RES / "s18_aop_skeleton.csv")
    ctx["aop_skeleton_table"] = table(
        aop, ["step", "level", "event", "source_db", "n_records"])
    ctx["aop_skeleton_note"] = (
        "AOP-Wiki holds no adverse outcome pathway for opioid-induced "
        "respiratory depression; all 598 AOPs were surveyed and KE 1425 "
        "belongs to AOPs whose outcome is Analgesia. Rather than stop at that "
        "absence, the table sets out a CANDIDATE skeleton assembled only from "
        "evidence this project collected, with the record count and source "
        "database for each step. KE-1, the cellular step, is empty: no "
        "database queried here records a cellular event, and although there "
        "are 509 protein-pathway edges there is no pathway-to-outcome edge, "
        "so the molecular steps do not reach the individual-level outcome. "
        "KE-2 rests on external literature only. State clearly that this is a "
        "proposal and not an established AOP: entering it in AOP-Wiki would "
        "require each key event relationship to be assessed for biological "
        "plausibility and empirical support, which was not done. Source file: "
        "experiment/results/s18_aop_skeleton.csv, produced by "
        "experiment/build_aop_skeleton.py.")

    ctx["attempt_log"] = _log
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
